"""Calendar-aligned aggregation of minute bars without inventing missing data."""

from dataclasses import dataclass

import pandas as pd

from chartforge.data import check_timezone, validate_bars

TIMEFRAMES = {"1m": "1min", "5m": "5min", "15m": "15min", "1h": "1h", "4h": "4h", "1D": "1D"}


@dataclass(frozen=True)
class Gap:
    """Inclusive missing bar-open range; missing_bars excludes closed weekends."""

    start: pd.Timestamp
    end: pd.Timestamp
    missing_bars: int


def _minute_bars(frame: pd.DataFrame) -> pd.DataFrame:
    frame = validate_bars(frame)
    utc = frame.index.tz_convert("UTC")
    if not (utc == utc.floor("min")).all():
        raise ValueError("Source bars must lie on minute boundaries")
    return frame


def detect_gaps(frame: pd.DataFrame, *, weekends_closed: bool = True) -> list[Gap]:
    """Find missing minutes between observed bars, using the index's timezone.

    No assumptions are made about missing data before the first or after the last
    record. A weekend closure is optional; holidays and daily breaks are unknown.
    """
    frame = _minute_bars(frame)
    result = []
    for before, after in zip(frame.index[:-1], frame.index[1:], strict=True):
        if after - before <= pd.Timedelta(minutes=1):
            continue
        expected = pd.date_range(
            before + pd.Timedelta(minutes=1), after - pd.Timedelta(minutes=1), freq="min"
        )
        if weekends_closed:
            expected = expected[expected.day_of_week < 5]
        if len(expected):
            result.append(Gap(expected[0], expected[-1], len(expected)))
    return result


def aggregate_bars(
    frame: pd.DataFrame, timeframe: str, *, timezone: str | None = None
) -> pd.DataFrame:
    """Left-closed, left-labelled buckets anchored at local midnight.

    Input timestamps denote minute-bar opens. Empty buckets are omitted. Partial
    buckets are retained as observed; no forward fill or fabricated OHLC is used.
    Intraday buckets represent elapsed time; daily buckets follow local dates.
    """
    if timeframe not in TIMEFRAMES:
        raise ValueError(f"Unsupported timeframe: {timeframe}. Choose {', '.join(TIMEFRAMES)}")
    frame = _minute_bars(frame)
    if timezone is not None:
        check_timezone(timezone)
        frame.index = frame.index.tz_convert(timezone)
    result = frame.resample(
        TIMEFRAMES[timeframe], origin="start_day", closed="left", label="left"
    ).agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    result = result.dropna(subset=["open"])
    result.attrs["timeframe"] = timeframe
    return validate_bars(result)
