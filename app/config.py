import os


class Config:
    """Configuração base. Valores sensíveis vêm sempre de variáveis de ambiente."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-key-troque-em-producao")

    # Banco de dados
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/video_summarizer"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Fila (Celery + Redis)
    CELERY_BROKER_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    CELERY_RESULT_BACKEND = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

    # Storage (S3 ou compatível, ex: MinIO em dev)
    S3_BUCKET = os.environ.get("S3_BUCKET", "video-summarizer-dev")
    S3_ENDPOINT_URL = os.environ.get("S3_ENDPOINT_URL")  # None = AWS padrão
    S3_ACCESS_KEY = os.environ.get("S3_ACCESS_KEY")
    S3_SECRET_KEY = os.environ.get("S3_SECRET_KEY")

    # Whisper (self-hosted)
    WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "medium")
    WHISPER_DEVICE = os.environ.get("WHISPER_DEVICE", "cuda")  # cuda | cpu
    WHISPER_COMPUTE_TYPE = os.environ.get("WHISPER_COMPUTE_TYPE", "float16")

    # OpenAI (sumarização)
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
    OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    MAX_CONTENT_LENGTH = 2 * 1024 * 1024 * 1024  # 2GB por upload


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}
