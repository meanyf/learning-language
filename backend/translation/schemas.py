from pydantic import BaseModel, ConfigDict


class SentenceTranslation(BaseModel):
    """Словарный перевод слова, цитата из предложения и её перевод."""

    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)

    translation: str
    example: str
    example_translation: str
