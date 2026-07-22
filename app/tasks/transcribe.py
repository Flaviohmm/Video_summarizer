from datetime import datetime

from flask import current_app

from app.extensions import celery, db
from app.models import Video, Transcription, Job
from app.tasks.summarize import summarize_video_task

# faster-whisper é carregado uma vez por processo worker (evita recarregar o modelo a cada job)
_whisper_model = None


def _get_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel

        _whisper_model = WhisperModel(
            current_app.config["WHISPER_MODEL"],
            device=current_app.config["WHISPER_DEVICE"],
            compute_type=current_app.config["WHISPER_COMPUTE_TYPE"],
        )
    return _whisper_model


@celery.task(name="transcribe_video", bind=True, max_retries=2)
def transcribe_video_task(self, video_id):
    video = Video.query.get(video_id)
    if not video:
        return

    job = Job(video_id=video.id, stage="transcription", started_at=datetime.utcnow())
    db.session.add(job)
    video.status = Video.STATUS_TRANSCRIBING
    db.session.commit()

    try:
        audio_path = _extract_audio(video)

        model = _get_whisper_model()
        segments, info = model.transcribe(audio_path, vad_filter=True)
        full_text = " ".join(segment.text.strip() for segment in segments)

        transcription = Transcription(
            video_id=video.id,
            raw_text=full_text,
            language=info.language,
            whisper_model_used=current_app.config["WHISPER_MODEL"],
        )
        db.session.add(transcription)

        job.finished_at = datetime.utcnow()
        db.session.commit()

        summarize_video_task.delay(video.id)

    except Exception as exc:
        job.error = str(exc)
        job.finished_at = datetime.utcnow()
        video.status = Video.STATUS_FAILED
        db.session.commit()
        raise self.retry(exc=exc, countdown=30)


def _extract_audio(video):
    """
    Baixa (se youtube_url) ou lê do S3 (se upload), extrai áudio em .wav 16kHz mono
    usando ffmpeg, e retorna o caminho local temporário.
    """
    import subprocess
    import tempfile

    local_input = f"/tmp/{video.id}_input"
    local_audio = f"/tmp/{video.id}.wav"

    if video.source_type == "youtube_url":
        # yt-dlp baixa o vídeo/áudio a partir da URL
        subprocess.run(
            ["yt-dlp", "-f", "bestaudio", "-o", local_input, video.source_url],
            check=True,
        )
    else:
        # aqui entra o download real do S3 (ex: boto3 download_file)
        pass

    subprocess.run(
        ["ffmpeg", "-i", local_input, "-ar", "16000", "-ac", "1", local_audio, "-y"],
        check=True,
    )

    return local_audio
