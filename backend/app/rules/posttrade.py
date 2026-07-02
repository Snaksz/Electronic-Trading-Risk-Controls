"""Post-trade / post-acceptance risk checks.

These evaluate the *resulting* position after the order would fill, catching
limit breaches that only appear in aggregate (concentration, position caps).
Run after pre-trade passes and (in a real system) after each fill.
"""
from __future__ import annotations

from .base import RiskContext, block, ok, warn
from ..schemas import RuleResult


def _projected_position(ctx: RiskContext) -> int:
    signed = ctx.order.quantity if ctx.order.side == "BUY" else -ctx.order.quantity
    return ctx.current_position + signed


class PositionLimitRule:
    """Cap absolute resulting position in shares and notional."""

    code = "POSITION_LIMIT"
    phase = "POST_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        projected = _projected_position(ctx)
        abs_shares = abs(projected)

        max_shares = ctx.account.max_position_shares
        if max_shares is not None and abs_shares > max_shares:
            return block(self.code,
                         f"Resulting position {projected:,} exceeds max "
                         f"{max_shares:,} shares in {ctx.symbol.symbol}",
                         {"projected": projected, "max_shares": max_shares})

        max_notional = ctx.account.max_position_notional
        if max_notional is not None:
            proj_notional = abs_shares * ctx.symbol.last_price
            if proj_notional > max_notional:
                return block(self.code,
                             f"Resulting position ${proj_notional:,.0f} exceeds max "
                             f"${max_notional:,.0f} in {ctx.symbol.symbol}",
                             {"projected_notional": proj_notional,
                              "max_notional": max_notional})
        return ok(self.code, "Within position limits")


class PositionFlipRule:
    """Warn when an order flips a long to short (or vice versa).

    Retail accounts flipping through zero is often unintended; hold for review.
    """

    code = "POSITION_FLIP"
    phase = "POST_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult:
        projected = _projected_position(ctx)
        if ctx.current_position > 0 and projected < 0:
            return warn(self.code,
                        f"Order flips {ctx.symbol.symbol} from long "
                        f"{ctx.current_position:,} to short {projected:,}",
                        {"before": ctx.current_position, "after": projected})
        if ctx.current_position < 0 and projected > 0:
            return warn(self.code,
                        f"Order flips {ctx.symbol.symbol} from short "
                        f"{ctx.current_position:,} to long {projected:,}",
                        {"before": ctx.current_position, "after": projected})
        return ok(self.code, "No position flip")


POST_TRADE_RULES = [
    PositionLimitRule(),
    PositionFlipRule(),
]
