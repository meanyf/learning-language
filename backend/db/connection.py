from functools import cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from backend.config import get_database_url

@cache
def get_engine() -> Engine:
    return create_engine(get_database_url())
