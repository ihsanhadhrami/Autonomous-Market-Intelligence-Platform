import httpx
from bs4 import BeautifulSoup

from app.core.logging import get_logger
from app.services.scraping.base import FetchedItem
from app.services.scraping.robots import USER_AGENT

logger = get_logger(__name__)

_FETCH_TIMEOUT = 20.0
# Tags whose text is never meaningful page content.
_NOISE_TAGS = ("script", "style", "noscript", "template", "svg")


def extract_text(html: str) -> tuple[str | None, str]:
    """Return (title, cleaned body text) from an HTML string."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(_NOISE_TAGS):
        tag.decompose()
    title = soup.title.string.strip() if soup.title and soup.title.string else None
    text = soup.get_text(separator="\n", strip=True)
    return title, text


async def fetch_static(url: str, *, client: httpx.AsyncClient | None = None) -> list[FetchedItem]:
    """Fetch a static HTML page and extract its main text (one item)."""
    owns_client = client is None
    client = client or httpx.AsyncClient(
        timeout=_FETCH_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    )
    try:
        response = await client.get(url)
        response.raise_for_status()
        html = response.text
    finally:
        if owns_client:
            await client.aclose()

    title, text = extract_text(html)
    if not text.strip():
        logger.warning("static_empty_content", extra={"url": url})
        return []

    logger.info("static_fetched", extra={"url": url, "chars": len(text)})
    return [FetchedItem(url=url, title=title, content=text)]
