from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, String, func
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.document import Document


class FactType(str, enum.Enum):
    SWOT = "swot"
    FUNDING_EVENT = "funding_event"
    PRODUCT_LAUNCH = "product_launch"
    LEADERSHIP_CHANGE = "leadership_change"
    HIRING_TREND = "hiring_trend"
    PARTNERSHIP = "partnership"
    FINANCIAL_METRIC = "financial_metric"
    OTHER = "other"


class ExtractedFact(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A structured fact pulled from a document by the extraction pipeline.

    `payload` is validated against a fixed Pydantic schema (keyed by
    `fact_type`) at the service layer before insert — the DB stores the
    already-validated JSON, it does not enforce the schema itself.
    """

    __tablename__ = "extracted_facts"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    fact_type: Mapped[FactType] = mapped_column(
        SqlEnum(FactType, name="fact_type", native_enum=True), nullable=False, index=True
    )
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_used: Mapped[str | None] = mapped_column(String(100), nullable=True)
    extracted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    company: Mapped["Company"] = relationship(back_populates="facts")
    document: Mapped["Document"] = relationship(back_populates="facts")

    def __repr__(self) -> str:
        return f"ExtractedFact(id={self.id!r}, type={self.fact_type!r}, company_id={self.company_id!r})"
