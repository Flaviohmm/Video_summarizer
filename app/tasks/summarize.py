from datetime import datetime

from flask import current_app
from openai import OpenAI

from app.extensions import celery, db
from app.models import Video, Transcription, Summary, Job

SUMMARY_PROMPT = """\
Você é um assistente que resume transcrições de vídeos longos em insights acionáveis.
Dada a transcrição abaixo, gere:
1. Um resumo objetivo de até 5 parágrafos.
2. Uma lista de 3 a 7 insights acionáveis (bullet points diretos, sem enrolação).

Transcrição:
{transcript}
"""


@celery.task(name="summarize_video", bind=True, max_retries=2)
def summarize_video_task(self, video_id):
    video = Video.query.get(video_id)
    if not video:
        return

    job = Job(video_id=video.id, stage="summarization", started_at=datetime.utcnow()) 
    db.session.add(job)
    video.status = Video.STATUS_SUMMARIZING
    db.session.commit()

    try:
        transcription = Transcription.query.filter_by(video_id=video.id).first()
        text = transcription.raw_text

        chunks = _chunk_text(text, max_chars=12000)
        summary_text, key_insights, tokens_used = _summarize_chunks(chunks)

        summary = Summary(
            video_id=video.id,
            summary_text=summary_text,
            key_insights=key_insights,
            tokens_used=tokens_used,
            model_used=current_app.config["OPENAI_MODEL"],
        )
        db.session.add(summary)

        video.status = Video.STATUS_DONE
        job.finished_at = datetime.utcnow()
        db.session.commit()

    except Exception as exc:
        job.error = str(exc)
        job.finished_at = datetime.utcnow()
        video.status = Video.STATUS_FAILED
        db.session.commit()
        raise self.retry(exc=exc, countdown=30)


def _chunk_text(text, max_chars):
    """Vídeos longos geram transcrições grandes — divide em blocos para não estourar contexto."""
    return [text[i:i + max_chars] for i in range(0, len(text), max_chars)] or [""]


def _summarize_chunks(chunks):
    client = OpenAI(api_key=current_app.config["OPENAI_API_KEY"])
    model = current_app.config["OPENAI_MODEL"]

    partial_summaries = []
    total_tokens = 0

    for chunk in chunks:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": SUMMARY_PROMPT.format(transcript=chunk)}],
        )
        partial_summaries.append(response.choices[0].message.content)
        total_tokens += response.usage.total_tokens

    # se houve mais de um chunk, faz uma passada final consolidando tudo
    if len(partial_summaries) > 1:
        consolidation_prompt = "Consolide os resumos parciais abaixo em um único resumo final:\n\n" + \
            "\n\n---\n\n".join(partial_summaries)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": consolidation_prompt}],
        )
        final_text = response.choices[0].message.content
        total_tokens += response.usage.total_tokens
    else:
        final_text = partial_summaries[0]

    # extração simples dos insights (na prática, vale pedir JSON estruturado no prompt)
    key_insights = [
        line.strip("-• ").strip()
        for line in final_text.split("\n")
        if line.strip().startswith(("-", "•"))
    ]

    return final_text, key_insights, total_tokens
