#!/usr/bin/env python3
"""Visual analysis: measurable composition facts for a reference or a design.

Gives the numbers; you still give the judgement. For each image:
  palette        6 dominant colours with share, hex, and a named temperature
  contrast       WCAG contrast between the two dominant colours; luminance spread
  colourfulness  Hasler-Süsstrunk metric (0 = grey, >80 = very colourful)
  saturation     mean saturation; share of highly saturated pixels
  complexity     edge density (visual busyness 0..1)
  negative_space share of the frame that is low-detail, flat area
  focus          centre of visual weight (x,y 0..1) and which thirds cell holds it
  thirds_grid    3x3 visual-weight distribution (sums to 1)
  symmetry       left/right and top/bottom similarity (1 = mirror)
  format         aspect ratio and nearest social format
  hashes         dhash/phash for de-duplication

Examples:
  py visual_analysis.py ref.jpg
  py visual_analysis.py https://example.com/poster.jpg --md
  py visual_analysis.py exports/*.png --out research/analysis.jsonl
"""
from __future__ import annotations

import argparse
import colorsys

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cached, cli, dhash, eprint, expand, load_image, phash, write_jsonl  # noqa: E402

FORMATS = {"1:1 (1080x1080)": 1.0, "4:5 (1080x1350)": 0.8, "9:16 (1080x1920)": 0.5625,
           "16:9 (1920x1080)": 16 / 9, "2:3 Pinterest (1000x1500)": 2 / 3, "1.91:1 link (1200x628)": 1.91}


def rel_lum(rgb) -> float:
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def rel_lum_array(px):
    """WCAG relative luminance for an (N,3) array of 0-255 values."""
    c = np.asarray(px, dtype=np.float64) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ np.array([0.2126, 0.7152, 0.0722])


def read_letters(real, bare, cover, size_px: float) -> dict | None:
    """The contrast a viewer sees at the letters. real: the ad; bare: the ad without its text; cover: how much of each
    pixel the letters fill (0-255). None when there is nothing to see."""
    peak = int(cover.max()) if cover.size else 0
    if peak < 8:
        return None
    core = cover >= 0.85 * peak
    inside = core.astype(np.float64)

    def near(v):  # mean of 5x5 pixels inside the letters: grain is not contrast
        c = np.pad((v * inside).cumsum(0).cumsum(1), ((3, 2), (3, 2)), "edge")
        c[:3], c[:, :3] = 0, 0
        return c[5:, 5:] - c[:-5, 5:] - c[5:, :-5] + c[:-5, :-5]
    n = np.maximum(near(np.ones_like(inside)), 1)
    la, lb = (near(rel_lum_array(p.reshape(-1, 3)).reshape(cover.shape)) / n for p in (real, bare))
    r2 = np.where(core, (np.maximum(la, lb) + .05) / (np.minimum(la, lb) + .05), 0)
    # Smoothed edge pixels read weaker than the stroke they belong to, so each takes the best value within
    # about a stroke's width. A whole letter on a bad patch of background still reads as bad.
    for _ in range(min(8, max(2, round(size_px * .07)))):
        g = r2.copy()
        g[1:] = np.maximum(g[1:], r2[:-1]); g[:-1] = np.maximum(g[:-1], r2[1:])
        g[:, 1:] = np.maximum(g[:, 1:], r2[:, :-1]); g[:, :-1] = np.maximum(g[:, :-1], r2[:, 1:])
        r2 = g
    ratio = r2[core]
    # Steps of grey between letter and ground on a screen, 0 to 255. The ratio flatters dark letters on a middling ground.
    ga, gb = (np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - .055) * 255 for v in (la[core], lb[core]))
    ry, rx = np.flatnonzero(core.any(1)), np.flatnonzero(core.any(0))
    # The last letter of a long line is 2% of its ink and still a hole in the word, so the worst letter counts by itself.
    lost, at, w = 0.0, (int(rx[0]), int(ry[0])), max(6, round(size_px * .45))
    for line in np.split(ry, np.flatnonzero(np.diff(ry) > 1) + 1):
        rows = slice(line[0], line[-1] + 1)
        ink, low = (np.convolve(a[rows].sum(0), np.ones(w), "valid") for a in (core, core & (r2 < 2.95)))
        if len(line) >= size_px * .3 and ink.size and ink.max():
            share = np.where(ink >= .6 * np.median(ink[ink > 0]), low / np.maximum(ink, 1), 0)
            if share.max() > lost:
                lost, at = float(share.max()), (int(share.argmax()), int(line[0]))
    return {"ink": (int(rx[0]), int(ry[0]), int(rx[-1] - rx[0] + 1), int(ry[-1] - ry[0] + 1)),
            "contrast": round(float(np.median(ratio)), 2), "contrast_low": round(float(np.percentile(ratio, 10)), 2),
            "share_below_3": round(float((ratio < 2.95).mean()), 3), "share_below_4_5": round(float((ratio < 4.45).mean()), 3),
            "lost_letter": round(lost, 2), "lost_at": at, "grey_steps": round(float(np.median(np.abs(ga - gb)))),
            "uneven": round(float(np.cbrt(lb[core]).std()) * 100, 1)}  # 0 on one colour, 3 and more on stone, leaves or cloth


def contrast(a, b) -> float:
    la, lb = sorted([rel_lum(a), rel_lum(b)], reverse=True)
    return round(float((la + 0.05) / (lb + 0.05)), 2)


def hexc(rgb) -> str:
    return "#%02x%02x%02x" % tuple(int(c) for c in rgb)


def describe(rgb) -> str:
    r, g, b = [c / 255 for c in rgb]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.12 or l < 0.08 or l > 0.94:
        tone = "black" if l < 0.15 else "white" if l > 0.9 else "grey"
        return f"neutral {tone}"
    deg = h * 360
    names = [(15, "red"), (40, "orange"), (65, "yellow"), (160, "green"), (195, "cyan"),
             (255, "blue"), (290, "violet"), (335, "magenta"), (361, "red")]
    name = next(n for lim, n in names if deg < lim)
    temp = "warm" if deg < 70 or deg >= 330 else "cool" if 150 <= deg < 300 else "neutral"
    light = "dark " if l < 0.3 else "light " if l > 0.7 else ""
    sat = "muted " if s < 0.35 else ""
    return f"{temp} {sat}{light}{name}".replace("  ", " ")


def palette(im, k: int = 6):
    small = im.copy()
    small.thumbnail((200, 200))
    q = small.quantize(colors=k, method=0)  # median cut
    pal = q.getpalette()[: k * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    merged: list[list] = []  # [count, rgb] — merge swatches closer than ~ΔRGB 28
    for c, idx in counts:
        rgb = tuple(pal[idx * 3: idx * 3 + 3])
        for m in merged:
            if sum((x - y) ** 2 for x, y in zip(m[1], rgb)) ** 0.5 < 28:
                n = m[0] + c
                m[1] = tuple(round((x * m[0] + y * c) / n) for x, y in zip(m[1], rgb))
                m[0] = n
                break
        else:
            merged.append([c, rgb])
    merged.sort(key=lambda m: -m[0])
    return [{"hex": hexc(rgb), "share": round(c / total, 3), "name": describe(rgb), "rgb": rgb} for c, rgb in merged]


def colour_plan(im) -> tuple[float, float]:
    """(share of the picture that is calm, without detail; share its three commonest colours cover).
    Medians of 1,400 studied ads: .44 and .44. Ours that looked generated: .17 and .28."""
    from PIL import Image, ImageFilter
    im = im.convert("RGB")
    im.thumbnail((360, 360))
    grey = im.convert("L")
    soft = np.asarray(grey.filter(ImageFilter.BoxBlur(3)), dtype=float)
    rough = np.uint8(np.clip((np.asarray(grey, dtype=float) - soft) ** 2, 0, 255))
    calm = np.sqrt(np.asarray(Image.fromarray(rough).filter(ImageFilter.BoxBlur(3)), dtype=float)) < 2.2
    q = (np.asarray(im.convert("LAB"), dtype=float) / [16, 10, 10]).round().astype(int)
    n = np.sort(np.unique(q @ [10000, 100, 1], return_counts=True)[1])[::-1]
    return float(calm.mean()), float(n[:3].sum() / n.sum())


def analyze(im, *, path: str = "") -> dict:
    w, h = im.size
    if min(w, h) < 16:
        raise ValueError(f"image is too small to analyse ({w}x{h})")
    work = im.copy()
    work.thumbnail((512, 512))
    a = np.asarray(work, dtype=np.float32)
    gray = a @ np.array([0.299, 0.587, 0.114], dtype=np.float32)

    # edges (Sobel-ish via gradients)
    gy, gx = np.gradient(gray)
    mag = np.hypot(gx, gy)
    edge = mag > 18
    complexity = float(edge.mean())

    # negative space: 16x16 blocks with low variance and few edges
    bs = 16
    H, W = gray.shape
    hh, ww = H // bs * bs, W // bs * bs
    blocks = gray[:hh, :ww].reshape(hh // bs, bs, ww // bs, bs)
    var = blocks.std(axis=(1, 3))
    eblocks = edge[:hh, :ww].reshape(hh // bs, bs, ww // bs, bs).mean(axis=(1, 3))
    flat = (var < 9) & (eblocks < 0.04)
    negative_space = float(flat.mean())

    # saturation + colourfulness
    rgb = a / 255.0
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    rg = a[..., 0] - a[..., 1]
    yb = 0.5 * (a[..., 0] + a[..., 1]) - a[..., 2]
    colourfulness = float(np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean()))

    # visual weight = edges + local contrast from mean colour + saturation
    meanc = a.reshape(-1, 3).mean(axis=0)
    dist = np.linalg.norm(a - meanc, axis=2) / 441.0
    # local contrast against the *border* colour (backgrounds usually touch the edges) + edges + saturation
    border = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    bgc = np.median(border, axis=0)
    dist_bg = np.linalg.norm(a - bgc, axis=2) / 441.0
    try:
        from PIL import Image, ImageFilter
        m8 = Image.fromarray(np.uint8(255 * mag / (mag.max() + 1e-6))).filter(ImageFilter.GaussianBlur(6))
        mag_s = np.asarray(m8, dtype=np.float32) / 255
    except Exception:
        mag_s = mag / (mag.max() + 1e-6)
    mxb, mnb = bgc.max(), bgc.min()
    sat_diff = np.abs(sat - (mxb - mnb) / max(float(mxb), 1e-6))  # against the background: a grey subject on a vivid ground still counts
    weight = 0.4 * mag_s + 0.25 * dist_bg + 0.2 * dist + 0.15 * sat_diff
    # keep only what rises above the 85th percentile, so the centroid follows the subject. Subtracting (not
    # comparing with >=) matters on flat grounds, where the threshold IS the background value and would keep it all
    cut = np.percentile(weight, 85)
    floor = np.percentile(weight, 20)
    top = np.clip(weight - max(cut, floor + 1e-4), 0, None)
    weight = np.where(top > 0, weight - floor, 0) if top.any() else np.ones_like(weight)
    weight = weight / (weight.sum() + 1e-9)
    ys, xs = np.mgrid[0:H, 0:W]
    cx, cy = float((weight * xs).sum() / W), float((weight * ys).sum() / H)
    grid = np.zeros((3, 3))
    for r in range(3):
        for c in range(3):
            grid[r, c] = weight[r * H // 3:(r + 1) * H // 3, c * W // 3:(c + 1) * W // 3].sum()
    cells = [["top-left", "top-centre", "top-right"], ["middle-left", "centre", "middle-right"],
             ["bottom-left", "bottom-centre", "bottom-right"]]
    r_, c_ = np.unravel_index(grid.argmax(), grid.shape)

    lr = 1 - float(np.abs(gray - gray[:, ::-1]).mean() / 255)
    tb = 1 - float(np.abs(gray - gray[::-1, :]).mean() / 255)

    pal = palette(im)
    dom2 = contrast(pal[0]["rgb"], pal[1]["rgb"]) if len(pal) > 1 else 1.0
    lum = np.asarray(work.convert("L"), dtype=np.float32)
    ratio = w / h
    nearest = min(FORMATS, key=lambda k: abs(FORMATS[k] - ratio))
    warm = sum(p["share"] for p in pal if p["name"].startswith("warm"))
    cool = sum(p["share"] for p in pal if p["name"].startswith("cool"))

    res = {
        "path": path, "size": [w, h], "aspect": round(ratio, 3), "nearest_format": nearest,
        "palette": [{k: v for k, v in p.items() if k != "rgb"} for p in pal],
        "temperature": "warm" if warm > cool + 0.15 else "cool" if cool > warm + 0.15 else "balanced/neutral",
        "dominant_contrast": dom2,
        "luminance": {"mean": round(float(lum.mean()) / 255, 3), "spread_p5_p95":
                      round(float(np.percentile(lum, 95) - np.percentile(lum, 5)) / 255, 3)},
        "colourfulness": round(colourfulness, 1),
        "saturation": {"mean": round(float(sat.mean()), 3), "high_share": round(float((sat > 0.6).mean()), 3)},
        "complexity": round(complexity, 3),
        "negative_space": round(negative_space, 3),
        "focus": {"x": round(cx, 3), "y": round(cy, 3), "thirds_cell": cells[r_][c_]},
        "thirds_grid": [[round(float(v), 3) for v in row] for row in grid],
        "symmetry": {"left_right": round(lr, 3), "top_bottom": round(tb, 3)},
        "hashes": {"dhash": dhash(im), "phash": phash(im)},
    }
    res["reading"] = interpret(res)
    return res


def interpret(r: dict) -> list[str]:
    out = []
    ns, cx = r["negative_space"], r["complexity"]
    if ns > 0.55:
        out.append(f"negative-space-led ({ns:.0%} flat area)")
    elif ns < 0.15:
        out.append(f"dense / full-frame composition ({ns:.0%} flat area)")
    if cx > 0.22:
        out.append("visually busy — check mobile legibility")
    elif cx < 0.05:
        out.append("very calm, minimal detail")
    f = r["focus"]
    if abs(f["x"] - 0.5) < 0.07 and abs(f["y"] - 0.5) < 0.07:
        out.append("weight sits dead centre (watch for the template look)")
    else:
        out.append(f"weight biased to {f['thirds_cell']} (asymmetric pull)")
    if r["symmetry"]["left_right"] > 0.93 and ns < 0.7:
        out.append("near mirror-symmetric left/right")
    if r["colourfulness"] < 15:
        out.append("near-monochrome palette")
    elif r["colourfulness"] > 80:
        out.append("highly colourful")
    if r["dominant_contrast"] >= 7:
        out.append("strong dominant-colour contrast")
    elif r["dominant_contrast"] < 2:
        out.append("tonal: dominant colours are close in luminance")
    return out


def to_md(r: dict) -> str:
    pal = " ".join(f"`{p['hex']}` {p['share']:.0%} ({p['name']})" for p in r["palette"])
    g = r["thirds_grid"]
    grid = "\n".join("    " + "  ".join(f"{v:.2f}" for v in row) for row in g)
    return (f"### {r['path']}\n- size {r['size'][0]}×{r['size'][1]} → {r['nearest_format']}\n"
            f"- palette: {pal}\n- temperature: {r['temperature']}; dominant contrast {r['dominant_contrast']}:1\n"
            f"- colourfulness {r['colourfulness']}, saturation mean {r['saturation']['mean']}\n"
            f"- complexity {r['complexity']}, negative space {r['negative_space']:.0%}\n"
            f"- focus ({r['focus']['x']}, {r['focus']['y']}) in {r['focus']['thirds_cell']}\n"
            f"- thirds weight:\n{grid}\n- symmetry L/R {r['symmetry']['left_right']}, T/B {r['symmetry']['top_bottom']}\n"
            f"- reading: {'; '.join(r['reading'])}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+", help="paths, globs or http(s) URLs")
    ap.add_argument("--md", action="store_true", help="human-readable markdown instead of JSON")
    ap.add_argument("--out", help="write JSONL here")
    a = ap.parse_args()
    paths = expand(a.images)
    results, failed = [], 0
    for pth in paths:
        try:
            if Path(pth).is_file():  # same pixels, same answer: analyse each image once
                r, _ = cached("visual-v1", Path(pth).read_bytes(), lambda: analyze(load_image(pth), path=pth))
                results.append({**r, "path": pth} if "path" in r else r)
            else:
                results.append(analyze(load_image(pth), path=pth))
        except Exception as e:
            failed += 1
            eprint(f"failed {pth}: {e}")
    if a.out:
        write_jsonl(a.out, results)
        eprint(f"{len(results)} analyses -> {a.out}")
    if a.md:
        print("\n".join(to_md(r) for r in results))
    elif not a.out:
        if results:
            print(json.dumps(results if len(results) != 1 else results[0], indent=2, ensure_ascii=False))
    if failed:
        eprint(f"{failed} of {len(paths)} images could not be analysed")
        sys.exit(1)


if __name__ == "__main__":
    cli(main)
