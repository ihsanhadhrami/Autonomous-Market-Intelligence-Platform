from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.company import Company


class ReportType(str, enum.Enum):
    WEEKLY_SUMMARY = "weekly_summary"
    SWOT = "swot"
    COMPETITIVE_LANDSCAPE = "competitive_landscape"


class ReportStatus(str, enum.Enum):
    PENDING = "pending"
    GENERATED = "generated"
    FAILED = "failed"


class Report(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A template-driven executive report for a company over a time window.

    `sections` holds the LLM-filled content for each template section — the
    template structure itself lives in code/config, not in this row.
    """

    __tablename__ = "reports"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    report_type: Mapped[ReportType] = mapped_column(
        SqlEnum(ReportType, name="report_type", native_enum=True), nullable=False
    )
    status: Mapped[ReportStatus] = mapped_column(
        SqlEnum(ReportStatus, name="report_status", native_enum=True),
        nullable=False,
        default=ReportStatus.PENDING,
    )
    template_version: Mapped[str] = mapped_column(String(20), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sections: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    company: Mapped["Company"] = relationship(back_populates="reports")

    def __repr__(self) -> str:
        return f"Report(id={self.id!r}, type={self.report_type!r}, status={self.status!r})"
