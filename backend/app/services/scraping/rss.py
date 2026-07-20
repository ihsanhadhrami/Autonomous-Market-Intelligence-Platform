from datetime import datetime, timezone
from time import struct_time

import feedparser
import httpx

from app.core.logging import get_logger
from app.services.scraping.base import FetchedItem
from app.services.scraping.robots import USER_AGENT

logger = get_logger(__name__)

_FETCH_TIMEOUT = 20.0


def _to_datetime(parsed: struct_time | None) -> datetime | None:
    if parsed is None:
        return None
    # feedparser returns UTC struct_time; the first 6 fields are calendar parts.
    return datetime(*parsed[:6], tzinfo=timezone.utc)


async def fetch_rss(url: str, *, client: httpx.AsyncClient | None = None) -> list[FetchedItem]:
    """Fetch and parse an RSS/Atom feed into FetchedItems.

    We retrieve the bytes with httpx (shared UA, timeouts) and hand them to
    feedparser, rather than letting feedparser fetch, so all network egress
    goes through one configured client.
    """
    owns_client = client is None
    client = client or httpx.AsyncClient(
        timeout=_FETCH_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    )
    try:
        response = await client.get(url)
        response.raise_for_status()
        raw = response.content
    finally:
        if owns_client:
            await client.aclose()

    feed = feedparser.parse(raw)
    if feed.bozo:
        logger.warning("rss_parse_warning", extra={"url": url, "error": str(feed.bozo_exception)})

    items: list[FetchedItem] = []
    for entry in feed.entries:
        link = entry.get("link")
        content = entry.get("summary") or entry.get("description") or entry.get("title") or ""
        if not link or not content.strip():
            continue
        published = _to_datetime(
            entry.get("published_parsed") or entry.get("updated_parsed")
        )
        items.append(
            FetchedItem(
                url=link,
                title=entry.get("title"),
                content=content,
                published_at=published,
            )
        )

    logger.info("rss_fetched", extra={"url": url, "item_count": len(items)})
    return items
