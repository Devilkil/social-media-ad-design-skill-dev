#!/usr/bin/env python3
"""Reference board: numbered contact sheets of candidate images for fast visual inspection.

Looking is the research. This downloads candidate images (to the cache, not the
project), tiles them into numbered boards of up to --per images, and writes an
index mapping each number to its record. Read each board image, note the numbers
worth shortlisting, then mark them:

  py reference_board.py research/candidates.jsonl --out research/boards/run1 [--source pinterest] [--per 24]
  py reference_board.py --mark research/boards/run1 --inspected 1-48 --shortlist 3,7,12,30 --out-jsonl research/shortlist.jsonl

--mark sets status=inspected on everything shown (or the given range) and
status=shortlisted on the chosen numbers, so the research log counts stay honest.
"""
from __future__ import annotations

import argparse
import re
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, eprint, load_image, positive, prefetch, read_jsonl, write_jsonl  # noqa: E402


def font(size):
    for n in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def parse_nums(s: str) -> set[int]:
    out = set()
    for part in filter(None, re.split(r"[,\s]+", re.sub(r"\s*[-–]\s*", "-", s or ""))):
        m = re.fullmatch(r"(\d{1,5})(?:-(\d{1,5}))?", part)
        if not m:
            raise ValueError(f"write numbers like 1-48 or 3,7,12, not \"{part}\"")
        a, b = int(m[1]), int(m[2] or m[1])
        out |= set(range(min(a, b), max(a, b) + 1))
    return out


def key(r) -> tuple:
    """One picture. Its link alone isn't enough: pins captured signed out can share a shop's page."""
    return r.get("url"), r.get("image")


def build(a):
    rows = [r for r in read_jsonl(a.candidates, must_exist=True) if r.get("image") and (not a.source or r.get("source") == a.source)]
    if a.limit:
        rows = rows[: a.limit]
    if not rows:
        raise ValueError(f"no rows with an image in {a.candidates}")
    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    prefetch(r["image"] for r in rows)
    marks = {key(r): r.get("status") for r in read_jsonl(outdir / "index.jsonl")}  # building again keeps them
    index, tiles = [], []
    for r in rows:
        try:
            im = load_image(r["image"])
        except Exception as e:
            eprint(f"skip (image failed: {e.__class__.__name__}) {r['image'][:80]}")
            continue
        n = len(index) + 1
        index.append({"n": n, **r})
        if marks.get(key(r)) in ("inspected", "shortlisted"):
            index[-1]["status"] = marks[key(r)]
        tiles.append((n, im))
    cols, cell = a.cols, a.cell
    f = font(int(cell * 0.09))
    boards = []
    for b in range(0, len(tiles), a.per):
        chunk = tiles[b:b + a.per]
        rows_n = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell + (cols + 1) * 12, rows_n * cell + (rows_n + 1) * 12), "#1c1c1c")
        d = ImageDraw.Draw(sheet)
        for i, (n, im) in enumerate(chunk):
            t = im.copy()
            t.thumbnail((cell, cell))
            x = 12 + (i % cols) * (cell + 12) + (cell - t.width) // 2
            y = 12 + (i // cols) * (cell + 12) + (cell - t.height) // 2
            sheet.paste(t, (x, y))
            bx, by = 12 + (i % cols) * (cell + 12), 12 + (i // cols) * (cell + 12)
            d.rectangle([bx, by, bx + int(cell * 0.2), by + int(cell * 0.12)], fill="#ffde00")
            d.text((bx + 6, by + 2), str(n), fill="#000", font=f)
        p = outdir / f"board-{b // a.per + 1:02d}.png"
        sheet.save(p)
        boards.append(str(p))
    write_jsonl(outdir / "index.jsonl", index)
    print("\n".join(boards))
    eprint(f"{len(index)} images on {len(boards)} boards; index -> {outdir / 'index.jsonl'}. Read every board before marking.")


def mark(a):
    d = Path(a.mark)
    idx = read_jsonl(d / "index.jsonl", must_exist=True)
    there = {r["n"] for r in idx}
    seen = parse_nums(a.inspected) if a.inspected else there
    short, drop = parse_nums(a.shortlist), parse_nums(a.drop)
    if wrong := sorted((seen | short | drop) - there):
        raise ValueError(f"not on these boards (1-{max(there, default=0)}): {', '.join(map(str, wrong[:8]))}")
    for r in idx:
        if r["n"] in short:
            r["status"] = "shortlisted"
        elif r["n"] in drop or (r["n"] in seen and r.get("status") != "shortlisted"):  # a later pass adds to the shortlist
            r["status"] = "inspected"
    write_jsonl(d / "index.jsonl", idx)
    if a.out_jsonl:
        mine = {key(r) for r in idx}
        rest = [r for r in read_jsonl(a.out_jsonl) if key(r) not in mine]
        write_jsonl(a.out_jsonl, rest + [r for r in idx if r.get("status") == "shortlisted"])
    c = {s: sum(1 for r in idx if r.get("status") == s) for s in ("discovered", "inspected", "shortlisted")}
    print(f"discovered-only {c['discovered']}, inspected {c['inspected']}, shortlisted {c['shortlisted']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("candidates", nargs="?")
    ap.add_argument("--out", help="board output folder")
    ap.add_argument("--source", help="only rows from this source (e.g. pinterest)")
    ap.add_argument("--per", type=positive, default=24)
    ap.add_argument("--cols", type=positive, default=6)
    ap.add_argument("--cell", type=positive, default=300)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--mark", help="board folder to update statuses in")
    ap.add_argument("--inspected", help="numbers actually looked at, e.g. 1-48 (default: all on the boards)")
    ap.add_argument("--shortlist", default="", help="numbers to shortlist, e.g. 3,7,12")
    ap.add_argument("--drop", default="", help="numbers to take off the shortlist again")
    ap.add_argument("--out-jsonl", help="keep the shortlisted records of these boards in this file")
    a = ap.parse_args()
    if a.mark:
        mark(a)
    elif a.candidates and a.out:
        build(a)
    else:
        ap.error("give candidates + --out to build, or --mark <folder>")


if __name__ == "__main__":
    cli(main)
