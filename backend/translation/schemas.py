from pydantic import BaseModel, ConfigDict


class _WordMeaning(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)

    lemma: str
    translation: str


class ContextualTranslation(_WordMeaning):
    """Словарная форма и переводы слова и его контекста."""

    context_translation: str


class SentenceTranslation(BaseModel):
    """Словарный перевод слова, цитата из предложения и её перевод."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)

    translation: str
    example: str
    example_translation: str
