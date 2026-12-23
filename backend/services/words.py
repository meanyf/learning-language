from backend.config import get_translation_settings
from backend.db.connection import get_engine
from backend.db.translations import insert_translation_request
from backend.db.words import insert_word


def save_word(word: str, source_language: str) -> int:
    settings = get_translation_settings()
    with get_engine().begin() as connection:
        word_id = insert_word(connection, word, source_language)
        insert_translation_request(connection, word_id, settings.target_language, settings.provider, settings.model)
    return word_id
