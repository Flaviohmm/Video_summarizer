import os
import uuid

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import Video, Summary
from app.tasks.transcribe import transcribe_video_task

videos_bp = Blueprint("videos", __name__)

ALLOWED_EXTENSIONS = {"mp4", "mov", "mkv", "webm"}


def _allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@videos_bp.route("", methods=["POST"])
def create_video():
    """
    Cria um vídeo a partir de upload de arquivo OU de uma URL do YouTube,
    e dispara o job de transcrição de forma assíncrona.
    """
    user_id = request.headers.get("X-User-Id")  # substituir por auth real (JWT etc.)
    if not user_id:
        return jsonify({"error": "usuário não autenticado"}), 401

    youtube_url = request.form.get("youtube_url")
    file = request.files.get("file")

    if not youtube_url and not file:
        return jsonify({"error": "envie 'file' ou 'youtube_url'"}), 400

    video = Video(user_id=user_id)

    if youtube_url:
        video.source_type = "youtube_url"
        video.source_url = youtube_url
    else:
        if not _allowed_file(file.filename):
            return jsonify({"error": "formato de arquivo não suportado"}), 400
        filename = secure_filename(file.filename)
        storage_key = f"uploads/{uuid.uuid4()}_{filename}"
        # aqui entra a chamada real de upload pro S3 (ex: boto3 put_object)
        # s3_client.upload_fileobj(file, bucket, storage_key)
        video.source_type = "upload"
        video.storage_path = storage_key

    db.session.add(video)
    db.session.commit()

    transcribe_video_task.delay(video.id)

    return jsonify({"id": video.id, "status": video.status}), 201


@videos_bp.route("/<video_id>/status", methods=["GET"])
def get_status(video_id):
    video = Video.query.get_or_404(video_id)
    return jsonify({"id": video.id, "status": video.status})


@videos_bp.route("/<video_id>/summary", methods=["GET"])
def get_summary(video_id):
    video = Video.query.get_or_404(video_id)

    if video.status != Video.STATUS_DONE:
        return jsonify({"status": video.status, "message": "ainda processando"}), 202

    summary = Summary.query.filter_by(video_id=video.id).first()
    if not summary:
        return jsonify({"error": "resumo não encontrado"}), 404

    return jsonify({
        "summary": summary.summary_text,
        "key_insights": summary.key_insights,
        "model_used": summary.model_used,
    })


@videos_bp.route("", methods=["GET"])
def list_videos():
    user_id = request.headers.get("X-User-Id")
    if not user_id:
        return jsonify({"error": "usuário não autenticado"}), 401

    videos = Video.query.filter_by(user_id=user_id).order_by(Video.created_at.desc()).all()
    return jsonify([
        {"id": v.id, "status": v.status, "created_at": v.created_at.isoformat()}
        for v in videos
    ])


@videos_bp.route("/<video_id>/reprocess", methods=["POST"])
def reprocess_video(video_id):
    video = Video.query.get_or_404(video_id)
    video.status = Video.STATUS_PENDING
    db.session.commit()
    transcribe_video_task.delay(video.id)
    return jsonify({"id": video.id, "status": video.status})
