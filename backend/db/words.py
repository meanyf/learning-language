from sqlalchemy import text
from sqlalchemy.engine import Connection


def insert_word(connection: Connection, word: str, source_language: str) -> int:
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
