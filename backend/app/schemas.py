"""Pydantic request/response models."""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class OrderRequest(BaseModel):
    account_id: str
    symbol: str = Field(..., min_length=1, max_length=8)
    side: Literal["BUY", "SELL"]
    quantity: int = Field(..., gt=0)
    order_type: Literal["LIMIT", "MARKET"] = "LIMIT"
    limit_price: Optional[float] = Field(None, gt=0)
    # Optional client-supplied idempotency key; otherwise derived from payload.
    client_order_id: Optional[str] = None


class RuleResult(BaseModel):
    rule_code: str
    passed: bool
    severity: Literal["INFO", "WARN", "BLOCK"]
    message: str
    detail: dict = {}


class RiskDecision(BaseModel):
    order_id: str
    decision: Literal["ACCEPTED", "REJECTED", "HELD"]
    phase: Literal["PRE_TRADE", "POST_TRADE"]
    results: list[RuleResult]
    blocked_by: list[str] = []


class AlertOut(BaseModel):
    id: int
    order_id: Optional[str]
    account_id: Optional[str]
    symbol: Optional[str]
    rule_code: str
    severity: str
    phase: str
    message: str
    created_at: datetime

    class Config:
        from_attributes = True
