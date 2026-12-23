from sqlalchemy import text
from sqlalchemy.engine import Connection


def insert_word(connection: Connection, word: str, source_language: str, context: str | None = None) -> int:
    return connection.execute(
        text(
            """
            INSERT INTO words (word, source_language, context)
            VALUES (:word, :source_language, :context)
            RETURNING id
            """
        ),
        {"word": word, "source_language": source_language, "context": context},
    ).scalar_one()
