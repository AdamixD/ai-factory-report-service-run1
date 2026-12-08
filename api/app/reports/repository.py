"""The only queries of the reports domain."""

from __future__ import annotations

import datetime
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.reports.models import Report


def add(session: Session, report: Report) -> None:
    session.add(report)


def find_available(
    session: Session, report_id: uuid.UUID, consumer_id: str, now: datetime.datetime
) -> Report | None:
    """The consumer's report while it has not expired (BR-01, BR-07); otherwise None."""
    query = select(Report).where(
        Report.id == report_id, Report.consumer_id == consumer_id, Report.expires_at > now
    )
    return session.scalars(query).one_or_none()
