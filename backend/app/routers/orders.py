"""Reference-data and order-history read endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Account, Order, Symbol

router = APIRouter(prefix="/api", tags=["reference"])


@router.get("/accounts")
def list_accounts(db: Session = Depends(get_db)):
    rows = db.scalars(select(Account))
    return [
        {
            "id": a.id, "display_name": a.display_name,
            "buying_power": a.buying_power, "is_restricted": a.is_restricted,
            "max_order_notional": a.max_order_notional,
            "max_position_shares": a.max_position_shares,
        }
        for a in rows
    ]


@router.get("/symbols")
def list_symbols(db: Session = Depends(get_db)):
    rows = db.scalars(select(Symbol))
    return [
        {
            "symbol": s.symbol, "name": s.name, "last_price": s.last_price,
            "reference_price": s.reference_price, "avg_daily_volume": s.avg_daily_volume,
            "is_restricted": s.is_restricted, "restriction_reason": s.restriction_reason,
        }
        for s in rows
    ]


@router.get("/orders")
def list_orders(db: Session = Depends(get_db), limit: int = 100):
    rows = db.scalars(select(Order).order_by(Order.created_at.desc()).limit(limit))
    return [
        {
            "id": o.id, "account_id": o.account_id, "symbol": o.symbol,
            "side": o.side, "quantity": o.quantity, "order_type": o.order_type,
            "limit_price": o.limit_price, "status": o.status,
            "reject_reason": o.reject_reason, "created_at": o.created_at,
        }
        for o in rows
    ]
