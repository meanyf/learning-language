import os

from litellm import APIConnectionError, InternalServerError, RateLimitError, ServiceUnavailableError, Timeout
from sqlalchemy.exc import OperationalError

from backend.db.translations import get_saved_translation, save_translation
from backend.translation.queue import TRANSLATE_WORD_TASK, app
from backend.translation.translator import ContextualTranslation, PROVIDERS, TranslationError, translate_word


@app.task(
    name=TRANSLATE_WORD_TASK,
    acks_late=True,
    reject_on_worker_lost=True,
    autoretry_for=(
        APIConnectionError,
        InternalServerError,
        RateLimitError,
        ServiceUnavailableError,
        Timeout,
        OperationalError,
    ),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def translate_word_task(
    word: str,
    source_language: str,
    target_language: str,
    provider: str,
    model: str,
    *,
    word_id: int | None = None,
    context: str | None = None,
) -> str:
    if word_id is not None:
        saved = get_saved_translation(word_id, target_language)
        if saved is not None:
            return saved

    if provider not in PROVIDERS:
        raise TranslationError(f"Choose a provider from {', '.join(PROVIDERS)}.")

    key_name = f"{provider.upper()}_API_KEY"
    api_key = os.getenv(key_name, "").strip()
    if not api_key:
        raise TranslationError(f"Set {key_name} in the worker environment.")

    result = translate_word(
        word, source_language, target_language, provider=provider, model=model, api_key=api_key, context=context
    )
    if isinstance(result, ContextualTranslation):
        if word_id is not None:
            save_translation(
                word_id, target_language, result.translation, lemma=result.lemma,
                context_translation=result.context_translation,
            )
        return result.translation
    if word_id is not None:
        save_translation(word_id, target_language, result)
    return result
