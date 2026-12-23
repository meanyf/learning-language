import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


@dataclass(frozen=True)
class TranslationSettings:
    target_language: str
    provider: str
    model: str


def get_translation_settings() -> TranslationSettings:
    load_dotenv(ENV_FILE)
    return TranslationSettings(
        target_language=os.getenv("TRANSLATION_TARGET_LANGUAGE", "ru"),
        provider=os.getenv("TRANSLATION_PROVIDER", "gemini"),
        model=os.getenv("TRANSLATION_MODEL", "gemini-3.5-flash-lite"),
    )


def get_database_url() -> URL:
    load_dotenv(ENV_FILE)
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "learning_language"),
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "learning_language"),
    )
