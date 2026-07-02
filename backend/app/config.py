"""Application configuration loaded from environment variables."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Infrastructure
    database_url: str = "postgresql+psycopg2://risk:risk@postgres:5432/risk"
    redis_url: str = "redis://redis:6379/0"

    # Market hours (US equities, exchange local time — America/New_York)
    market_open: str = "09:30"
    market_close: str = "16:00"
    market_timezone: str = "America/New_York"

    # Global default risk limits (per-account overrides live in the DB)
    default_max_order_notional: float = 250_000.0
    default_max_order_shares: int = 10_000
    default_price_collar_pct: float = 0.05          # 5% away from reference price
    default_fat_finger_notional: float = 100_000.0  # notional that triggers review
    default_fat_finger_qty_multiple: float = 20.0   # x ADV-normalized typical clip
    duplicate_window_seconds: int = 30              # dedupe window in Redis


@lru_cache
def get_settings() -> Settings:
    return Settings()
