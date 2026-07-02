"""Core abstractions for the risk rules engine.

A rule is a small, independently testable unit that inspects a `RiskContext`
and returns a `RuleResult`. Rules never mutate state; they only observe and
report. The engine is responsible for ordering, short-circuiting, and turning
results into a decision + alerts.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Protocol

from ..config import Settings
from ..schemas import OrderRequest, RuleResult


@dataclass
class AccountView:
    id: str
    buying_power: float
    is_restricted: bool
    max_order_notional: Optional[float] = None
    max_order_shares: Optional[int] = None
    max_position_shares: Optional[int] = None
    max_position_notional: Optional[float] = None


@dataclass
class SymbolView:
    symbol: str
    last_price: float
    reference_price: float
    avg_daily_volume: int
    is_restricted: bool
    restriction_reason: Optional[str] = None


@dataclass
class RiskContext:
    """Everything a rule needs to make a decision, resolved up front.

    Resolving all data before evaluation keeps individual rules pure and fast
    (no I/O inside the hot path) and makes them trivial to unit test.
    """

    order: OrderRequest
    account: AccountView
    symbol: SymbolView
    settings: Settings
    current_position: int = 0          # signed shares held before this order
    is_duplicate: bool = False         # resolved via Redis before evaluation
    is_market_open: bool = True
    now_local: str = ""                # HH:MM in exchange tz, for messaging

    # --- convenience helpers used by multiple rules ---
    @property
    def effective_price(self) -> float:
        """Price used for notional/collar math.

        Prefer the explicit limit; fall back to last trade for market orders.
        """
        if self.order.limit_price:
            return self.order.limit_price
        return self.symbol.last_price

    @property
    def notional(self) -> float:
        return self.effective_price * self.order.quantity

    def limit(self, override: Optional[float], default: float) -> float:
        return override if override is not None else default


class Rule(Protocol):
    code: str
    phase: str  # "PRE_TRADE" | "POST_TRADE"

    def evaluate(self, ctx: RiskContext) -> RuleResult: ...


def ok(code: str, message: str = "OK", detail: dict | None = None) -> RuleResult:
    return RuleResult(rule_code=code, passed=True, severity="INFO",
                      message=message, detail=detail or {})


def block(code: str, message: str, detail: dict | None = None) -> RuleResult:
    return RuleResult(rule_code=code, passed=False, severity="BLOCK",
                      message=message, detail=detail or {})


def warn(code: str, message: str, detail: dict | None = None) -> RuleResult:
    # A WARN fails the check for review (HELD) but is not an outright reject.
    return RuleResult(rule_code=code, passed=False, severity="WARN",
                      message=message, detail=detail or {})
