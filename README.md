# ESG Media Sentiment Analysis Pipeline (GDELT)

Analyzes GDELT Global Knowledge Graph (GKG) data to measure ESG (Environmental,
Social, Governance) sentiment in media coverage, attributed by country and
tracked over time. The pipeline is orchestrated from `main.ipynb`; each stage
is a standalone module:

| Stage | Module | Purpose |
| :--- | :--- | :--- |
| Download | `download_raw.py` | Fetch GDELT GKG batches from the official server |
| Fetch | `fetch_raw.py` | Load raw `.gkg.csv` files, filter by date range |
| Preprocess | `preprocess.py` | NA handling, dedup, column retention |
| ESG classify | `esg_classify.py` | Multi-label E/S/G tagging |
| Tone | `tone.py` | Extract tone / sentiment from `V2Tone` |
| Geo attribute | `geo_attr.py` | Attribute media source & location to countries |
| Aggregate | `aggregate.py` | Aggregate metrics by date x country x ESG category |
| Visualize | `viz_map.py` | Interactive choropleth maps with time slider |
| GIF export | `make_gif.py` | Render map frames to an animated looping GIF |

---

## Pipeline Configuration

All parameters are centralized in `config.py` and can be overridden per run in
the notebook's parameters cell (cell 2 of `main.ipynb`):

| Parameter | Default | Notes |
| :--- | :--- | :--- |
| `date_range` | `(None, None)` | Inclusive bounds in GDELT timestamp (`YYYYMMDDHHMMSS`) or ISO format; `None` disables a bound |
| `continents` | `["ALL"]` | Target continents, e.g. `["Europe"]`; `["ALL"]` keeps everything |
| `countries` | `["ALL"]` | Target ISO codes / names for source media; `["ALL"]` keeps everything |
| `esg_categories` | `["Environmental", "Social", "Governance"]` | ESG pillars to track |
| `aggregation_freq` | `"1W"` | Time window: `"1D"` / `"1W"` / `"1M"`. Weekly is the default: more articles per country bucket, so the sentiment signal is less noisy than daily |
| `rolling_window_days` | `60` | Trailing window size (days) for the rolling aggregation (Strategy 2). Each evaluation step aggregates articles in `[t - window, t]` |
| `rolling_step_freq` | `"1W"` | Evaluation step frequency for the rolling aggregation (e.g. `"1W"` = evaluate once per week) |
| `MIN_ARTICLES` | `3` | Minimum articles per (date, country) bucket for the map to color it; smaller buckets are hidden as too noisy |

### Behavior notes

- **Missing GDELT days**: `fetch_raw.py` returns the list of days in the
  requested range with no raw file (`missing_days`), and `download_raw.py`
  warns and skips batches that 404 instead of aborting.
- **Min-articles mask**: `aggregate.py` keeps all buckets in the CSV, but
  `viz_map.py` hides buckets with fewer than `MIN_ARTICLES` articles
  (`n_articles < MIN_ARTICLES`), so a lone article's tone doesn't read as a
  signal on the map. Set `min_articles=0` to disable.
- **Continent clipping**: the choropleth auto-zooms to the continents implied
  by the filtered countries (via `COUNTRY_TO_CONTINENT`), falling back to the
  full world when no continent can be inferred.
- **Composite bucket**: aggregation always includes a `Composite` category
  (all rows, ESG-tagged or not) alongside E/S/G.
- **Rolling aggregation**: `aggregate_rolling` (Strategy 2) aggregates each
  evaluation step over the trailing `rolling_window_days` window and saves to
  `data/output/aggregated_sentiment_rolling.csv`, kept separate from the
  discrete `aggregated_sentiment.csv` so the two can be compared directly.
- **Rolling map slider**: `build_rolling_slider_figure` renders the rolling
  data as a choropleth with a date slider. Each frame's title shows the full
  evaluation window span (e.g. `Window: 2025-01-01 to 2025-03-01 (Past 60
  Days)`), and the hover tooltip is two-tier: rolling aggregate metrics
  (tone_mean, window volume N) plus the window span. Saved to
  `data/output/map_composite_slider_rolling.html`.
- **Dual-layer line plots**: `build_dual_layer_line_figure` renders a solid
  bold rolling-window trend curve per country with a semi-transparent discrete
  scatter "ghost" layer and an optional coverage ribbon (mean ± 1 SE). A
  dropdown toggles between rolling, discrete, and both. Saved to
  `data/output/line_dual_layer.html`.

---

## GIF Export

`make_gif.py` renders every frame of a map figure to a PNG and assembles them
into an animated, looping GIF. It supports both the rolling-window map slider
and the discrete date-slider map:

```bash
cd main

# Rolling-window map slider (Strategy 2)
BROWSER_PATH=/path/to/chrome .venv/bin/python make_gif.py \
    --data data/output/aggregated_sentiment_rolling.csv \
    --builder rolling --category Composite --out map_composite_slider_rolling

# Discrete date-slider map (old map)
BROWSER_PATH=/path/to/chrome .venv/bin/python make_gif.py \
    --data data/output/aggregated_sentiment.csv \
    --builder discrete --category Composite --out map_composite_slider
```

Options: `--width`/`--height` (pixels, default 1200×700), `--duration`
(ms/frame, default 400). Output is written to `data/output/<name>.gif`.

### Dependencies

GIF export needs a Chrome/Chromium binary for static rendering (kaleido) plus
the image libraries. Install once in the venv:

```bash
cd main
.venv/bin/python -m pip install kaleido pillow imageio playwright
.venv/bin/python -m playwright install chromium
```

If Chrome is not on `PATH`, point kaleido at a binary via the `BROWSER_PATH`
environment variable (as in the examples above).

---

## Virtual Environment Setup

The project uses a Python 3.13 virtual environment at `main/.venv`. Two files
make it reproducible on any machine:

- `requirements.txt` — all dependencies pinned to exact versions
- `setup_venv.sh` — creates the venv and installs the dependencies

### Quick start (recommended)

```bash
cd main
./setup_venv.sh
```

This creates `.venv` (if missing) and installs everything from
`requirements.txt`. It uses `uv` when available (much faster) and falls back
to `python3 -m venv` + `pip` otherwise.

### Recreating from scratch

If `.venv` is broken or you want a clean environment:

```bash
cd main
./setup_venv.sh --force
```

`--force` deletes the existing `.venv` and recreates it.

### Manual setup

If you prefer to do it by hand:

```bash
cd main

# Option A: uv (fast)
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# Option B: pip
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

### Requirements

- **Python 3.13** (the venv is pinned to it; `uv` will fetch it automatically
  if not installed)
- **uv** (optional but recommended) or **pip**
- Internet access on first install (packages are fetched from PyPI)

### Running the notebook

```bash
cd main
.venv/bin/jupyter notebook main.ipynb
```

Or open `main.ipynb` in VS Code and select the `.venv` kernel
(`main/.venv/bin/python`).

> **Important**: after pulling updated code, restart the kernel
> (Kernel → Restart & Run All) so the modules are re-imported. A stale kernel
> keeps old module versions in memory and causes confusing errors.

### Troubleshooting

| Problem | Fix |
| :--- | :--- |
| `uv: command not found` | Install uv (`curl -LsSf https://astral.sh/uv/install.sh \| sh`) or rely on the pip fallback |
| `Python 3.13 not found` | Install Python 3.13, or let uv download it (`uv python install 3.13`) |
| Old code still running | Kernel → Restart & Run All |
| Missing packages after setup | Re-run `./setup_venv.sh` (it re-installs from `requirements.txt`) |

---

## Data Layout

```
main/
├── data/
│   ├── raw/        # downloaded GDELT .gkg.csv batches
│   ├── processed/  # cleaned intermediate data
│   └── output/     # aggregated metrics + interactive map HTML + GIFs
├── *.py            # pipeline modules
├── main.ipynb      # orchestrator notebook
├── requirements.txt
└── setup_venv.sh
```

---

## AI Disclaimer

This project was developed with AI assistance through the Mistral Vibe
terminal interface:

- **DeepSeek V4 Flash 0731** — coding the main program
- **Gemini 3.7 Flash** — planning the code framework
