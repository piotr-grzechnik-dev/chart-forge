import pandas as pd
import pytest

from chartforge.data import generate_demo, load_csv, validate_bars


def test_csv_round_trip(tmp_path, bars):
    path = tmp_path / "bars.csv"
    bars.to_csv(path)
    pd.testing.assert_frame_equal(load_csv(path), bars, check_freq=False)


def test_naive_csv_localizes(tmp_path, bars):
    bars.index = bars.index.tz_localize(None)
    path = tmp_path / "bars.csv"
    bars.to_csv(path)
    result = load_csv(path, "Europe/Warsaw")
    assert result.index[0].hour == 10
    assert result.index[0].tz_convert("UTC").hour == 9


@pytest.mark.parametrize("stamp", ["2026-03-29 02:30", "2026-10-25 02:30", "bad"])
def test_invalid_local_time_rejected(tmp_path, stamp):
    path = tmp_path / "bars.csv"
    path.write_text(f"timestamp,open,high,low,close,volume\n{stamp},10,12,9,11,1\n")
    with pytest.raises(ValueError, match="timestamp"):
        load_csv(path, "Europe/Warsaw")


def test_explicit_dst_offsets_are_unambiguous(tmp_path):
    path = tmp_path / "bars.csv"
    path.write_text(
        "timestamp,open,high,low,close,volume\n"
        "2026-10-25T02:30:00+02:00,10,12,9,11,1\n"
        "2026-10-25T02:30:00+01:00,11,13,10,12,2\n"
    )
    result = load_csv(path, "Europe/Warsaw")
    assert result.index[1] - result.index[0] == pd.Timedelta(hours=1)


def test_mixed_naive_and_aware_rejected(tmp_path):
    path = tmp_path / "bars.csv"
    path.write_text(
        "timestamp,open,high,low,close,volume\n"
        "2026-01-05 10:00,10,12,9,11,1\n"
        "2026-01-05T10:01:00Z,11,13,10,12,2\n"
    )
    with pytest.raises(ValueError, match="Mixed"):
        load_csv(path)


@pytest.mark.parametrize(
    "field,value",
    [
        ("high", 1),
        ("low", 100),
        ("volume", -1),
        ("close", float("nan")),
        ("open", float("inf")),
        ("open", 0),
    ],
)
def test_invalid_values_rejected(bars, field, value):
    bars = bars.astype(float)
    bars.loc[bars.index[0], field] = value
    with pytest.raises(ValueError):
        validate_bars(bars)


def test_duplicates_rejected(bars):
    with pytest.raises(ValueError, match="unique"):
        validate_bars(pd.concat([bars.iloc[:1], bars]))


def test_unsorted_rejected(bars):
    with pytest.raises(ValueError, match="increasing"):
        validate_bars(bars.iloc[::-1])


def test_empty_rejected(bars):
    with pytest.raises(ValueError, match="at least one"):
        validate_bars(bars.iloc[:0])


def test_missing_column_rejected(bars):
    with pytest.raises(ValueError, match="columns"):
        validate_bars(bars.drop(columns="high"))


def test_demo_reproducible():
    pd.testing.assert_frame_equal(generate_demo(40, seed=2), generate_demo(40, seed=2))
    assert not generate_demo(40, seed=2).equals(generate_demo(40, seed=3))


def test_demo_weekend_gap():
    result = generate_demo(10, start="2026-01-09T23:55:00Z")
    assert len(result) == 10
    assert (result.index.day_of_week < 5).all()
    assert result.index[5] == pd.Timestamp("2026-01-12T00:00:00Z")
    assert result.open.iloc[5] != result.close.iloc[4]


@pytest.mark.parametrize("periods", [0, -1, 2.5, True])
def test_invalid_demo_count(periods):
    with pytest.raises(ValueError, match="positive integer"):
        generate_demo(periods)


def test_unknown_timezone():
    with pytest.raises(ValueError, match="timezone"):
        generate_demo(1, timezone="Nowhere/Unknown")
