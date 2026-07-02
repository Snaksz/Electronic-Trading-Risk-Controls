"""ORM models: accounts, symbols, orders, positions, and alerts."""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    display_name: Mapped[str] = mapped_column(String, nullable=False)
    buying_power: Mapped[float] = mapped_column(Float, default=0.0)
    # Per-account risk overrides (nullable -> fall back to global defaults)
    max_order_notional: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_order_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_position_shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_position_notional: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_restricted: Mapped[bool] = mapped_column(Boolean, default=False)

    positions: Mapped[list["Position"]] = relationship(back_populates="account")


class Symbol(Base):
    __tablename__ = "symbols"

    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    last_price: Mapped[float] = mapped_column(Float, default=0.0)
    reference_price: Mapped[float] = mapped_column(Float, default=0.0)  # prior close
    avg_daily_volume: Mapped[int] = mapped_column(Integer, default=1_000_000)
    is_restricted: Mapped[bool] = mapped_column(Boolean, default=False)
    restriction_reason: Mapped[str | None] = mapped_column(String, nullable=True)


class Position(Base):
    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"))
    symbol: Mapped[str] = mapped_column(ForeignKey("symbols.symbol"))
    quantity: Mapped[int] = mapped_column(Integer, default=0)  # signed; negative = short
    avg_cost: Mapped[float] = mapped_column(Float, default=0.0)

    account: Mapped["Account"] = relationship(back_populates="positions")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"))
    symbol: Mapped[str] = mapped_column(String, nullable=False)
    side: Mapped[str] = mapped_column(String, nullable=False)  # BUY / SELL
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    order_type: Mapped[str] = mapped_column(String, default="LIMIT")  # LIMIT / MARKET
    limit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String, default="NEW")  # NEW/ACCEPTED/REJECTED/HELD
    reject_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[str | None] = mapped_column(String, nullable=True)
    account_id: Mapped[str | None] = mapped_column(String, nullable=True)
    symbol: Mapped[str | None] = mapped_column(String, nullable=True)
    rule_code: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)  # INFO/WARN/BLOCK
    phase: Mapped[str] = mapped_column(String, nullable=False)  # PRE_TRADE/POST_TRADE
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
