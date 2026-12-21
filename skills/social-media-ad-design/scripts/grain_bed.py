#!/usr/bin/env python3
"""Draw a bed of crumbs (soil, coffee, spice, gravel, salt) as a transparent PNG, to set under or in front of an object.

  py grain_bed.py designs/soil-back.png --width 1080 --height 560 --seed 3
  py grain_bed.py designs/soil-front.png --width 1080 --height 470 --seed 8 --rough 11
  py grain_bed.py designs/salt.png --tones "#f4f2ee,#dfe3e6,#ffffff" --under "#b9bec2" --size .7

Thousands of shaded grains are painted from the back edge to the front, small to large, lit from the upper left.
To bury something: place it over the "back" file, then lay a second file with another seed ("front") about 100 px
lower, over its foot. Put a soft dark ellipse at the foot and darken the bed where small type sits.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli  # noqa: E402

SOIL = "#603a26,#4e2e1f,#70462e,#3e251a,#583422"


def rgb(h):
    h = h.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h): raise SystemExit(f"not a 6-digit hex colour: {h}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def grain(r, rng, tone):
    n = int(r * 2.6) + 4
    yy, xx = np.mgrid[-1.3:1.3:n * 1j, -1.3:1.3:n * 1j]
    a = np.arctan2(yy, xx)
    k = 1 + sum(rng.uniform(.3, 1) * amp * np.sin(f * a + rng.uniform(0, 6.3)) for f, amp in ((2, .17), (3, .1), (5, .035), (9, .015)))
    d = np.hypot(xx, yy * rng.uniform(1, 1.35)) / k
    light = np.clip(-.45 * xx - .75 * yy + .55 * np.sqrt(np.clip(1 - d ** 2, 0, 1)), 0, 1.3)
    col = np.array(tone)[None, None] * (.32 + 1.05 * light[..., None] + rng.normal(0, .05, (n, n))[..., None])
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), np.clip((1 - d) * r * .9, 0, 1) * 255]).astype("uint8"))


def bed(width, height, tones, under, seed=1, rough=16, size=1.0):
    S, rng = 2, np.random.default_rng(seed)
    w, h = width * S, height * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    xs = np.linspace(0, 6.3 * width / 1080, w)
    edge = 30 * S + sum(rng.uniform(.5, 1) * a * rough * S * np.sin(f * xs + rng.uniform(0, 6)) for f, a in ((1, .7), (2.7, .5), (7, .25), (17, .14)))
    edge = np.maximum(edge, 8 * S)
    jit = np.convolve(rng.normal(0, 1, w + 40), np.ones(41) / 41, "valid") * 22 * S
    at = lambda x: min(x, w - 1)  # noqa: E731
    ImageDraw.Draw(im).polygon([(0, h), *[(x, float(edge[at(x)] + 9 * S + jit[at(x)])) for x in (*range(0, w, 3), w)], (w, h)], fill=(*under, 255))
    n = int(w * h / 290 / size ** 2)
    for t in np.sort(np.concatenate([rng.uniform(0, 1, n), rng.uniform(0, .16, n // 3)])):  # more crumbs along the back edge
        x = int(rng.uniform(-30, w))
        y = edge[min(max(x, 0), w - 1)] + t * (h - edge.min())
        r = (rng.gamma(1.5, 2.7) + (rng.random() < .012) * rng.uniform(10, 20)) * S * size * (.5 + t) + 2
        g = grain(min(r, 34 * S), rng, tones[rng.integers(len(tones))])
        im.alpha_composite(g, (max(0, min(w - 1, x - g.width // 2 + 15)), int(max(0, min(h - 1, y - g.height // 2)))))
    return im.resize((width, height), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out"); ap.add_argument("--width", type=int, default=1080); ap.add_argument("--height", type=int, default=520)
    ap.add_argument("--tones", default=SOIL, help="comma-separated hex colours"); ap.add_argument("--under", default="#1e110b", help="colour between the grains")
    ap.add_argument("--seed", type=int, default=1); ap.add_argument("--rough", type=float, default=16, help="how uneven the top edge is, px")
    ap.add_argument("--size", type=float, default=1.0, help="grain size, 1 = garden soil")
    a = ap.parse_args()
    if a.width < 50 or a.height < 60 or a.size < .3: raise SystemExit("width 50+, height 60+, size .3+ please")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    bed(a.width, a.height, [rgb(t) for t in a.tones.split(",")], rgb(a.under), a.seed, a.rough, a.size).save(a.out)
    print(a.out)


if __name__ == "__main__":
    cli(main)
