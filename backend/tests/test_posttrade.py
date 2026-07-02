"""Unit tests for post-trade position rules."""
from __future__ import annotations

import dataclasses

from app.rules.posttrade import PositionFlipRule, PositionLimitRule


def test_position_limit_shares_block(make_ctx):
    # hold 3,500 + buy 2,000 = 5,500 > 5,000 cap
    ctx = make_ctx(side="BUY", quantity=2_000, current_position=3_500, limit_price=211.0)
    r = PositionLimitRule().evaluate(ctx)
    assert not r.passed and r.severity == "BLOCK"


def test_position_limit_ok(make_ctx):
    # 500 + 100 = 600 shares; notional 600*212.5=127.5k < 200k cap
    ctx = make_ctx(side="BUY", quantity=100, current_position=500, limit_price=211.0)
    assert PositionLimitRule().evaluate(ctx).passed


def test_position_limit_notional_block(make_ctx, account, symbol):
    # tight notional cap; last_price 212.5 * 1000 shares = $212.5k > $100k
    acct = dataclasses.replace(account, max_position_shares=1_000_000,
                               max_position_notional=100_000)
    ctx = make_ctx(account=acct, side="BUY", quantity=1_000, current_position=0)
    assert not PositionLimitRule().evaluate(ctx).passed


def test_position_flip_long_to_short_warn(make_ctx):
    ctx = make_ctx(side="SELL", quantity=1_000, current_position=200)
    r = PositionFlipRule().evaluate(ctx)
    assert not r.passed and r.severity == "WARN"


def test_position_flip_none(make_ctx):
    ctx = make_ctx(side="BUY", quantity=100, current_position=500)
    assert PositionFlipRule().evaluate(ctx).passed
