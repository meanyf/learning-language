from typing import Annotated

from pydantic import BaseModel, StringConstraints

NonEmptyText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]+$"),
]


class WordCreate(BaseModel):
    word: NonEmptyText
    source_language: NonEmptyText
    context: NonEmptyText | None = None


class WordCreated(BaseModel):
    id: int


class WordTranslation(BaseModel):
    translation: str | None
    lemma: str | None = None
    context: str | None = None
    context_translation: str | None = None


class WordSetCreate(BaseModel):
    name: NonEmptyText


class WordSet(BaseModel):
    id: int
    name: str


class WordSetWord(BaseModel):
    id: int
    word: str
    source_language: str
    context: str | None
