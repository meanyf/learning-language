from typing import Annotated

from pydantic import BaseModel, StringConstraints

NonEmptyText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]+$"),
]


class WordCreate(BaseModel):
    word: NonEmptyText
    source_language: NonEmptyText


class WordCreated(BaseModel):
    id: int


class WordTranslation(BaseModel):
    translation: str | None
