"""Persist risk-rule outcomes as alerts for the surveillance/desk UI."""
from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import Alert
from ..schemas import RiskDecision


def record_alerts(db: Session, decision: RiskDecision, account_id: str, symbol: str) -> list[Alert]:
    """Write one alert per non-passing rule result.

    Passing INFO results are not persisted to keep the alert feed signal-rich.
    """
    created: list[Alert] = []
    for r in decision.results:
        if r.passed:
            continue
        alert = Alert(
            order_id=decision.order_id,
            account_id=account_id,
            symbol=symbol,
            rule_code=r.rule_code,
            severity=r.severity,
            phase=decision.phase,
            message=r.message,
        )
        db.add(alert)
        created.append(alert)
    if created:
        db.commit()
        for a in created:
            db.refresh(a)
    return created
