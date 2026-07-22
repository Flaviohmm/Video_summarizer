from flask_sqlalchemy import SQLAlchemy
from celery import Celery

db = SQLAlchemy()

# Instanciado sem app aqui; é configurado em create_celery() dentro de __init__.py
celery = Celery(__name__)
