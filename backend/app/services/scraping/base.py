from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class FetchedItem:
    """One raw item produced by a fetcher, before dedup/persistence.

    Fetchers are responsible only for retrieval and text extraction; hashing,
    dedup, and DB writes happen downstream in the ingestion service.
    """

    url: str
    title: str | None
    content: str
    published_at: datetime | None = None
