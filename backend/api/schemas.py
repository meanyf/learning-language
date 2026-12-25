from datetime import datetime
from typing import Annotated, Literal

from fastapi import Path

from pydantic import BaseModel, Field, StringConstraints, model_validator

NonEmptyText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]+$"),
]
DatabaseId = Annotated[int, Path(gt=0, le=2**63 - 1)]


class WordSelection(BaseModel):
    word: NonEmptyText
    source_language: NonEmptyText
    context: NonEmptyText | None = None
    context_words: list[NonEmptyText] | None = None
    word_position: int | None = Field(default=None, ge=1, strict=True)

    @model_validator(mode="after")
    def validate_sentence_selection(self) -> "WordSelection":
        if self.context is None and self.context_words is None and self.word_position is None:
            return self
        if self.context is None or self.context_words is None or self.word_position is None:
            raise ValueError("context, context_words and word_position are required for sentence translation.")
        if self.word_position > len(self.context_words) or self.context_words[self.word_position - 1] != self.word:
            raise ValueError("word_position must point to word in context_words.")
        return self


class CreatedId(BaseModel):
    id: int


class WordTranslation(BaseModel):
    translation: str | None
    lemma: str | None = None
    context: str | None = None
    context_translation: str | None = None
    example: str | None = None
    example_translation: str | None = None


class TranslationPreview(WordTranslation):
    status: Literal["pending", "ready", "failed"]


class AddTranslatedWord(BaseModel):
    request_id: int = Field(gt=0, le=2**63 - 1, strict=True)


class WordSetCreate(BaseModel):
    name: NonEmptyText


class WordSet(BaseModel):
    id: int
    name: str


class WordSetWord(WordTranslation):
    id: int
    word: str
    source_language: str
    ipa: str | None = None


ReviewChoice = Annotated[int, Field(strict=True, gt=0)] | Literal["learned"]


class ReviewCard(WordSetWord):
    review_options: list[ReviewChoice]


class ReviewAnswer(BaseModel):
    choice: ReviewChoice


class ReviewProgress(BaseModel):
    review_interval_days: int
    next_review_at: datetime | None
    learned: bool
