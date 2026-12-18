import pandas as pd
import pytest

from chartforge.sessions import session_spans


def test_session_coordinates_exclude_close():
    index = pd.date_range("2026-01-05T08:00:00Z", periods=10, freq="h")
    spans = session_spans(index, [{"name": "Day", "start": "09:00", "end": "16:00"}])
    assert len(spans) == 1
    assert (spans[0].start, spans[0].end) == (0.5, 7.5)
    assert spans[0].opening_visible and spans[0].closing_visible


def test_overnight_uses_opening_weekday():
    index = pd.date_range("2026-01-09T22:00:00Z", periods=6, freq="h")
    spans = session_spans(index, [{"name": "Night", "start": "22:00", "end": "02:00", "days": [4]}])
    assert (spans[0].start, spans[0].end) == (-0.5, 3.5)


def test_active_overnight_session_at_first_bar():
    index = pd.date_range("2026-01-10T00:00:00Z", periods=3, freq="h")
    spans = session_spans(index, [{"name": "Night", "start": "22:00", "end": "02:00", "days": [4]}])
    assert spans[0].start == -0.5
    assert not spans[0].opening_visible


def test_sessions_follow_dst():
    index = pd.DatetimeIndex(["2026-03-06T14:30:00Z", "2026-03-09T13:30:00Z"])
    spans = session_spans(
        index, [{"name": "Day", "start": "09:30", "end": "16:00", "timezone": "America/New_York"}]
    )
    assert [(s.start, s.end) for s in spans] == [(-0.5, 0.5), (0.5, 1.5)]


def test_24_hour_session():
    index = pd.date_range("2026-01-05T00:00:00Z", periods=24, freq="h")
    spans = session_spans(index, [{"name": "Full day", "start": "00:00", "end": "00:00"}])
    assert len(spans) == 1
    assert (spans[0].start, spans[0].end) == (-0.5, 23.5)


def test_weekend_exclusion():
    index = pd.date_range("2026-01-10T09:00:00Z", periods=5, freq="h")
    assert session_spans(index, [{"name": "Day", "start": "09:00", "end": "16:00"}]) == []


@pytest.mark.parametrize("day", ["2026-03-29", "2026-10-25"])
def test_ambiguous_or_nonexistent_boundary_rejected(day):
    index = pd.date_range(day + "T00:00:00Z", periods=8, freq="h")
    with pytest.raises(ValueError, match="DST"):
        session_spans(
            index,
            [
                {
                    "name": "Clock change",
                    "start": "02:30",
                    "end": "04:00",
                    "timezone": "Europe/Warsaw",
                    "days": [6],
                }
            ],
        )


@pytest.mark.parametrize(
    "patch",
    [
        {"start": "25:00"},
        {"end": "9:30"},
        {"days": [7]},
        {"timezone": "Unknown/Zone"},
        {"alpha": -1},
        {"color": "bad-color"},
        {"days": [True]},
    ],
)
def test_invalid_session(patch):
    index = pd.date_range("2026-01-05T00:00:00Z", periods=24, freq="h")
    spec = {"name": "Day", "start": "09:00", "end": "16:00", **patch}
    with pytest.raises(ValueError):
        session_spans(index, [spec])
