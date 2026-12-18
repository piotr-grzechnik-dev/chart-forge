"""A local-file CLI. No credentials, remote data sources or network clients."""

import argparse
import json
import sys
from pathlib import Path

from chartforge import __version__
from chartforge.aggregate import TIMEFRAMES, aggregate_bars, detect_gaps
from chartforge.data import generate_demo, load_csv
from chartforge.render import render_chart


def _read_config(path):
    if path is None:
        return {}
    value = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(value, list):
        value = {"levels": value}
    if not isinstance(value, dict):
        raise ValueError("Config must be a JSON object or a list of price levels")
    return value


def parser():
    root = argparse.ArgumentParser(prog="chartforge", description=__doc__)
    root.add_argument("--version", action="version", version=f"chartforge {__version__}")
    commands = root.add_subparsers(dest="command", required=True)
    render = commands.add_parser("render", help="Render a local minute-OHLCV CSV")
    render.add_argument("input", type=Path, help="CSV with bar-open timestamps")
    render.add_argument(
        "--tf", choices=TIMEFRAMES, default="15m", help="Target interval (default: 15m)"
    )
    render.add_argument("--theme", choices=("dark", "light"), default=None)
    render.add_argument(
        "--levels",
        "--config",
        dest="config",
        type=Path,
        help="One JSON chart configuration, or an array of price levels",
    )
    render.add_argument(
        "--timezone", default=None, help="CSV localization and aggregation timezone (default: UTC)"
    )
    render.add_argument(
        "--calendar",
        choices=("weekdays", "continuous"),
        default="weekdays",
        help="Expected minute coverage for gap detection (default: weekdays)",
    )
    render.add_argument(
        "--strict-gaps", action="store_true", help="Refuse output if minutes are missing"
    )
    render.add_argument("--title", default=None)
    render.add_argument("--width", type=int, default=None, help="PNG width in pixels")
    render.add_argument("--height", type=int, default=None, help="PNG height in pixels")
    render.add_argument("--dpi", type=int, default=None)
    render.add_argument("--out", type=Path, required=True, help="Destination .png or .svg")
    demo = commands.add_parser("demo", help="Write seeded fictional one-minute bars to CSV")
    demo.add_argument("--bars", type=int, default=7200)
    demo.add_argument("--seed", type=int, default=7)
    demo.add_argument("--start", default="2026-01-05T00:00:00Z")
    demo.add_argument("--timezone", default="UTC")
    demo.add_argument("--out", type=Path, required=True)
    return root


def main(argv=None):
    """Return 0 on success, 2 on invalid input. No silent fallbacks."""
    args = parser().parse_args(argv)
    try:
        if args.command == "demo":
            frame = generate_demo(
                args.bars, seed=args.seed, start=args.start, timezone=args.timezone
            )
            if args.out.suffix.lower() != ".csv":
                raise ValueError("Demo output must have a .csv extension")
            args.out.parent.mkdir(parents=True, exist_ok=True)
            frame.to_csv(args.out, float_format="%.10f")
            print(f"Wrote {len(frame):,} fictional minute bars to {args.out} (seed {args.seed})")
            return 0
        config = _read_config(args.config)
        for key in ("theme", "title", "width", "height", "dpi", "timezone"):
            value = getattr(args, key)
            if value is not None:
                config[key] = value
        zone = config.get("timezone", "UTC")
        source = load_csv(args.input, timezone=zone)
        gaps = detect_gaps(source, weekends_closed=args.calendar == "weekdays")
        if gaps:
            count = sum(gap.missing_bars for gap in gaps)
            message = (
                f"{count:,} missing minutes in {len(gaps)} gap windows; no bars will be filled"
            )
            if args.strict_gaps:
                raise ValueError(message)
            print(f"chartforge: warning: {message}", file=sys.stderr)
            for gap in gaps[:3]:
                print(f"  {gap.start.isoformat()} through {gap.end.isoformat()}", file=sys.stderr)
        bars = aggregate_bars(source, args.tf, timezone=zone)
        config["timeframe"] = args.tf
        config.setdefault("title", "Local market / Price study")
        config.setdefault("subtitle", "Local CSV · observed bars · empty time compressed")
        render_chart(bars, args.out, config)
        print(f"Rendered {len(bars):,} {args.tf} bars to {args.out}")
        return 0
    except (ValueError, OSError, TypeError, OverflowError) as exc:
        print(f"chartforge: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
