import asyncio
import logging

from amqp.exceptions import AMQPError
from kombu.exceptions import OperationalError
from sqlalchemy.exc import SQLAlchemyError

from backend.db.connection import get_engine
from backend.db.translations import get_unpublished_translation, mark_translation_queued
from backend.translation.queue import TRANSLATE_WORD_TASK, app

logger = logging.getLogger(__name__)


def _publish_translation() -> bool:
    """Отправить одну заявку в RabbitMQ и вернуть True после подтверждения."""
    with get_engine().begin() as connection:
        request = get_unpublished_translation(connection)
        if request is None:
            return False

        task_args = dict(request)
        if task_args["context"] is None:
            del task_args["context"]
        app.send_task(TRANSLATE_WORD_TASK, kwargs=task_args, retry=False, confirm_timeout=5)
        mark_translation_queued(connection, request["word_id"], request["target_language"])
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
