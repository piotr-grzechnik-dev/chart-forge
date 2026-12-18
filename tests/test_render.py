import hashlib
import struct
import xml.etree.ElementTree as ET

import pytest

from chartforge.aggregate import aggregate_bars
from chartforge.data import generate_demo
from chartforge.render import build_chart, render_chart


@pytest.mark.parametrize("kind", ["png", "svg"])
@pytest.mark.parametrize("theme", ["dark", "light"])
def test_identical_export_hashes(tmp_path, kind, theme):
    bars = aggregate_bars(generate_demo(90, seed=51), "5m")
    config = {"theme": theme, "width": 800, "height": 480}
    first = render_chart(bars, tmp_path / f"first.{kind}", config)
    second = render_chart(bars, tmp_path / f"second.{kind}", config)
    assert (
        hashlib.sha256(first.read_bytes()).digest() == hashlib.sha256(second.read_bytes()).digest()
    )


def test_exact_png_dimensions(tmp_path):
    output = render_chart(
        generate_demo(10), tmp_path / "sized.png", {"width": 1000, "height": 600, "dpi": 100}
    )
    data = output.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", data[16:24]) == (1000, 600)


def test_svg_has_no_clock_metadata(tmp_path):
    output = render_chart(generate_demo(10), tmp_path / "chart.svg")
    root = ET.fromstring(output.read_text())
    assert "viewBox" in root.attrib
    assert "dc:date" not in output.read_text()


@pytest.mark.parametrize("count", [1, 10000])
def test_extreme_bar_counts_export(tmp_path, count):
    output = render_chart(generate_demo(count), tmp_path / "chart.png")
    assert output.stat().st_size > 1000


def test_flat_prices_zero_volume_export(tmp_path):
    bars = generate_demo(10, volatility=0)
    bars["volume"] = 0
    output = render_chart(bars, tmp_path / "flat.png")
    assert output.stat().st_size > 1000


def test_weekend_axis_compressed():
    bars = generate_demo(10, start="2026-01-09T23:55:00Z")
    fig = build_chart(bars)
    assert fig.axes[0].get_xlim()[1] - fig.axes[0].get_xlim()[0] < 12
    assert len(fig.axes) == 2
    assert len(fig.axes[0].collections[1].get_paths()) == 10
    fig.clear()


@pytest.mark.parametrize(
    "config",
    [
        {"theme": "neon"},
        {"width": 0},
        {"height": 200},
        {"dpi": -1},
        {"unknown": True},
        {"width": True},
    ],
)
def test_invalid_config_rejected(config):
    with pytest.raises(ValueError):
        build_chart(generate_demo(1), config)


def test_reject_unsupported_output(tmp_path):
    with pytest.raises(ValueError, match="extension"):
        render_chart(generate_demo(1), tmp_path / "chart.pdf")


def test_inputs_are_unchanged():
    bars = generate_demo(2)
    original = bars.copy()
    config = {"theme": "light", "timezone": "America/New_York"}
    fig = build_chart(bars, config)
    assert bars.equals(original)
    assert config == {"theme": "light", "timezone": "America/New_York"}
    fig.clear()
