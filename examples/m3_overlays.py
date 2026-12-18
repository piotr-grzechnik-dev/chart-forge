"""An annotated fictional intraday study with two local sessions."""

from pathlib import Path

from chartforge.aggregate import aggregate_bars
from chartforge.data import generate_demo
from chartforge.render import render_chart


def main():
    bars = aggregate_bars(generate_demo(1440, seed=13), "5m")
    low, high = float(bars.low.min()), float(bars.high.max())
    span = high - low
    render_chart(
        bars,
        Path(__file__).resolve().parents[1] / "gallery" / "m3_overlays.png",
        {
            "title": "Meridian / Intraday structure",
            "timeframe": "5m",
            "subtitle": "Synthetic market · session context and price structure · seed 13",
            "levels": [{"price": low + span * 0.35, "label": "Reference", "color": "#d9aa57"}],
            "zones": [
                {
                    "low": low + span * 0.65,
                    "high": low + span * 0.75,
                    "label": "Illustrative supply",
                    "color": "#e68d9a",
                }
            ],
            "indicators": [
                {"type": "ema", "period": 20, "color": "#78a6f5"},
                {"type": "sma", "period": 50, "color": "#d9aa57"},
            ],
            "sessions": [
                {
                    "name": "London",
                    "timezone": "Europe/London",
                    "start": "08:00",
                    "end": "12:00",
                    "color": "#78a6f5",
                },
                {
                    "name": "New York",
                    "timezone": "America/New_York",
                    "start": "09:30",
                    "end": "16:00",
                    "color": "#b59be3",
                },
            ],
        },
    )


if __name__ == "__main__":
    main()
