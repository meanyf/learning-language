import os

from celery import Celery
from dotenv import load_dotenv

from backend.config import ENV_FILE
from backend.translation.translator import PROVIDERS, TranslationError, translate_word

load_dotenv(ENV_FILE)

app = Celery(
    "learning_language",
    broker=os.getenv("CELERY_BROKER_URL", "amqp://guest:guest@127.0.0.1:5672//"),
)
app.conf.update(
    task_default_queue="translations",
    broker_transport_options={"confirm_publish": True},
)


@app.task(name="translation.translate_word", acks_late=True, reject_on_worker_lost=True)
def translate_word_task(word: str, source_language: str, target_language: str, provider: str, model: str) -> str:
    if provider not in PROVIDERS:
        raise TranslationError(f"Choose a provider from {', '.join(PROVIDERS)}.")

    key_name = f"{provider.upper()}_API_KEY"
    api_key = os.getenv(key_name, "").strip()
    if not api_key:
        raise TranslationError(f"Set {key_name} in the worker environment.")

    return translate_word(word, source_language, target_language, provider=provider, model=model, api_key=api_key)
