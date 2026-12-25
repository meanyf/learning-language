from dataclasses import asdict

from backend.config import get_translation_settings
from backend.db.connection import get_engine
from backend.db.translation_requests import find_request, insert_request


class TranslationRequestNotFound(LookupError):
    pass


class TranslationRequestNotReady(ValueError):
    pass


def request_translation(selection: dict) -> int:
    """Создать заявку на перевод выбранного слова."""
    payload = {**selection, **asdict(get_translation_settings())}
    with get_engine().begin() as connection:
        return insert_request(connection, payload)


def get_translation_result(request_id: int) -> dict:
    """Вернуть состояние заявки и готовый перевод."""
    with get_engine().connect() as connection:
        request = find_request(connection, request_id)
    if request is None:
        raise TranslationRequestNotFound(request_id)
    if request["result"] is not None:
        return {"status": "ready", **request["result"]}
    return {"status": "failed" if request["failed_at"] is not None else "pending", "translation": None}
