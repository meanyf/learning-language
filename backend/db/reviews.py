from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Connection, RowMapping


def lock_review_item(connection: Connection, set_id: int, word_id: int) -> RowMapping | None:
    """Заблокировать карточку набора на время записи ответа."""
    return connection.execute(
        text("""
            SELECT review_interval_days, next_review_at, learned_at
            FROM word_set_items
            WHERE set_id = :set_id AND word_id = :word_id
              AND (
                  SELECT translation FROM translations
                  WHERE word_id = :word_id
                  ORDER BY target_language
                  LIMIT 1
              ) IS NOT NULL
            FOR UPDATE
        """),
        {"set_id": set_id, "word_id": word_id},
    ).mappings().one_or_none()


def update_review(
    connection: Connection,
    set_id: int,
    word_id: int,
    *,
    interval_days: int,
    next_review_at: datetime | None,
    learned_at: datetime | None,
) -> None:
    connection.execute(
        text("""
            UPDATE word_set_items
            SET review_interval_days = :interval_days, next_review_at = :next_review_at, learned_at = :learned_at
            WHERE set_id = :set_id AND word_id = :word_id
        """),
        {
            "set_id": set_id, "word_id": word_id, "interval_days": interval_days,
            "next_review_at": next_review_at, "learned_at": learned_at,
        },
    )
