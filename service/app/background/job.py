import asyncio
import logging
from datetime import datetime, timezone

from app.config import settings
from app.di.container import container
from app.repositories.sqlalchemy.job_run import SQLAlchemyJobRunRepository

logger = logging.getLogger("job")


def compute_slot(interval_seconds: int, now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    epoch = int(now.timestamp())
    slot_epoch = epoch - (epoch % interval_seconds)
    return datetime.fromtimestamp(slot_epoch, tz=timezone.utc)


async def run_periodic_job() -> None:
    while True:
        slot = compute_slot(settings.JOB_INTERVAL_SECONDS)
        try:
            async with container() as request_container:
                job_repo = await request_container.get(SQLAlchemyJobRunRepository)
                did_run = await job_repo.try_run_once(
                    settings.JOB_LOCK_KEY, slot, settings.INSTANCE_ID
                )
                if did_run:
                    logger.info(
                        "job executed: slot=%s instance=%s",
                        slot.isoformat(),
                        settings.INSTANCE_ID,
                    )
                else:
                    logger.info(
                        "job skipped (lock busy or already done): slot=%s instance=%s",
                        slot.isoformat(),
                        settings.INSTANCE_ID,
                    )
        except Exception:
            logger.exception("periodic job iteration failed")

        await asyncio.sleep(settings.JOB_INTERVAL_SECONDS)