import json
from collections.abc import Callable
from hashlib import sha256

from backend.db.connection import get_engine
from backend.db.sentence_translations import (
    find_sentence_translation,
    insert_sentence_translation,
    lock_sentence_translation,
)
from backend.translation.schemas import ContextualTranslation, SentenceTranslation
from backend.translation.translator import SENTENCE_PROMPT_VERSION


def get_sentence_word_translation(
    sentence: str,
    context_words: list[str],
    word_position: int,
    source_language: str,
    target_language: str,
    *,
    provider: str,
    model: str,
    translate: Callable[[], SentenceTranslation],
) -> ContextualTranslation:
    """Получить карточку из кэша или заполнить кэш разбором предложения."""
    metadata = {
        "sentence": sentence,
        "source_language": source_language,
        "target_language": target_language,
        "provider": provider,
        "model": model,
        "prompt_version": SENTENCE_PROMPT_VERSION,
    }
    key_data = json.dumps({**metadata, "context_words": context_words}, sort_keys=True, ensure_ascii=False)
    cache_key = sha256(key_data.encode("utf-8")).digest()

    with get_engine().begin() as connection:
        lock_sentence_translation(connection, cache_key)
        cached = find_sentence_translation(connection, cache_key)
        if cached is None:
            result = translate()
            insert_sentence_translation(connection, cache_key, **metadata, **result.model_dump())
        else:
            result = SentenceTranslation.model_validate(dict(cached))

    selected = result.words[word_position - 1]
    return ContextualTranslation(
        lemma=selected.lemma, translation=selected.translation, context_translation=result.context_translation,
    )
