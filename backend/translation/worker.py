import os

from litellm import APIConnectionError, InternalServerError, RateLimitError, ServiceUnavailableError, Timeout
from sqlalchemy.exc import OperationalError

from backend.db.connection import get_engine
from backend.db.translation_requests import complete_request, fail_request, find_request
from backend.services.sentence_translations import get_sentence_word_translation
from backend.translation.queue import TRANSLATE_REQUEST_TASK, app
from backend.translation.schemas import SentenceTranslation
from backend.translation.translator import PROVIDERS, TranslationError, translate_sentence

RETRYABLE_ERRORS = (
    APIConnectionError, InternalServerError, RateLimitError, ServiceUnavailableError, Timeout, OperationalError,
)


def _get_provider_api_key(provider: str) -> str:
    if provider not in PROVIDERS:
        raise TranslationError(f"Choose a provider from {', '.join(PROVIDERS)}.")
    key_name = f"{provider.upper()}_API_KEY"
    api_key = os.getenv(key_name, "").strip()
    if not api_key:
        raise TranslationError(f"Set {key_name} in the worker environment.")
    return api_key


def _translate(
    word: str,
    source_language: str,
    target_language: str,
    provider: str,
    model: str,
    *,
    context: str | None = None,
    context_words: list[str] | None = None,
    word_position: int | None = None,
) -> SentenceTranslation:
    if context is not None or context_words is not None or word_position is not None:
        if context is None or context_words is None or word_position is None:
            raise TranslationError("Missing sentence or selected word position.")
        if not 1 <= word_position <= len(context_words) or context_words[word_position - 1] != word:
            raise TranslationError("The selected word does not match its sentence position.")
        return get_sentence_word_translation(
            context, context_words, word_position, source_language, target_language, provider=provider, model=model,
            translate=lambda: translate_sentence(
                context, context_words, word_position, source_language, target_language, provider=provider, model=model,
                api_key=_get_provider_api_key(provider),
            ),
        )

    return translate_sentence(
        word, [word], 1, source_language, target_language, provider=provider, model=model,
        api_key=_get_provider_api_key(provider),
    )


@app.task(
    bind=True,
    name=TRANSLATE_REQUEST_TASK,
    acks_late=True,
    reject_on_worker_lost=True,
    autoretry_for=RETRYABLE_ERRORS,
    retry_backoff=True,
    max_retries=5,
)
def translate_request_task(self, request_id: int) -> None:
    """Заполнить результат предпросмотра, чтобы расширение могло его прочитать."""
    with get_engine().connect() as connection:
        request = find_request(connection, request_id)
    if request is None or request["result"] is not None or request["failed_at"] is not None:
        return

    try:
        result = _translate(**request["payload"])
        with get_engine().begin() as connection:
            complete_request(connection, request_id, result.model_dump())
    except Exception as error:
        if not isinstance(error, RETRYABLE_ERRORS) or self.request.retries >= self.max_retries:
            with get_engine().begin() as connection:
                fail_request(connection, request_id)
        raise
