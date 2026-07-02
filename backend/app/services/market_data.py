"""Market calendar helpers.

A production system would use an exchange calendar (holidays, half-days) and a
real market-data feed. Here we approximate: regular trading hours on weekdays in
the configured exchange timezone.
"""
from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo

from ..config import Settings


def _parse_hhmm(value: str) -> time:
    hh, mm = value.split(":")
    return time(int(hh), int(mm))


def market_status(settings: Settings, now: datetime | None = None) -> tuple[bool, str]:
    """Return (is_open, local_hhmm) for the exchange.

    `now` is injectable so tests can pin a specific instant.
    """
    tz = ZoneInfo(settings.market_timezone)
    local = (now or datetime.now(tz)).astimezone(tz)
    local_hhmm = local.strftime("%H:%M")

    # Weekend closed (Mon=0 .. Sun=6)
    if local.weekday() >= 5:
        return False, local_hhmm

    open_t = _parse_hhmm(settings.market_open)
    close_t = _parse_hhmm(settings.market_close)
    is_open = open_t <= local.time() < close_t
    return is_open, local_hhmm
