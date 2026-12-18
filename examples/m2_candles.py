"""Render dark and light base charts from the same fictional minute series."""

from pathlib import Path

from chartforge.aggregate import aggregate_bars
from chartforge.data import generate_demo
from chartforge.render import render_chart


def main():
    gallery = Path(__file__).resolve().parents[1] / "gallery"
    bars = aggregate_bars(generate_demo(2400, seed=31), "15m")
    for theme in ("dark", "light"):
        render_chart(
            bars,
            gallery / f"m2_{theme}.png",
            {
                "theme": theme,
                "title": "Atlas / Price study",
                "timeframe": "15m",
                "subtitle": "Synthetic market · candlesticks and volume · seed 31",
            },
        )


if __name__ == "__main__":
    main()
