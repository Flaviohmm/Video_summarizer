import uuid 
from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime

from app.extensions import db


def gen_uuid():
    """Generate a UUID string for model primary keys."""
    return str(uuid.uuid4())


class User(db.Model):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(db.String(36), primary_key=True, default=gen_uuid)
    email: Mapped[str] = mapped_column(db.String(255), unique=True, nullable=False)
    plan: Mapped[str] = mapped_column(db.String(50), default="free")
    created_at: Mapped[datetime] = mapped_column(db.DateTime, default=datetime.utcnow)

    videos: Mapped[list["Video"]] = relationship(back_populates="user")


class Video(db.Model):
    __tablename__ = "videos"

    STATUS_PENDING = "pending"
    STATUS_TRANSCRIBING = "transcribing"
    STATUS_SUMMARIZING = "summarizing"
    STATUS_DONE = "done"
    STATUS_FAILED = "failed"

    id: Mapped[str] = mapped_column(db.String(36), primary_key=True, default=gen_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
    source_type = db.Column(db.String(20), nullable=False)  # upload | youtube_url
    source_url = db.Column(db.String(1000))  # se for youtube_url
    storage_path = db.Column(db.String(500))  # caminho no S3 se for upload
    duration_seconds = db.Column(db.Integer)
    status = db.Column(db.String(20), default=STATUS_PENDING)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    transcription = db.relationship("Transcription", backref="video", uselist=False)
    summary = db.relationship("Summary", backref="video", uselist=False)
    jobs = db.relationship("Job", backref="video", lazy=True)
    user: Mapped["User"] = relationship(back_populates="videos")


class Transcription(db.Model):
    __tablename__ = "transcriptions"

    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    video_id = db.Column(db.String(36), db.ForeignKey("videos.id"), nullable=False)
    raw_text = db.Column(db.Text)
    language = db.Column(db.String(10))
    whisper_model_used = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Summary(db.Model):
    __tablename__ = "summaries"

    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    video_id = db.Column(db.String(36), db.ForeignKey("videos.id"), nullable=False)
    summary_text = db.Column(db.Text)
    key_insights = db.Column(db.JSON)  # lista de insights acionáveis
    tokens_used = db.Column(db.Integer)
    model_used = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Job(db.Model):
    """Rastreia cada etapa assíncrona de um vídeo — essencial para debugar filas."""

    __tablename__ = "jobs"

    id = db.Column(db.String(36), primary_key=True, default=gen_uuid)
    video_id = db.Column(db.String(36), db.ForeignKey("videos.id"), nullable=False)
    stage = db.Column(db.String(30))  # transcription | summarization
    worker_id = db.Column(db.String(100))
    started_at = db.Column(db.DateTime)
    finished_at = db.Column(db.DateTime)
    error = db.Column(db.Text)
