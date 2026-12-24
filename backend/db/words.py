from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Connection


def insert_word(
    connection: Connection,
    word: str,
    source_language: str,
    context: str | None = None,
    *,
    context_words: list[str] | None = None,
    word_position: int | None = None,
) -> int:
    return connection.execute(
        text(
            """
            INSERT INTO words (word, source_language, context, context_words, word_position)
            VALUES (:word, :source_language, :context, :context_words, :word_position)
            RETURNING id
            """
        ).bindparams(bindparam("context_words", type_=JSONB(none_as_null=True))),
        {
            "word": word,
            "source_language": source_language,
            "context": context,
            "context_words": context_words,
            "word_position": word_position,
        },
    ).scalar_one()
