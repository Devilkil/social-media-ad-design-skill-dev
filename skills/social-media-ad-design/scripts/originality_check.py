#!/usr/bin/env python3
"""Originality check: is the design inspired by the references — or a copy of one?

Compares a rendered design against every reference image used for the job:
  image     perceptual hash, plus a search for the reference (or a crop or mirror of it) inside the
            design and the other way round
  layout    same arrangement of shapes and type, whatever the colours and words
  weight    3x3 visual-weight grid distance (same placement of masses)
  palette   dominant-colour distance (same colour story)
Image copies and reused layouts are flagged. It can't see a copied idea drawn differently, and turning it
more than about 7 degrees or cutting it into a collage can hide a copy, so pair it with the written transfer test
(references/creative-research.md §5).

Examples:
  py originality_check.py exports/d2-1080x1350.png --refs research/shortlist.jsonl
  py originality_check.py exports/*.png --refs "research/refs/*.jpg" --refs research/boards/run1/index.jsonl
  py originality_check.py exports/*.png --refs knowledge-base/pinterest-shortlist.jsonl --lib <library folder>
Exit code 1 if any design is flagged REPLICATION RISK, 2 if there was nothing to compare against.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, eprint, expand, hamming, is_thumb, load_image, read_jsonl  # noqa: E402
from visual_analysis import analyze  # noqa: E402


N = 32
SCALES, SPOTS = (0.92, 0.84, 0.76, 0.68, 0.6, 0.5), (0.0, 0.5, 1.0)
TILTS = (-5, -2.5, 2.5, 5)
# Set on 600 library pins and 140 synthetic layouts sampled apart from the benchmark (2026-12-15): unrelated pins
# reached 0.88 on image and 0.82 on layout; lone centred subjects score high on layout, hence the review band.
# A pale, soft design can match any soft patch at 0.90; without shared detail that match means nothing.
DETAIL_CLOSE = 0.40
IMAGE_COPY, LAYOUT_COPY, LAYOUT_CLOSE = 0.90, 0.84, 0.72
# An image match must also agree in fine detail: a few flat colour blocks share one big edge with many unrelated photos.
# On 310 edited copies of 90 pins the lowest was 0.86; on 12 false matches of flat designs the highest was 0.63.
DETAIL_COPY = 0.72


def _unit(a):
    a = a.astype(np.float32).ravel()
    a = a - a.mean()
    n = np.linalg.norm(a)
    return a / n if n > 40 else np.zeros_like(a)  # a flat patch matches nothing


def _box(im, k, fx, fy, shape):
    """A window of `im`: k of its size at position fx, fy. With `shape` (width / height) the window has those proportions,
    so a 4:5 ad reused as a square, or a square pasted into a Story, still lines up."""
    w, h = im.size
    bw, bh = (min(w, h * shape), min(h, w / shape)) if shape else (w, h)
    bw, bh = k * bw, k * bh
    x, y = (w - bw) * fx, (h - bh) * fy
    return x, y, x + bw, y + bh


def _patch(im, k=1.0, fx=0.0, fy=0.0, shape=None):
    return _unit(np.asarray(im.resize((N, N), Image.BILINEAR, box=_box(im, k, fx, fy, shape)), np.float32))


def _mirror(v):
    return v.reshape(N, N)[:, ::-1].ravel()


def _detail(im, k=1.0, fx=0.0, fy=0.0, shape=None, n=48):
    a = np.asarray(im.resize((n, n), Image.BILINEAR, box=_box(im, k, fx, fy, shape)), np.float32)
    gy, gx = np.gradient(a)
    m = np.hypot(gx, gy)
    m = np.minimum(m, np.percentile(m, 97) + 1e-3)
    m -= m.mean()
    return m / max(np.linalg.norm(m), 1e-3)


def _detail_match(a, b, lines=6):
    """How alike two detail maps are. One long straight edge (a shelf, a horizon, a two-colour split) can carry the
    whole score, so when a few rows or columns hold most of it, the rest of the picture has to agree as well."""
    p = a * b
    base = float(p.sum())
    for axis in (1, 0):
        line = p.sum(axis=axis)
        top = np.argsort(line)[-lines:]
        if base > 0 and line[top].sum() > 0.55 * base:
            ra, rb = (np.delete(x, top, axis=1 - axis) for x in (a, b))
            ra, rb = ra - ra.mean(), rb - rb.mean()
            base = min(base, float((ra * rb).sum() / max(np.linalg.norm(ra) * np.linalg.norm(rb), 1e-6)))
    return base


def layout_map(im, n=28):
    """Where edges are, not how strong they are, so a recoloured layout still matches."""
    g = np.asarray(im.convert("L").resize((n * 8, n * 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1)), np.float32)
    gy, gx = np.gradient(g)
    m = np.hypot(gx, gy)
    m = np.minimum(m / max(np.percentile(m, 80), 2.0), 1.0)
    return _unit(np.asarray(Image.fromarray(np.uint8(m * 255)).filter(ImageFilter.GaussianBlur(5)).resize((n, n), Image.BOX)))


def _refine(whole, im, start):
    """Slide and zoom a window over `im` to where it best matches `whole`."""
    best, (k, x, y, *shape) = start
    step = 0.06, 0.25
    for _ in range(5):
        moved = True
        while moved:
            moved = False
            for dk, dx, dy in ((step[0], 0, 0), (-step[0], 0, 0), (0, step[1], 0), (0, -step[1], 0), (0, 0, step[1]), (0, 0, -step[1])):
                c = min(1, max(.4, k + dk)), min(1, max(0, x + dx)), min(1, max(0, y + dy))
                v = float(whole @ _patch(im, *c, *shape))
                if v > best + 1e-4:
                    best, (k, x, y), moved = v, c, True
        step = step[0] / 2, step[1] / 2
    return best, (k, x, y, *shape)


def pal_dist(p1, p2):
    def rgb(h):
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    tot = 0.0
    for c in p1[:4]:
        tot += min(math.dist(rgb(c["hex"]), rgb(d["hex"])) for d in p2[:4]) * c["share"]
    return tot / 441


def profile(src, im=None):
    im = im or load_image(src)
    v = analyze(im, path=src)
    small = im.convert("L")
    small.thumbnail((200, 200))
    win = [(1.0, 0.0, 0.0)] + [(k, x, y) for k in SCALES for x in SPOTS for y in SPOTS]
    return {"src": src, "aspect": im.width / im.height, "phash": v["hashes"]["phash"], "layout": layout_map(im), "gray": small, "windows": win,
            "patches": np.stack([_patch(small, *w) for w in win]),
            "grid": np.array(v["thirds_grid"]).flatten(), "palette": v["palette"]}


def compare(d: dict, refs: list[dict]) -> list[dict]:
    """One row per reference, flagged ones first."""
    if not refs:
        return []
    whole, flip = d["patches"][0], _mirror(d["patches"][0])
    turned = []  # the design turned back a little, so a tilted copy lines up again
    for angle in TILTS:
        im = d["gray"].rotate(angle, Image.BILINEAR)
        w, h = im.size
        im = im.crop((int(w * .08), int(h * .08), int(w * .92), int(h * .92)))
        turned.append((im, _patch(im)))
    mine = {}  # windows of the design cut to a reference's proportions, shared by references of the same shape

    def windows(im, shape):
        win = [(k, x, y, shape) for k in (1.0, 0.8, 0.64, 0.5) for x in SPOTS for y in SPOTS]
        return win, np.stack([_patch(im, *w) for w in win])

    tries = []  # per reference: (score, template, image to search, window, where the template came from, mirrored)
    for r in refs:
        a, m, b = r["patches"] @ whole, r["patches"] @ flip, d["patches"] @ r["patches"][0]
        opts = [(float(a[i]), whole, r["gray"], r["windows"][i], d["gray"], False) for i in np.argsort(-a)[:2]]
        opts += [(float(m[i]), flip, r["gray"], r["windows"][i], d["gray"], True) for i in np.argsort(-m)[:1]]
        opts += [(float(b[i]), r["patches"][0], d["gray"], d["windows"][i], r["gray"], False) for i in np.argsort(-b)[:1]]
        if abs(math.log(d["aspect"] / r["aspect"])) > 0.06:  # different proportions: compare like with like
            win, p = windows(r["gray"], d["aspect"])
            for tpl, mirrored in ((whole, False), (flip, True)):
                i = int(np.argmax(p @ tpl))
                opts.append((float(p[i] @ tpl), tpl, r["gray"], win[i], d["gray"], mirrored))
            shape = round(r["aspect"], 2)
            win, p = mine.get(shape) or mine.setdefault(shape, windows(d["gray"], shape))
            i = int(np.argmax(p @ r["patches"][0]))
            opts.append((float(p[i] @ r["patches"][0]), r["patches"][0], d["gray"], win[i], r["gray"], False))
        for im, t in turned:
            c = r["patches"] @ t
            i = int(np.argmax(c))
            opts.append((float(c[i]), t, r["gray"], r["windows"][i], im, False))
        tries.append(sorted(opts, key=lambda o: -o[0]))
    found = [t[0][0] for t in tries]
    for i in sorted(range(len(refs)), key=lambda i: -found[i])[:10]:  # fine search only where it could matter
        if 0.45 < found[i] < IMAGE_COPY:
            found[i] = max(_refine(o[1], o[2], (o[0], o[3]))[0] for o in tries[i][:5])

    def same_detail(i):
        best = 0.0
        for score, tpl, im, win, src, mirrored in tries[i]:
            score, win = _refine(tpl, im, (score, win))
            if score >= IMAGE_COPY - 0.02:
                full = _detail(src)
                best = max(best, _detail_match(full[:, ::-1] if mirrored else full, _detail(im, *win)))
        return best

    rows = []
    for i, (r, image) in enumerate(zip(refs, found)):
        hd = hamming(d["phash"], r["phash"])
        # a layout only counts as reused at similar proportions
        layout = float(d["layout"] @ r["layout"]) if abs(math.log(d["aspect"] / r["aspect"])) < 0.12 else 0.0
        wdist = float(np.abs(d["grid"] - r["grid"]).sum())
        pdist = pal_dist(d["palette"], r["palette"])
        close = 0.4 * max(0.0, layout) + 0.3 * max(0.0, image) + 0.15 * max(0.0, 1 - wdist / 0.6) + 0.15 * max(0.0, 1 - pdist / 0.25)
        verdict = "ok"
        detail = same_detail(i) if image >= IMAGE_COPY else 0.0
        if hd <= 8 or detail >= DETAIL_COPY:
            verdict = "REPLICATION RISK (same image, or a crop or mirror of it)"
        elif layout >= LAYOUT_COPY:
            verdict = "REPLICATION RISK (same layout)"
        elif layout >= LAYOUT_CLOSE or close > 0.72:
            verdict = "close — check the transfer test"
        elif detail >= DETAIL_CLOSE:  # flat light fields share tone and grain with many unrelated images (16 Dec: 5 of 5 such flags)
            verdict = ("close — check the transfer test" if layout >= 0.3 else
                       "close (tone and texture only, layout differs) — look at both side by side")
        rows.append({"ref": r.get("label", r["src"]), "closeness": round(close, 3), "image_match": round(image, 3), "layout_match": round(layout, 3),
                     "weight_distance": round(wdist, 3), "palette_distance": round(pdist, 3), "phash_distance": hd, "detail": round(detail, 3), "verdict": verdict})
    rank = {"R": 0, "c": 1, "o": 2}
    rows.sort(key=lambda x: (rank[x["verdict"][0]], -x["closeness"]))
    return rows


def refs_from(specs, lib=None):
    out = []
    for s in specs:
        if s.endswith(".jsonl"):
            for r in read_jsonl(s, must_exist=True):
                img = r.get("image") or r.get("original")
                if r.get("local") and (Path(lib or Path(s).parent) / r["local"]).exists():
                    img = str(Path(lib or Path(s).parent) / r["local"])
                if img:
                    out.append((img, r.get("url") or r.get("pin_url") or img))
        else:
            out += [(p, p) for p in (sorted(glob.glob(s)) if any(c in s for c in "*?[") else [s])]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("designs", nargs="+")
    ap.add_argument("--refs", action="extend", nargs="+", required=True, help="JSONL with image fields, image paths or globs; several are fine")
    ap.add_argument("--lib", help="folder that `local` image paths in a JSONL are relative to (Pinterest library)")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    refs = []
    for img, label in refs_from(a.refs, a.lib):
        try:
            p = profile(img)
            p["label"] = label
            refs.append(p)
        except Exception as e:
            print(f"  (skip ref {img[:70]}: {e.__class__.__name__})", file=sys.stderr)
    if not refs:
        eprint("error: NOT CHECKED. No reference image could be read, so nothing was compared. "
               "Pass image files, a JSONL with an `image` field, or --lib for a library JSONL.")
        sys.exit(2)
    designs = expand(a.designs)
    flagged = False
    results = []
    for d in designs:
        if is_thumb(d):
            continue
        dp = profile(d)
        rows = compare(dp, refs)
        worst = rows[0]["verdict"]
        flagged |= worst.startswith("REPLICATION")
        results.append({"design": d, "verdict": worst, "nearest": rows[: a.top]})
    if a.json:
        print(json.dumps(results, indent=2))
    else:
        print(f"compared against {len(refs)} references")
        for r in results:
            print(f"\n{r['verdict'].upper() if r['verdict'].startswith('REPL') else r['verdict']}  {r['design']}")
            for n in r["nearest"]:
                print(f"  {n['closeness']:.2f}  image {n['image_match']:.2f}  layout {n['layout_match']:+.2f}  weight Δ{n['weight_distance']:.2f}  "
                      f"palette Δ{n['palette_distance']:.2f}" + (f"  detail {n['detail']:.2f}" if n.get('detail') else "") + f"  {n['verdict']}  {n['ref'][:80]}")
    sys.exit(1 if flagged else 0)


if __name__ == "__main__":
    cli(main)
