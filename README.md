# 🎬 Video Summarizer

Plataforma que transcreve e resume vídeos longos automaticamente usando IA,
entregando insights acionáveis em segundos.

**Stack:** Python · Flask · Celery · Redis · PostgreSQL · faster-whisper (self-hosted) · OpenAI API

## Como funciona
1. Envie um vídeo (upload ou link do YouTube)
2. Um worker transcreve o áudio localmente com Whisper
3. A transcrição é resumida pela API da OpenAI em insights acionáveis
4. Acompanhe o status e receba o resumo via API

#

# Micro SaaS de resumo de vídeos

## Estrutura

```
app/
  __init__.py         → application factory (Flask + Celery)
  config.py           → configurações via variáveis de ambiente
  extensions.py       → instâncias compartilhadas (db, celery)
  models/             → modelos SQLAlchemy (User, Video, Transcription, Summary, Job)
  routes/videos.py     → endpoints da API
  tasks/
    transcribe.py      → task Celery: extrai áudio e transcreve com faster-whisper
    summarize.py        → task Celery: sumariza a transcrição com a API da OpenAI
run.py                 → entrypoint da API Flask
celery_worker.py       → entrypoint do worker Celery
requirements.txt
```

## Setup local

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/video_summarizer
export REDIS_URL=redis://localhost:6379/0
export OPENAI_API_KEY=sk-...
export WHISPER_DEVICE=cuda   # ou "cpu" se não tiver GPU disponível

# subir Postgres e Redis (ex: via docker-compose)
```

## Rodando

Terminal 1 — API:
```bash
python run.py
```

Terminal 2 — worker (processa transcrição + sumarização):
```bash
celery -A celery_worker.celery worker --loglevel=info --concurrency=1
```

## Fluxo de uso

```bash
# Criar vídeo a partir de uma URL do YouTube
curl -X POST http://localhost:5000/videos \
  -H "X-User-Id: user-123" \
  -F "youtube_url=https://youtube.com/watch?v=..."

# Consultar status
curl http://localhost:5000/videos/<video_id>/status

# Pegar o resumo quando status = done
curl http://localhost:5000/videos/<video_id>/summary
```

## Próximos passos sugeridos

1. Trocar `X-User-Id` por autenticação real (JWT com Flask-JWT-Extended)
2. Implementar upload real para S3 (`boto3`) nos comentários marcados em `routes/videos.py`
3. Adicionar migrations com `Flask-Migrate` / Alembic
4. Configurar autoscaling do worker Celery por profundidade de fila (KEDA, Runpod Serverless etc.)
5. Adicionar WebSocket ou SSE para notificação de status em tempo real, em vez de polling
