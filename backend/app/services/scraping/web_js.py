from playwright.async_api import async_playwright

from app.core.logging import get_logger
from app.services.scraping.base import FetchedItem
from app.services.scraping.robots import USER_AGENT
from app.services.scraping.web_static import extract_text

logger = get_logger(__name__)

_NAV_TIMEOUT_MS = 30_000


async def fetch_js(url: str) -> list[FetchedItem]:
    """Render a JS-heavy page with headless Chromium and extract its text.

    Reserved for source_type=WEB sources flagged requires_js_rendering — it's
    far heavier than the static path, so the scheduler only routes here when a
    source actually needs a browser.
    """
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            page = await browser.new_page(user_agent=USER_AGENT)
            await page.goto(url, wait_until="networkidle", timeout=_NAV_TIMEOUT_MS)
            html = await page.content()
        finally:
            await browser.close()

    title, text = extract_text(html)
    if not text.strip():
        logger.warning("js_empty_content", extra={"url": url})
        return []

    logger.info("js_fetched", extra={"url": url, "chars": len(text)})
    return [FetchedItem(url=url, title=title, content=text)]
