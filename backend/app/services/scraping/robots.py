from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.core.logging import get_logger

logger = get_logger(__name__)

# Identifies the crawler to origin servers; also the UA robots rules match on.
USER_AGENT = "AMIPBot/0.1 (+https://github.com/; market-intelligence-research)"

_ROBOTS_TIMEOUT = 10.0


class RobotsDisallowedError(Exception):
    """Raised when robots.txt forbids fetching a URL.

    This is a deliberate scope boundary, not a transient failure: callers
    should drop the URL, not retry it.
    """


async def is_fetch_allowed(url: str, *, client: httpx.AsyncClient | None = None) -> bool:
    """Return whether robots.txt for the URL's origin permits our crawler.

    Follows RFC 9309: a 2xx robots.txt is obeyed; a 4xx (including a missing
    file) means no restrictions are published, so fetching is allowed; a 5xx
    or network failure means policy is undeterminable, so we fail closed and
    disallow rather than risk crawling something we shouldn't.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        logger.warning("robots_check_invalid_url", extra={"url": url})
        return False

    robots_url = urljoin(f"{parsed.scheme}://{parsed.netloc}", "/robots.txt")

    owns_client = client is None
    client = client or httpx.AsyncClient(
        timeout=_ROBOTS_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    )
    try:
        response = await client.get(robots_url)
    except httpx.HTTPError as exc:
        logger.warning(
            "robots_fetch_failed", extra={"url": url, "robots_url": robots_url, "error": str(exc)}
        )
        return False
    finally:
        if owns_client:
            await client.aclose()

    # 4xx: no policy published -> unrestricted. 5xx: server error, policy
    # undeterminable -> fail closed.
    if 400 <= response.status_code < 500:
        return True
    if response.status_code != 200:
        logger.warning(
            "robots_unavailable",
            extra={"url": url, "robots_url": robots_url, "status": response.status_code},
        )
        return False

    parser = RobotFileParser()
    parser.parse(response.text.splitlines())
    allowed = parser.can_fetch(USER_AGENT, url)
    if not allowed:
        logger.info("robots_disallowed", extra={"url": url})
    return allowed
