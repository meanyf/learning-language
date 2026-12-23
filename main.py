from typing import Annotated

from fastapi import FastAPI, status
from pydantic import BaseModel, StringConstraints
from sqlalchemy import create_engine, text

from database import get_database_url

app = FastAPI(title="Word Click API")
engine = create_engine(get_database_url())

NonEmptyText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00]+$"),
]


class WordCreate(BaseModel):
    word: NonEmptyText
    source_language: NonEmptyText


class WordCreated(BaseModel):
    id: int


@app.post("/words", status_code=status.HTTP_201_CREATED)
def create_word(payload: WordCreate) -> WordCreated:
    with engine.begin() as connection:
        word_id = connection.execute(
            text(
                """
                INSERT INTO words (word, source_language)
                VALUES (:word, :source_language)
                RETURNING id
                """
            ),
            payload.model_dump(),
        ).scalar_one()

    return WordCreated(id=word_id)
