import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL


def get_database_url() -> URL:
    load_dotenv(Path(__file__).with_name(".env"))
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "learning_language"),
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "learning_language"),
    )
