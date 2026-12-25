from datetime import datetime

from psycopg.errors import ForeignKeyViolation
from sqlalchemy.exc import IntegrityError

from backend.db.connection import get_engine
from backend.db.translation_requests import find_request, link_request_to_word
from backend.db.translations import insert_completed_translation
from backend.db.word_sets import find_word_set_words, find_word_sets, insert_word_set, insert_word_set_item
from backend.db.words import insert_word
from backend.services.pronunciations import get_pronunciations
from backend.services.translation_requests import TranslationRequestNotFound, TranslationRequestNotReady


class WordSetNotFound(LookupError):
    pass


def get_word_sets() -> list[dict[str, int | str]]:
    """Получить список наборов слов."""
    return [dict(word_set) for word_set in find_word_sets()]


def create_word_set(name: str) -> int:
    return insert_word_set(name)


def add_translation_to_set(set_id: int, request_id: int) -> int:
    """Сохранить готовую карточку и добавить её в набор одной транзакцией."""
    with get_engine().begin() as connection:
        request = find_request(connection, request_id, for_update=True)
        if request is None:
            raise TranslationRequestNotFound(request_id)
        if request["result"] is None:
            raise TranslationRequestNotReady(request_id)

        word_id = request["word_id"]
        if word_id is None:
            payload = request["payload"]
            word_id = insert_word(
                connection, payload["word"], payload["source_language"], payload["context"],
                context_words=payload["context_words"], word_position=payload["word_position"],
            )
            insert_completed_translation(
                connection, word_id, payload["target_language"], payload["provider"], payload["model"], request["result"],
            )
            link_request_to_word(connection, request_id, word_id)
        try:
            insert_word_set_item(connection, set_id, word_id)
        except IntegrityError as error:
            if isinstance(error.orig, ForeignKeyViolation):
                raise WordSetNotFound(set_id) from error
            raise
    return word_id


def get_word_set_words(set_id: int, *, review_at: datetime | None = None) -> list[dict[str, int | str | None]]:
    """Получить сохранённые слова набора с транскрипциями."""
    words = find_word_set_words(set_id, review_at=review_at)
    if words is None:
        raise WordSetNotFound(set_id)
    if review_at is not None:
        words = [word for word in words if word["translation"] is not None]
    keys = [(word["source_language"].lower(), word["lemma"] or word["word"]) for word in words]
    pronunciations = get_pronunciations(set(keys))
    return [dict(word, ipa=pronunciations.get(key)) for word, key in zip(words, keys, strict=True)]
