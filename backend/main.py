import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from backend.api.study_page import router as study_page_router
from backend.api.translation_requests import router as translation_requests_router
from backend.api.word_sets import router as word_sets_router
from backend.translation.publisher import publish_translations


@asynccontextmanager
async def lifespan(app: FastAPI):
    publisher = asyncio.create_task(publish_translations())
    try:
        yield
    finally:
        publisher.cancel()
        with suppress(asyncio.CancelledError):
            await publisher


app = FastAPI(title="Word Click API", lifespan=lifespan)
app.include_router(study_page_router)
app.include_router(word_sets_router)
app.include_router(translation_requests_router)
