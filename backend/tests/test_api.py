"""End-to-end API tests using an in-memory SQLite DB (no Postgres needed)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Account, Position, Symbol


@pytest.fixture
def client(monkeypatch):
    # Pin market status so tests don't depend on the wall clock / RTH.
    monkeypatch.setattr("app.routers.risk.market_status",
                        lambda *a, **k: (True, "10:30"))

    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(engine)

    db = TestingSession()
    db.add(Account(id="RET-1001", display_name="Retail", buying_power=50_000,
                   is_restricted=False, max_order_notional=250_000,
                   max_order_shares=10_000, max_position_shares=5_000,
                   max_position_notional=200_000))
    db.add(Symbol(symbol="AAPL", name="Apple", last_price=212.5, reference_price=210.0,
                  avg_daily_volume=55_000_000, is_restricted=False))
    db.add(Symbol(symbol="GME", name="GameStop", last_price=24.3, reference_price=23.8,
                  avg_daily_volume=8_000_000, is_restricted=True,
                  restriction_reason="halt"))
    db.add(Position(account_id="RET-1001", symbol="AAPL", quantity=500, avg_cost=190))
    db.commit()
    db.close()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_clean_order_accepted(client):
    r = client.post("/api/risk/check", json={
        "account_id": "RET-1001", "symbol": "AAPL", "side": "BUY",
        "quantity": 100, "order_type": "LIMIT", "limit_price": 211.0,
    })
    assert r.status_code == 200
    assert r.json()["decision"] == "ACCEPTED"


def test_restricted_symbol_rejected(client):
    r = client.post("/api/risk/check", json={
        "account_id": "RET-1001", "symbol": "GME", "side": "BUY",
        "quantity": 100, "order_type": "LIMIT", "limit_price": 24.0,
    })
    body = r.json()
    assert body["decision"] == "REJECTED"
    assert "RESTRICTED_SYMBOL" in body["blocked_by"]


def test_submit_order_creates_alerts(client):
    r = client.post("/api/orders", json={
        "account_id": "RET-1001", "symbol": "AAPL", "side": "BUY",
        "quantity": 50_000, "order_type": "LIMIT", "limit_price": 211.0,
    })
    assert r.status_code == 201
    assert r.json()["decision"] == "REJECTED"

    alerts = client.get("/api/alerts").json()
    assert any(a["rule_code"] == "MAX_ORDER_SIZE" for a in alerts)


def test_position_limit_breach(client):
    # hold 500 AAPL, buy 2,000 -> 2,500 * $212.5 = $531k > $200k notional cap
    # (buying power $50k is also breached; either code is acceptable)
    r = client.post("/api/risk/check", json={
        "account_id": "RET-1001", "symbol": "AAPL", "side": "BUY",
        "quantity": 2_000, "order_type": "LIMIT", "limit_price": 211.0,
    })
    body = r.json()
    # buying power ($422k > $50k) blocks first; both should be flagged
    assert body["decision"] == "REJECTED"
    codes = [x["rule_code"] for x in body["results"] if not x["passed"]]
    assert "POSITION_LIMIT" in codes or "BUYING_POWER" in codes
