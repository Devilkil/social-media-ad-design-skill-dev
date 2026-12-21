#!/usr/bin/env python3
"""Contact sheet: tile rendered directions side by side for comparison and review.

Use it to present 6–10 concept directions, or one design across formats, on a
single board — and to look at everything at phone scale at once.

Examples:
  py contact_sheet.py exports/*-1080x1350.png --out concepts/directions.png --cols 4
  py contact_sheet.py exports/d3-*.png --out concepts/d3-formats.png --height 900 --labels
"""
from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, expand, is_thumb  # noqa: E402


def font(size):
    for name in ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "Helvetica.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", type=int, default=0, help="default: all in one row up to 5")
    ap.add_argument("--height", type=int, default=600, help="tile height in px")
    ap.add_argument("--gap", type=int, default=32)
    ap.add_argument("--labels", action="store_true", help="file name under each tile")
    ap.add_argument("--bg", default="#e9e7e2")
    a = ap.parse_args()
    files = [f for f in expand(a.images) if not is_thumb(f)]
    if not files:
        sys.exit("no images")
    tiles = []
    for f in files:
        im = Image.open(f).convert("RGB")
        w = round(im.width * a.height / im.height)
        tiles.append((Path(f).stem, im.resize((w, a.height), Image.LANCZOS)))
    cols = a.cols or min(5, len(tiles))
    rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
    lab = 40 if a.labels else 0
    W = max(sum(t.width for _, t in r) + a.gap * (len(r) + 1) for r in rows)
    H = len(rows) * (a.height + lab) + a.gap * (len(rows) + 1)
    sheet = Image.new("RGB", (W, H), a.bg)
    d = ImageDraw.Draw(sheet)
    f = font(20)
    y = a.gap
    for r in rows:
        x = a.gap
        for name, t in r:
            sheet.paste(t, (x, y))
            if a.labels:
                d.text((x, y + a.height + 10), name, fill="#222", font=f)
            x += t.width + a.gap
        y += a.height + lab + a.gap
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out)
    print(a.out)


if __name__ == "__main__":
    cli(main)
