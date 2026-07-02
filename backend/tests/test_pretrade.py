"""Unit tests for each pre-trade rule and the engine decision logic."""
from __future__ import annotations

import dataclasses

from app.rules.engine import evaluate
from app.rules.pretrade import (
    BuyingPowerRule,
    DuplicateOrderRule,
    FatFingerRule,
    MarketHoursRule,
    MaxOrderSizeRule,
    PriceCollarRule,
    RestrictedSymbolRule,
)


def _result(rule, ctx):
    return rule.evaluate(ctx)


# --- MAX_ORDER_SIZE -------------------------------------------------------
def test_max_order_size_shares_block(make_ctx):
    ctx = make_ctx(quantity=20_000)  # > 10k shares
    r = _result(MaxOrderSizeRule(), ctx)
    assert not r.passed and r.severity == "BLOCK"


def test_max_order_size_notional_block(make_ctx):
    ctx = make_ctx(quantity=2_000, limit_price=200.0)  # $400k > $250k
    r = _result(MaxOrderSizeRule(), ctx)
    assert not r.passed and "notional" in r.message.lower()


def test_max_order_size_ok(make_ctx):
    ctx = make_ctx(quantity=100)
    assert _result(MaxOrderSizeRule(), ctx).passed


# --- RESTRICTED_SYMBOL ----------------------------------------------------
def test_restricted_symbol_block(make_ctx, symbol):
    restricted = dataclasses.replace(symbol, is_restricted=True,
                                     restriction_reason="halt")
    ctx = make_ctx(symbol=restricted)
    r = _result(RestrictedSymbolRule(), ctx)
    assert not r.passed and r.severity == "BLOCK"


def test_restricted_account_block(make_ctx, account):
    ctx = make_ctx(account=dataclasses.replace(account, is_restricted=True))
    assert not _result(RestrictedSymbolRule(), ctx).passed


# --- PRICE_COLLAR ---------------------------------------------------------
def test_price_collar_block_above(make_ctx):
    ctx = make_ctx(limit_price=250.0)  # ref 210 -> +19% > 5%
    r = _result(PriceCollarRule(), ctx)
    assert not r.passed and r.severity == "BLOCK"


def test_price_collar_ok(make_ctx):
    ctx = make_ctx(limit_price=214.0)  # ~+1.9%
    assert _result(PriceCollarRule(), ctx).passed


def test_price_collar_skipped_for_market(make_ctx):
    ctx = make_ctx(order_type="MARKET", limit_price=None)
    assert _result(PriceCollarRule(), ctx).passed


# --- DUPLICATE_ORDER ------------------------------------------------------
def test_duplicate_block(make_ctx):
    ctx = make_ctx(is_duplicate=True)
    assert not _result(DuplicateOrderRule(), ctx).passed


# --- FAT_FINGER -----------------------------------------------------------
def test_fat_finger_large_notional_warn(make_ctx, symbol):
    # $100k+ notional -> WARN (held)
    ctx = make_ctx(quantity=500, limit_price=250.0)  # $125k
    r = _result(FatFingerRule(), ctx)
    assert not r.passed and r.severity == "WARN"


def test_fat_finger_qty_multiple_warn(make_ctx, symbol):
    import dataclasses
    thin = dataclasses.replace(symbol, avg_daily_volume=100_000)  # clip ~50
    ctx = make_ctx(symbol=thin, quantity=5_000, limit_price=1.0)  # tiny notional, huge qty ratio
    r = _result(FatFingerRule(), ctx)
    assert not r.passed and r.severity == "WARN"


# --- MARKET_HOURS ---------------------------------------------------------
def test_market_hours_market_order_block(make_ctx):
    ctx = make_ctx(is_market_open=False, order_type="MARKET", limit_price=None)
    r = _result(MarketHoursRule(), ctx)
    assert not r.passed and r.severity == "BLOCK"


def test_market_hours_limit_order_warn(make_ctx):
    ctx = make_ctx(is_market_open=False, order_type="LIMIT")
    r = _result(MarketHoursRule(), ctx)
    assert not r.passed and r.severity == "WARN"


# --- BUYING_POWER ---------------------------------------------------------
def test_buying_power_block(make_ctx):
    ctx = make_ctx(quantity=1_000, limit_price=200.0)  # $200k > $50k BP
    r = _result(BuyingPowerRule(), ctx)
    assert not r.passed and r.severity == "BLOCK"


def test_buying_power_sell_ignored(make_ctx):
    ctx = make_ctx(side="SELL", quantity=1_000, limit_price=200.0)
    assert _result(BuyingPowerRule(), ctx).passed


# --- ENGINE ---------------------------------------------------------------
def test_engine_accepts_clean_order(make_ctx):
    d = evaluate(make_ctx(quantity=100, limit_price=211.0), "ord_x")
    assert d.decision == "ACCEPTED" and not d.blocked_by


def test_engine_rejects_on_block(make_ctx):
    d = evaluate(make_ctx(quantity=50_000), "ord_x")
    assert d.decision == "REJECTED" and "MAX_ORDER_SIZE" in d.blocked_by


def test_engine_holds_on_warn(make_ctx):
    # Outside hours limit order -> WARN -> HELD, no blocks
    d = evaluate(make_ctx(is_market_open=False, order_type="LIMIT",
                          quantity=100, limit_price=211.0), "ord_x")
    assert d.decision == "HELD"
