"""Read and validate OHLCV bars; generate reproducible example data."""

import math
import random
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd

COLUMNS = ["open", "high", "low", "close", "volume"]


def check_timezone(name: str) -> ZoneInfo:
    """Resolve an IANA timezone, with a consistent public error type."""
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, TypeError, ValueError) as exc:
        raise ValueError(f"Unknown timezone: {name!r}") from exc


def validate_bars(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a validated copy. Never sort, deduplicate, fill or repair prices."""
    if not isinstance(frame.index, pd.DatetimeIndex) or frame.index.tz is None:
        raise ValueError("Bars require a timezone-aware DatetimeIndex")
    if frame.empty or frame.index.hasnans:
        raise ValueError("Bars must contain at least one valid timestamp")
    if not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError("Timestamps must be unique and strictly increasing")
    if set(frame.columns) != set(COLUMNS):
        raise ValueError(f"Expected exactly these value columns: {', '.join(COLUMNS)}")
    result = frame.loc[:, COLUMNS].copy()
    for column in COLUMNS:
        try:
            result[column] = pd.to_numeric(result[column], errors="raise")
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Column {column!r} must be numeric") from exc
        if not result[column].map(math.isfinite).all():
            raise ValueError(f"Column {column!r} contains non-finite values")
    if (result[COLUMNS[:4]] <= 0).any().any():
        raise ValueError("Prices must be positive")
    if (result.volume < 0).any():
        raise ValueError("Volume must be non-negative")
    if (result.high < result[["open", "close", "low"]].max(axis=1)).any() or (
        result.low > result[["open", "close", "high"]].min(axis=1)
    ).any():
        raise ValueError("OHLC bounds are inconsistent")
    result.index.name = "timestamp"
    return result


def load_csv(path: str | Path, timezone: str = "UTC") -> pd.DataFrame:
    """Read bar-open timestamps. Naive times use timezone; aware times convert to it.

    Mixed naive/aware input, ambiguous or nonexistent local times are rejected.
    Explicit offsets can represent both occurrences of a repeated DST hour.
    """
    check_timezone(timezone)
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype={"timestamp": str})
    if set(frame.columns) != {"timestamp", *COLUMNS}:
        raise ValueError("CSV requires timestamp,open,high,low,close,volume")
    try:
        stamps = [pd.Timestamp(value) for value in frame.pop("timestamp")]
        aware = {stamp.tzinfo is not None for stamp in stamps if not pd.isna(stamp)}
        if len(aware) > 1:
            raise ValueError("Mixed naive and timezone-aware timestamps")
        if aware == {True}:
            index = pd.DatetimeIndex(pd.to_datetime(stamps, utc=True)).tz_convert(timezone)
        else:
            index = pd.DatetimeIndex(stamps).tz_localize(
                timezone, ambiguous="raise", nonexistent="raise"
            )
    except Exception as exc:
        raise ValueError(f"Invalid or ambiguous timestamp: {exc}") from exc
    frame.index = index
    return validate_bars(frame)


def generate_demo(
    periods: int = 7200,
    *,
    seed: int = 7,
    start: str = "2026-01-05T00:00:00Z",
    timezone: str = "UTC",
    start_price: float = 100.0,
    volatility: float = 0.0007,
) -> pd.DataFrame:
    """Create fictional one-minute bars with trends, variable volume and weekends off.

    The calendar is weekdays in timezone, not an exchange or holiday calendar.
    """
    check_timezone(timezone)
    if isinstance(periods, bool) or not isinstance(periods, int) or periods < 1:
        raise ValueError("periods must be a positive integer")
    if not math.isfinite(start_price) or start_price <= 0:
        raise ValueError("start_price must be positive and finite")
    if not math.isfinite(volatility) or not 0 <= volatility <= 0.1:
        raise ValueError("volatility must be between 0 and 0.1")
    current = pd.Timestamp(start)
    if pd.isna(current):
        raise ValueError("start must be a valid timestamp")
    current = (
        current.tz_localize(timezone) if current.tzinfo is None else current.tz_convert(timezone)
    )
    if current != current.tz_convert("UTC").floor("min").tz_convert(timezone):
        raise ValueError("start must lie on a minute boundary")
    rng = random.Random(seed)
    rows, stamps = [], []
    previous_close = start_price
    volume_day, daily_volume = None, 1.0
    for ordinal in range(periods):
        while current.weekday() >= 5:
            current = (current + pd.DateOffset(days=1)).normalize()
        opening = previous_close
        if stamps and current - stamps[-1] > pd.Timedelta(minutes=1):
            opening *= math.exp(rng.gauss(0, volatility * 6))
        drift = volatility * (0.12 * math.sin(ordinal / 230) + 0.002)
        closing = opening * math.exp(rng.gauss(drift, volatility))
        spread = abs(rng.gauss(volatility * 0.55, volatility * 0.2))
        high = max(opening, closing) * math.exp(spread)
        low = min(opening, closing) * math.exp(-spread)
        activity = 1 + 0.7 * math.sin(math.pi * current.hour / 24) ** 2
        if current.date() != volume_day:
            volume_day = current.date()
            daily_volume = random.Random(f"{seed}:{volume_day}").lognormvariate(0, 0.3)
        volume = int(rng.lognormvariate(7.0, 0.45) * activity * daily_volume)
        rows.append((opening, high, low, closing, volume))
        stamps.append(current)
        previous_close = closing
        current += pd.Timedelta(minutes=1)
    return validate_bars(pd.DataFrame(rows, index=pd.DatetimeIndex(stamps), columns=COLUMNS))
