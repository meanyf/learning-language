from pydantic import BaseModel, ConfigDict


class SentenceTranslation(BaseModel):
    """Словарная форма, перевод слова или выражения, цитата и её перевод."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)

    lemma: str
    translation: str
    example: str
    example_translation: str
