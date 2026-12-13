"""Standalone GIF converter for the interactive map figures (plan.txt Section 5.1).

Renders each frame of a Plotly map figure to a PNG (via kaleido + a Chrome
binary) and assembles them into an animated, looping GIF.

Usage:
    python make_gif.py --data <csv> --builder rolling|discrete \
        [--category Composite] [--out <name>] [--width 1200] [--height 700] \
        [--duration 400]

Examples:
    # Rolling-window map slider (Strategy 2)
    python make_gif.py --data data/output/aggregated_sentiment_rolling.csv \
        --builder rolling --category Composite --out map_composite_slider_rolling

    # Discrete date-slider map (old map)
    python make_gif.py --data data/output/aggregated_sentiment.csv \
        --builder discrete --category Composite --out map_composite_slider

Dependencies (install once in the venv):
    pip install kaleido pillow imageio playwright
    python -m playwright install chromium

Kaleido needs a Chrome/Chromium binary. If it is not on PATH, point kaleido at
one via the BROWSER_PATH environment variable, e.g.:
    BROWSER_PATH=/path/to/chrome python make_gif.py ...
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from PIL import Image

import config
from viz_map import build_date_slider_figure, build_rolling_slider_figure


def _build_figure(builder: str, df: pd.DataFrame, category: str) -> go.Figure:
    """Build the requested map figure from the aggregated data."""
    if builder == "rolling":
        return build_rolling_slider_figure(
            df, category=category, window_days=config.rolling_window_days
        )
    if builder == "discrete":
        return build_date_slider_figure(df, category=category)
    raise ValueError(f"unknown builder: {builder!r} (expected 'rolling' or 'discrete')")


def make_gif(
    df: pd.DataFrame,
    builder: str,
    category: str,
    out: Path,
    width: int = 1200,
    height: int = 700,
    duration: int = 400,
) -> Path:
    """Render every frame of the map figure and save it as a looping GIF.

    Args:
        df: Aggregated table (rolling or discrete) with a ``date`` column.
        builder: "rolling" or "discrete" (which map figure to build).
        category: ESG category to display.
        out: Destination path for the GIF.
        width, height: Output image size in pixels.
        duration: Milliseconds per frame.

    Returns:
        The path the GIF was written to.
    """
    fig = _build_figure(builder, df, category)
    base_layout = fig.layout
    frames = list(fig.frames)
    if not frames:
        raise ValueError("figure has no frames; nothing to animate")

    print(f"rendering {len(frames)} frames ({builder}, {category}) ...", flush=True)
    images: list[Image.Image] = []
    for i, fr in enumerate(frames):
        single = go.Figure(data=fr.data, layout=base_layout)
        if fr.layout and fr.layout.title:
            single.layout.title.text = fr.layout.title.text
        single.write_image("/tmp/_gif_frame.png", width=width, height=height)
        images.append(Image.open("/tmp/_gif_frame.png").convert("RGB"))
        if (i + 1) % 25 == 0:
            print(f"  {i + 1}/{len(frames)}", flush=True)

    out.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(
        out, save_all=True, append_images=images[1:], duration=duration, loop=0
    )
    print(f"saved GIF: {out} ({out.stat().st_size} bytes, {len(images)} frames)", flush=True)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert a map figure to an animated GIF.")
    parser.add_argument("--data", required=True, help="Path to the aggregated CSV.")
    parser.add_argument("--builder", required=True, choices=["rolling", "discrete"])
    parser.add_argument("--category", default="Composite")
    parser.add_argument("--out", default=None, help="Output filename (without .gif).")
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=700)
    parser.add_argument("--duration", type=int, default=400)
    args = parser.parse_args()

    df = pd.read_csv(args.data)
    df["date"] = pd.to_datetime(df["date"])

    if args.out:
        out = config.output_data_dir / f"{args.out}.gif"
    else:
        stem = Path(args.data).stem
        out = config.output_data_dir / f"{stem}_{args.builder}.gif"

    make_gif(
        df,
        builder=args.builder,
        category=args.category,
        out=out,
        width=args.width,
        height=args.height,
        duration=args.duration,
    )


if __name__ == "__main__":
    main()
