import pandas as pd
import pytest

from chartforge.data import generate_demo
from chartforge.overlays import moving_average
from chartforge.render import build_chart, render_chart


def test_sma_known_values():
    result = moving_average(pd.Series([10.0, 20.0, 30.0, 40.0]), "sma", 3)
    assert result.iloc[:2].isna().all()
    assert result.iloc[2:].tolist() == [20.0, 30.0]


def test_ema_known_values():
    result = moving_average(pd.Series([10.0, 20.0, 30.0]), "ema", 3)
    assert result.iloc[:2].isna().all()
    assert result.iloc[2] == 22.5


@pytest.mark.parametrize("kind,period", [("rsi", 3), ("ema", 0), ("sma", 1.5), ("ema", True)])
def test_invalid_indicator(kind, period):
    with pytest.raises(ValueError):
        moving_average(pd.Series([10, 11]), kind, period)


def test_overlay_artists_and_extents():
    bars = generate_demo(20)
    fig = build_chart(
        bars,
        {
            "levels": [{"price": 105, "label": "Reference"}],
            "zones": [{"low": 98, "high": 99, "label": "Demand"}],
            "indicators": [{"type": "sma", "period": 3}],
        },
    )
    axis = fig.axes[0]
    assert axis.get_ylim()[1] > 105
    assert axis.get_ylim()[0] < 98
    assert any("Reference" in t.get_text() for t in axis.texts)
    assert len(axis.patches) == 1
    assert axis.get_legend().get_texts()[0].get_text() == "SMA 3"
    fig.clear()


def test_zone_time_bounds():
    bars = generate_demo(20)
    fig = build_chart(
        bars,
        {
            "zones": [
                {
                    "low": 99,
                    "high": 100,
                    "start": bars.index[3].isoformat(),
                    "end": bars.index[6].isoformat(),
                }
            ]
        },
    )
    patch = fig.axes[0].patches[0]
    assert patch.get_x() == 2.5
    assert patch.get_width() == 4
    fig.clear()


def test_point_label():
    bars = generate_demo(10)
    fig = build_chart(
        bars,
        {"labels": [{"timestamp": bars.index[3].isoformat(), "price": 100, "text": "Observation"}]},
    )
    assert any(t.get_text() == "Observation" for t in fig.axes[0].texts)
    fig.clear()


@pytest.mark.parametrize(
    "config",
    [
        {"levels": [{"price": float("inf")}]},
        {"levels": [{"price": 100, "color": "not-a-color"}]},
        {"levels": [{"price": 100, "style": "zigzag"}]},
        {"zones": [{"low": 101, "high": 100}]},
        {"zones": [{"low": 99, "high": 100, "alpha": 2}]},
        {"zones": [{"low": 99, "high": 100, "start": "2026-01-05 00:01"}]},
        {"levels": {"price": 100}},
        {"indicators": [{"type": "ema"}]},
        {"labels": [{"timestamp": "2020-01-01T00:00:00Z", "price": 100, "text": "Outside"}]},
    ],
)
def test_invalid_overlay_config(config):
    with pytest.raises(ValueError):
        build_chart(generate_demo(10), config)


def test_all_overlays_deterministic(tmp_path):
    bars = generate_demo(40)
    config = {
        "levels": [{"price": 100}],
        "zones": [{"low": 99, "high": 99.5}],
        "indicators": [{"type": "ema", "period": 5}],
        "labels": [{"timestamp": bars.index[10].isoformat(), "price": 100, "text": "Mark"}],
        "sessions": [{"name": "Session", "start": "00:05", "end": "00:30"}],
    }
    one = render_chart(bars, tmp_path / "one.svg", config)
    two = render_chart(bars, tmp_path / "two.svg", config)
    assert one.read_bytes() == two.read_bytes()
