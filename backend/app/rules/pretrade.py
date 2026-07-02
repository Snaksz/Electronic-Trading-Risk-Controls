"""Pre-trade risk checks.

These run before an order is released to the market. A BLOCK result rejects the
order outright; a WARN holds it for desk review. Each rule is a single class
with an `evaluate` method so they can be unit tested in isolation and reordered
without touching the engine.
"""
from __future__ import annotations

from .base import RiskContext, block, ok, warn
from ..schemas import RuleResult


class MaxOrderSizeRule:
    """Cap absolute order size in both shares and notional."""

    code = "MAX_ORDER_SIZE"
    phase = "PRE_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        max_shares = ctx.limit(ctx.account.max_order_shares,
                               ctx.settings.default_max_order_shares)
        max_notional = ctx.limit(ctx.account.max_order_notional,
                                 ctx.settings.default_max_order_notional)

        if ctx.order.quantity > max_shares:
            return block(self.code,
                         f"Order qty {ctx.order.quantity:,} exceeds max {max_shares:,} shares",
                         {"quantity": ctx.order.quantity, "max_shares": max_shares})
        if ctx.notional > max_notional:
            return block(self.code,
                         f"Order notional ${ctx.notional:,.0f} exceeds max ${max_notional:,.0f}",
                         {"notional": ctx.notional, "max_notional": max_notional})
        return ok(self.code, "Within max order size")


class RestrictedSymbolRule:
    """Reject symbols on the restricted list (or restricted accounts)."""

    code = "RESTRICTED_SYMBOL"
    phase = "PRE_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        if ctx.symbol.is_restricted:
            reason = ctx.symbol.restriction_reason or "on restricted list"
            return block(self.code,
                         f"{ctx.symbol.symbol} is restricted: {reason}",
                         {"reason": reason})
        if ctx.account.is_restricted:
            return block(self.code,
                         f"Account {ctx.account.id} is restricted from trading",
                         {"account_id": ctx.account.id})
        return ok(self.code, "Symbol/account tradable")


class PriceCollarRule:
    """Reject limit prices too far from the reference (prior close/last).

    Guards against off-market limits that could execute at a bad print or sit
    as a stale resting order.
    """

    code = "PRICE_COLLAR"
    phase = "PRE_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        # Market orders have no limit to collar; skip.
        if ctx.order.order_type == "MARKET" or not ctx.order.limit_price:
            return ok(self.code, "No limit price to collar")

        ref = ctx.symbol.reference_price or ctx.symbol.last_price
        if ref <= 0:
            return warn(self.code, "No reference price available for collar")

        collar = ctx.settings.default_price_collar_pct
        upper = ref * (1 + collar)
        lower = ref * (1 - collar)
        px = ctx.order.limit_price

        if px > upper or px < lower:
            pct_away = (px - ref) / ref * 100
            return block(self.code,
                         f"Limit ${px:,.2f} is {pct_away:+.1f}% vs ref ${ref:,.2f} "
                         f"(collar ±{collar * 100:.0f}%)",
                         {"limit_price": px, "reference": ref,
                          "collar_pct": collar, "pct_away": pct_away})
        return ok(self.code, "Limit within price collar")


class DuplicateOrderRule:
    """Flag orders with an identical fingerprint inside the dedupe window."""

    code = "DUPLICATE_ORDER"
    phase = "PRE_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        if ctx.is_duplicate:
            return block(self.code,
                         "Duplicate of a recent identical order "
                         f"(within {ctx.settings.duplicate_window_seconds}s)",
                         {"window_s": ctx.settings.duplicate_window_seconds})
        return ok(self.code, "Not a duplicate")


class FatFingerRule:
    """Heuristic outlier check on notional and qty vs. typical clip size.

    A large notional OR a quantity that is an unusually large fraction of the
    symbol's average daily volume gets held for review rather than blocked.
    """

    code = "FAT_FINGER"
    phase = "PRE_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        notional_ceiling = ctx.settings.default_fat_finger_notional
        # Typical retail clip ~ 0.05% of ADV; anything > qty_multiple x that is odd.
        typical_clip = max(1.0, ctx.symbol.avg_daily_volume * 0.0005)
        qty_ratio = ctx.order.quantity / typical_clip

        if ctx.notional >= notional_ceiling:
            return warn(self.code,
                        f"Large notional ${ctx.notional:,.0f} "
                        f"(≥ ${notional_ceiling:,.0f}) — confirm before send",
                        {"notional": ctx.notional})
        if qty_ratio >= ctx.settings.default_fat_finger_qty_multiple:
            return warn(self.code,
                        f"Qty {ctx.order.quantity:,} is {qty_ratio:.0f}x a typical "
                        f"clip for {ctx.symbol.symbol} — possible fat-finger",
                        {"qty_ratio": qty_ratio, "typical_clip": typical_clip})
        return ok(self.code, "No fat-finger signal")


class MarketHoursRule:
    """Reject/hold orders outside regular trading hours.

    Retail flow defaults to RTH only; a market order outside hours is blocked
    (no reference liquidity), a limit order is held for the open.
    """

    code = "MARKET_HOURS"
    phase = "PRE_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        if ctx.is_market_open:
            return ok(self.code, "Market open")
        window = f"{ctx.settings.market_open}-{ctx.settings.market_close} "
        if ctx.order.order_type == "MARKET":
            return block(self.code,
                         f"Market order outside RTH ({window.strip()} "
                         f"{ctx.settings.market_timezone}); now {ctx.now_local}",
                         {"now_local": ctx.now_local})
        return warn(self.code,
                    f"Order received outside RTH; will queue for the open "
                    f"(now {ctx.now_local})",
                    {"now_local": ctx.now_local})


class BuyingPowerRule:
    """Ensure a BUY does not exceed available buying power."""

    code = "BUYING_POWER"
    phase = "PRE_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        if ctx.order.side != "BUY":
            return ok(self.code, "Sell order — buying power not consumed")
        if ctx.notional > ctx.account.buying_power:
            return block(self.code,
                         f"Order notional ${ctx.notional:,.0f} exceeds buying power "
                         f"${ctx.account.buying_power:,.0f}",
                         {"notional": ctx.notional,
                          "buying_power": ctx.account.buying_power})
        return ok(self.code, "Sufficient buying power")


# Ordered pipeline. Cheapest / most decisive checks first.
PRE_TRADE_RULES = [
    RestrictedSymbolRule(),
    DuplicateOrderRule(),
    MarketHoursRule(),
    MaxOrderSizeRule(),
    PriceCollarRule(),
    BuyingPowerRule(),
    FatFingerRule(),
]
