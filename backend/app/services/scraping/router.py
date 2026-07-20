import httpx

from app.core.logging import get_logger
from app.models.source import Source, SourceType
from app.services.scraping.base import FetchedItem
from app.services.scraping.robots import RobotsDisallowedError, USER_AGENT, is_fetch_allowed
from app.services.scraping.rss import fetch_rss
from app.services.scraping.web_js import fetch_js
from app.services.scraping.web_static import fetch_static

logger = get_logger(__name__)


async def fetch_for_source(source: Source) -> list[FetchedItem]:
    """Fetch raw items for a source using the appropriate strategy.

    WEB sources are gated on robots.txt; RSS/API endpoints are published for
    machine consumption and are fetched directly. Raises RobotsDisallowedError
    for a disallowed WEB source so the caller can drop it without retrying.
    """
    if source.source_type in (SourceType.RSS, SourceType.API):
        # A shared client keeps the feed fetch on one configured transport.
        async with httpx.AsyncClient(
            timeout=20.0, headers={"User-Agent": USER_AGENT}, follow_redirects=True
        ) as client:
            return await fetch_rss(source.url, client=client)

    # SourceType.WEB
    if not await is_fetch_allowed(source.url):
        raise RobotsDisallowedError(source.url)

    if source.requires_js_rendering:
        return await fetch_js(source.url)
    return await fetch_static(source.url)
