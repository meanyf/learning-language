from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from backend.api.schemas import WordSet, WordSetCreate, WordSetWord
from backend.services import word_sets

router = APIRouter(prefix="/word-sets")
DatabaseId = Annotated[int, Path(gt=0, le=2**63 - 1)]


@router.get("")
def read_word_sets() -> list[WordSet]:
    return [WordSet(**word_set) for word_set in word_sets.get_word_sets()]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_word_set(payload: WordSetCreate) -> WordSet:
    set_id = word_sets.create_word_set(payload.name)
    return WordSet(id=set_id, name=payload.name)


@router.put("/{set_id}/words/{word_id}", status_code=status.HTTP_204_NO_CONTENT)
def add_word_to_set(set_id: DatabaseId, word_id: DatabaseId) -> None:
    try:
        word_sets.add_word_to_set(set_id, word_id)
    except word_sets.WordSetItemTargetNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Word set or word not found") from error


@router.get("/{set_id}/words")
def read_word_set_words(set_id: DatabaseId) -> list[WordSetWord]:
    try:
        words = word_sets.get_word_set_words(set_id)
    except word_sets.WordSetNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Word set not found") from error
    return [WordSetWord(**word) for word in words]
