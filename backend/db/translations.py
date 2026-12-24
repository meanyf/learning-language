from sqlalchemy import text
from sqlalchemy.engine import Connection, RowMapping

from backend.db.connection import get_engine


def insert_translation_request(
    connection: Connection, word_id: int, target_language: str, provider: str, model: str
) -> None:
    connection.execute(
        text(
            """
            INSERT INTO translations (word_id, target_language, provider, model)
            VALUES (:word_id, :target_language, :provider, :model)
            """
        ),
        {"word_id": word_id, "target_language": target_language, "provider": provider, "model": model},
    )


def get_unpublished_translation(connection: Connection) -> RowMapping | None:
    return connection.execute(
        text(
            """
            SELECT t.word_id, t.target_language, t.provider, t.model, w.word, w.source_language,
                   w.context, w.context_words, w.word_position
            FROM translations AS t
            JOIN words AS w ON w.id = t.word_id
            WHERE t.queued_at IS NULL
            ORDER BY t.word_id, t.target_language
            LIMIT 1
            FOR UPDATE OF t SKIP LOCKED
            """
        )
    ).mappings().one_or_none()


def mark_translation_queued(connection: Connection, word_id: int, target_language: str) -> None:
    connection.execute(
        text(
            """
            UPDATE translations SET queued_at = now()
            WHERE word_id = :word_id AND target_language = :target_language
            """
        ),
        {"word_id": word_id, "target_language": target_language},
    )


def find_word_translation(word_id: int) -> RowMapping | None:
    with get_engine().connect() as connection:
        return connection.execute(
            text(
                """
                SELECT t.translation, t.lemma, w.context, t.context_translation, t.example, t.example_translation
                FROM translations AS t
                JOIN words AS w ON w.id = t.word_id
                WHERE t.word_id = :word_id
                ORDER BY t.target_language
                LIMIT 1
                """
            ),
            {"word_id": word_id},
        ).mappings().one_or_none()


def get_saved_translation(word_id: int, target_language: str) -> str | None:
    with get_engine().connect() as connection:
        return connection.execute(
            text(
                """
                SELECT translation FROM translations
                WHERE word_id = :word_id AND target_language = :target_language
                """
            ),
            {"word_id": word_id, "target_language": target_language},
        ).scalar_one()


def save_translation(
    word_id: int,
    target_language: str,
    translation: str,
    *,
    lemma: str | None = None,
    context_translation: str | None = None,
    example: str | None = None,
    example_translation: str | None = None,
) -> None:
    with get_engine().begin() as connection:
        connection.execute(
            text(
                """
                UPDATE translations
                SET translation = :translation, lemma = :lemma, context_translation = :context_translation,
                    example = :example, example_translation = :example_translation
                WHERE word_id = :word_id AND target_language = :target_language AND translation IS NULL
                """
            ),
            {
                "word_id": word_id,
                "target_language": target_language,
                "translation": translation,
                "lemma": lemma,
                "context_translation": context_translation,
                "example": example,
                "example_translation": example_translation,
            },
        )
