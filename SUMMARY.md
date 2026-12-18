# Build log

This project was written independently from a new, empty directory. Inputs are
local files or explicitly fictional generated data. No external market data was
requested. Each milestone must pass before the next begins.

Environment: macOS, Python 3.14.8, pandas 3.1.2, Matplotlib 3.11.2,
pytest 9.2.0, Ruff 0.17.8. Runtime requirements are Python 3.11+ with pandas
and Matplotlib. pytest is the optional development dependency; Ruff is a
separately installed development tool.

## M1: Data and aggregation

Completed: **2026-12-17 18:18 UTC**. Verification time: pytest **0.17 s**.

- Added strict CSV schema and OHLCV validation; input is never silently sorted,
  deduplicated or repaired. Naive timestamps use an explicit IANA timezone;
  ambiguous/nonexistent local times and mixed naive/aware inputs are rejected.
- Added a seeded random-walk generator with changing drift, wicks, variable
  volume, weekday sessions and opening price jumps after weekend closures.
- Added 1m, 5m, 15m, 1h, 4h and daily aggregation with correct OHLCV, local
  midnight alignment, optional timezone conversion and omission of empty bins.
- Added missing-minute detection with an explicit weekend policy. DST transitions
  are checked in absolute time, including a 23-hour local day.
- `pytest -q`: **40 passed**, no warnings. `ruff check .`: **passed**.
- `pip install -e . --no-build-isolation`: **passed** in the project virtual
  environment after the owner installed dependencies. Package fetching from the
  agent environment was unavailable; no project implementation was reused.
- Generated `gallery/m1_data_preview.png`. This is a close-price data preview;
  the candlestick renderer belongs to M2.

Known limits: the demo calendar is weekdays, not a holiday/exchange calendar.
Missing data outside the observed range cannot be inferred. Partial aggregation
buckets are retained and are not represented as complete source coverage.
Rendering determinism will be verified within the same dependency/font environment.

M1 gate: **passed**. M2 may begin.

## M2: Base rendering

Completed: **2026-12-17 18:20 UTC**. Verification time: pytest **1.64 s**.

- Added headless candlesticks and a shared volume panel, dark/light palettes,
  right-hand price scales, last-price marker, OHLC header and timezone caption.
- The x axis uses observed bar positions, so weekends and missing records do not
  create blank spans. Date/time labels still show actual timestamps.
- Collections render candle bodies, wicks and volume efficiently. Dojis retain
  their actual price rather than acquiring artificial price height.
- PNG exports preserve requested pixel dimensions. SVG removes creation dates
  and uses a fixed hash salt for deterministic element identities.
- `pytest -q`: **58 passed**, no warnings. `ruff check .`: **passed**.
- Identical PNG/SVG hashes verified for both themes. One-candle, flat-price,
  zero-volume and 10,000-candle exports passed.
- Generated `gallery/m2_dark.png` and `gallery/m2_light.png`; visually inspected
  the dark chart for spacing, legibility, candle density and panel alignment.

Known limits: compressed spacing does not visualize elapsed closure duration.
Byte determinism applies within the same dependency/font environment, not across
arbitrary library versions or operating systems. Overlays and session context
are intentionally deferred to M3.

M2 gate: **passed**. M3 may begin.

## M3: Overlays and sessions

Completed: **2026-12-17 18:24 UTC**. Verification time: pytest **2.42 s**.

- Added labelled price levels, time-bounded rectangular zones, EMA/SMA and
  timestamp-bound point annotations, configured through plain dictionaries.
- Config validation rejects unknown fields, invalid prices/colors, reversed
  zones, missing indicator parameters and ambiguous annotation timestamps.
- Added timezone-aware recurring sessions, weekday filters, overnight windows,
  24-hour windows, shared price/volume shading and opening/closing boundaries.
- Session weekday belongs to the opening date. Membership uses the displayed
  bar's opening timestamp. DST-ambiguous/nonexistent boundary times fail clearly.
- `pytest -q`: **92 passed**, no warnings. `ruff check .`: **passed**.
- Verified numerical SMA/EMA examples, overnight and DST session coordinates,
  overlay artists/extents and deterministic combined SVG output.
- Generated and visually inspected `gallery/m3_overlays.png`: session labels,
  level price, zone, average legend and volume context are legible. Suppressed
  price-axis ticks that would collide with the last-price badge.

Known limits: sessions are recurring clock rules, not holiday-aware calendars.
Bars that straddle a boundary are assigned by opening time; they are not split.
EMA uses adjust=False and starts producing visible values after a full period;
averages use observed bars and do not fill missing time slots. Point annotations
must match a displayed bar. A dense set of user labels can still overlap.

M3 gate: **passed**. M4 may begin.

## M4: CLI, gallery and documentation

Completed: **2026-12-17 18:31 UTC**. Work window after M3: approximately **7 minutes**.
Verification time: main environment pytest **5.87 s**; fresh environment **11.66 s**.

- Added the installed `chartforge` command and `python -m chartforge`, with
  `demo` and `render` subcommands, all requested intervals, PNG/SVG output,
  dimensions, timezone, themes, JSON configuration and explicit CLI overrides.
- Added gap warnings, an optional strict gap gate and an explicit weekday or
  continuous coverage policy. CLI failures return code 2 with readable errors.
- Added eight distinct gallery plates covering 1m through daily candles, both
  themes, overlays, daytime/overnight sessions and a compressed weekend. Added
  a vector example and a manifest recording seeds, settings and PNG hashes.
- Refined the fictional generator's long-horizon drift and daily volume variation
  so daily examples do not have a forced, steep compound growth curve. Milestone
  preview images remain the historical previews produced at their own gates.
- Wrote the English README, executable examples, configuration reference,
  installation/quickstart instructions, gallery and design decisions. MIT license
  names Piotr Grzechnik as author. All README file/image links resolve.
- `pytest -q`: **106 passed**. `ruff check .`: **passed**.
  `ruff format --check .`: **21 files already formatted**.
- **Fresh macOS virtual environment:** installed pytest/Ruff, then ran
  `pip install -e .` with normal build isolation, then ran all 106 tests with
  pytest's source-path override disabled. All passed. Build dependencies and
  runtime dependencies were installed from original pip-cached wheels through
  a local wheel directory because the agent could not reach the package index.
  This did not rely on packages installed in the working project environment.
- Rechecked byte-identical PNG/SVG exports from independent Python processes.
  Verified all eight manifest hashes and exact 1600 × 960 PNG dimensions.
  Reviewed the gallery visually and inspected the revised daily plate separately.
- Parsed all Python files using Python 3.11 syntax rules. Execution was tested on
  macOS with Python 3.14.8; a Python 3.11 runtime was not available for execution.
- Scanned publication files for prior-project names, provider names, private-key
  and token patterns, passwords, machine paths and IPv4 addresses: **no matches**.
  Dependencies, caches and the virtual environment are excluded from Git.

Known limits are documented in the README: synthetic weekday calendar only,
positive-price input, no automatic repair of gaps, bar-open session membership,
potentially overlapping user annotations and environment-scoped hash determinism.

M4 gate: **passed**. All four milestones are complete. The repository and its
English commit history are local; no remote account or destination was supplied,
so publication to GitHub has not been performed.

## Release preparation, 2026-12-18

- Added GitHub Actions CI for Python 3.11 and 3.12 on Ubuntu, with editable
  installation, pytest and Ruff. Added Ruff to the development extra.
- Added the CI badge, project rationale, author link placeholder and release
  changelog. Standardized ignore rules for local environments and archives.
- Re-ran the exact CI install/test/lint commands locally: editable install
  passed, **106 tests passed** in 9.91 seconds, Ruff passed.
- Local runtime: macOS, Python 3.14.8, pytest 9.2.0, Ruff 0.17.8. Installation
  used the existing environment and cached build wheel with networking disabled.
  Python 3.11/3.12 and hosted CI runs remain to be verified on GitHub.
- CI YAML parsed successfully with Ruby Psych; triggers, permissions, matrix
  and run commands were checked. No application, example or test logic changed.
- Publication scan: zero matches for excluded project references, private
  absolute paths, common credential formats, private keys or credentials in URLs.
  Scope: 30 UTF-8 files among 42 tracked/new deliverables, excluding ignored
  dependencies, caches and Git metadata. This is a scoped scan, not a guarantee
  that every possible secret format can be recognized.
- Replace `piotr-grzechnik-dev` and `https://github.com/piotr-grzechnik-dev` before publishing. No repository
  was pushed and no hosted CI result is claimed.

Recorded at: 2026-12-18T05:49:35+00:00.
