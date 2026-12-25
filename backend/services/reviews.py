from datetime import datetime, timedelta, timezone
from typing import Literal

from backend.db.connection import get_engine
from backend.db.reviews import lock_review_item, update_review
from backend.services.word_sets import get_word_set_words

ReviewChoice = int | Literal["learned"]
REVIEW_OPTIONS: dict[int | None, tuple[ReviewChoice, ...]] = {
    None: (1, 3, 5),
    1: (1, 3, 5),
    3: (1, 5, 7),
    5: (1, 7, 10),
    7: (1, 10, 14),
    10: (1, 14),
    14: (1, "learned"),
}


class ReviewItemNotFound(LookupError):
    pass


class ReviewChoiceUnavailable(ValueError):
    pass


def get_reviews(set_id: int) -> list[dict]:
    """Выдать новые карточки и карточки, у которых подошёл срок повторения."""
    words = get_word_set_words(set_id, review_at=datetime.now(timezone.utc))
    return [{**word, "review_options": REVIEW_OPTIONS[word["review_interval_days"]]} for word in words]


def submit_review(set_id: int, word_id: int, choice: ReviewChoice) -> dict:
    """Проверить ответ и записать следующее повторение либо отметить карточку выученной."""
    with get_engine().begin() as connection:
        progress = lock_review_item(connection, set_id, word_id)
        if progress is None:
            raise ReviewItemNotFound(word_id)

        now = datetime.now(timezone.utc)
        due_at = progress["next_review_at"]
        if progress["learned_at"] is not None or (due_at is not None and due_at > now):
            raise ReviewChoiceUnavailable("This card is not due for review.")
        if choice not in REVIEW_OPTIONS[progress["review_interval_days"]]:
            raise ReviewChoiceUnavailable("This review option is unavailable for the card.")

        if choice == "learned":
            interval_days = 14
            next_review_at = None
            learned_at = now
        else:
            interval_days = choice
            next_review_at = now + timedelta(days=choice)
            learned_at = None
        update_review(
            connection, set_id, word_id, interval_days=interval_days,
            next_review_at=next_review_at, learned_at=learned_at,
        )
    return {"review_interval_days": interval_days, "next_review_at": next_review_at, "learned": learned_at is not None}
