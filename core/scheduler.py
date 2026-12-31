import asyncio
from contextlib import suppress
import logging

import httpx

from app.core.config import settings

logger = logging.getLogger("uvicorn.error.scheduler")

STARTUP_DELAY_SECONDS = 5.0


async def ping_health_db() -> None:
    async with httpx.AsyncClient(
        timeout=settings.HEALTH_CHECK_TIMEOUT_SECONDS
    ) as client:
        response = await client.get(settings.HEALTH_DB_URL)
        response.raise_for_status()
        logger.info(
            "Scheduled DB health check succeeded (%s): %s",
            response.status_code,
            response.json(),
        )


async def _run_health_check_loop() -> None:
    interval_seconds = settings.HEALTH_CHECK_INTERVAL_MINUTES * 60

    # Allow Uvicorn to finish binding before the first request.
    await asyncio.sleep(STARTUP_DELAY_SECONDS)

    while True:
        try:
            await ping_health_db()
        except httpx.HTTPError as exc:
            logger.warning("Scheduled DB health check HTTP error: %s", exc)
        except Exception:
            logger.exception("Unexpected error during scheduled DB health check")

        await asyncio.sleep(interval_seconds)


def start_health_check_scheduler() -> asyncio.Task[None] | None:
    if not settings.HEALTH_CHECK_SCHEDULER_ENABLED:
        logger.info("DB health check scheduler is disabled")
        return None

    logger.info(
        "Starting DB health check scheduler (url=%s, interval=%sm)",
        settings.HEALTH_DB_URL,
        settings.HEALTH_CHECK_INTERVAL_MINUTES,
    )
    return asyncio.create_task(
        _run_health_check_loop(),
        name="db-health-check-scheduler",
    )


async def stop_health_check_scheduler(task: asyncio.Task[None] | None) -> None:
    if task is None:
        return

    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
    logger.info("Stopped DB health check scheduler")
