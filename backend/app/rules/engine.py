"""Rules engine: orchestrates pre- and post-trade evaluation into a decision.

Decision logic:
  * any BLOCK  -> REJECTED (order never reaches the market)
  * any WARN   -> HELD     (queued for desk review / manual release)
  * otherwise  -> ACCEPTED
Pre-trade BLOCKs short-circuit post-trade evaluation — a rejected order has no
resulting position to check.
"""
from __future__ import annotations

from .base import RiskContext
from .posttrade import POST_TRADE_RULES
from .pretrade import PRE_TRADE_RULES
from ..schemas import RiskDecision, RuleResult


def _decide(results: list[RuleResult]) -> tuple[str, list[str]]:
    blocked_by = [r.rule_code for r in results if r.severity == "BLOCK" and not r.passed]
    if blocked_by:
        return "REJECTED", blocked_by
    held_by = [r.rule_code for r in results if r.severity == "WARN" and not r.passed]
    if held_by:
        return "HELD", held_by
    return "ACCEPTED", []


def evaluate(ctx: RiskContext, order_id: str) -> RiskDecision:
    results: list[RuleResult] = [rule.evaluate(ctx) for rule in PRE_TRADE_RULES]

    has_block = any(r.severity == "BLOCK" and not r.passed for r in results)
    phase = "PRE_TRADE"

    # Only run post-trade checks if the order survives pre-trade blocks.
    if not has_block:
        post = [rule.evaluate(ctx) for rule in POST_TRADE_RULES]
        results.extend(post)
        # The decisive phase is post-trade only if a post-trade rule fired.
        if any(not r.passed for r in post):
            phase = "POST_TRADE"

    decision, blocked_by = _decide(results)
    return RiskDecision(
        order_id=order_id,
        decision=decision,
        phase=phase,
        results=results,
        blocked_by=blocked_by,
    )
