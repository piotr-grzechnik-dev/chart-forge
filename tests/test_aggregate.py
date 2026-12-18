import pandas as pd
import pytest

from chartforge.aggregate import aggregate_bars, detect_gaps
from chartforge.data import generate_demo


def test_known_5m_ohlcv(bars):
    result = aggregate_bars(bars, "5m")
    assert result.iloc[0].tolist() == [10, 16, 9, 15, 15]
    assert result.iloc[1].tolist() == [15, 17, 14, 16, 6]
    assert result.index[0] == bars.index[0]
    assert result.index[1] == bars.index[5]


@pytest.mark.parametrize(
    "tf,expected", [("1m", 60), ("5m", 12), ("15m", 4), ("1h", 1), ("4h", 1), ("1D", 1)]
)
def test_supported_timeframes(tf, expected):
    source = generate_demo(60)
    result = aggregate_bars(source, tf)
    assert len(result) == expected
    assert result.volume.sum() == source.volume.sum()
    assert result.open.iloc[0] == source.open.iloc[0]
    assert result.close.iloc[-1] == source.close.iloc[-1]


def test_daily_uses_local_midnight():
    source = generate_demo(120, start="2026-01-05T22:00:00Z")
    result = aggregate_bars(source, "1D", timezone="Europe/Warsaw")
    assert len(result) == 2
    assert list(result.index.hour) == [0, 0]
    assert result.volume.sum() == source.volume.sum()


def test_weekends_do_not_create_empty_candles():
    result = aggregate_bars(generate_demo(10, start="2026-01-09T23:55:00Z"), "1h")
    assert len(result) == 2
    assert not result.isna().any().any()


def test_missing_minute_reported(bars):
    gaps = detect_gaps(bars.drop(bars.index[2:4]))
    assert len(gaps) == 1
    assert gaps[0].missing_bars == 2
    assert gaps[0].start == bars.index[2]
    assert gaps[0].end == bars.index[3]


def test_weekend_policy_explicit():
    source = generate_demo(2, start="2026-01-09T23:59:00Z")
    assert detect_gaps(source) == []
    assert detect_gaps(source, weekends_closed=False)[0].missing_bars == 2880


def test_dst_spring_gap_is_not_missing_data():
    frame = generate_demo(5)
    frame.index = pd.date_range("2026-03-29T00:58:00Z", periods=5, freq="min").tz_convert(
        "Europe/Warsaw"
    )
    assert detect_gaps(frame, weekends_closed=False) == []
    assert len(aggregate_bars(frame, "1h")) == 2


def test_dst_daily_bucket_has_23_hours():
    frame = generate_demo(23 * 60)
    frame.index = pd.date_range("2026-03-28T23:00:00Z", periods=23 * 60, freq="min").tz_convert(
        "Europe/Warsaw"
    )
    result = aggregate_bars(frame, "1D")
    assert len(result) == 1
    assert result.volume.iloc[0] == frame.volume.sum()


def test_gap_is_not_filled_by_aggregation(bars):
    source = bars.iloc[[0, 5]]
    result = aggregate_bars(source, "1m")
    assert len(result) == 2
    assert result.volume.sum() == 7


def test_subminute_input_rejected(bars):
    bars.index += pd.Timedelta(seconds=1)
    with pytest.raises(ValueError, match="minute boundaries"):
        aggregate_bars(bars, "5m")


def test_unknown_timeframe(bars):
    with pytest.raises(ValueError, match="Unsupported"):
        aggregate_bars(bars, "7m")
