import os

from litellm import APIConnectionError, InternalServerError, RateLimitError, ServiceUnavailableError, Timeout
from sqlalchemy.exc import OperationalError

from backend.db.translations import get_saved_translation, save_translation
from backend.services.sentence_translations import get_sentence_word_translation
from backend.translation.queue import TRANSLATE_WORD_TASK, app
from backend.translation.schemas import ContextualTranslation
from backend.translation.translator import PROVIDERS, TranslationError, translate_sentence, translate_word


def _get_provider_api_key(provider: str) -> str:
    if provider not in PROVIDERS:
        raise TranslationError(f"Choose a provider from {', '.join(PROVIDERS)}.")
    key_name = f"{provider.upper()}_API_KEY"
    api_key = os.getenv(key_name, "").strip()
    if not api_key:
        raise TranslationError(f"Set {key_name} in the worker environment.")
    return api_key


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
    context_words: list[str] | None = None,
    word_position: int | None = None,
) -> str:
    if word_id is not None:
        saved = get_saved_translation(word_id, target_language)
        if saved is not None:
            return saved

    if context_words is not None or word_position is not None:
        if context is None or context_words is None or word_position is None:
            raise TranslationError("Missing sentence or selected word position.")
        if not 1 <= word_position <= len(context_words) or context_words[word_position - 1] != word:
            raise TranslationError("The selected word does not match its sentence position.")
        result = get_sentence_word_translation(
            context, context_words, word_position, source_language, target_language, provider=provider, model=model,
            translate=lambda: translate_sentence(
                context, context_words, source_language, target_language, provider=provider, model=model,
                api_key=_get_provider_api_key(provider),
            ),
        )
    else:
        result = translate_word(
            word, source_language, target_language, provider=provider, model=model,
            api_key=_get_provider_api_key(provider), context=context,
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
