from fastapi import APIRouter, HTTPException, status

from backend.api.schemas import WordCreate, WordCreated, WordTranslation
from backend.services.words import TranslationRequestNotFound, get_word_translation, save_word

router = APIRouter()


@router.post("/words", status_code=status.HTTP_201_CREATED)
def create_word(payload: WordCreate) -> WordCreated:
    word_id = save_word(word=payload.word, source_language=payload.source_language)
    return WordCreated(id=word_id)


@router.get("/words/{word_id}/translation")
def read_word_translation(word_id: int) -> WordTranslation:
    try:
        translation = get_word_translation(word_id)
    except TranslationRequestNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Translation request not found") from error
    return WordTranslation(translation=translation)
