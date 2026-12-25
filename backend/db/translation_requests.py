from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Connection, RowMapping


def insert_request(connection: Connection, payload: dict) -> int:
    return connection.execute(
        text("INSERT INTO translation_requests (payload) VALUES (:payload) RETURNING id")
        .bindparams(bindparam("payload", type_=JSONB)),
        {"payload": payload},
    ).scalar_one()


def find_request(connection: Connection, request_id: int, *, for_update: bool = False) -> RowMapping | None:
    query = "SELECT payload, result, failed_at, word_id FROM translation_requests WHERE id = :id"
    if for_update:
        query += " FOR UPDATE"
    return connection.execute(text(query), {"id": request_id}).mappings().one_or_none()


def find_unpublished_request(connection: Connection) -> int | None:
    return connection.execute(text("""
        SELECT id FROM translation_requests
        WHERE queued_at IS NULL
        ORDER BY id
        LIMIT 1
        FOR UPDATE SKIP LOCKED
    """)).scalar_one_or_none()


def mark_request_queued(connection: Connection, request_id: int) -> None:
    connection.execute(
        text("UPDATE translation_requests SET queued_at = now() WHERE id = :id"),
        {"id": request_id},
    )


def complete_request(connection: Connection, request_id: int, result: dict) -> None:
    connection.execute(
        text("""
            UPDATE translation_requests SET result = :result, failed_at = NULL
            WHERE id = :id AND result IS NULL
        """).bindparams(bindparam("result", type_=JSONB)),
        {"id": request_id, "result": result},
    )


def fail_request(connection: Connection, request_id: int) -> None:
    connection.execute(
        text("UPDATE translation_requests SET failed_at = now() WHERE id = :id AND result IS NULL"),
        {"id": request_id},
    )


def link_request_to_word(connection: Connection, request_id: int, word_id: int) -> None:
    connection.execute(
        text("UPDATE translation_requests SET word_id = :word_id WHERE id = :id"),
        {"id": request_id, "word_id": word_id},
    )
