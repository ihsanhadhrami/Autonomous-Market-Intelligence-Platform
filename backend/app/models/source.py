from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.document import Document


class SourceType(str, enum.Enum):
    RSS = "rss"
    API = "api"
    WEB = "web"


class Source(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single feed/API/page the scraper watches on behalf of a company.

    Only RSS feeds, public APIs, and permissive-robots.txt sites are valid
    here — enforced at ingestion time, not by this table.
    """

    __tablename__ = "sources"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_type: Mapped[SourceType] = mapped_column(
        SqlEnum(SourceType, name="source_type", native_enum=True), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Only meaningful for source_type=WEB: routes fetching to Playwright (JS
    # rendering) vs. BeautifulSoup (static HTML). RSS/API sources ignore it.
    requires_js_rendering: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fetch_interval_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    last_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    company: Mapped["Company"] = relationship(back_populates="sources")
    documents: Mapped[list["Document"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Source(id={self.id!r}, type={self.source_type!r}, url={self.url!r})"
