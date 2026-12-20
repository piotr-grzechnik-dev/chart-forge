# Chart Forge

[![CI](https://github.com/piotr-grzechnik-dev/chart-forge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/piotr-grzechnik-dev/chart-forge/actions/workflows/ci.yml)

**Raw candles in. Publication-ready charts out.**

A small Python library and command-line tool that turns local OHLCV files into
clear candlestick charts. It renders every candle directly with Matplotlib,
including volume, price levels, zones, moving averages and session context.
No charting service, account, API key or network data source is required.

Built by **Piotr Grzechnik**. Python 3.11+ · pandas + Matplotlib · MIT.

![Intraday chart with session backgrounds and moving averages](gallery/04_session_context.png)

## Why this exists

Local OHLCV data should be enough to create a clear, reproducible chart.
Chart Forge makes aggregation, gap handling and visual choices explicit, so a
chart can be inspected and regenerated without a charting service.

## Install

From the repository directory on macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
pytest -q
ruff check .
```

On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell instead.
The only direct runtime dependencies are **pandas** and **Matplotlib**. pytest
and Ruff are included in the `dev` extra. Their normal
transitive dependencies are installed by pip. Package installation may require
internet access; chart generation never downloads market data.

## Run with Docker

Build and run these commands from the repository root on a machine with Docker
and BuildKit. Building downloads Python and package dependencies. Rendering uses
only local data, and the examples explicitly disable the container's network.

```bash
docker build -t chart-forge .
mkdir -p out && docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD/out:/out" chart-forge render --demo --tf 4h --out /out/chart.png
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD/data.csv:/input/data.csv:ro" -v "$PWD/out:/out" chart-forge render /input/data.csv --tf 4h --out /out/custom.png
```

The third command expects an existing local `data.csv` in the documented format.
Open `out/chart.png` or `out/custom.png` on the host. Create `out` before mounting
it. On Linux, matching your non-root host UID/GID avoids bind-mount permission
errors; run these examples from an ordinary user account, not a root shell.
The image itself defaults to UID/GID 10001. Its Matplotlib cache lives in `/tmp`.

`render --demo` is a **container-entrypoint convenience**: it runs the existing
`demo` CLI with seed 13 and 7,200 minute bars in a temporary directory, then calls
the existing `render` CLI and removes the temporary CSV. The installed Python
CLI keeps its original commands. Other arguments pass through unchanged.

The CI `docker` job builds the image and runs its real entrypoint with networking
disabled, then checks the PNG signature and dimensions. Image execution has not
been verified in the local offline development environment; the first hosted
CI run after publication supplies that evidence. No image is published to a registry.

Learn from the files with the [Polish Docker walkthrough](docs/DOCKER_LEKCJA.md).

## Quickstart

Create a reproducible fictional dataset and render it:

```bash
chartforge demo --bars 7200 --seed 13 --out demo.csv
chartforge render demo.csv --tf 15m --theme dark --out chart.png
chartforge render demo.csv --tf 4h --theme light --levels examples/levels.json --out chart.svg
chartforge render demo.csv --tf 5m --config examples/study.json --out study.png
```

`python -m chartforge` is equivalent to the installed `chartforge` command.
Output directories are created automatically. Existing output files are replaced.
Use `--width 1920 --height 1080 --dpi 150` for exact PNG dimensions; SVG remains
resolution independent and uses the same physical figure dimensions.

### Your own CSV

Exactly these columns are required; timestamps identify **bar opens**:

```csv
timestamp,open,high,low,close,volume
2026-01-05T09:00:00Z,100.0,101.2,99.8,100.8,1400
2026-01-05T09:01:00Z,100.8,101.0,100.2,100.4,950
```

The CLI expects one-minute bars, in strictly increasing order without duplicates.
Missing minutes are allowed and reported. Prices must be finite and positive;
volume must be finite and non-negative. High/low must contain open and close.
Invalid data are rejected instead of silently repaired. UTF-8 with or without a
BOM is supported.

```bash
chartforge render data.csv --tf 4h --timezone Europe/Warsaw --out chart.png
chartforge render data.csv --tf 1h --strict-gaps --calendar continuous --out chart.png
```

Naive timestamps are localized using `--timezone` (UTC by default). Timestamps
with offsets are converted into that timezone. Do not mix the two forms in one
file. Ambiguous or nonexistent local times at daylight-saving transitions are
rejected; include explicit offsets to disambiguate a repeated hour.

`--calendar weekdays` treats Saturdays and Sundays as closed for gap detection.
`continuous` expects every minute. Neither option knows holidays or daily breaks.
Gap detection covers only the interval between the first and last supplied bars.
`--strict-gaps` turns a gap warning into an error before writing the chart.

## Configure a study

Use one JSON file, passed as `--config` or its alias `--levels`. The short form
is an array of level objects, as in [examples/levels.json](examples/levels.json).
The full form is an object, as in [examples/study.json](examples/study.json):

```json
{
  "title": "My local study",
  "theme": "dark",
  "timezone": "UTC",
  "levels": [{"price": 101.5, "label": "Reference", "style": "dashed"}],
  "zones": [{"low": 99.0, "high": 99.6, "label": "Demand", "color": "#37c9a5"}],
  "indicators": [{"type": "ema", "period": 20, "color": "#78a6f5"}],
  "sessions": [
    {"name": "New York", "start": "09:30", "end": "16:00",
     "timezone": "America/New_York", "days": [0, 1, 2, 3, 4], "alpha": 0.08}
  ]
}
```

Explicit CLI display options override JSON values. `--tf` controls aggregation;
the timezone in the CLI/JSON controls localization, aggregation and display.
Individual sessions can use different timezones. Unknown configuration fields
raise an error to catch spelling mistakes.

| Field | Meaning |
|---|---|
| `title`, `subtitle` | Header text, at most 120 characters each |
| `theme` | `dark` or `light` |
| `width`, `height`, `dpi` | PNG pixels and figure density; defaults 1600 × 960 at 150 DPI |
| `timezone` | IANA timezone; default UTC in the CLI, input index timezone in Python |
| `levels` | `price`; optional `label`, `color`, `style` (`solid`, `dashed`, `dotted`) |
| `zones` | `low`, `high`; optional `start`, `end`, `label`, `color`, `alpha` |
| `indicators` | `type` (`ema`, `sma`), `period`; optional `color` |
| `labels` | `timestamp`, `price`, `text`; optional `color` |
| `sessions` | `name`, `start`, `end`; optional `timezone`, `days`, `color`, `alpha` |

Zone endpoints are inclusive bar-open timestamps, with explicit offsets. Omitted
endpoints extend to the visible data edges. Point labels must match an actual
displayed bar-open timestamp. Levels and visible zones expand the price range.

Sessions use `HH:MM` local times and a left-closed, right-open window. `end <= start`
means overnight; equal times mean 24 hours. Weekdays are numbered Monday = 0
through Sunday = 6 and refer to the **opening date**. Default days are Monday
through Friday. A bar belongs to a session if its opening timestamp is inside
the window. Bars crossing a boundary are not split. Ambiguous/nonexistent session
boundaries at DST changes raise an error instead of choosing an offset silently.

## Python API

```python
from chartforge.aggregate import aggregate_bars, detect_gaps
from chartforge.data import generate_demo, load_csv
from chartforge.render import render_chart

minutes = generate_demo(7200, seed=13)
# Or: minutes = load_csv("data.csv", timezone="Europe/Warsaw")
gaps = detect_gaps(minutes, weekends_closed=True)
bars = aggregate_bars(minutes, "15m")
render_chart(
    bars,
    "chart.png",
    {
        "title": "Fictional market / 15-minute study",
        "subtitle": "Synthetic example, seed 13",
        "timeframe": "15m",
        "indicators": [{"type": "ema", "period": 20}],
    },
)
```

The renderer accepts validated bars at any interval; it does not aggregate them.
`build_chart(bars, config)` returns a Matplotlib `Figure` for further customization.
It uses an Agg canvas and does not create a GUI window or register global pyplot
figures. Use `figure.clear()` when finished with a retained figure.

## Gallery

Every plate uses fictional, seeded data. Labels describe graphical examples,
not trading recommendations. The generator produces varying drift, wicks, volume
and weekend opening gaps. Rebuild all eight plates and one SVG with:

```bash
python examples/generate_gallery.py
```

The generated [manifest](gallery/manifest.json) records seeds, source counts,
chart configuration and PNG SHA256 hashes. Milestone previews are also retained.

| 1-minute detail, dark | 5-minute averages, light |
|---|---|
| ![One-minute candles](gallery/01_minute_dark.png) | ![Five-minute averages](gallery/02_five_minute_light.png) |

| 15-minute structure | Intraday session context |
|---|---|
| ![Levels, a zone and an annotation](gallery/03_price_structure.png) | ![Session backgrounds](gallery/04_session_context.png) |

| Overnight sessions, light | Four-hour perspective, dark |
|---|---|
| ![Sessions crossing midnight](gallery/05_overnight.png) | ![Four-hour candles](gallery/06_four_hour.png) |

| Sixty daily candles, light | Compressed weekend, dark |
|---|---|
| ![Daily chart](gallery/07_daily.png) | ![Friday and Monday on adjacent observed bars](gallery/08_weekend.png) |

[Open the vector example](gallery/08_weekend.svg).

## Design decisions

- **Validate before drawing.** No inferred prices, sorting, duplicate removal or
  forward filling. Failures are explicit; the input stays unchanged.
- **One time model.** Source timestamps are minute-bar opens. Aggregation uses
  local-midnight anchoring and left-closed, left-labelled buckets. Intraday
  buckets measure elapsed time; daily buckets follow local dates and can span
  23 or 25 hours. Supported intervals: `1m`, `5m`, `15m`, `1h`, `4h`, `1D`.
- **Preserve incomplete evidence.** Partial buckets are retained as observed.
  Empty buckets disappear. A candle does not certify complete source coverage;
  use gap reporting and inspect the first/last bucket as appropriate.
- **Compress time deliberately.** Each observed bar occupies one x position.
  Weekends and missing intervals consume no empty space, while tick labels retain
  real timestamps. The chart alone is therefore not a data-completeness report.
- **Use collections, not a patch per candle.** Candle bodies, wicks and volume
  are batched into Matplotlib collections. The suite includes a 10,000-bar export.
  For readable publication, choose an interval with roughly 60 to 300 visible bars.
- **Keep indicator semantics visible.** SMA requires a full period. EMA uses
  `adjust=False`, seeded by the first value, and also requires a full period
  before displaying values. Periods count supplied bars, not wall-clock minutes.
- **Determinism has a boundary.** Fixed seeds, a bundled Matplotlib font, fixed
  SVG IDs and absent SVG creation timestamps support byte-identical repeated
  exports. Tests compare hashes and separate-process output. Different font or
  library versions can still change bytes; cross-platform hash equality is not
  promised.
- **One configuration surface.** Python dictionaries or one JSON file, plus
  explicit CLI overrides. No environment-driven chart settings, plugins, web
  framework or data-provider integration.

## Verification and limits

```bash
pytest -q
ruff check .
ruff format --check .
```

Tests cover known OHLCV aggregates, invalid CSV, duplicates, gaps, DST transitions,
overnight sessions, indicator values, annotation bounds, deterministic PNG/SVG,
CLI errors and tiny/large datasets. Actual milestones and measured results are
recorded in [SUMMARY.md](SUMMARY.md).

This is a renderer, not a data collector, exchange calendar, signal engine or
backtesting tool. Its synthetic calendar omits weekends but has no holidays.
Very dense annotations may overlap; choose labels suitable for the output size.
No cross-machine performance or byte-equivalence claim is made.

## License

[MIT](LICENSE), copyright © 2026 Piotr Grzechnik.

## About the author

**Piotr Grzechnik, AI Solutions Architect.**

[LinkedIn](https://github.com/piotr-grzechnik-dev)
