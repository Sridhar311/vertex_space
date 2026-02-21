"""
Utility helpers shared across services:
  - UTC / IST conversions
  - 15-minute slot grid snapping
"""
from datetime import datetime, timezone, timedelta
import pytz
from app.config import settings

IST = pytz.timezone(settings.IST_TZ)
UTC = timezone.utc


def utcnow() -> datetime:
    return datetime.now(UTC)


def to_ist(dt: datetime) -> datetime:
    """Convert any aware datetime to IST."""
    return dt.astimezone(IST)


def to_utc(dt: datetime) -> datetime:
    """Convert any aware datetime to UTC."""
    return dt.astimezone(UTC)


def ist_to_utc(dt: datetime) -> datetime:
    """Localize a naive or aware IST datetime to UTC."""
    if dt.tzinfo is None:
        dt = IST.localize(dt)
    return dt.astimezone(UTC)


def snap_to_grid(dt: datetime, grid_minutes: int = 15) -> datetime:
    """
    Snap `dt` down to the nearest `grid_minutes` boundary.
    E.g. 09:17 IST → 09:15 IST.
    """
    total_minutes = dt.hour * 60 + dt.minute
    snapped_minutes = (total_minutes // grid_minutes) * grid_minutes
    return dt.replace(hour=snapped_minutes // 60, minute=snapped_minutes % 60,
                      second=0, microsecond=0)


def is_on_grid(dt: datetime, grid_minutes: int = 15) -> bool:
    return dt.minute % grid_minutes == 0 and dt.second == 0 and dt.microsecond == 0
