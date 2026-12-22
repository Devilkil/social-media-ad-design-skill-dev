#!/usr/bin/env python3
"""One picture in which an ad can be judged: the whole, as small as a phone shows it, squinted at, and its delicate places at full size.

  py close_look.py exports/x-1080x1350.png [...]      -> exports/x-1080x1350-close.png, next to each

check.py design makes it for every ad. Whoever sees only the whole ad misses a bad letter, a halo or a floating shadow; whoever
opens crops one by one pays for seven pictures. The crops are chosen from the layout map: where the largest line starts, the
sign-off, the smallest words, the foot of each cut-out, and the parts of the picture with the most detail (hands, faces, joins).
Under them stand the measures an eye can't take: which edges nearly line up, the margins, the sizes.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, expand, read_layout  # noqa: E402

W, H, GAP, LEFT = 460, 305, 20, 560  # a crop, the space between, the column with the whole ad. The sheet stays under 1568 px: larger pictures are shrunk before a model sees them


def font(size: int):
    for name in ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def ink(e: dict) -> dict:
    return (e.get("measured") or {}).get("ink") or e["box"]


def lines_of(layout: dict | None) -> list[dict]:
    return [e for e in (layout or {}).get("elements", []) if e["kind"] == "text" and not e.get("parent") and not e.get("inside") and not e.get("art")
            and (e.get("measured") or {}).get("visible", True)]


def window(cx: float, cy: float, size) -> tuple[int, int, int, int]:
    x, y = (int(min(max(0, c - n / 2), max(0, s - n))) for c, n, s in ((cx, W, size[0]), (cy, H, size[1])))
    return x, y, min(W, size[0]), min(H, size[1])


def shared(a, b) -> float:
    w, h = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]), min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h) / (a[2] * a[3])


def places(im: Image.Image, layout: dict | None, n: int = 6) -> list[tuple[str, tuple]]:
    """The windows worth seeing at full size, the most telling first."""
    text, out = lines_of(layout), []

    def add(name, cx, cy, most=.45):
        w = window(cx, cy, im.size)
        if len(out) < n and not any(shared(w, o) > most for _, o in out):
            out.append((name, w))

    if text:
        big = max(text, key=lambda e: e["font_size"])
        b = ink(big)
        add(f"largest line, {big['font_size']:.0f} px", b["x"] - 24 + W / 2, b["y"] - 24 + H / 2 if b["h"] > H else b["y"] + b["h"] / 2)
        for e in [e for e in text if e.get("role") == "logo"][:1]:
            b = ink(e)
            add("sender", b["x"] + b["w"] / 2, b["y"] + b["h"] / 2)
        small = min(text, key=lambda e: e["font_size"])
        b = ink(small)
        add(f"smallest words, {small['font_size']:.0f} px", b["x"] + min(b["w"], W) / 2, b["y"] + b["h"] / 2)
    for e in (layout or {}).get("images", []):  # a cut-out stands on something: that is where a montage shows
        b = e["box"]
        foot = b["y"] + b["h"]
        if b["w"] * b["h"] < .7 * im.width * im.height and b["w"] > 60 and 0 < foot < im.height - 4:
            add("foot of the cut-out", b["x"] + b["w"] / 2, foot - H * .22)
    small = im.convert("L").resize((im.width // 4, im.height // 4), Image.BOX)
    gy, gx = np.gradient(np.asarray(small, float))
    d = np.minimum(np.hypot(gx, gy), 40)
    for e in text:
        b = ink(e)
        d[max(0, int(b["y"] / 4) - 2):int((b["y"] + b["h"]) / 4) + 2, max(0, int(b["x"] / 4) - 2):int((b["x"] + b["w"]) / 4) + 2] = 0
    w, h = min(W // 4, small.width), min(H // 4, small.height)
    while len(out) < n:
        c = np.pad(d, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        s = c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]
        y, x = np.unravel_index(np.argmax(s), s.shape)
        if s[y, x] < .8 * w * h:  # an even ground: nothing to inspect
            break
        add("detail", (x + w / 2) * 4, (y + h / 2) * 4, .3)
        d[y:y + h, x:x + w] = 0
    for e in sorted(text, key=lambda e: -e["font_size"]):  # an ad made of letters: more of them
        b = ink(e)
        add(f"{e['font_size']:.0f} px", b["x"] + b["w"] / 2, b["y"] + b["h"] / 2, .3)
        add(f"end of the {e['font_size']:.0f} px line", b["x"] + b["w"] + 24 - W / 2, b["y"] + b["h"] / 2, .3)
    return out


def measures(im: Image.Image, layout: dict | None) -> list[str]:
    """What an eye can't tell: two pixels off, a margin that isn't the other one."""
    text = lines_of(layout)
    if not text:
        return ["No layout map: sizes and edges weren't measured."]
    s = layout["canvas"]["w"] / im.width
    name = lambda e: e.get("role") or f"\"{e['text'][:14]}\""  # noqa: E731
    out, edges = [], sorted((round(ink(e)["x"]), name(e)) for e in text)
    near = [f"{a[1]} at {a[0]} and {b[1]} at {b[0]}" for i, a in enumerate(edges) for b in edges[i + 1:] if 6 * s <= b[0] - a[0] <= 16 * s and a[1] != b[1]]
    out.append("Left edges that nearly line up: " + ("; ".join(near[:3]) if near else "none") + ".")
    x0, y0 = min(ink(e)["x"] for e in text), min(ink(e)["y"] for e in text)
    x1, y1 = max(ink(e)["x"] + ink(e)["w"] for e in text), max(ink(e)["y"] + ink(e)["h"] for e in text)
    out[0] += f" Words keep {x0 / s:.0f} px from the left, {im.width - x1 / s:.0f} right, {y0 / s:.0f} top, {im.height - y1 / s:.0f} bottom."
    rows = sorted(text, key=lambda e: ink(e)["y"])
    gaps = [round(ink(b)["y"] - ink(a)["y"] - ink(a)["h"]) for a, b in zip(rows, rows[1:])]
    low = min((e for e in text if (e.get("measured") or {}).get("contrast")), key=lambda e: e["measured"]["contrast"], default=None)
    out.append("Sizes " + " / ".join(f"{v:.0f}" for v in sorted({round(e['font_size']) for e in text}, reverse=True)) + " px. Between the lines, top to bottom: "
               + (" / ".join(str(g) for g in gaps if g >= 0) or "one block") + " px."
               + (f" Weakest contrast {low['measured']['contrast']:.1f} ({name(low)})." if low else ""))
    return out


def close_look(png: Path, out: Path | None = None) -> Path:
    im = Image.open(png).convert("RGB")
    lay = png.with_suffix(".layout.json")
    layout = read_layout(lay) if lay.exists() else None
    if layout and abs(layout["canvas"]["w"] - im.width) > 1:  # exported at another scale: sizes in the map are those of the design
        im = im.resize((round(layout["canvas"]["w"]), round(layout["canvas"]["h"])), Image.LANCZOS)
    k = min(LEFT / im.width, 700 / im.height)
    whole = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    small = im.resize((200, round(200 * im.height / im.width)), Image.LANCZOS)
    squint = im.convert("L").resize((200, small.height), Image.LANCZOS).filter(ImageFilter.GaussianBlur(4)).convert("RGB")
    crops = places(im, layout)
    f, bar = font(17), 24
    rows = max(1, -(-len(crops) // 2))
    tall = max(whole.height + bar + GAP + small.height + bar, rows * (H + bar + GAP) - GAP)
    said = measures(im, layout)
    sheet = Image.new("RGB", (GAP * 4 + LEFT + 2 * W if crops else GAP * 2 + LEFT, GAP * 2 + tall + 26 * len(said) + 8), "#7d7d7d")
    pen = ImageDraw.Draw(sheet)

    def put(pic, x, y, name):
        sheet.paste(pic, (x, y))
        pen.text((x, y + pic.height + 3), name, fill="white", font=f)

    put(whole, GAP + (LEFT - whole.width) // 2, GAP, "the whole")
    y = GAP + whole.height + bar + GAP
    put(small, GAP + 60, y, "as small as on a phone")
    put(squint, GAP + 60 + 200 + 40, y, "squinted at")
    for i, (name, (x, y, w, h)) in enumerate(crops):
        put(im.crop((x, y, x + w, y + h)), GAP * 2 + LEFT + (i % 2) * (W + GAP), GAP + (i // 2) * (H + bar + GAP), f"{'ABCDEF'[i]}  {name}, full size, at {x},{y}")
    for i, line in enumerate(said):
        pen.text((GAP, GAP + tall + 12 + 26 * i), line, fill="white", font=f)
    out = out or png.with_name(png.stem + "-close.png")
    sheet.save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("png", nargs="+")
    for p in expand(ap.parse_args().png):
        print(close_look(Path(p)).as_posix())


if __name__ == "__main__":
    cli(main)
