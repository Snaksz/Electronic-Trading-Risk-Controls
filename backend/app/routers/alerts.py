"""Read endpoints for the surveillance/alerts feed."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alert
from ..schemas import AlertOut

router = APIRouter(prefix="/api", tags=["alerts"])


@router.get("/alerts", response_model=list[AlertOut])
def list_alerts(
    db: Session = Depends(get_db),
    severity: str | None = Query(None, description="Filter by INFO/WARN/BLOCK"),
    account_id: str | None = None,
    limit: int = Query(100, le=500),
) -> list[Alert]:
    stmt = select(Alert).order_by(Alert.created_at.desc()).limit(limit)
    if severity:
        stmt = stmt.where(Alert.severity == severity.upper())
    if account_id:
        stmt = stmt.where(Alert.account_id == account_id)
    return list(db.scalars(stmt))
