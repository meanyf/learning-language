from backend.config import get_translation_settings
from backend.db.connection import get_engine
from backend.db.translations import find_word_translation, insert_translation_request
from backend.db.words import insert_word


class TranslationRequestNotFound(LookupError):
    pass


def get_word_translation(word_id: int) -> dict[str, str | None]:
    """Получить результат существующей заявки на перевод слова."""
    request = find_word_translation(word_id)
    if request is None:
        raise TranslationRequestNotFound(word_id)
    if request["context"] is None:
        return {"translation": request["translation"]}
    result = dict(request)
    if result["example"] is None:
        del result["example"], result["example_translation"]
    return result


def save_word(
    word: str,
    source_language: str,
    context: str | None = None,
    *,
    context_words: list[str] | None = None,
    word_position: int | None = None,
) -> int:
    settings = get_translation_settings()
    with get_engine().begin() as connection:
        word_id = insert_word(
            connection, word, source_language, context,
            context_words=context_words, word_position=word_position,
        )
        insert_translation_request(connection, word_id, settings.target_language, settings.provider, settings.model)
    return word_id
