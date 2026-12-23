import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from backend.api.word_sets import router as word_sets_router
from backend.api.words import router as words_router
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
app.include_router(words_router)
app.include_router(word_sets_router)
