from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from backend.config import get_database_url


def run_migrations_offline():
    context.configure(dialect_name="postgresql", literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    engine = create_engine(get_database_url(), poolclass=NullPool)

    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
