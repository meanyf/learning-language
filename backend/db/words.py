from sqlalchemy import text

from backend.db.connection import engine


def insert_word(word: str, source_language: str) -> int:
    with engine.begin() as connection:
        return connection.execute(
            text(
                """
                INSERT INTO words (word, source_language)
                VALUES (:word, :source_language)
                RETURNING id
                """
            ),
            {"word": word, "source_language": source_language},
        ).scalar_one()
