from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Connection, RowMapping


def lock_sentence_translation(connection: Connection, cache_key: bytes) -> None:
    """Дождаться завершения другой транзакции для того же разбора."""
    lock_id = int.from_bytes(cache_key[:8], byteorder="big", signed=True)
    connection.execute(text("SELECT pg_advisory_xact_lock(:lock_id)"), {"lock_id": lock_id})


def find_sentence_translation(connection: Connection, cache_key: bytes) -> RowMapping | None:
    return connection.execute(
        text("SELECT context_translation, words FROM sentence_translations WHERE cache_key = :cache_key"),
        {"cache_key": cache_key},
    ).mappings().one_or_none()


def insert_sentence_translation(
    connection: Connection,
    cache_key: bytes,
    *,
    sentence: str,
    source_language: str,
    target_language: str,
    provider: str,
    model: str,
    prompt_version: int,
    context_translation: str,
    words: list[dict],
) -> None:
    connection.execute(
        text(
            """
            INSERT INTO sentence_translations (
                cache_key, sentence, source_language, target_language, provider, model,
                prompt_version, context_translation, words
            )
            VALUES (
                :cache_key, :sentence, :source_language, :target_language, :provider, :model,
                :prompt_version, :context_translation, :words
            )
            """
        ).bindparams(bindparam("words", type_=JSONB)),
        {
            "cache_key": cache_key,
            "sentence": sentence,
            "source_language": source_language,
            "target_language": target_language,
            "provider": provider,
            "model": model,
            "prompt_version": prompt_version,
            "context_translation": context_translation,
            "words": words,
        },
    )
