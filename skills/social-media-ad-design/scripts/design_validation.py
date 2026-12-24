#!/usr/bin/env python3
"""Design validation: technical and legibility checks on a rendered ad.

Pass the PNG. If a `<png>.layout.json` from render.py sits beside it (or you
pass --layout), text-level checks run too. Checks:

  dimensions     exact pixel size for the format
  safe zones     text / logo / CTA inside platform UI-free areas (story, reel, tiktok, feed)
  type size      every text block above the minimum readable size at phone scale
  contrast       WCAG contrast of the letters as rendered (opacity, gradients, overlays included)
  overlap        letters of two text blocks touching (mark data-overlap if intended)
  cut-off text   text hidden, cropped by the canvas or by its own box
  assets         images, fonts or files that failed to load; pictures stretched out of proportion or blown up until soft
  logo           an element marked data-role="logo" exists
  profile grid   headline and logo still whole after Instagram's 3:4 profile-grid crop
  margins        text kept off the edges (unless marked data-bleed)
  copy load      total word count for a single ad
  copy errors    template variables, "undefined", garbled characters, placeholders, doubled words
  families       ≤2 font families; hierarchy ratio between the two largest sizes
  template look  centred image + headline above + logo below (all centred)
  image edge     a picture's own rectangle showing faintly against a smooth background
  clutter        edge density; thumbnail (360px) contrast and focus
Verdicts: PASS, CHECK (warnings), FAIL (errors), and NOT CHECKED when there is no layout map, because
text can't be verified without one. Exit code 1 on FAIL or NOT CHECKED, so it can gate exports.
A PASS covers these checks only. Still look at the export.

Examples:
  py design_validation.py exports/d1-1080x1350.png --placement feed
  py design_validation.py exports/d1-1080x1920.png --placement story --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, expand, is_thumb, load_image, parse_format, read_layout, scripts_in  # noqa: E402
from visual_analysis import analyze, colour_plan, contrast  # noqa: E402

# Unsafe bands as fractions of height/width. Checked 2026-12-15:
# story, reel: Meta Ads Guide, "14% of the top, 35% of the bottom and 6% on each side" (Instagram Stories and Reels)
#   https://www.facebook.com/business/ads-guide/update/image/instagram-story
# tiktok: 240px top, 660px bottom, 120px sides, 180px beside the buttons at the lower right; third-party measurement of TikTok's own
#   templates (manypixels.co). TikTok publishes templates, not numbers, and long captions need more room at the bottom.
# min_px is for a 1080-wide ad and scales with the width: a phone shows every ad about 390 points wide, whatever its pixels.
PLACEMENTS = {
    "feed": {"min_px": 24, "margin": 0.04},
    "story": {"top": 0.14, "bottom": 0.35, "right": 0.06, "left": 0.06, "min_px": 30, "margin": 0.05},
    "reel": {"top": 0.14, "bottom": 0.35, "right": 0.06, "left": 0.06, "min_px": 30, "margin": 0.05},
    "tiktok": {"top": 0.125, "bottom": 0.344, "right": 0.111, "left": 0.111, "rail": 0.167, "min_px": 30, "margin": 0.05},
    "reel-cover": {"top": 0.125, "bottom": 0.125, "min_px": 40, "margin": 0.05},
    "landscape": {"min_px": 24, "margin": 0.04},
}
IMPORTANT_ROLES = {"logo", "cta", "headline", "product", "legal"}


INDIC = re.compile(r"[\u0900-\u0DFF]")  # Devanagari, Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam, Sinhala
TO_ACT_ON = re.compile(r"[₹$€£]\s?\d|\d\s?% off|\b(?:rs|inr)\.? ?\d", re.I)
LOWERCASE = re.compile(r"[a-z]{2}")
PLACEHOLDER = re.compile(r"lorem ipsum|dolor sit|your (text|headline|logo|copy|brand) here|headline (goes )?here|^replace me$|\bTBC\b|\bXX\b|[₹$€£] ?XX+\b|(?-i:\bXXX+(?= ?%| [a-z]))", re.I)  # not the size XXL or Super Bowl XXX

# A letter's second and later bytes in UTF-8, as they look when a file is read in the Windows alphabet: \u20b9 becomes \u00e2\u201a\u00b9
_REST = "[" + "".join(re.escape(bytes([b]).decode("cp1252", "replace").replace("\ufffd", chr(b))) for b in range(0x80, 0xC0)) + "]"
# Copy that broke on its way into the design. (pattern, what it is)
BROKEN = [(re.compile(r"\{\{.*?\}\}|\$\{.*?\}|\{[a-z_]{2,}\}|%[sd]\b|<%"), "an unfilled template variable"),
          (re.compile(r"\b(undefined|NaN|null)\b|\[object Object\]"), "a value the page failed to fill in"),
          # AMANH\u00c3\u2026 in capitals and voil\u00e0\u00a0\u00bb are real words with a real sign after them
          (re.compile(f"(?<![A-Z\u00c0-\u00de])[\u00c2\u00c3]{_REST}|[\u00c2\u00c3](?![\u00a0\u00bb\u201d\u2026]){_REST}|\u00e0[\u00a1-\u00bf]{_REST}|\u00e2{_REST}{{2}}|\u00f0{_REST}{{3}}|\ufffd"),
           "garbled characters (wrong text encoding: save the file as UTF-8; a page also needs <meta charset=utf-8>)")]
DOUBLED = re.compile(r"\b(the|a|an|and|or|of|to|in|on|for|from|with|is|are|your|our)\s+\1\b", re.I)


def parse_css_color(s: str):
    m = re.match(r"rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)", s or "")
    if not m:
        return None, 1.0
    return tuple(float(m.group(i)) for i in (1, 2, 3)), float(m.group(4) or 1)


def bg_behind(arr: np.ndarray, box: dict, text_rgb) -> tuple:
    """Estimate background colour behind a text box: pixels in the box (plus padding) far from the text colour."""
    H, W, _ = arr.shape
    pad = max(4, int(box["h"] * 0.15))
    x0, y0 = max(0, box["x"] - pad), max(0, box["y"] - pad)
    x1, y1 = min(W, box["x"] + box["w"] + pad), min(H, box["y"] + box["h"] + pad)
    if x1 <= x0 or y1 <= y0:
        return None, None
    reg = arr[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32)
    if text_rgb is not None:
        d = np.linalg.norm(reg - np.array(text_rgb, dtype=np.float32), axis=1)
        far = reg[d > 60]
        if len(far) > 20:
            reg = far
    med = np.median(reg, axis=0)
    # worst-case background: the 10th percentile of contrast against the text colour
    if text_rgb is not None and len(reg) > 50:
        lum = reg @ np.array([0.2126, 0.7152, 0.0722])
        tl = np.dot(text_rgb, [0.2126, 0.7152, 0.0722])
        idx = np.argsort(np.abs(lum - tl))[: max(1, len(reg) // 10)]
        worst = reg[idx].mean(axis=0)
        return tuple(med), tuple(worst)
    return tuple(med), tuple(med)


def ghost_edge(arr: np.ndarray, box: dict, s: float) -> float:
    """Share of an image's border that shows as a faint straight step on a smooth field: the rectangle of a cut-out
    that was meant to melt into the background. Strong edges are ordinary crops and are ignored."""
    H, W = arr.shape[:2]
    a = arr.astype(np.float32).mean(axis=2)
    x0, y0, x1, y1 = (int(round(v * s)) for v in (box["x"], box["y"], box["x"] + box["w"], box["y"] + box["h"]))
    hits = total = 0
    for at, lo, hi, size, img in ((x0, y0, y1, W, a.T), (x1, y0, y1, W, a.T), (y0, x0, x1, H, a), (y1, x0, x1, H, a)):
        lo, hi = max(0, lo + 4), min(img.shape[1], hi - 4)
        if at < 12 or at > size - 12 or hi - lo < 120:
            continue
        one, two = img[at - 9:at - 2, lo:hi], img[at + 2:at + 9, lo:hi]
        step = one.mean(axis=0) - two.mean(axis=0)
        calm = (one.std(axis=0) < 2.2) & (two.std(axis=0) < 2.2)
        faint = calm & (np.abs(step) > 2.5) & (np.abs(step) < 40)
        sign = np.sign(np.median(step[faint])) if faint.any() else 0
        hits += int((faint & (np.sign(step) == sign)).sum())
        total += hi - lo
    return hits / total if total else 0.0


def covered(box, bands) -> float:
    """Largest share of the box that one band covers."""
    best = 0.0
    for _, (x0, y0, x1, y1) in bands:
        w = min(box["x"] + box["w"], x1) - max(box["x"], x0)
        h = min(box["y"] + box["h"], y1) - max(box["y"], y0)
        if w > 0 and h > 0:
            best = max(best, w * h / max(1, box["w"] * box["h"]))
    return best


def intersects(box, band, tol=0.0):
    x0, y0, x1, y1 = band
    box, band = {"x": box["x"] + tol, "y": box["y"] + tol, "w": box["w"] - 2 * tol, "h": box["h"] - 2 * tol}, (x0, y0, x1, y1)
    bx0, by0, bx1, by1 = box["x"], box["y"], box["x"] + box["w"], box["y"] + box["h"]
    x0, y0, x1, y1 = band
    return not (bx1 <= x0 or bx0 >= x1 or by1 <= y0 or by0 >= y1)


WIDTH = re.compile(r"\s+((ultra|extra|semi)\s*-?)?(condensed|expanded|extended|compressed|narrow|wide)$", re.I)


def families(texts: list) -> dict[str, set]:
    """Font families by the script they set. रातांबा in a Hindi face beside a Latin pair is that pair's partner, not a
    third voice, so each script has its own two. Prices and signs count with the ad's main script."""
    by: dict = {}
    for e in texts:
        for s in scripts_in(e.get("text", "")) or {None}:
            by.setdefault(s, set()).add(WIDTH.sub("", e["font_family"]))  # Mona Sans Condensed is Mona Sans
    signs = by.pop(None, set())
    main = "Latin" if "Latin" in by else max(by, key=lambda s: len(by[s]), default="this")
    if signs:
        by.setdefault(main, set()).update(signs)
    return by


def together(issues: list[dict]) -> list[dict]:
    """A wall of 120 chalked numbers is one finding: as 120 lines it hid the two real faults of that ad."""
    same, out = {}, []
    for i in issues:
        same.setdefault((i["level"], i["check"]), []).append(i)
    for k in same.values():
        names = [m.group() for i in k if (m := re.search(r'".+?"', i["msg"]))]
        out += k if len(names) < 6 else [{**k[0], "msg": f"{k[0]['msg']}. The same for {len(k) - 1} more: {', '.join(names[1:5])} ... (data-art if this is lettering in a drawing)"}]
    return out


def text_places(texts: list[dict], W: float) -> list[list[dict]]:
    """The spots where something stands to be read: lines close together, or a row of facts, are one. Logo, legal line and lettering in a drawing don't count."""
    groups = [[t] for t in texts if not t.get("art") and not t.get("inside") and t.get("role") not in ("legal", "logo") and t.get("text", "").strip()]

    def near(a, b):
        p, q = a["box"], b["box"]
        dx = max(p["x"], q["x"]) - min(p["x"] + p["w"], q["x"] + q["w"])
        dy = max(p["y"], q["y"]) - min(p["y"] + p["h"], q["y"] + q["h"])
        if abs(p["y"] - q["y"]) < .012 * W and abs(a["font_size"] - b["font_size"]) < .05 * a["font_size"]:
            return True  # one row of facts, however far apart
        if "headline" not in (a.get("role"), b.get("role")) and -dy > .5 * min(p["h"], q["h"]) and min(p["y"], q["y"]) > .9 * W:
            return True  # the row at the foot: price at the left, button at the right
        return dx < .14 * W and -dy > .5 * min(p["h"], q["h"]) or dx < .04 * W and dy < max(.055 * W, .6 * max(a["font_size"], b["font_size"]))
    i = 0
    while i < len(groups):
        j = next((j for j in range(i + 1, len(groups)) if any(near(a, b) for a in groups[i] for b in groups[j])), None)
        if j is None:
            i += 1
        else:
            groups[i] += groups.pop(j)
            i = 0
    for g in [g for g in groups if len(g) == 1 and g[0].get("role") == "cta"]:  # a button beside a block of two or three lines belongs to it
        b = g[0]["box"]
        for h in groups:
            if h is not g and not any(t.get("role") == "headline" for t in h) and min(t["box"]["y"] for t in h) - b["h"] < b["y"] < max(t["box"]["y"] + t["box"]["h"] for t in h):
                h += g
                groups.remove(g)
                break
    return groups


def lines_size(e: dict, lay: dict) -> float:
    """The type size a line height is judged by: a big line over a small one in the same text needs room for the middle of the two."""
    same = {t["font_size"] for t in lay["elements"] if t["kind"] == "text" and t.get("font_size") and t.get("line_height") and t["box"] == e["box"]}
    return sum(same) / len(same) if same else e["font_size"]


def validate(png: Path, fmt: str | None, placement: str, layout_path: Path | None) -> dict:
    im = load_image(str(png))
    W, H = im.size
    arr = np.asarray(im)
    P = PLACEMENTS[placement]
    issues: list[dict] = []

    def add(level, check, msg):
        issues.append({"level": level, "check": check, "msg": msg})

    if fmt:
        fw, fh = parse_format(fmt)
        if (W, H) != (fw, fh):
            if W > fw and abs(W / fw - H / fh) < 0.002:
                add("INFO", "dimensions", f"{W}x{H} is an @{W / fw:.3g}x export of {fmt}")
            else:
                add("ERROR", "dimensions", f"image is {W}x{H}, format needs {fmt}")
    s = W / (int(fmt.split("x")[0]) if fmt else W)  # export scale

    bands = []
    if P.get("top"):
        bands.append(("top UI", (0, 0, W, H * P["top"])))
    if P.get("bottom"):
        bands.append(("bottom UI", (0, H * (1 - P["bottom"]), W, H)))
    if P.get("left"):
        bands.append(("left margin", (0, 0, W * P["left"], H)))
    if P.get("right"):
        bands.append(("right margin", (W * (1 - P["right"]), 0, W, H)))
    if P.get("rail"):
        bands.append(("button column", (W * (1 - P["rail"]), H * 0.45, W, H)))
    tol = 0.003 * W  # Meta words its zones as "roughly"; don't fail on a pixel or two

    va = analyze(im, path=str(png))
    if va["complexity"] > 0.24:
        add("WARN", "clutter", f"edge density {va['complexity']} — busy at phone scale; simplify or add a calm zone for type")
    calm, three = colour_plan(im)
    stats = {"words": None, "calm": round(calm, 2), "three_colours": round(three, 2)}
    if calm < .2 and three < .3:  # 5 of our 7 ads that looked generated, 1 in 6 of the strong ones we studied
        add("WARN", "no colour plan", f"{calm:.0%} of the ad is calm and its three commonest colours cover {three:.0%}; strong ads have 44% and 44%. "
            "One thing less, a tighter crop, a calmer ground (sky, floor, cloth, one colour). Keep it if the place or the crowd is the idea")
    thumb = im.copy()
    thumb.thumbnail((360, 360))
    g = np.asarray(thumb.convert("L"), dtype=np.float32)
    if g.std() < 1.5:
        add("ERROR", "blank", "the image is practically one flat colour: nothing can be seen")
    elif g.std() < 28:
        add("WARN", "thumbnail", f"low thumbnail contrast (RMS {g.std():.0f}) — may vanish in feed")

    if layout_path is None:
        cand = png.with_suffix(".layout.json")
        layout_path = cand if cand.exists() else None
    if layout_path:
        lay = read_layout(layout_path)
        for im_ in lay.get("images", []):
            share = ghost_edge(arr, im_["box"], s)
            if share > 0.3:
                add("WARN", "image edge", f"the rectangle of {im_['src'].split('/')[-1] or 'an image'} shows faintly against the background ({share:.0%} of its border): cut it out, fade it, or match the two colours exactly")
        for p in lay.get("pictures", []):
            (x, y), wide = p["scale"], p["scale"][0] / p["scale"][1]
            if abs(wide - 1) > .03 and not p.get("art"):
                add("ERROR", "image", f"{p['name']} is stretched, {max(wide, 1 / wide) - 1:.0%} too {'wide' if wide > 1 else 'tall'}: keep its proportions (data-art if the distortion is the idea)")
            elif max(x, y) > 1.3:
                add("WARN", "image", f"{p['name']} is enlarged to {max(x, y):.0%} of its own pixels and looks soft: use a larger file, or show it smaller")
        if lay["canvas"]["w"] < 2 or lay["canvas"]["h"] < 2:
            add("ERROR", "blank", "the canvas has no size")
        texts = [e for e in lay["elements"] if e["kind"] == "text"]
        roles = [e for e in lay["elements"] if e["kind"] == "role"]
        # One wide drawing cut into carousel slides carries the other slides' lettering too: not part of this slide.
        # Only unmarked SVG text, wholly outside. A headline or logo pushed off the canvas is still an error.
        def elsewhere(e):
            b = e["box"]
            return e.get("svg") and not e.get("role") and (b["x"] >= W / s or b["x"] + b["w"] <= 0 or b["y"] >= H / s or b["y"] + b["h"] <= 0)
        away = [e for e in texts if elsewhere(e)]
        if away:
            texts = [e for e in texts if not elsewhere(e)]
            add("INFO", "panorama", f"{len(away)} lettering items lie wholly off this slide and were skipped")
        inner = [e for e in texts if e.get("inside")]  # words inside a smart object, CSS content or a form button: read, but their letters can't be measured
        texts, inner = [e for e in texts if not e.get("inside")], [e for e in inner if not e.get("art")]
        art = [e for e in texts if e.get("art") and not e.get("role")]
        for e in texts:
            if e.get("art") and e.get("role") in IMPORTANT_ROLES:
                add("INFO", "art", f"\"{e['text'][:24]}\" is marked as lettering in a drawing and as {e['role']}: the {e['role']} is always checked. If it is only part of the picture, give the layer another name")
        if art:
            texts = [e for e in texts if e not in art]
            add("INFO", "art", f"{len(art)} lettering items marked data-art (part of the picture) were not checked as copy; check by eye that they read as drawing, not as small print")
        sc = lambda b: {k: int(v * s) for k, v in b.items()}  # noqa: E731
        words = sum(e.get("words", 0) for e in texts if e.get("role") != "legal")
        stats["words"] = words
        if words > 25:
            add("WARN", "copy load", f"{words} words outside legal — single ads read best under ~25")
        spots = text_places(texts, lay["canvas"]["w"])
        if len(spots) > 4:  # headline, block, one tie and one more. On 24 December 2026 blind judges named scattered text more often than any other fault
            add("WARN", "text places", f"text stands in {len(spots)} places ({', '.join(chr(34) + g[0]['text'][:18].strip() + chr(34) for g in spots[:6])}): the eye has to hunt. "
                "One headline, one block with name, price and button, and one fact on the thing it is about; what belongs to them moves in, the rest goes")
        icons = [e for e in roles if e["role"] == "icon"]
        if len(icons) > 5:
            add("WARN", "icons", f"{len(icons)} icons: nobody reads more than five facts. Keep the two to four that decide")
        if icons and min(max(e["box"]["w"], e["box"]["h"]) for e in icons) < 38 * lay["canvas"]["w"] / 1080:
            add("WARN", "icons", f"an icon is {min(max(e['box']['w'], e['box']['h']) for e in icons):.0f}px: on a phone it is a speck. 44px or more, or leave it out")
        for script, fams in families(texts).items():
            if len(fams) > 2:
                add("WARN", "typography", f"{len(fams)} font families for {script} text ({', '.join(sorted(fams))}) — keep to 2")
        for pr in lay.get("problems", []):
            lvl = "ERROR" if pr["kind"] == "image" else "WARN"
            add(lvl, pr["kind"], (pr["what"] if re.search(" has no | is drawn in | can't be opened ", pr["what"]) else f"{pr['kind']} did not load: {pr['what']}" ))
        for o in lay.get("overlaps", []):
            if not o["ok"]:
                add("ERROR", "overlap", f"\"{o['a']}\" and \"{o['b']}\" touch or overlap")
        if not any(e["role"] == "logo" for e in roles):
            add("WARN", "logo", "no element marked data-role=\"logo\" — mark it so it can be checked, or confirm the ad is meant to run unbranded")
        head = max((e["font_size"] for e in texts if e.get("role") == "headline"), default=0)  # its lines may differ in size: one level
        sizes = sorted({round(head if e.get("role") == "headline" else e["font_size"]) for e in texts if e.get("role") not in ("logo", "price") or len(texts) < 3 or e["font_size"] > head}, reverse=True)
        if len(sizes) >= 2 and sizes[0] / max(sizes[1], 1) < 1.5:
            add("WARN", "hierarchy", f"largest type {sizes[0]}px vs next {sizes[1]}px — ratio {sizes[0]/sizes[1]:.1f}, aim ≥2")
        if len(sizes) > 5:
            add("WARN", "hierarchy", f"{len(sizes)} distinct type sizes — consolidate to ~3 levels")
        if sizes and sizes[0] * s < 0.045 * W:
            add("WARN", "headline size", f"the largest type is {sizes[0]}px: at 200 px wide, where people first see the ad, it is under 9 px and can't be read")
        mx = P["margin"] * W
        unit = lay["canvas"]["w"] / 1080
        smallest = P["min_px"] * unit
        if any("measured" not in e for e in texts):
            add("WARN", "old layout map", "the layout map has no letter measurements, so overlap and hidden text were not checked; re-render with render.py")
        def words_of(e, label):  # what the words alone can tell
            if e["font_size"] < smallest - .5 and e.get("role") != "legal":
                add("ERROR", "type size", f"{label} is {e['font_size']:.0f}px, about {e['font_size'] / unit * .361:.0f} points on a phone (min {smallest:.0f}px for {placement} at this width)")
            elif e["font_size"] < smallest * 0.75:
                add("WARN", "type size", f"legal {label} at {e['font_size']:.0f}px is very small")
            elif e["font_size"] < 32 * unit and e.get("role") != "legal" and TO_ACT_ON.search(e["text"]):
                add("WARN", "type size", f"{label} holds the price at {e['font_size']:.0f}px, {e['font_size'] / unit * .361:.0f} points on a phone: people act on this line, give it {32 * unit:.0f}px or more")
            if e["font_size"] >= 100 * unit and e.get("tracking", 0) > .004 and LOWERCASE.search(e["text"]):
                add("WARN", "letter spacing", f"{label}: its {e['font_size']:.0f}px letters stand {e['tracking'] * 1000:.0f}/1000 wider than the font sets them, so the word falls apart. Large small letters want -10 to -40")
            if PLACEHOLDER.search(e["text"]):
                add("ERROR", "placeholder", f"{label} looks like leftover placeholder copy")
            for pat, what in BROKEN:
                if pat.search(e["text"]):
                    add("ERROR", "broken copy", f"{label} contains {what}")
            if DOUBLED.search(e["text"]):
                add("WARN", "typo", f"{label} repeats a word: \"{DOUBLED.search(e['text']).group(0)}\"")
        for e in inner:
            words_of(e, f"\"{e['text'][:40]}\"")
        if inner:
            more = f" and {len(inner) - 2} more" if len(inner) > 2 else ""
            hint = "([art] in the layer's name if it is lettering in a drawing)" if lay.get("app") == "photoshop" else "(data-art if it is lettering in a drawing)"
            add("WARN", "smart object" if lay.get("app") == "photoshop" else "drawn text", ", ".join(f"\"{e['text'][:40]}\"" for e in inner[:2]) + more + f" inside {inner[0]['inside']}: read as copy, but contrast and cropping can't be measured there; look, or keep it live text {hint}")
        for e in texts:
            b = sc(e["box"])
            label = f"\"{e['text'][:40]}\""
            words_of(e, label)
            need = 3.0 if e["font_size"] >= 48 * unit or (e["font_size"] >= 37 * unit and int(e.get("font_weight", 400)) >= 700) else 4.5
            m = e.get("measured")
            if m and not m["visible"]:
                add("ERROR", "contrast", f"{label} can't be seen: fully transparent or covered by something")
            elif m:
                under = m["share_below_3" if need == 3.0 else "share_below_4_5"]
                if e.get("faint") and any(o is not e and o["text"] == e["text"] and not o.get("faint") for o in texts):  # an echo of a line that reads elsewhere may vanish altogether
                    add("INFO", "faint", f"{label} is a repeat of a line that can be read elsewhere, so it may fade")
                elif e.get("faint") and need == 3.0 and under <= .6:  # some letters nearly gone on purpose, in a big line that still reads
                    if under > .05:
                        add("INFO", "faint", f"{under:.0%} of {label} is meant to be hard to read: cover those letters and check that the ad still makes sense")
                elif m["contrast"] < need - 0.05:
                    add("ERROR", "contrast", f"{label} contrast {m['contrast']}:1 vs background (needs {need}:1)")
                elif under > 0.25:
                    add("ERROR", "contrast", f"{under:.0%} of {label} is under {need}:1 (drops to {m['contrast_low']}:1)")
                elif need == 4.5 and m.get("grey_steps", 255) < 125 and m.get("uneven", 0) >= 2.5:  # dark letters on paving pass the ratio, and blind judges called them faint. Only a warning: soft folds of a pink cloth measure the same and read well
                    add("WARN", "small print", f"{label} is {m['contrast']}:1 and may still drown on a phone: letters and ground are {m['grey_steps']} of 255 grey steps apart, on a restless ground. Look at it at phone size; if it sinks, use light letters, a calmer place or larger type")
                elif under > 0.05:
                    add("WARN", "contrast", f"{under:.0%} of {label} is under {need}:1 (drops to {m['contrast_low']}:1)")
                elif m.get("lost_letter", 0) >= .5 and not e.get("overlap_ok"):
                    add("WARN", "contrast", f"a letter of {label} at {m['lost_at'][0]},{m['lost_at'][1]} can't be read: the ground there has nearly its colour. Move or shorten the line")
            else:  # layout map made by hand or by an older render.py: estimate from CSS colour and the pixels around it
                rgb, alpha = parse_css_color(e.get("color", ""))
                med, worst = bg_behind(arr, b, rgb) if rgb else (None, None)
                if rgb and med:
                    k = alpha * float(e.get("opacity", 1))
                    ink = [t * k + g_ * (1 - k) for t, g_ in zip(rgb, med)]
                    c_med = contrast(ink, med)
                    if c_med < need:
                        add("ERROR", "contrast", f"{label} contrast about {c_med}:1 vs background (needs {need}:1)")
                    elif contrast(ink, worst) < need * 0.75:
                        add("WARN", "contrast", f"{label} drops to about {contrast(ink, worst)}:1 over part of its background")
                else:
                    add("WARN", "contrast", f"couldn't measure the contrast of {label}; re-render with render.py")
            if m and m["visible"] and m.get("hidden_letters", 0) > (.2 if e.get("faint") and e.get("overlap_ok") else .04) and not e.get("bleed"):  # tagged [faint] [overlap]: somebody stands before a letter on purpose, and the line above has said how much is gone
                add("ERROR", "hidden text", f"{m['hidden_letters']:.0%} of the letters in {label} can't be seen: something covers or crops them")
            elif e.get("under_box", 0) > 0.04 and not e.get("overlap_ok") and not e.get("bleed"):
                add("ERROR", "hidden text", f"{e['under_box']:.0%} of the letters in {label} sit partly under another box (a button or panel over a line?)")
            elif (e.get("cut") or e.get("cut_at")) and not e.get("overlap_ok") and not e.get("bleed"):
                what = f"the tail of \"{e['cut'][0]}\"" if e.get("cut") else f"part of a letter at {e['cut_at'][0]},{e['cut_at'][1]}"
                add("ERROR", "hidden text", f"{what} in {label} is cut off by the box of the next line, a highlight or a panel. Make that box lower, paint it behind the letters, or give the lines more room")
            if e.get("blur", 0) > 0.03 * (e.get("font_size") or 1e9) and not e.get("overlap_ok"):
                soft = e["blur"] / e["font_size"]
                add("ERROR" if soft > 0.08 else "WARN", "blur", f"{label} is blurred by {e['blur']:g}px, {soft:.0%} of its size; if the blur is the idea, mark it data-overlap and check it at thumbnail size")
            # Indic vowel signs reach far above and below the line: at Latin leading they touch the next line.
            # Measured on 24 Devanagari fonts (December 2026): marks need 1.15-1.45 x the font size, most about 1.2.
            if INDIC.search(e["text"]) and e.get("line_height") and (e.get("lines") or 1) >= 1.6:
                lh = e["line_height"] / e["font_size"]
                if lh < 1.2:
                    add("ERROR" if lh < 1.1 else "WARN", "leading", f"{label} is set at {lh:.2f} line height; Indic vowel marks of one line touch the next below about 1.2 (more for Martel, Eczar, Gotu, Poppins)")
            elif e.get("line_height") and e.get("font_size") and (e.get("lines") or 1) >= 1.6 and e["line_height"] < .7 * lines_size(e, lay) and not e.get("overlap_ok"):
                # capitals are .7 of the size high; the tightest of 346 finished texts is set at .8
                add("ERROR", "leading", f"the lines of {label} are printed over each other: line height {e['line_height'] / lines_size(e, lay):.2f} of the type size")
            if INDIC.search(e["text"]) and abs(e.get("tracking") or 0) > .01:
                add("ERROR", "tracking", f"{label} has letter-spacing {e['tracking']:+.2f}em; in Indic scripts it breaks the joined headline bar into pieces (use 0)")
            if e.get("clipped") and not e.get("bleed"):
                add("ERROR", "clip", f"{label} is cut off by its own container")
            off = max(-b["x"], b["x"] + b["w"] - W)
            r, em = e.get("reach"), e["font_size"] * s
            high = max(-r[0] * s, r[1] * s - H) > .03 * em if r else max(-b["y"], b["y"] + b["h"] - H) > .3 * em
            if (off > 0.02 * W or high) and not e.get("bleed"):
                add("ERROR", "clip", f"{label} runs off the canvas; mark data-bleed if the crop is intended")
            if not e.get("bleed"):
                k = {n: v * s for n, v in m["ink"].items()} if m and m.get("ink") else b  # the letters, not their empty line box
                if k["x"] < mx or k["y"] < mx or k["x"] + k["w"] > W - mx or k["y"] + k["h"] > H - mx:
                    add("WARN", "margins", f"{label} sits within {P['margin']:.0%} of the edge — intentional? mark data-bleed if so")
            seen = {n: v * s for n, v in m["ink"].items()} if m and m.get("ink") else b
            for name, band in bands:
                if intersects(seen, band, tol):
                    add("ERROR", "safe zone", f"{label} overlaps {placement} {name}")
        for e in roles:
            if e["role"] in IMPORTANT_ROLES and e["role"] != "product":
                b = sc(e["box"])
                # bare text was already checked on its visible letters; a button's or logo's own shape still counts
                if any(t.get("role") == e["role"] and (e["role"] in ("headline", "legal") or (abs(t["box"]["x"] - e["box"]["x"]) < 3 and t["box"]["w"] > 0.97 * e["box"]["w"])) for t in texts):
                    continue
                for name, band in bands:
                    if intersects(b, band, tol):
                        add("ERROR", "safe zone", f"{e['role']} overlaps {placement} {name}")
            elif e["role"] == "product" and not e.get("bleed") and covered(sc(e["box"]), bands) > 0.3:
                add("WARN", "safe zone", f"{covered(sc(e['box']), bands):.0%} of the product sits under {placement} UI — move it, or mark data-bleed if intended")
        # Instagram's profile grid shows the centre 3:4 of every post, of a carousel its first slide (seen on live profiles, December 2026)
        if placement in ("feed", "story", "reel", "reel-cover") and abs(W / H - 0.75) > 0.005 and (lay.get("slide") or [1])[0] == 1:
            gw, gh = (H * 0.75, H) if W / H > 0.75 else (W, W / 0.75)
            x0, y0 = (W - gw) / 2, (H - gh) / 2
            biggest = max(texts, key=lambda e: e["font_size"], default=None)
            for e in texts + [r for r in roles if r["role"] == "logo"]:
                if e.get("bleed") or not (e is biggest or e.get("role") in ("headline", "logo")) or (e.get("text") and e.get("role") == "logo" and any(r["role"] == "logo" for r in roles)):
                    continue
                m = e.get("measured")
                k = {n: v * s for n, v in m["ink"].items()} if m and m.get("ink") else sc(e["box"])
                cut = max(x0 - k["x"], k["x"] + k["w"] - (W - x0), y0 - k["y"], k["y"] + k["h"] - (H - y0))
                if cut > tol:
                    what = f"\"{e['text'][:40]}\"" if e.get("text") else "the logo"
                    add("WARN", "profile grid", f"Instagram's 3:4 profile grid cuts {cut:.0f}px off {what}; safe area is x {x0:.0f}-{W - x0:.0f}, y {y0:.0f}-{H - y0:.0f}")
        # template look: image/product centred, headline above it, logo below it, all centred
        prod = next((e for e in roles if e["role"] == "product"), None)
        head = max(texts, key=lambda e: e["font_size"], default=None)
        logo = next((e for e in roles if e["role"] == "logo"), None)
        if prod and head and logo:
            cxp = (prod["box"]["x"] + prod["box"]["w"] / 2) / lay["canvas"]["w"]
            cxh = (head["box"]["x"] + head["box"]["w"] / 2) / lay["canvas"]["w"]
            cxl = (logo["box"]["x"] + logo["box"]["w"] / 2) / lay["canvas"]["w"]
            if all(abs(c - 0.5) < 0.05 for c in (cxp, cxh, cxl)) and head["box"]["y"] < prod["box"]["y"] < logo["box"]["y"]:
                add("WARN", "template look", "centred product + headline above + logo below — the banned default; justify or recompose")
    else:
        add("WARN", "layout", "no layout map, so text, contrast and safe zones were NOT checked (render with render.py to get one)")

    issues = together(issues)
    errors = sum(1 for i in issues if i["level"] == "ERROR")
    warns = sum(1 for i in issues if i["level"] == "WARN")
    return {"file": str(png), "size": [W, H], "placement": placement, "errors": errors, "warnings": warns,
            "issues": issues, "visual": {k: va[k] for k in ("complexity", "negative_space", "focus", "palette", "reading")},
            "stats": stats, "verdict": "FAIL" if errors else "NOT CHECKED" if not layout_path else ("CHECK" if warns else "PASS")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("png", nargs="+")
    ap.add_argument("--format", help="expected WxH (default: inferred from the layout map, else skipped)")
    ap.add_argument("--placement", choices=list(PLACEMENTS), help="default: story for 9:16, landscape for wide, else feed")
    ap.add_argument("--layout", help="layout JSON (default: <png>.layout.json)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    any_err = False
    if a.format:
        parse_format(a.format)
    for p in expand(a.png):
        if is_thumb(p):
            continue
        png = Path(p)
        lp = Path(a.layout) if a.layout else None
        fmt = a.format
        lay_file = lp or png.with_suffix(".layout.json")
        if not fmt and lay_file.exists():
            fmt = read_layout(lay_file).get("format")
        from PIL import Image
        with Image.open(png) as im:
            r = im.width / im.height
        placement = a.placement or ("story" if r < 0.6 else "landscape" if r > 1.3 else "feed")
        res = validate(png, fmt, placement, lp)
        any_err |= res["verdict"] in ("FAIL", "NOT CHECKED")
        if a.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(f"\n{res['verdict']}  {png}  ({res['size'][0]}x{res['size'][1]}, {placement}) — "
                  f"{res['errors']} errors, {res['warnings']} warnings")
            for i in res["issues"]:
                print(f"  [{i['level']}] {i['check']}: {i['msg']}")
            v = res["visual"]
            print(f"  visual: complexity {v['complexity']}, negative space {v['negative_space']:.0%}, "
                  f"focus {v['focus']['thirds_cell']} — {'; '.join(v['reading'])}")
    sys.exit(1 if any_err else 0)


if __name__ == "__main__":
    cli(main)
