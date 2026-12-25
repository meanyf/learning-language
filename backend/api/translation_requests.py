from fastapi import APIRouter, HTTPException, status

from backend.api.schemas import CreatedId, DatabaseId, TranslationPreview, WordSelection
from backend.services.translation_requests import TranslationRequestNotFound, get_translation_result, request_translation

router = APIRouter(prefix="/translation-requests")


@router.post("", status_code=status.HTTP_201_CREATED)
def create_translation_request(payload: WordSelection) -> CreatedId:
    return CreatedId(id=request_translation(payload.model_dump()))


@router.get("/{request_id}", response_model_exclude_unset=True)
def read_translation_request(request_id: DatabaseId) -> TranslationPreview:
    try:
        return TranslationPreview(**get_translation_result(request_id))
    except TranslationRequestNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Translation request not found") from error
