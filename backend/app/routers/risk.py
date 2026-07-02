"""Risk-check endpoints: build a context, run the engine, persist outcome."""
from __future__ import annotations

import hashlib
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import Account, Order, Position, Symbol
from ..redis_client import register_order_fingerprint
from ..rules.base import AccountView, RiskContext, SymbolView
from ..rules.engine import evaluate
from ..schemas import OrderRequest, RiskDecision
from ..services.alerts import record_alerts
from ..services.market_data import market_status

router = APIRouter(prefix="/api", tags=["risk"])
settings = get_settings()


def _fingerprint(o: OrderRequest) -> str:
    """Stable idempotency key for duplicate detection."""
    if o.client_order_id:
        raw = f"{o.account_id}|{o.client_order_id}"
    else:
        raw = f"{o.account_id}|{o.symbol}|{o.side}|{o.quantity}|{o.order_type}|{o.limit_price}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _build_context(o: OrderRequest, db: Session, check_duplicate: bool = True) -> RiskContext:
    account = db.get(Account, o.account_id)
    if account is None:
        raise HTTPException(404, f"Unknown account {o.account_id}")

    sym = db.get(Symbol, o.symbol.upper())
    if sym is None:
        # Unknown symbol is itself a block-worthy condition; model as restricted.
        sym = Symbol(symbol=o.symbol.upper(), name="UNKNOWN", last_price=0.0,
                     reference_price=0.0, avg_daily_volume=0, is_restricted=True,
                     restriction_reason="symbol not in reference data")

    pos = db.scalar(
        select(Position).where(Position.account_id == o.account_id,
                               Position.symbol == o.symbol.upper())
    )
    current_position = pos.quantity if pos else 0

    is_open, now_local = market_status(settings)

    is_dup = False
    if check_duplicate:
        # register_* returns True when the fingerprint is NEW -> not a duplicate.
        is_dup = not register_order_fingerprint(_fingerprint(o))

    return RiskContext(
        order=o,
        account=AccountView(
            id=account.id, buying_power=account.buying_power,
            is_restricted=account.is_restricted,
            max_order_notional=account.max_order_notional,
            max_order_shares=account.max_order_shares,
            max_position_shares=account.max_position_shares,
            max_position_notional=account.max_position_notional,
        ),
        symbol=SymbolView(
            symbol=sym.symbol, last_price=sym.last_price,
            reference_price=sym.reference_price,
            avg_daily_volume=sym.avg_daily_volume,
            is_restricted=sym.is_restricted,
            restriction_reason=sym.restriction_reason,
        ),
        settings=settings,
        current_position=current_position,
        is_duplicate=is_dup,
        is_market_open=is_open,
        now_local=now_local,
    )


@router.post("/risk/check", response_model=RiskDecision)
def check_risk(order: OrderRequest, db: Session = Depends(get_db)) -> RiskDecision:
    """Dry-run the rules engine without persisting an order.

    Idempotency/dedupe is *not* consumed here so the desk can re-check freely.
    """
    ctx = _build_context(order, db, check_duplicate=False)
    return evaluate(ctx, order_id=f"chk_{uuid.uuid4().hex[:10]}")


@router.post("/orders", response_model=RiskDecision, status_code=201)
def submit_order(order: OrderRequest, db: Session = Depends(get_db)) -> RiskDecision:
    """Submit an order: run risk, persist the order + resulting alerts."""
    order_id = f"ord_{uuid.uuid4().hex[:10]}"
    ctx = _build_context(order, db, check_duplicate=True)
    decision = evaluate(ctx, order_id=order_id)

    status = {"ACCEPTED": "ACCEPTED", "HELD": "HELD", "REJECTED": "REJECTED"}[decision.decision]
    reject_reason = "; ".join(r.message for r in decision.results if not r.passed) or None

    db.add(Order(
        id=order_id, account_id=order.account_id, symbol=order.symbol.upper(),
        side=order.side, quantity=order.quantity, order_type=order.order_type,
        limit_price=order.limit_price, status=status, reject_reason=reject_reason,
    ))
    db.commit()

    record_alerts(db, decision, account_id=order.account_id, symbol=order.symbol.upper())
    return decision
