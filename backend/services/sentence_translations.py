import json
from collections.abc import Callable
from hashlib import sha256

from backend.db.connection import get_engine
from backend.db.sentence_translations import (
    find_sentence_translation,
    insert_sentence_translation,
    lock_sentence_translation,
)
from backend.translation.schemas import SentenceTranslation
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
) -> SentenceTranslation:
    """Получить из кэша перевод для выбранной позиции в предложении."""
    metadata = {
        "sentence": sentence,
        "source_language": source_language,
        "target_language": target_language,
        "provider": provider,
        "model": model,
        "prompt_version": SENTENCE_PROMPT_VERSION,
    }
    word = context_words[word_position - 1]
    key_data = json.dumps(
        {**metadata, "word": word, "word_occurrence": context_words[:word_position].count(word)},
        sort_keys=True,
        ensure_ascii=False,
    )
    cache_key = sha256(key_data.encode("utf-8")).digest()

    with get_engine().begin() as connection:
        lock_sentence_translation(connection, cache_key)
        cached = find_sentence_translation(connection, cache_key)
        if cached is None:
            result = translate()
            insert_sentence_translation(connection, cache_key, **metadata, **result.model_dump())
            return result
        return SentenceTranslation.model_validate(dict(cached))
