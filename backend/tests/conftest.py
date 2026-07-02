"""Shared test fixtures: build RiskContexts without any external I/O."""
from __future__ import annotations

import pytest

from app.config import get_settings
from app.rules.base import AccountView, RiskContext, SymbolView
from app.schemas import OrderRequest


@pytest.fixture
def settings():
    return get_settings()


@pytest.fixture
def account():
    return AccountView(
        id="RET-1001", buying_power=50_000.0, is_restricted=False,
        max_order_notional=250_000.0, max_order_shares=10_000,
        max_position_shares=5_000, max_position_notional=200_000.0,
    )


@pytest.fixture
def symbol():
    return SymbolView(
        symbol="AAPL", last_price=212.50, reference_price=210.00,
        avg_daily_volume=55_000_000, is_restricted=False,
    )


@pytest.fixture
def make_ctx(settings, account, symbol):
    """Factory: override any field of the order/context per test."""

    def _make(**over) -> RiskContext:
        order = OrderRequest(
            account_id=over.pop("account_id", account.id),
            symbol=over.pop("symbol_str", symbol.symbol),
            side=over.pop("side", "BUY"),
            quantity=over.pop("quantity", 100),
            order_type=over.pop("order_type", "LIMIT"),
            limit_price=over.pop("limit_price", 211.00),
        )
        return RiskContext(
            order=order,
            account=over.pop("account", account),
            symbol=over.pop("symbol", symbol),
            settings=settings,
            current_position=over.pop("current_position", 0),
            is_duplicate=over.pop("is_duplicate", False),
            is_market_open=over.pop("is_market_open", True),
            now_local=over.pop("now_local", "10:30"),
        )

    return _make
