"""The table `report` of docs/data-model.md, with the constraint names of docs/generated/schema.sql."""

from __future__ import annotations

import datetime
import uuid

from sqlalchemy import CheckConstraint, DateTime, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Report(Base):
    """One generated document of a report type in one format, for one consumer (BR-01..BR-08)."""

    __tablename__ = "report"
    __table_args__ = (
        CheckConstraint("char_length(consumer_id) BETWEEN 1 AND 200", name="ck_report_consumer_id"),
        CheckConstraint("report_type IN ('formula-sheet')", name="ck_report_report_type_enum"),
        CheckConstraint("report_format IN ('pdf', 'csv')", name="ck_report_report_format_enum"),
        CheckConstraint(r"template_version ~ '^[0-9]+\.[0-9]+\.[0-9]+$'", name="ck_report_template_version"),
        CheckConstraint("content_size > 0", name="ck_report_content_size"),
        CheckConstraint("expires_at > created_at", name="ck_report_expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    consumer_id: Mapped[str] = mapped_column(Text)
    report_type: Mapped[str] = mapped_column(Text)
    report_format: Mapped[str] = mapped_column(Text)
    template_version: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    content_size: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True))
