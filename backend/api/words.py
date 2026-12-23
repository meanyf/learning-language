from fastapi import APIRouter, status

from backend.api.schemas import WordCreate, WordCreated
from backend.db.words import insert_word

router = APIRouter()


@router.post("/words", status_code=status.HTTP_201_CREATED)
def create_word(payload: WordCreate) -> WordCreated:
    word_id = insert_word(word=payload.word, source_language=payload.source_language)
    return WordCreated(id=word_id)
