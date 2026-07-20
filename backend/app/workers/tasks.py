import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select

from app.core.database import worker_session
from app.core.logging import get_logger
from app.models.source import Source
from app.services.ingestion import ingest_source
from app.services.scraping.robots import RobotsDisallowedError
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


async def _due_source_ids() -> list[uuid.UUID]:
    """Active sources whose next fetch is due (never fetched, or interval elapsed)."""
    now = datetime.now(timezone.utc)
    async with worker_session() as session:
        result = await session.execute(select(Source).where(Source.is_active.is_(True)))
        sources = result.scalars().all()

    due: list[uuid.UUID] = []
    for source in sources:
        if source.last_fetched_at is None:
            due.append(source.id)
            continue
        next_due = source.last_fetched_at + timedelta(minutes=source.fetch_interval_minutes)
        if next_due <= now:
            due.append(source.id)
    return due


@celery_app.task(name="app.workers.tasks.dispatch_due_sources")
def dispatch_due_sources() -> int:
    """Beat entrypoint: enqueue a fetch task per due source. Returns the count.

    Kept deliberately thin — it only fans out work, so a slow or failing
    source can't block the scheduler or the other sources.
    """
    source_ids = asyncio.run(_due_source_ids())
    for source_id in source_ids:
        fetch_source.delay(str(source_id))
    logger.info("dispatch_due_sources", extra={"dispatched": len(source_ids)})
    return len(source_ids)


@celery_app.task(
    bind=True,
    name="app.workers.tasks.fetch_source",
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
)
def fetch_source(self, source_id: str) -> int:
    """Fetch one source and persist new documents. Returns count of new docs.

    Idempotent: content-hash dedup means re-running on the same source is
    safe. Transient network errors retry with backoff; a robots.txt
    disallow is terminal (the source is out of scope) and is not retried.
    """
    sid = uuid.UUID(source_id)
    try:
        new_ids = asyncio.run(_run_ingest(sid))
    except RobotsDisallowedError:
        logger.warning("fetch_source_robots_disallowed", extra={"source_id": source_id})
        asyncio.run(_deactivate_source(sid))
        return 0
    except (httpx.HTTPError, TimeoutError) as exc:
        logger.warning(
            "fetch_source_transient_error",
            extra={"source_id": source_id, "error": str(exc), "retries": self.request.retries},
        )
        raise self.retry(exc=exc)

    logger.info("fetch_source_done", extra={"source_id": source_id, "new_docs": len(new_ids)})
    return len(new_ids)


async def _run_ingest(source_id: uuid.UUID) -> list[uuid.UUID]:
    async with worker_session() as session:
        return await ingest_source(session, source_id)


async def _deactivate_source(source_id: uuid.UUID) -> None:
    """Take a source out of rotation (e.g. robots.txt now disallows it)."""
    async with worker_session() as session:
        source = await session.get(Source, source_id)
        if source is not None:
            source.is_active = False
            await session.commit()
