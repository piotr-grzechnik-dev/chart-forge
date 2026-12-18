"""Configurable recurring sessions on a timezone-aware, compressed bar axis."""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

import pandas as pd

from chartforge.data import check_timezone
from chartforge.overlays import color, items, number, text


@dataclass(frozen=True)
class SessionSpan:
    """Coordinates cover bars whose opening timestamps belong to the session."""

    start: float
    end: float
    label: str
    color: str
    alpha: float
    opening_visible: bool
    closing_visible: bool


def _clock(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{2}:\d{2}", value):
        raise ValueError("Session times must use HH:MM")
    try:
        return datetime.strptime(value, "%H:%M").time()
    except ValueError as exc:
        raise ValueError("Invalid session time") from exc


def session_spans(index: pd.DatetimeIndex, sessions: list[dict]) -> list[SessionSpan]:
    """Return spans in observed-bar coordinates, with weekday tied to opening date.

    End <= start means an overnight session (equal times mean 24 hours).
    Ambiguous/nonexistent DST boundary times are rejected, never guessed.
    """
    if not isinstance(index, pd.DatetimeIndex) or index.tz is None or index.empty:
        raise ValueError("Sessions require a non-empty timezone-aware index")
    if index.hasnans or not index.is_unique or not index.is_monotonic_increasing:
        raise ValueError("Session timestamps must be valid, unique and increasing")
    result = []
    for spec in items(
        {"sessions": sessions},
        "sessions",
        allowed={"name", "start", "end", "timezone", "days", "color", "alpha"},
        required={"name", "start", "end"},
    ):
        zone = spec.get("timezone", str(index.tz))
        check_timezone(zone)
        start_clock, end_clock = (_clock(spec[key]) for key in ("start", "end"))
        days = spec.get("days", [0, 1, 2, 3, 4])
        if (
            not isinstance(days, list)
            or not days
            or any(type(day) is not int or day not in range(7) for day in days)
        ):
            raise ValueError("Session days must be a non-empty list of integers 0..6")
        name, shade = text(spec["name"]), color(spec.get("color", "#78a6f5"))
        alpha = number(spec.get("alpha", 0.08), "alpha", positive=False)
        if not 0 <= alpha <= 1:
            raise ValueError("Session alpha must be between 0 and 1")
        local = index.tz_convert(zone)
        day = local[0].date() - timedelta(days=1)
        while day <= local[-1].date():
            if day.weekday() in days:
                close_day = day + timedelta(days=int(end_clock <= start_clock))
                try:
                    opening = pd.Timestamp(datetime.combine(day, start_clock)).tz_localize(
                        zone, ambiguous="raise", nonexistent="raise"
                    )
                    closing = pd.Timestamp(datetime.combine(close_day, end_clock)).tz_localize(
                        zone, ambiguous="raise", nonexistent="raise"
                    )
                except Exception as exc:
                    raise ValueError(f"Invalid DST session boundary for {name} on {day}") from exc
                first = int(index.searchsorted(opening, side="left"))
                stop = int(index.searchsorted(closing, side="left"))
                if first < stop:
                    result.append(
                        SessionSpan(
                            first - 0.5,
                            stop - 0.5,
                            name,
                            shade,
                            alpha,
                            index[0] <= opening <= index[-1],
                            index[0] <= closing <= index[-1],
                        )
                    )
            day += timedelta(days=1)
    return result


def apply_sessions(axes, index, config):
    """Shade price and volume panels; label only spans wide enough to remain legible."""
    spans = session_spans(index, config.get("sessions", []))
    for span in spans:
        for axis in axes:
            axis.axvspan(span.start, span.end, color=span.color, alpha=span.alpha, zorder=0)
            for position, visible in (
                (span.start, span.opening_visible),
                (span.end, span.closing_visible),
            ):
                if visible:
                    axis.axvline(
                        position,
                        color=span.color,
                        alpha=0.4,
                        linewidth=0.65,
                        linestyle=(0, (2, 4)),
                        zorder=0.5,
                    )
        if span.end - span.start >= max(2, len(index) * 0.075):
            axes[0].text(
                (span.start + span.end) / 2,
                0.975,
                span.label,
                transform=axes[0].get_xaxis_transform(),
                ha="center",
                va="top",
                color=span.color,
                fontsize=8,
                alpha=0.9,
            )
    return spans
