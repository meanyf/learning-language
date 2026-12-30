from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(prefix="/study", include_in_schema=False)
STUDY_FILES = Path(__file__).resolve().parents[2] / "extension"


@router.get("/")
def study_page() -> FileResponse:
    return FileResponse(STUDY_FILES / "study.html", media_type="text/html")


@router.get("/study.css")
def study_styles() -> FileResponse:
    return FileResponse(STUDY_FILES / "study.css", media_type="text/css")


@router.get("/study.js")
def study_script() -> FileResponse:
    return FileResponse(STUDY_FILES / "study.js", media_type="text/javascript")
