#!/usr/bin/env python3
"""Behance ingest: turn behance_capture.js output into reference candidates and project sheets.

  py behance_ingest.py captures/behance-grid-*.json --out research/candidates.jsonl --append
      -> one candidate per project cover (then reference_board.py ... --source behance to look at them)
  py behance_ingest.py captures/behance-project*.json --sheets research/boards/projects
      -> one sheet per project: the case study's images in order, so its system can be read, not just its cover

A cover is chosen to sell the project. Judge a project only after reading its sheet.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, eprint, expand, load_image, prefetch, read_json, read_jsonl, write_jsonl  # noqa: E402


def sheet(data, out, cols, width, limit):
    """Masonry keeps every image's own proportions, so layouts stay readable."""
    # animated gifs can be tens of MB, so stills come first and gifs only fill the gap
    items = [it for it in data["items"] if not it["url"].lower().split("?")[0].endswith(".gif")]
    items = (items if len(items) >= 4 else data["items"])[:limit]
    prefetch(it["url"] for it in items)
    heights, cells = [0] * cols, []
    for it in items:
        try:
            im = load_image(it["url"])
        except Exception as e:
            eprint(f"  skip image ({e.__class__.__name__}) {it['url'][:80]}")
            continue
        h = max(1, round(im.height * width / im.width))
        if h > width * 3:  # whole case study in one tall image: cut it into readable pieces
            im = im.resize((width, h))
            parts = [im.crop((0, y, width, min(h, y + width * 2))) for y in range(0, min(h, width * 12), width * 2)]
        else:
            parts = [im.resize((width, h))]
        for p in parts:
            c = heights.index(min(heights))
            cells.append((p, c, heights[c]))
            heights[c] += p.height + 8
    if not cells:
        return False
    s = Image.new("RGB", (cols * (width + 8), max(heights)), "#1c1c1c")
    for p, c, y in cells:
        s.paste(p, (c * (width + 8), y))
    s.save(out, quality=85)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("captures", nargs="+")
    ap.add_argument("--out", help="candidates JSONL for grid captures")
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--sheets", help="folder for project sheets")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--width", type=int, default=380)
    ap.add_argument("--limit", type=int, default=24, help="images per project sheet")
    ap.add_argument("--text", type=int, default=600, help="characters of case-study text to print per project")
    a = ap.parse_args()
    files = [Path(p) for p in expand(a.captures)]
    if not a.out and not a.sheets:
        ap.error("give --out for grid captures, --sheets for project captures, or both")
    seen = {r.get("url") for r in read_jsonl(a.out)} if a.out and a.append else set()
    rows, made, unknown = [], 0, []
    for f in files:
        d = read_json(f)
        if d.get("kind") == "behance-grid" and a.out:
            n = 0
            for it in d["items"]:
                if it["url"] in seen:
                    continue
                seen.add(it["url"])
                n += 1
                rows.append({"source": "behance", "query": d.get("query", ""), "page": d["page"], "url": it["url"], "image": it["image"], "title": it["title"],
                             "designer": it.get("owner", ""), "likes": it.get("likes"), "views": it.get("views"), "status": "discovered", "discovered_at": d.get("captured_at")})
            eprint(f"{f.name}: {len(d['items'])} projects, {n} new")
        elif d.get("kind") == "behance-projects" and a.sheets:
            Path(a.sheets).mkdir(parents=True, exist_ok=True)
            for e in d.get("failed", []):
                eprint(f"  not captured: {e}")
            for p in d["items"]:
                out = Path(a.sheets) / f"{re.search(r'/gallery/([0-9]+)', p['page'])[1]}.jpg"
                ok = sheet(p, out, a.cols, a.width, a.limit)
                made += ok
                print(f"{out.name if ok else 'NO IMAGES'} | {p['title']} | {', '.join(p.get('owners', [])[:4])} | {len(p['items'])} images, {p.get('videos', 0)} videos, {p.get('likes')} likes"
                      f"\n    {(p.get('description') or '')[:200]}\n    {p.get('text', '')[:a.text]!r}")
        elif d.get("kind") not in ("behance-grid", "behance-projects"):
            unknown.append(f.name)
    if unknown:
        eprint(f"not a capture from behance_capture.js: {', '.join(unknown)}")
        if len(unknown) == len(files):
            sys.exit(1)
    if a.out and (rows or a.append or not a.sheets):
        if not rows and not a.append:
            raise ValueError(f"no projects in these captures; {a.out} was not written")
        write_jsonl(a.out, rows, append=a.append)
        eprint(f"{len(rows)} candidates -> {a.out}")
    if a.sheets:
        eprint(f"{made} project sheets -> {a.sheets}")


if __name__ == "__main__":
    cli(main)
