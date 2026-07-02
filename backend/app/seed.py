"""Create tables and load demo reference data (accounts, symbols, positions).

Idempotent: safe to run on every container start.
"""
from __future__ import annotations

from sqlalchemy import select

from .database import Base, SessionLocal, engine
from .models import Account, Position, Symbol

SYMBOLS = [
    # symbol, name, last, prior_close, ADV, restricted, reason
    ("AAPL", "Apple Inc.", 212.50, 210.00, 55_000_000, False, None),
    ("MSFT", "Microsoft Corp.", 445.20, 448.00, 22_000_000, False, None),
    ("TSLA", "Tesla Inc.", 248.90, 255.00, 95_000_000, False, None),
    ("SPY", "SPDR S&P 500 ETF", 560.10, 559.00, 70_000_000, False, None),
    ("GME", "GameStop Corp.", 24.30, 23.80, 8_000_000, True, "volatility halt / surveillance"),
    ("XYZ", "Penny Micro Co.", 1.05, 1.02, 300_000, True, "restricted list — low float"),
]

ACCOUNTS = [
    # id, name, buying_power, restricted, max_notional, max_shares, max_pos_shares, max_pos_notional
    ("RET-1001", "Retail — Standard", 50_000, False, 250_000, 10_000, 5_000, 200_000),
    ("RET-1002", "Retail — Small",     5_000, False,  25_000,  2_000, 1_000,  25_000),
    ("RET-1003", "Retail — Restricted", 100_000, True, 250_000, 10_000, 5_000, 200_000),
    ("PRO-2001", "Active Trader",     500_000, False, 1_000_000, 50_000, 25_000, 1_000_000),
]

POSITIONS = [
    # account, symbol, qty, avg_cost
    ("RET-1001", "AAPL", 3_500, 190.00),
    ("PRO-2001", "TSLA", -4_000, 260.00),  # existing short
    ("RET-1002", "SPY", 800, 540.00),
]


def seed() -> None:
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        if db.scalar(select(Symbol).limit(1)) is None:
            for s, name, last, ref, adv, r, reason in SYMBOLS:
                db.add(Symbol(symbol=s, name=name, last_price=last, reference_price=ref,
                              avg_daily_volume=adv, is_restricted=r, restriction_reason=reason))
        if db.scalar(select(Account).limit(1)) is None:
            for aid, name, bp, r, mn, ms, mps, mpn in ACCOUNTS:
                db.add(Account(id=aid, display_name=name, buying_power=bp, is_restricted=r,
                               max_order_notional=mn, max_order_shares=ms,
                               max_position_shares=mps, max_position_notional=mpn))
            for aid, sym, qty, cost in POSITIONS:
                db.add(Position(account_id=aid, symbol=sym, quantity=qty, avg_cost=cost))
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
    print("Seed complete.")
