from backend.db.word_sets import find_word_set_words, find_word_sets, insert_word_set, insert_word_set_item
from backend.services.pronunciations import get_pronunciations


class WordSetNotFound(LookupError):
    pass


class WordSetItemTargetNotFound(LookupError):
    pass


def get_word_sets() -> list[dict[str, int | str]]:
    """Получить список наборов слов."""
    return [dict(word_set) for word_set in find_word_sets()]


def create_word_set(name: str) -> int:
    return insert_word_set(name)


def add_word_to_set(set_id: int, word_id: int) -> None:
    """Добавить сохранённое слово в набор."""
    if not insert_word_set_item(set_id, word_id):
        raise WordSetItemTargetNotFound(set_id, word_id)


def get_word_set_words(set_id: int) -> list[dict[str, int | str | None]]:
    """Получить сохранённые слова набора с транскрипциями."""
    words = find_word_set_words(set_id)
    if words is None:
        raise WordSetNotFound(set_id)
    keys = [(word["source_language"].lower(), word["lemma"] or word["word"]) for word in words]
    pronunciations = get_pronunciations(set(keys))
    return [dict(word, ipa=pronunciations.get(key)) for word, key in zip(words, keys, strict=True)]
