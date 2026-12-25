import os

from celery import Celery
from dotenv import load_dotenv

from backend.config import ENV_FILE

load_dotenv(ENV_FILE)

TRANSLATE_REQUEST_TASK = "translation.translate_request"

app = Celery(
    "learning_language",
    broker=os.getenv("CELERY_BROKER_URL", "amqp://guest:guest@127.0.0.1:5672//"),
)
app.conf.update(
    task_default_queue="translations",
    broker_transport_options={"confirm_publish": True},
)
