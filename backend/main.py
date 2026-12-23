from fastapi import FastAPI

from backend.api.words import router as words_router

app = FastAPI(title="Word Click API")
app.include_router(words_router)
