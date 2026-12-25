import asyncio
import logging

from amqp.exceptions import AMQPError
from kombu.exceptions import OperationalError
from sqlalchemy.exc import SQLAlchemyError

from backend.db.connection import get_engine
from backend.db.translation_requests import find_unpublished_request, mark_request_queued
from backend.translation.queue import TRANSLATE_REQUEST_TASK, app

logger = logging.getLogger(__name__)


def _publish_translation() -> bool:
    """Отправить одну заявку в RabbitMQ и вернуть True после подтверждения."""
    with get_engine().begin() as connection:
        request_id = find_unpublished_request(connection)
        if request_id is None:
            return False

        app.send_task(TRANSLATE_REQUEST_TASK, kwargs={"request_id": request_id}, retry=False, confirm_timeout=5)
        mark_request_queued(connection, request_id)
    return True


async def publish_translations() -> None:
    """Проверять новые заявки и повторять отправку после временных сбоев."""
    while True:
        try:
            published = await asyncio.to_thread(_publish_translation)
        except (AMQPError, OperationalError, OSError, SQLAlchemyError):
            logger.exception("Could not publish the pending translation. Retrying in 5 seconds.")
            await asyncio.sleep(5)
        else:
            if not published:
                await asyncio.sleep(1)
