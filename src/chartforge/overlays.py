"""Small, explicit overlay primitives configured with ordinary dictionaries."""

import math

import pandas as pd
from matplotlib.colors import is_color_like
from matplotlib.patches import Rectangle

OVERLAY_KEYS = {"levels", "zones", "indicators", "labels"}


def items(config, key, *, allowed, required=()):
    """Validate the shape of one list of configuration objects."""
    values = config.get(key, [])
    if not isinstance(values, list):
        raise ValueError(f"{key} must be a list")
    for value in values:
        if not isinstance(value, dict):
            raise ValueError(f"Each {key} entry must be an object")
        if value.keys() - set(allowed) or set(required) - value.keys():
            raise ValueError(f"Invalid {key} fields; allowed: {', '.join(sorted(allowed))}")
    return values


def number(value, name, *, positive=True):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if positive and value <= 0:
        raise ValueError(f"{name} must be positive")
    return value


def color(value):
    if not isinstance(value, str) or not is_color_like(value):
        raise ValueError(f"Invalid color: {value!r}")
    return value


def text(value):
    if not isinstance(value, str) or len(value) > 80:
        raise ValueError("Overlay labels must be strings of at most 80 characters")
    return value


def timestamp(value):
    try:
        stamp = pd.Timestamp(value)
    except (ValueError, TypeError) as exc:
        raise ValueError("Overlay timestamps must be ISO 8601 strings with an offset") from exc
    if pd.isna(stamp) or stamp.tzinfo is None:
        raise ValueError("Overlay timestamps require an explicit timezone offset")
    return stamp


def moving_average(series: pd.Series, kind: str, period: int) -> pd.Series:
    """Compute on observed bars, with a full period required before the first value.

    EMA uses adjust=False, seeded by the first observed value. Missing time slots
    are not filled; period means a count of supplied bars, not elapsed minutes.
    """
    if isinstance(period, bool) or not isinstance(period, int) or period < 1:
        raise ValueError("Indicator period must be a positive integer")
    if kind == "sma":
        return series.rolling(period, min_periods=period).mean()
    if kind == "ema":
        return series.ewm(span=period, adjust=False, min_periods=period).mean()
    raise ValueError("Indicator type must be ema or sma")


def apply_overlays(axis, frame, config, palette):
    """Add levels, time-bounded zones, averages and point annotations in place."""
    extents = []
    default = "#d9aa57" if config.get("theme", "dark") == "dark" else "#936517"
    for zone in items(
        config,
        "zones",
        allowed={"low", "high", "start", "end", "label", "color", "alpha"},
        required={"low", "high"},
    ):
        low, high = (number(zone[k], k) for k in ("low", "high"))
        if low >= high:
            raise ValueError("Zone low must be below high")
        start = timestamp(zone["start"]) if "start" in zone else frame.index[0]
        end = timestamp(zone["end"]) if "end" in zone else frame.index[-1]
        if start > end:
            raise ValueError("Zone start must not follow end")
        left = frame.index.searchsorted(start, side="left") - 0.5
        right = frame.index.searchsorted(end, side="right") - 0.5
        shade = color(zone.get("color", default))
        alpha = number(zone.get("alpha", 0.13), "alpha", positive=False)
        if not 0 <= alpha <= 1:
            raise ValueError("alpha must be between 0 and 1")
        label = text(zone.get("label", ""))
        if right <= left:
            continue
        axis.add_patch(
            Rectangle(
                (left, low),
                right - left,
                high - low,
                facecolor=shade,
                edgecolor=shade,
                alpha=alpha,
                zorder=0.8,
            )
        )
        if label:
            axis.text(left + 0.4, high, label, color=shade, fontsize=8, va="bottom", clip_on=True)
        extents.extend((low, high))
    for level in items(
        config, "levels", allowed={"price", "label", "color", "style"}, required={"price"}
    ):
        price = number(level["price"], "price")
        shade = color(level.get("color", default))
        style = level.get("style", "dashed")
        if style not in {"solid", "dashed", "dotted"}:
            raise ValueError("Level style must be solid, dashed or dotted")
        label = text(level.get("label", "Level"))
        axis.axhline(price, color=shade, linewidth=0.85, linestyle=style, alpha=0.85)
        axis.annotate(
            f"{label}  {price:,.4f}".rstrip("0").rstrip("."),
            xy=(0.012, price),
            xycoords=axis.get_yaxis_transform(),
            xytext=(0, 4),
            textcoords="offset points",
            color=shade,
            fontsize=8,
            bbox={"facecolor": palette["panel"], "edgecolor": "none", "alpha": 0.85},
        )
        extents.append(price)
    for spec in items(
        config, "indicators", allowed={"type", "period", "color"}, required={"type", "period"}
    ):
        values = moving_average(frame.close, spec["type"], spec["period"])
        shade = color(spec.get("color", "#78a6f5"))
        axis.plot(
            range(len(frame)),
            values,
            color=shade,
            linewidth=1.25,
            zorder=4,
            label=f"{spec['type'].upper()} {spec['period']}",
        )
    if config.get("indicators"):
        legend = axis.legend(
            loc="lower left",
            framealpha=0.9,
            fontsize=8,
            facecolor=palette["panel"],
            edgecolor="none",
            labelcolor=palette["text"],
            ncols=len(config["indicators"]),
        )
        legend.set_zorder(6)
    for label in items(
        config,
        "labels",
        allowed={"timestamp", "price", "text", "color"},
        required={"timestamp", "price", "text"},
    ):
        when = timestamp(label["timestamp"])
        price = number(label["price"], "price")
        caption = text(label["text"])
        shade = color(label.get("color", default))
        if when not in frame.index:
            raise ValueError("Label timestamp must match a displayed bar's opening timestamp")
        location = frame.index.get_loc(when)
        axis.annotate(
            caption,
            xy=(location, price),
            xytext=(8, 18),
            textcoords="offset points",
            color=shade,
            fontsize=8,
            arrowprops={"arrowstyle": "-", "color": shade},
            bbox={"facecolor": palette["panel"], "edgecolor": "none", "pad": 3},
        )
        extents.append(price)
    if extents:
        low, high = axis.get_ylim()
        low, high = min(low, *extents), max(high, *extents)
        margin = max(high - low, 1e-9) * 0.035
        axis.set_ylim(low - margin, high + margin)
