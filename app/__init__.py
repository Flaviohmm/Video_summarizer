from flask import Flask
from celery import Celery
from flask_migrate import Migrate

from app.config import config_by_name
from app.extensions import db, celery as celery_instance

migrate = Migrate()

def create_app(env_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[env_name])

    db.init_app(app)
    migrate.init_app(app, db)
    _configure_celery(app)

    from app.routes.videos import videos_bp

    app.register_blueprint(videos_bp, url_prefix="/videos")

    return app


def _configure_celery(app):
    """Liga o Celery às configs do Flask e garante contexto de app dentro das tasks."""
    celery_instance.conf.update(
        broker_url=app.config["CELERY_BROKER_URL"],
        result_backend=app.config["CELERY_RESULT_BACKEND"]
    )

    class ContextTask(celery_instance.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
            
    celery_instance.Task = ContextTask
    return celery_instance


def make_celery():
    """Usado pelo entrypoint do worker (celery_worker.py)."""
    app = create_app(env_name="production")
    return celery_instance
