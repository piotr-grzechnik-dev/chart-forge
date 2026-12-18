"""Rebuild the eight portfolio plates from deterministic fictional data."""

import argparse
import hashlib
import json
from pathlib import Path

from chartforge.aggregate import aggregate_bars
from chartforge.data import generate_demo
from chartforge.render import render_chart


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "gallery")
    args = parser.parse_args(argv)
    specifications = [
        ("01_minute_dark", "1m", 240, 13, "Atlas / The close view", "dark"),
        ("02_five_minute_light", "5m", 1200, 31, "Atlas / Intraday rhythm", "light"),
        ("03_price_structure", "15m", 2400, 23, "Meridian / Price structure", "dark"),
        ("04_session_context", "5m", 1440, 13, "Meridian / Session context", "dark"),
        ("05_overnight", "15m", 2880, 41, "Horizon / Across midnight", "light"),
        ("06_four_hour", "4h", 28800, 7, "Horizon / The wider frame", "dark"),
        ("07_daily", "1D", 86400, 19, "Atlas / Sixty trading days", "light"),
        ("08_weekend", "1h", 5760, 37, "Meridian / Across the weekend", "dark"),
    ]
    manifest = {"data": "Fictional seeded minute bars; no external market data", "images": []}
    for name, tf, count, seed, title, theme in specifications:
        start = "2026-01-08T00:00:00Z" if name == "08_weekend" else "2026-01-05T00:00:00Z"
        bars = aggregate_bars(generate_demo(count, seed=seed, start=start), tf)
        config = {
            "title": title,
            "theme": theme,
            "timeframe": tf,
            "subtitle": f"Synthetic market · {tf} bars · seed {seed} · OHLCV rendered locally",
        }
        low, high = float(bars.low.min()), float(bars.high.max())
        span = high - low
        if name == "03_price_structure":
            config.update(
                {
                    "levels": [{"price": round(low + span * 0.38, 2), "label": "Reference"}],
                    "zones": [
                        {
                            "low": low + span * 0.70,
                            "high": low + span * 0.80,
                            "label": "Illustrative supply",
                            "color": "#e68d9a",
                            "start": bars.index[len(bars) // 3].isoformat(),
                        }
                    ],
                    "labels": [
                        {
                            "timestamp": bars.index[30].isoformat(),
                            "price": float(bars.high.iloc[30]),
                            "text": "Local observation",
                        }
                    ],
                }
            )
        if name in {"04_session_context", "05_overnight"}:
            config["sessions"] = (
                [
                    {
                        "name": "London",
                        "start": "08:00",
                        "end": "12:00",
                        "timezone": "Europe/London",
                        "color": "#78a6f5",
                    },
                    {
                        "name": "New York",
                        "start": "09:30",
                        "end": "16:00",
                        "timezone": "America/New_York",
                        "color": "#b59be3",
                    },
                ]
                if name == "04_session_context"
                else [
                    {
                        "name": "Overnight",
                        "start": "22:00",
                        "end": "06:00",
                        "timezone": "UTC",
                        "color": "#567ba4",
                        "alpha": 0.09,
                    }
                ]
            )
        if name in {"02_five_minute_light", "04_session_context", "06_four_hour", "07_daily"}:
            config["indicators"] = [
                {"type": "ema", "period": 20, "color": "#528bd7"},
                {"type": "sma", "period": 50 if len(bars) > 100 else 10, "color": "#b28a37"},
            ]
        if name == "08_weekend":
            monday = next(i for i, t in enumerate(bars.index) if t.day_of_week == 0)
            config["labels"] = [
                {
                    "timestamp": bars.index[monday].isoformat(),
                    "price": float(bars.open.iloc[monday]),
                    "text": "Monday reopen",
                }
            ]
        output = render_chart(bars, args.out / f"{name}.png", config)
        manifest["images"].append(
            {
                "file": output.name,
                "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                "seed": seed,
                "source_minutes": count,
                "displayed_bars": len(bars),
                "config": config,
            }
        )
        print(f"Rendered {output.name}: {len(bars)} bars")
    # One vector example makes the resolution-independent output easy to inspect.
    render_chart(bars, args.out / "08_weekend.svg", config)
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
