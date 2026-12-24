#!/usr/bin/env python3
"""Campaign consistency: do the pieces of one campaign look like one system?

  py campaign_check.py exports/*.layout.json
  py campaign_check.py exports/slide-*.layout.json --carousel    # slides of one post: the logo is needed once
  py campaign_check.py exports/*.layout.json --json
  py campaign_check.py */exports/*.layout.json --varied       # the opposite: separate posts that must not share one template

Reads the layout maps that render.py writes next to each PNG. Compares every piece with the others:
  - type families: the same headline face (for each script: a Hindi version has its own) and supporting face everywhere
  - headline size relative to the frame, and text colours
  - the logo: present everywhere, at a similar size and on the same side or corner
  - margins: the left edge of the text column
  - the background colour, taken from the PNG's corners
  - formats covered (feed, square, story, landscape)
Exit 1 when something breaks the system (a different headline face, a missing logo). Differences the idea needs
(a story placing the logo lower) are WARN: decide and say why.

--varied names what separate designs have in common without anybody having decided it: the logo in the same place, the
button in the same place or shape, the headline starting at the same point, one headline typeface, one margin.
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


def places(L) -> dict:
    """Where the parts sit that a habit puts in the same spot every time, in shares of the frame."""
    W, H = L["canvas"]["w"], L["canvas"]["h"]
    E = [e for e in L["elements"] if not e.get("art") and not e.get("inside")]
    def parts(role):  # a sign and the name beside it are one thing; a second logo elsewhere is another
        piles = []
        for b in ([b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]] for b in (e["box"] for e in E if e.get("role") == role)):
            near = [p for p in piles if b[0] < p[2] + .06 * W and p[0] < b[2] + .06 * W and b[1] < p[3] + .04 * H and p[1] < b[3] + .04 * H]
            piles = [p for p in piles if p not in near] + [[f(x) for f, x in zip((min, min, max, max), zip(b, *near))]]
        return [[round(v / d, 3) for v, d in zip(p, (W, H, W, H))] for p in sorted(piles, key=lambda p: (p[0] - p[2]) * (p[3] - p[1]))]
    text = [e for e in E if e["kind"] == "text" and e.get("text")]
    top = max(text, key=lambda e: e.get("font_size") or 0, default=None)
    first = min((e for e in text if (e.get("font_size") or 0) >= .5 * top["font_size"]), key=lambda e: e["box"]["y"]) if top else None
    cta, words = parts("cta"), [e for e in text if e.get("role") == "cta"]
    boxed = any(e["kind"] != "text" and e.get("role") == "cta" and any(e["box"]["x"] < w["box"]["x"] and e["box"]["y"] < w["box"]["y"] and e["box"]["x"] + e["box"]["w"] > w["box"]["x"] + w["box"]["w"] and e["box"]["y"] + e["box"]["h"] > w["box"]["y"] + w["box"]["h"] for w in words) for e in E)  # wider on all four sides: Photoshop lists a text layer's own box as well
    return {"logo": parts("logo"), "cta": cta[:1], "button": bool(boxed and cta and cta[0][3] - cta[0][1] < .1),
            "start": [round(first["box"]["x"] / W, 3), round(first["box"]["y"] / H, 3)] if first else None, "font": top["font_family"] if top else "",
            "margin": round(min(e["box"]["x"] for e in text) / W, 3) if text else None}


def together(a, b) -> bool:
    """Two boxes in the same place: the same corner or edge, or nearly the same middle."""
    d = [abs(x - y) for x, y in zip(a, b)]
    return max(d[1], d[3]) < .06 and min(d[0], d[2]) < .05 or abs(a[0] + a[2] - b[0] - b[2]) < .12 and abs(a[1] + a[3] - b[1] - b[3]) < .08


def meet(a, b) -> bool:
    return any(together(x, y) for x in a for y in b)


def habits(P: dict) -> list[tuple[str, list[str], int]]:
    """(what is the same, in which designs, of how many) for separate posts, {name: places}; three alike, or half of a small set."""
    ask = [("the logo sits in the same place", lambda p: p["logo"], meet),
           ("the call to action sits in the same place", lambda p: p["cta"], meet),
           ("the call to action is one line in a box", lambda p: p["button"], lambda a, b: a and b),
           ("the headline starts at the same point", lambda p: p["start"], lambda a, b: abs(a[0] - b[0]) < .015 and abs(a[1] - b[1]) < .02),
           ("the headline typeface is the same", lambda p: p["font"], lambda a, b: a == b),
           ("the left margin is the same", lambda p: p["margin"], lambda a, b: abs(a - b) < .006)]
    out = []
    for what, of, same in ask:
        have = {n: of(p) for n, p in P.items() if of(p)}
        best = max(([m for m, w in have.items() if same(v, w)] for v in have.values()), key=len, default=[])
        if len(best) >= max(2, min(3, (len(P) + 1) // 2)):
            out.append((what, best, len(P)))
    return out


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
    ap.add_argument("--varied", action="store_true", help="separate posts: name what they share like a template")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    a.layouts = expand(a.layouts)
    if len(a.layouts) < 2:
        ap.error("give at least two layout maps")
    if a.varied:
        same = habits({Path(f).name.replace(".layout.json", ""): places(read_layout(Path(f))) for f in a.layouts})
        if a.json:
            print(json.dumps([{"same": w, "designs": d, "of": n} for w, d, n in same], ensure_ascii=False, indent=1))
        else:
            print(f"{'LOOK' if same else 'VARIED'}  {len(a.layouts)} designs")
            for w, d, n in same:
                print(f"   {w} in {len(d)} of {n}: {', '.join(d)}")
            if same:
                print("   For each: did the idea of that design ask for it? If not, move it, change its form, or build it into something in the picture.")
        sys.exit(0)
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
