from psycopg.errors import ForeignKeyViolation
from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import IntegrityError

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


def insert_word_set_item(set_id: int, word_id: int) -> bool:
    """Вернуть False, если набор или слово отсутствует."""
    try:
        with get_engine().begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO word_set_items (set_id, word_id)
                    VALUES (:set_id, :word_id)
                    ON CONFLICT (set_id, word_id) DO NOTHING
                    """
                ),
                {"set_id": set_id, "word_id": word_id},
            )
    except IntegrityError as error:
        if isinstance(error.orig, ForeignKeyViolation):
            return False
        raise
    return True


def find_word_set_words(set_id: int) -> list[RowMapping] | None:
    """Вернуть слова набора с переводами или None, если набор отсутствует."""
    with get_engine().connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT words.id, words.word, words.source_language, words.context,
                       selected_translation.translation, selected_translation.lemma,
                       selected_translation.context_translation, selected_translation.example,
                       selected_translation.example_translation
                FROM word_sets
                LEFT JOIN word_set_items ON word_set_items.set_id = word_sets.id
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
            {"set_id": set_id},
        ).mappings().all()
    if not rows:
        return None
    return [word for word in rows if word["id"] is not None]
