from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Connection, RowMapping

from backend.db.connection import get_engine


def find_word_sets() -> list[RowMapping]:
    with get_engine().connect() as connection:
        return list(connection.execute(
            text("SELECT id, name FROM word_sets ORDER BY id"),
        ).mappings())


def insert_word_set(name: str) -> int:
    with get_engine().begin() as connection:
        return connection.execute(
            text("INSERT INTO word_sets (name) VALUES (:name) RETURNING id"),
            {"name": name},
        ).scalar_one()


def insert_word_set_item(connection: Connection, set_id: int, word_id: int) -> None:
    connection.execute(
        text("""
            INSERT INTO word_set_items (set_id, word_id)
            VALUES (:set_id, :word_id)
            ON CONFLICT (set_id, word_id) DO NOTHING
        """),
        {"set_id": set_id, "word_id": word_id},
    )


def find_word_set_words(set_id: int, *, review_at: datetime | None = None) -> list[RowMapping] | None:
    """Вернуть слова набора с переводами или None, если набор отсутствует."""
    with get_engine().connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT words.id, words.word, words.source_language, words.context,
                       selected_translation.translation, selected_translation.lemma,
                       selected_translation.context_translation, selected_translation.example,
                       selected_translation.example_translation, word_set_items.review_interval_days
                FROM word_sets
                LEFT JOIN word_set_items ON word_set_items.set_id = word_sets.id
                    AND (CAST(:review_at AS timestamptz) IS NULL OR (
                        word_set_items.learned_at IS NULL
                        AND (word_set_items.next_review_at IS NULL OR word_set_items.next_review_at <= :review_at)
                    ))
                LEFT JOIN words ON words.id = word_set_items.word_id
                LEFT JOIN LATERAL (
                    SELECT translation, lemma, context_translation, example, example_translation
                    FROM translations
                    WHERE word_id = words.id
                    ORDER BY target_language
                    LIMIT 1
                ) AS selected_translation ON TRUE
                WHERE word_sets.id = :set_id
                ORDER BY words.id
                """
            ),
            {"set_id": set_id, "review_at": review_at},
        ).mappings().all()
    if not rows:
        return None
    return [word for word in rows if word["id"] is not None]
