from sqlalchemy import text
from sqlalchemy.engine import Connection


def insert_completed_translation(
    connection: Connection, word_id: int, target_language: str, provider: str, model: str, result: dict
) -> None:
    connection.execute(
        text("""
            INSERT INTO translations (
                word_id, target_language, provider, model, queued_at, translation, lemma, example, example_translation
            )
            VALUES (
                :word_id, :target_language, :provider, :model, now(), :translation, :lemma, :example, :example_translation
            )
        """),
        {**result, "word_id": word_id, "target_language": target_language, "provider": provider, "model": model},
    )
