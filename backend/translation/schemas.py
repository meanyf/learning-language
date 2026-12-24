from pydantic import BaseModel, ConfigDict, Field


class _WordMeaning(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)

    lemma: str
    translation: str


class ContextualTranslation(_WordMeaning):
    """Словарная форма и переводы слова и его контекста."""

    context_translation: str


class SentenceWordTranslation(_WordMeaning):
    position: int = Field(ge=1)


class SentenceTranslation(BaseModel):
    """Перевод предложения и карточки слов по их позициям."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)

    context_translation: str
    words: list[SentenceWordTranslation]
