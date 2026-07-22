from app import make_celery

# Rodar com: celery -A celery_worker.celery worker --loglevel=info --concurrency=1
# concurrency=1 é importante em workers de GPU: cada worker segura o modelo Whisper
# inteiro na VRAM, então múltiplos processos concorrentes competem pela mesma GPU.
celery = make_celery()
