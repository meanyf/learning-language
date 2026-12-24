from sqlalchemy import bindparam, text

from backend.db.connection import get_engine

PronunciationKey = tuple[str, str]


def find_pronunciations(keys: set[PronunciationKey]) -> dict[PronunciationKey, str | None]:
    """Загрузить сохранённые транскрипции одним запросом."""
    if not keys:
        return {}
    statement = text(
        "SELECT language, term, ipa FROM pronunciations WHERE (language, term) IN :keys"
    ).bindparams(bindparam("keys", expanding=True))
    with get_engine().connect() as connection:
        rows = connection.execute(statement, {"keys": list(keys)})
        return {(language, term): ipa for language, term, ipa in rows}


def insert_pronunciations(pronunciations: dict[PronunciationKey, str | None]) -> None:
    """Сохранить новые транскрипции, учитывая параллельные запросы."""
    if not pronunciations:
        return
    rows = [
        {"language": language, "term": term, "ipa": ipa}
        for (language, term), ipa in sorted(pronunciations.items())
    ]
    with get_engine().begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO pronunciations (language, term, ipa)
                VALUES (:language, :term, :ipa)
                ON CONFLICT (language, term) DO NOTHING
                """
            ),
            rows,
        )
