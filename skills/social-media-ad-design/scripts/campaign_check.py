#!/usr/bin/env python3
"""Campaign consistency: do the pieces of one campaign look like one system?

  py campaign_check.py exports/*.layout.json
  py campaign_check.py exports/slide-*.layout.json --carousel    # slides of one post: the logo is needed once
  py campaign_check.py exports/*.layout.json --json

Reads the layout maps that render.py writes next to each PNG. Compares every piece with the others:
  - type families: the same headline face (for each script: a Hindi version has its own) and supporting face everywhere
  - headline size relative to the frame, and text colours
  - the logo: present everywhere, at a similar size and on the same side or corner
  - margins: the left edge of the text column
  - the background colour, taken from the PNG's corners
  - formats covered (feed, square, story, landscape)
Exit 1 when something breaks the system (a different headline face, a missing logo). Differences the idea needs
(a story placing the logo lower) are WARN: decide and say why.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, expand, read_layout, scripts_in  # noqa: E402

SIDES = ("left", "centre", "right")


def rgba(s):
    m = re.findall(r"[\d.]+", s or "")
    return tuple(int(float(x)) for x in m[:3]) if len(m) >= 3 else None


def corner_bg(png: Path):
    try:
        from PIL import Image
        im = Image.open(png).convert("RGB")
        w, h = im.size
        px = [im.getpixel((x, y)) for x, y in ((4, 4), (w - 5, 4), (4, h - 5), (w - 5, h - 5))]
        return Counter(px).most_common(1)[0][0]
    except Exception:
        return None


def summary(p: Path):
    L = read_layout(p)
    W, H = L["canvas"]["w"], L["canvas"]["h"]
    t = [e for e in L["elements"] if e.get("kind") == "text" and e.get("text") and not e.get("art") and not e.get("inside")]
    head = [e for e in t if e.get("role") == "headline"] or sorted(t, key=lambda e: -e.get("font_size", 0))[:1]
    logo = [e for e in L["elements"] if e.get("role") == "logo"]
    body = [e for e in t if e not in head and e.get("role") != "logo"]
    def side(b):
        cx = (b["x"] + b["w"] / 2) / W
        return SIDES[0] if cx < .4 else SIDES[2] if cx > .6 else SIDES[1]
    png = p.with_name(p.name.replace(".layout.json", ".png"))
    faces = {}
    for e in head:
        for script in scripts_in(e["text"]):
            faces[script] = sorted({*faces.get(script, []), e["font_family"]})
    return {
        "file": p.name, "format": L.get("format") or f"{W}x{H}", "ratio": round(W / H, 2),
        "head_font": head[0]["font_family"] if head else None, "head_faces": faces,
        "head_size": round(head[0]["font_size"] / min(W, H), 3) if head else None,
        "head_colour": rgba(head[0]["color"]) if head else None,
        "body_fonts": sorted({e["font_family"] for e in body}),
        "logo": ({"side": side(logo[0]["box"]), "top": logo[0]["box"]["y"] / H < .5,
                  "size": round(logo[0]["box"]["w"] / W, 3)} if logo else None),
        "left_margin": round(min((e["box"]["x"] for e in t), default=0) / W, 3),
        "bg": corner_bg(png) if png.exists() else None,
    }


def check(files, carousel=False):
    S = [summary(Path(f)) for f in files]
    issues = []
    for script in sorted({k for s in S for k in s["head_faces"]}):
        main_ = Counter(f for s in S for f in s["head_faces"].get(script, [])).most_common(1)[0][0]
        for s in S:
            own = s["head_faces"].get(script)
            if own and main_ not in own:
                issues.append(("ERROR", s["file"], f"headline face {', '.join(own)} differs from {main_}"))
    bare = [s["file"] for s in S if s["logo"] is None]
    if carousel and len(bare) == len(S):
        issues.append(("ERROR", "carousel", "no slide carries the logo (data-role=logo)"))
    elif not carousel:
        issues += [("ERROR", f, "no logo marked (data-role=logo); slides of one post need it once: --carousel") for f in bare]
    bf = Counter(f for s in S for f in s["body_fonts"])
    for s in S:
        odd = [f for f in s["body_fonts"] if bf[f] == 1 and len(S) > 2]
        if odd:
            issues.append(("WARN", s["file"], f"supporting face {', '.join(odd)} appears only here"))
    for ratio in {s["ratio"] for s in S}:
        group = [s for s in S if s["ratio"] == ratio and s["head_size"]]
        if len(group) > 1:
            lo, hi = min(g["head_size"] for g in group), max(g["head_size"] for g in group)
            if hi > lo * 1.6:
                issues.append(("WARN", ", ".join(g["file"] for g in group), f"headline size varies {lo:.2f}–{hi:.2f} of the frame in the same format"))
    logos = [s for s in S if s["logo"]]
    for ratio in {s["ratio"] for s in logos}:  # a Story may move the logo for its safe zones; compare like with like
        same = [s for s in logos if s["ratio"] == ratio]
        sides = Counter((s["logo"]["side"], s["logo"]["top"]) for s in same)
        if len(sides) > 1:
            main_ = sides.most_common(1)[0][0]
            for s in same:
                if (s["logo"]["side"], s["logo"]["top"]) != main_:
                    issues.append(("WARN", s["file"], f"logo sits {'top' if s['logo']['top'] else 'bottom'} {s['logo']['side']}, the others in this format {'top' if main_[1] else 'bottom'} {main_[0]}"))
    if len({s["logo"]["side"] for s in logos}) > 1:
        issues.append(("WARN", "logo", "the logo changes side between formats"))
    if logos:
        sz = [s["logo"]["size"] for s in logos]
        if max(sz) > min(sz) * 2:
            issues.append(("WARN", "logo", f"logo width varies {min(sz):.2f}–{max(sz):.2f} of the frame"))
    hc = [s["head_colour"] for s in S if s["head_colour"]]
    if len({c for c in hc}) > 2:
        issues.append(("WARN", "headline", f"{len(set(hc))} different headline colours"))
    bgs = [s["bg"] for s in S if s["bg"]]
    if bgs and len({tuple(round(x / 24) for x in b) for b in bgs}) > max(2, len(S) // 2):
        issues.append(("WARN", "background", "backgrounds don't share a colour family"))
    margins = [s["left_margin"] for s in S]
    if margins and max(margins) - min(margins) > .08:
        issues.append(("WARN", "margins", f"text starts at {min(margins):.2f}–{max(margins):.2f} of the width"))
    fmts = {s["ratio"] for s in S}
    missing = [] if carousel else [n for n, r in (("4:5 feed", .8), ("9:16 story", .56), ("1:1", 1.0), ("16:9", 1.78)) if r not in fmts]
    return S, issues, missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("layouts", nargs="+")
    ap.add_argument("--carousel", action="store_true", help="the pieces are slides of one post")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    a.layouts = expand(a.layouts)
    if len(a.layouts) < 2:
        ap.error("give at least two layout maps")
    S, issues, missing = check(a.layouts, a.carousel)
    if a.json:
        print(json.dumps({"pieces": S, "issues": issues, "formats_missing": missing}, ensure_ascii=False, indent=1))
    else:
        err = any(l == "ERROR" for l, *_ in issues)
        print(f"{'FAIL' if err else 'CHECK' if issues else 'PASS'}  {len(S)} pieces")
        for l, f, m in issues:
            print(f"   {l:5} {f}: {m}")
        if missing:
            print(f"   formats not in the set: {', '.join(missing)} (fine if the brief doesn't need them)")
    sys.exit(1 if any(l == "ERROR" for l, *_ in issues) else 0)


if __name__ == "__main__":
    cli(main)
