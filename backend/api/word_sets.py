from fastapi import APIRouter, HTTPException, status

from backend.api.schemas import (
    AddTranslatedWord, CreatedId, DatabaseId, ReviewAnswer, ReviewCard, ReviewProgress, WordSet, WordSetCreate, WordSetWord,
)
from backend.services import reviews, word_sets
from backend.services.translation_requests import TranslationRequestNotFound, TranslationRequestNotReady

router = APIRouter(prefix="/word-sets")


@router.get("")
def read_word_sets() -> list[WordSet]:
    return [WordSet(**word_set) for word_set in word_sets.get_word_sets()]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_word_set(payload: WordSetCreate) -> WordSet:
    set_id = word_sets.create_word_set(payload.name)
    return WordSet(id=set_id, name=payload.name)


@router.post("/{set_id}/words")
def save_translated_word(set_id: DatabaseId, payload: AddTranslatedWord) -> CreatedId:
    try:
        return CreatedId(id=word_sets.add_translation_to_set(set_id, payload.request_id))
    except TranslationRequestNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Translation request not found") from error
    except word_sets.WordSetNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Word set not found") from error
    except TranslationRequestNotReady as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Translation is not ready") from error


@router.get("/{set_id}/words")
def read_word_set_words(set_id: DatabaseId) -> list[WordSetWord]:
    try:
        words = word_sets.get_word_set_words(set_id)
    except word_sets.WordSetNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Word set not found") from error
    return [WordSetWord(**word) for word in words]


@router.get("/{set_id}/reviews")
def read_reviews(set_id: DatabaseId) -> list[ReviewCard]:
    try:
        return [ReviewCard(**word) for word in reviews.get_reviews(set_id)]
    except word_sets.WordSetNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Word set not found") from error


@router.post("/{set_id}/words/{word_id}/review")
def submit_review(set_id: DatabaseId, word_id: DatabaseId, payload: ReviewAnswer) -> ReviewProgress:
    try:
        return ReviewProgress(**reviews.submit_review(set_id, word_id, payload.choice))
    except reviews.ReviewItemNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Review card not found") from error
    except reviews.ReviewChoiceUnavailable as error:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(error)) from error
