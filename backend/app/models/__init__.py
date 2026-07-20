"""SQLAlchemy models. Import every model here so `Base.metadata` is fully
populated for Alembic autogenerate and for relationship resolution.
"""

from app.models.alert import Alert, AlertSeverity
from app.models.base import Base
from app.models.company import Company
from app.models.document import Document, DocumentChunk, DocumentStatus
from app.models.fact import ExtractedFact, FactType
from app.models.report import Report, ReportStatus, ReportType
from app.models.source import Source, SourceType

__all__ = [
    "Base",
    "Company",
    "Source",
    "SourceType",
    "Document",
    "DocumentChunk",
    "DocumentStatus",
    "ExtractedFact",
    "FactType",
    "Report",
    "ReportType",
    "ReportStatus",
    "Alert",
    "AlertSeverity",
]
