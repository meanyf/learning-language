import os
from pathlib import Path

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.pool import NullPool


def run_migrations_offline():
    context.configure(dialect_name="postgresql", literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    database_url = URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "learning_language"),
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "learning_language"),
    )
    engine = create_engine(database_url, poolclass=NullPool)

    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
