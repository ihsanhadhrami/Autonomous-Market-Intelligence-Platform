import hashlib
import uuid
from datetime import datetime, timezone

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.document import Document, DocumentStatus
from app.models.source import Source
from app.services.scraping.base import FetchedItem
from app.services.scraping.router import fetch_for_source

logger = get_logger(__name__)


def compute_content_hash(content: str) -> str:
    """Stable SHA-256 of an item's content, used as the dedup key.

    Whitespace is normalized so cosmetic reformatting between fetches doesn't
    present as new content and trigger a needless LLM call downstream.
    """
    normalized = " ".join(content.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


async def persist_new_documents(
    session: AsyncSession, source: Source, items: list[FetchedItem]
) -> list[uuid.UUID]:
    """Insert previously-unseen items as PENDING documents; skip duplicates.

    Dedup is enforced by the (source_id, content_hash) unique constraint via
    ON CONFLICT DO NOTHING — safe to run twice on the same batch (idempotent),
    and safe against a concurrent worker inserting the same item. Returns the
    ids of rows actually inserted (i.e. genuinely new content).

    Nothing here calls an LLM: this is the pre-LLM gate that ensures cost
    scales with new information, not total pages fetched.
    """
    if not items:
        return []

    inserted_ids: list[uuid.UUID] = []
    seen_hashes: set[str] = set()

    for item in items:
        content_hash = compute_content_hash(item.content)
        # Collapse duplicates within this single batch before hitting the DB.
        if content_hash in seen_hashes:
            continue
        seen_hashes.add(content_hash)

        doc_id = uuid.uuid4()
        stmt = (
            pg_insert(Document)
            .values(
                id=doc_id,
                company_id=source.company_id,
                source_id=source.id,
                url=item.url,
                title=item.title,
                raw_content=item.content,
                content_hash=content_hash,
                status=DocumentStatus.PENDING,
                published_at=item.published_at,
            )
            .on_conflict_do_nothing(constraint="uq_documents_source_content_hash")
            .returning(Document.id)
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none() is not None:
            inserted_ids.append(doc_id)

    await session.commit()
    logger.info(
        "ingestion_persisted",
        extra={
            "source_id": str(source.id),
            "fetched": len(items),
            "new": len(inserted_ids),
            "skipped": len(items) - len(inserted_ids),
        },
    )
    return inserted_ids


async def ingest_source(session: AsyncSession, source_id: uuid.UUID) -> list[uuid.UUID]:
    """Fetch a source and persist any new documents. Returns new document ids."""
    source = await session.get(Source, source_id)
    if source is None:
        logger.warning("ingest_source_missing", extra={"source_id": str(source_id)})
        return []

    items = await fetch_for_source(source)
    new_ids = await persist_new_documents(session, source, items)

    source.last_fetched_at = datetime.now(timezone.utc)
    await session.commit()
    return new_ids
