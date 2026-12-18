"""Headless candlesticks on an observed-bar axis, with deterministic exports."""

from pathlib import Path

import matplotlib as mpl
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.figure import Figure
from matplotlib.ticker import FixedFormatter, FixedLocator, FuncFormatter, MaxNLocator

from chartforge.data import check_timezone, validate_bars
from chartforge.overlays import OVERLAY_KEYS, apply_overlays
from chartforge.sessions import apply_sessions

THEMES = {
    "dark": {
        "background": "#0c1421",
        "panel": "#101c2c",
        "text": "#e5edf5",
        "muted": "#8fabc2",
        "grid": "#26374a",
        "up": "#37c9a5",
        "down": "#ef7b83",
    },
    "light": {
        "background": "#f5f7fb",
        "panel": "#ffffff",
        "text": "#172b42",
        "muted": "#64788d",
        "grid": "#e1e8f0",
        "up": "#168a76",
        "down": "#cc5365",
    },
}
STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "text.usetex": False,
    "svg.hashsalt": "chartforge",
    "axes.unicode_minus": False,
}
BASE_KEYS = {"theme", "width", "height", "dpi", "title", "subtitle", "timeframe", "timezone"}


def _settings(config):
    if config is not None and not isinstance(config, dict):
        raise ValueError("Chart configuration must be a dictionary")
    config = dict(config or {})
    unknown = config.keys() - BASE_KEYS - OVERLAY_KEYS - {"sessions"}
    if unknown:
        raise ValueError(f"Unknown chart configuration: {', '.join(sorted(unknown))}")
    defaults = {
        "theme": "dark",
        "width": 1600,
        "height": 960,
        "dpi": 150,
        "title": "Market study",
        "subtitle": "Local OHLCV data",
        "timeframe": "",
    }
    defaults.update(config)
    if defaults["theme"] not in THEMES:
        raise ValueError("theme must be dark or light")
    for key, low, high in (("width", 480, 8000), ("height", 320, 8000), ("dpi", 50, 600)):
        value = defaults[key]
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            raise ValueError(f"{key} must be an integer between {low} and {high}")
    for key in ("title", "subtitle", "timeframe"):
        if not isinstance(defaults[key], str) or len(defaults[key]) > 120:
            raise ValueError(f"{key} must be a string of at most 120 characters")
    if "timezone" in defaults:
        check_timezone(defaults["timezone"])
    return defaults


def _price(value, _position=None):
    if abs(value) >= 1000:
        return f"{value:,.1f}"
    if abs(value) >= 1:
        return f"{value:,.2f}"
    return f"{value:.6g}"


def _volume(value, _position=None):
    for size, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= size:
            return f"{value / size:.1f}{suffix}"
    return f"{value:g}"


def _time_axis(axis, index, width):
    count = min(len(index), max(2, min(8, width // 190)))
    ticks = sorted({round(i * (len(index) - 1) / max(1, count - 1)) for i in range(count)})
    long_range = index[-1] - index[0] >= pd.Timedelta(days=12)
    pattern = "%d %b\n%Y" if long_range else "%d %b\n%H:%M"
    labels = [index[i].strftime(pattern) for i in ticks]
    # Repeated local wall-clock hours at DST fall-back must remain distinguishable.
    if len(set(labels)) != len(labels):
        labels = [index[i].strftime(pattern + " %z") for i in ticks]
    axis.xaxis.set_major_locator(FixedLocator(ticks))
    axis.xaxis.set_major_formatter(FixedFormatter(labels))


def build_chart(frame: pd.DataFrame, config: dict | None = None) -> Figure:
    """Build a Figure without registering it in pyplot's global figure manager.

    Adjacent observed bars are equally spaced: missing minutes and weekends are
    compressed. No data are resampled or dropped here. Call aggregate_bars first.
    """
    frame = validate_bars(frame)
    settings = _settings(config)
    if "timezone" in settings:
        frame.index = frame.index.tz_convert(settings["timezone"])
    colors = THEMES[settings["theme"]]
    width, height, dpi = (settings[k] for k in ("width", "height", "dpi"))
    size = min(1.0, width / 1200, height / 720)
    with mpl.rc_context({**STYLE, "font.size": 9 * size}):
        fig = Figure(figsize=(width / dpi, height / dpi), dpi=dpi, facecolor=colors["background"])
        FigureCanvasAgg(fig)
        grid = fig.add_gridspec(
            2, 1, height_ratios=(4, 1), hspace=0.035, left=0.055, right=0.90, bottom=0.145, top=0.82
        )
        price_ax = fig.add_subplot(grid[0])
        volume_ax = fig.add_subplot(grid[1], sharex=price_ax)
        for axis in (price_ax, volume_ax):
            axis.set_facecolor(colors["panel"])
            axis.set_axisbelow(True)
            axis.grid(axis="y", color=colors["grid"], linewidth=0.55)
            axis.tick_params(colors=colors["muted"], length=0, pad=8, labelsize=9 * size)
            axis.yaxis.tick_right()
            for spine in axis.spines.values():
                spine.set_visible(False)
        price_ax.tick_params(axis="x", labelbottom=False)
        price_ax.yaxis.set_major_locator(MaxNLocator(nbins=7, min_n_ticks=3))
        price_ax.yaxis.set_major_formatter(FuncFormatter(_price))
        volume_ax.yaxis.set_major_locator(MaxNLocator(nbins=3, prune="upper"))
        volume_ax.yaxis.set_major_formatter(FuncFormatter(_volume))
        candle_colors, bodies, wicks, volumes, dojis = [], [], [], [], []
        for i, row in enumerate(frame.itertuples()):
            color = colors["up"] if row.close >= row.open else colors["down"]
            candle_colors.append(color)
            wicks.append(((i, row.low), (i, row.high)))
            bodies.append(
                (
                    (i - 0.32, row.open),
                    (i + 0.32, row.open),
                    (i + 0.32, row.close),
                    (i - 0.32, row.close),
                )
            )
            volumes.append(
                ((i - 0.32, 0), (i + 0.32, 0), (i + 0.32, row.volume), (i - 0.32, row.volume))
            )
            if row.open == row.close:
                dojis.append(((i - 0.32, row.open), (i + 0.32, row.open)))
        price_ax.add_collection(LineCollection(wicks, colors=candle_colors, linewidths=0.75))
        price_ax.add_collection(
            PolyCollection(
                bodies, facecolors=candle_colors, edgecolors=candle_colors, linewidths=0.35
            )
        )
        if dojis:
            price_ax.add_collection(LineCollection(dojis, colors=colors["muted"], linewidths=1))
        volume_ax.add_collection(
            PolyCollection(volumes, facecolors=candle_colors, edgecolors="none", alpha=0.60)
        )
        low, high = float(frame.low.min()), float(frame.high.max())
        margin = max(high - low, abs(high) * 0.002, 1e-9) * 0.10
        price_ax.set_ylim(low - margin, high + margin)
        price_ax.set_xlim(-0.9, len(frame) - 0.1 + min(3, len(frame) * 0.015))
        volume_ax.set_ylim(0, max(1, float(frame.volume.max())) * 1.2)
        _time_axis(volume_ax, frame.index, width)
        volume_ax.text(
            0.012,
            0.86,
            "VOLUME",
            transform=volume_ax.transAxes,
            color=colors["muted"],
            fontsize=8 * size,
            weight="bold",
        )
        last = float(frame.close.iloc[-1])
        last_color = candle_colors[-1]
        price_ax.axhline(last, color=last_color, alpha=0.4, linewidth=0.7, linestyle=(0, (3, 4)))
        price_ax.text(
            1.006,
            last,
            _price(last),
            transform=price_ax.get_yaxis_transform(),
            color=colors["background"],
            fontsize=8.5 * size,
            va="center",
            bbox={"facecolor": last_color, "edgecolor": "none", "pad": 3},
        )
        fig.text(
            0.055, 0.938, settings["title"], color=colors["text"], fontsize=21 * size, weight="bold"
        )
        fig.text(0.055, 0.893, settings["subtitle"], color=colors["muted"], fontsize=10 * size)
        row = frame.iloc[-1]
        stats = "    ".join(
            f"{label} {_price(float(row[key]))}"
            for label, key in (("O", "open"), ("H", "high"), ("L", "low"), ("C", "close"))
        )
        fig.text(0.055, 0.85, stats, fontsize=9 * size, color=colors["muted"])
        caption = f"{settings['timeframe']}  /  {len(frame):,} bars  /  {frame.index.tz}"
        fig.text(
            0.90, 0.04, caption.strip(" /"), color=colors["muted"], fontsize=8 * size, ha="right"
        )
        fig.text(
            0.055, 0.04, "CHART FORGE", color=colors["muted"], fontsize=8 * size, weight="bold"
        )
        apply_sessions((price_ax, volume_ax), frame.index, settings)
        apply_overlays(price_ax, frame, settings, colors)
        # Leave space for the last-price badge instead of colliding with a tick.
        span = price_ax.get_ylim()[1] - price_ax.get_ylim()[0]
        price_ax.yaxis.set_major_formatter(
            FuncFormatter(
                lambda value, pos: "" if abs(value - last) < span * 0.025 else _price(value, pos)
            )
        )
    return fig


def render_chart(frame: pd.DataFrame, output: str | Path, config: dict | None = None) -> Path:
    """Write PNG at exact pixel dimensions or SVG with a matching viewBox.

    Byte determinism is scoped to the same data, config, library versions and
    fonts. SVG timestamps and random element IDs are explicitly controlled.
    """
    output = Path(output)
    kind = output.suffix.lower().lstrip(".")
    if kind not in {"png", "svg"}:
        raise ValueError("Output must have a .png or .svg extension")
    fig = build_chart(frame, config)
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata = (
        {"Software": "Chart Forge"} if kind == "png" else {"Date": None, "Creator": "Chart Forge"}
    )
    try:
        with mpl.rc_context(STYLE):
            fig.savefig(output, format=kind, dpi=fig.dpi, metadata=metadata)
    finally:
        fig.clear()
    return output
