#!/usr/bin/env python3
"""The headline on the real photograph, before anything is built: which line, which face, which place.

  py check.py sketch <job> "It cuts the grass while you sleep" --picture assets/scene.png --small "Otto|from €890|See it mow"
  py check.py sketch <job> "First line" "Second line" "Third line" --picture a.png --picture b.png      # ideas side by side, a picture each
  options: --faces "Anton-Regular,GeneralSans-Bold" (otherwise six kinds that are installed)  --size 1080x1920  --ground "#0e3b2c" (no picture)

It finds the calm places of the picture, sets the line there as large as it fits, and in every other sketch
larger, over quiet texture too, in light or dark taken from the picture. It puts name, price and
button into one block, and shows all of it on one sheet at the size of a phone. Under it, for each: the text() call to start from. "/" in a line
is a break you want. A sketch: spacing, grading and depth come in the build.
"""
from __future__ import annotations

import argparse
import colorsys
import html
import json
import math
import re
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, parse_format  # noqa: E402

KINDS = {  # common faces of six kinds; one of each that is installed is tried, others for the next ad
    "narrow": "Anton|Bebas Neue|Oswald|League Gothic|Barlow Condensed|Mona Sans Condensed|Franklin Gothic Demi Cond|Big Shoulders Display|Avenir Next Condensed|Tw Cen MT Condensed Extra Bold|Impact",
    "plain": "Neue Montreal|General Sans|Inter Tight|Archivo|Satoshi|Mona Sans|Manrope|Helvetica Neue|Work Sans|Franklin Gothic Medium|Segoe UI|Arial",
    "fine serif": "Playfair Display|DM Serif Display|Nyght Serif|Instrument Serif|Bodoni MT|Bodoni 72|Didot|Frank Ruhl Libre|Noto Serif Display|Baskerville Old Face|High Tower Text",
    "book serif": "Source Serif 4|EB Garamond|Newsreader|PT Serif|Libre Baskerville|Garamond|Palatino Linotype|Palatino|Constantia|Georgia",
    "round or slab": "Recoleta|Rubik|Fredoka|Baloo 2|Rockwell|Roboto Slab|Zilla Slab|Bookman Old Style|American Typewriter|Cooper Black|Poppins",
    "wide or geometric": "Mona Sans Expanded|Unbounded|Syne|Outfit|Urbanist|Futura|Jost|Montserrat|Plus Jakarta Sans|Century Gothic|Tw Cen MT"}
WEAK = {"a", "an", "the", "of", "to", "for", "in", "on", "at", "and", "or", "is", "it", "its", "your", "our", "my", "with", "by", "as", "der", "die", "das", "ein", "eine", "und", "im", "le", "la", "les", "un", "une", "et", "de"}
INDIC = re.compile(r"[\u0900-\u0DFF]")  # letter-spacing breaks their headline bar
CELL = 15  # px of the picture at 540 wide


def installed(line: str, wanted: str | None) -> list[dict]:
    import find_fonts
    families, _ = find_fonts.find(line)
    every = {s["postscript"].lower(): {**s, "family": k} for k, v in families.items() for s in v}
    if wanted:
        out = []
        for n in (x.strip() for x in wanted.split(",") if x.strip()):
            hit = every.get(n.lower()) or next((max(v, key=lambda s: (s["weight"] <= 800, s["weight"])) | {"family": k} for k, v in families.items() if k.lower() == n.lower()), None)
            if not hit:
                raise ValueError(f"no installed face {n} with all letters of \"{line}\": find_fonts.py \"{line}\" lists those that have them")
            out.append(hit)
        return out
    out, turn = [], zlib.crc32(line.encode())
    for i, (kind, names) in enumerate(KINDS.items()):
        have = [n for n in names.split("|") if n in families and not all(find_fonts.TRIAL.search(f"{n} {s['style']}") for s in families[n])]
        if have:
            n = have[(turn >> (4 * i)) % min(len(have), 5)]
            real = [s for s in families[n] if "italic" not in s["style"].lower() and "oblique" not in s["style"].lower() and not find_fonts.TRIAL.search(s["style"])] or families[n]
            heavy = 400 if kind in ("fine serif", "book serif") else 700
            out.append({**min(real, key=lambda s: (abs(s["weight"] - heavy), s["postscript"])), "family": n, "kind": kind})
    if len(out) < 4:  # another script: the families with most weights that have the letters
        for k, v in [x for x in sorted(families.items(), key=lambda kv: -len(kv[1])) if x[0] not in {f["family"] for f in out}][:6 - len(out)]:
            out.append({**min(v, key=lambda s: abs(s["weight"] - 700)), "family": k})
    return out


def breaks(line: str) -> list[str]:
    """The line on one to five rows, each as even as it gets, never ending a row on "the" or between a number and its unit if it can be helped."""
    if "/" in line or "\n" in line:
        return [re.sub(r"\s*[/\n]\s*", "\n", line.strip())]
    w, out = line.split(), []
    for k in range(1, min(5, len(w)) + 1):
        best = (1e9, [])

        def cut(i, left, rows):
            nonlocal best
            if left == 1:
                rows = rows + [w[i:]]
                n = [len(" ".join(r)) for r in rows]
                bad = sum((max(n) - x) ** 2 for x in n) + 40 * sum(r[-1].lower().strip(",.") in WEAK or r[-1][-1].isdigit() for r in rows[:-1]) + 60 * sum(x[-1] in ".?!" for r in rows for x in r[:-1]) - 20 * sum(r[-1][-1] in ",.?!:" for r in rows[:-1])
                if bad < best[0]:
                    best = (bad, rows)
                return
            for j in range(i + 1, len(w) - left + 2):
                cut(j, left - 1, rows + [w[i:j]])
        cut(0, k, [])
        out.append("\n".join(" ".join(r) for r in best[1]))
    return out


def ground(picture: Path | None, W: int, H: int, colour: str, across: float, down: float) -> Image.Image:
    if not picture:
        return Image.new("RGB", (W, H), colour)
    im = Image.open(picture).convert("RGB")
    k = max(W / im.width, H / im.height)
    im = im.resize((max(W, round(im.width * k)), max(H, round(im.height * k))), Image.LANCZOS)
    x, y = round((im.width - W) * across), round((im.height - H) * down)
    return im.crop((x, y, x + W, y + H))


def survey(im: Image.Image) -> dict:
    """Which patches are calm, how light they are, and the picture's own light, dark and accent."""
    a = im.resize((540, round(540 * im.height / im.width)), Image.LANCZOS)
    g = a.convert("L")
    fine, wide = (np.asarray(g.filter(ImageFilter.GaussianBlur(r)), np.float32) for r in (1.5, 14))
    h, w = a.height // CELL, a.width // CELL
    cells = lambda x: x[:h * CELL, :w * CELL].reshape(h, CELL, w, CELL).transpose(0, 2, 1, 3).reshape(h, w, -1)  # noqa: E731
    light = cells(np.asarray(g, np.float32)).mean(2)
    rough = cells(fine - wide).std(2) / np.maximum(cells(wide).mean(2), 25) * 100
    px = np.asarray(a.resize((180, max(1, round(180 * a.height / a.width)))), np.float32).reshape(-1, 3)
    order = np.argsort(px @ [.299, .587, .114])
    n = max(1, len(px) // 20)

    def tint(c, to):  # the picture's own hue, light or dark enough to read
        hh, l_, s = colorsys.rgb_to_hls(*(c / 255))
        return "#%02x%02x%02x" % tuple(round(255 * v) for v in colorsys.hls_to_rgb(hh, to, min(s, .35)))
    hsv = np.array([colorsys.rgb_to_hsv(*(p / 255)) for p in px])
    strong = (hsv[:, 1] > .45) & (hsv[:, 2] > .35)
    accents = []
    for b in np.argsort(-np.bincount((hsv[strong, 0] * 18).astype(int) % 18, minlength=18)):
        m = strong & ((hsv[:, 0] * 18).astype(int) % 18 == b)
        if (m.mean() > .004 or hsv[m, 1].max(initial=0) > .7 and m.mean() > .0015) and len(accents) < 3:
            best = px[m][np.argsort(-hsv[m, 1] * hsv[m, 2])[:max(1, m.sum() // 4)]].mean(0)
            accents.append(("#%02x%02x%02x" % tuple(int(v) for v in best), round(float(m.mean()), 3)))
    return {"rough": rough > 4, "level": np.clip(rough, 0, 20) / 20, "light": light, "pale": tint(px[order[-n:]].mean(0), .95), "deep": tint(px[order[:n]].mean(0), .1), "accents": accents}


def total(a: np.ndarray) -> np.ndarray:
    return np.pad(a.astype(np.float64), ((1, 0), (1, 0))).cumsum(0).cumsum(1)


def cover(s: dict, spots: list[dict], W: int) -> np.ndarray:
    u, t = W / (540 / CELL), np.zeros_like(s["rough"])
    for c in spots:
        t[max(0, int(c["y"] / u) - 1):math.ceil((c["y"] + c["h"]) / u) + 1, max(0, int(c["x"] / u) - 1):math.ceil((c["x"] + c["w"]) / u) + 1] = True
    return t


def places(s: dict, shapes: list[tuple[str, float, float]], W: int, H: int, top: float, foot: float, other=(), keep: float = 0, big: bool = False) -> list[dict]:
    """The best spot for one line, or the best away from others: shapes are (rows, width, height) of the words at 100 px. Large, on calm patches of one brightness. keep: height left free for name and price.
    big: a third of the width at least, also over quiet texture such as a ceiling, water or a wall, never over faces and detail."""
    u = W / (540 / CELL)
    V = total(s["level"])
    R, L, L2 = total(s["rough"]), total(s["light"]), total(s["light"] ** 2)
    rows, cols = s["rough"].shape
    m = max(1, math.ceil(.06 * W / u))
    y0, y1 = max(m, math.ceil(top / u)), min(rows - m, math.floor((H - foot) / u))
    T = total(cover(s, list(other), W)) if other else None
    found = []
    for text, w100, h100 in shapes:
        size = min((cols - 2 * m) * u / w100 * 100, .30 * W)
        while size >= (.09 if big else .055) * W:
            w, h = math.ceil(w100 * size / 100 / u), math.ceil(h100 * size / 100 / u)
            if h <= y1 - y0 - keep / u and w <= cols - 2 * m:
                box = lambda A: A[y0 + h:y1 + 1, m + w:cols - m + 1] - A[y0:y1 + 1 - h, m + w:cols - m + 1] - A[y0 + h:y1 + 1, m:cols - m + 1 - w] + A[y0:y1 + 1 - h, m:cols - m + 1 - w]  # noqa: E731,B023
                busy, mean = box(R) / (w * h), box(L) / (w * h)
                uneven = np.sqrt(np.maximum(box(L2) / (w * h) - mean ** 2, 0)) / 255
                middle = np.abs(mean - 128) / 128  # neither black nor white letters stand well on mid grey
                score = math.log(size) - 8 * busy - 2.2 * uneven - .5 * (1 - middle) if not big else 2.4 * math.log(size) - 9 * box(V) / (w * h) - 1.5 * uneven - .5 * (1 - middle)
                if T is not None:
                    score = score - 50 * (box(T) > 0)
                y, x = np.unravel_index(int(np.argmax(score)), score.shape)
                found.append({"text": text, "size": size, "x": (x + m) * u, "y": (y + y0) * u, "w": w100 * size / 100, "h": h100 * size / 100, "busy": float(busy[y, x]), "mean": float(mean[y, x]), "score": float(score[y, x])})
            size *= .9
    return [max(found, key=lambda f: f["score"])] if found and max(f["score"] for f in found) > -20 else []


def css(face: dict, i: int) -> str:
    return f"@font-face{{font-family:f{i};src:url('{Path(face['file']).resolve().as_uri()}')}}"


def draw(job: Path, lines: list[str], pictures: list[Path], faces: str | None, size: str, small: str, colour: str, at: tuple[float, float], out: Path) -> tuple[Path, list[str]]:
    from playwright.sync_api import sync_playwright
    import render
    W, H = parse_format(size)
    story = H / W > 1.6
    top, foot = (.14 * H, .35 * H) if story else (0, 0)
    ims = [ground(p, W, H, colour, *at) for p in (pictures or [None])]
    S = [survey(im) for im in ims]
    many = len(lines) > 1 or len(ims) > 1
    combos = [(ln, ims.index(im)) for ln in lines for im in ims] if len(lines) == 1 or len(ims) == 1 else [(ln, min(i, len(ims) - 1)) for i, ln in enumerate(lines)]
    per = max(1, min(6, 9 // len(combos)))
    cells, said = [], []
    with sync_playwright() as p:
        b = render.launch_browser(p)
        g = b.new_page(viewport={"width": 1800, "height": 1200})
        f = out.with_suffix(".html")
        out.parent.mkdir(parents=True, exist_ok=True)
        for ln, k in combos:
            n = per if many else 8
            F = installed(ln, faces)[:n]
            f.write_text("<meta charset=utf-8><style>" + "".join(css(x, i) for i, x in enumerate(F)) + "</style>", encoding="utf-8")
            g.goto(f.resolve().as_uri())
            forms = breaks(ln)
            measured = g.evaluate("""async ([forms, faces, gap]) => { const out = [], c = document.createElement('canvas').getContext('2d'); c.font = '100px serif';
              for (let i = 0; i < faces.length; i++) { try { await document.fonts.load('100px f' + i, forms[0]); } catch (e) { out.push(null); continue; } const s = document.createElement('span'); s.style.cssText = `font:100px f${i};font-variation-settings:${faces[i]};position:absolute;white-space:pre;letter-spacing:${gap}`;
                document.body.append(s); out.push(forms.map(t => Math.max(...t.split('\\n').map(r => { s.textContent = r; return s.getBoundingClientRect().width; })))); s.remove(); } return out; }""",
                                  [forms, [vary(x) for x in F], "0" if INDIC.search(ln) else "-.02em"])
            for face in [x for x, m in zip(F, measured) if m is None]:  # one damaged font file took the whole sheet down
                said.append(f"left out: the browser can't read {face['postscript']} ({Path(face['file']).name}). Photoshop may still set it: look there")
            F, measured = [x for x, m in zip(F, measured) if m], [m for m in measured if m]
            for i, face in enumerate(F):
                lead = 1.0 if face.get("kind", "").endswith("serif") else .94 if ln != ln.upper() else .9
                if INDIC.search(ln):
                    lead = 1.25
                shapes = [(t, w, 100 * (.74 + lead * t.count("\n") + .16)) for t, w in zip(forms, measured[i])]
                big = i % 2 == 1  # every other face large: beside the calmest place, what the line can do when it leads
                spots = big and places(S[k], shapes, W, H, top, foot, keep=.17 * W if small else 0, big=True) or places(S[k], shapes, W, H, top, foot, keep=.17 * W if small else 0)
                for _ in range(0 if many or i else 2):  # the first face also in the next best places
                    spots += places(S[k], shapes, W, H, top, foot, spots, .17 * W if small else 0)
                for j, sp in enumerate(spots):
                    cells.append({**sp, "face": face, "picture": k, "lead": lead, "line": ln, "other": j})
        cells = sorted(cells, key=lambda c: c["other"] > 0)[:9]
        for n, c in enumerate(cells, 1):
            s = S[c["picture"]]
            c["color"] = s["pale"] if c["mean"] < 140 else s["deep"]
            c["accent"] = s["accents"][0][0] if s["accents"] else c["color"]
            block(c, s, small, W, H, top, foot)
        f.write_text(page(cells, ims, W, H, out), encoding="utf-8")
        g.goto(f.resolve().as_uri())
        g.evaluate("document.fonts.ready")
        g.locator("#s").screenshot(path=str(out), type="jpeg", quality=88)
        b.close()
    for n, c in enumerate(cells, 1):
        rows = c["text"].replace("\n", "\\n").replace('"', '\\"')
        where = "" if c["busy"] <= .12 else f"  <- {c['busy']:.0%} of the ground under it is restless: another crop, another picture, or words on a plain field"
        said.append(f"{n}. text(\"headline | {c['line'].split()[0].lower()}\", \"{rows}\", {c['x']:.0f}, {c['y']:.0f}, {{font: \"{c['face']['postscript']}\", size: {c['size']:.0f}, leading: {c['size'] * c['lead']:.0f}, tracking: {0 if INDIC.search(c['line']) else -20}, color: \"{c['color']}\"}});{where}")
    for i, s in enumerate(S):
        name = f"{pictures[i].name}: " if pictures else ""
        acc = ", ".join(f"{h} ({share:.1%} of it)" for h, share in s["accents"]) or "none: a quiet picture, let the letters be the only strong thing"
        said.append(f"{name}{(~s['rough']).mean():.0%} calm. Light {s['pale']}, dark {s['deep']}. Colours in it strong enough for an accent: {acc}")
    for x in out.parent.glob(out.stem + "-ground-*.jpg"):
        x.unlink()
    f.unlink()
    return out, said


def vary(face: dict) -> str:
    return ", ".join(f"'{k}' {v:g}" for k, v in face["axes"].items()) or "normal"


def block(c: dict, s: dict, small: str, W: int, H: int, top: float, foot: float):
    """Name, price and button as one block: under the line where there is room, else in the next calm place."""
    c["small"] = []
    if not small:
        return
    parts, z = [x.strip() for x in small.split("|") if x.strip()], .034 * W
    rows, button = parts[:-1] if len(parts) > 1 else parts, parts[-1] if len(parts) > 1 else None
    w, h = max(len(x) for x in parts) * z * .55 + z, len(rows) * z * 1.3 + (z * 2.2 if button else 0)
    u = W / (540 / CELL)
    under = (c["x"], c["y"] + c["h"] + z)
    y, x = int(under[1] / u), int(c["x"] / u)
    part = s["rough"][y:y + math.ceil(h / u), x:x + math.ceil(w / u)]
    if under[1] + h > H - max(foot, .06 * W) or part.size == 0 or part.mean() > .12:
        under = beside(s, w, h, W, H, top, foot, cover(s, [c], W), c["x"]) or under
    light = s["light"][int(under[1] / u):int((under[1] + h) / u) + 1, int(under[0] / u):int((under[0] + w) / u) + 1]
    c["small"], c["button"], c["at"] = rows, button, under
    c["ink"] = s["pale"] if (light.mean() if light.size else c["mean"]) < 140 else s["deep"]


def beside(s, w, h, W, H, top, foot, taken, line_up):
    """The calmest place for the block clear of the headline; on the headline's own edge or the margin if that is nearly as calm."""
    u = W / (540 / CELL)
    R, L, T = total(s["rough"]), s["light"], total(taken)
    rows, cols = s["rough"].shape
    m, a, b = max(1, math.ceil(.06 * W / u)), math.ceil(w / u), math.ceil(h / u)
    best = None
    for y in range(max(m, math.ceil(top / u)), min(rows - m, math.floor((H - foot) / u)) - b + 1):
        for x in range(m, cols - m - a + 1):
            if T[y + b, x + a] - T[y, x + a] - T[y + b, x] + T[y, x]:
                continue
            v = (R[y + b, x + a] - R[y, x + a] - R[y + b, x] + R[y, x]) / (a * b) + L[y:y + b, x:x + a].std() / 150 - y / rows * .1 + .06 * (x not in (m, cols - m - a, round(line_up / u)))
            if best is None or v < best[0]:
                best = (v, (x * u, y * u))
    return best[1] if best else None


def page(cells, ims, W, H, out) -> str:
    k = min(430 / W, 560 / H)
    cols = 3 if len(cells) in (3, 5, 6, 9) else 4 if len(cells) > 4 else len(cells)
    names = []
    for i, im in enumerate(ims):
        p = out.with_name(f"{out.stem}-ground-{i}.jpg")
        im.resize((round(W * k * 1.5), round(H * k * 1.5)), Image.LANCZOS).save(p, quality=88)
        names.append(p.name)
    esc = lambda t: html.escape(t)  # noqa: E731
    body = ""
    for n, c in enumerate(cells, 1):
        z = c["size"] * k
        body += f"<figure><div class=ad style=\"width:{W * k:.0f}px;height:{H * k:.0f}px;background-image:url('{names[c['picture']]}')\">"
        body += (f"<div style=\"left:{c['x'] * k:.1f}px;top:{(c['y'] - c['size'] * (c['lead'] - .74) / 2) * k:.1f}px;font:{z:.1f}px/{c['lead']} g{n};font-variation-settings:{vary(c['face'])};letter-spacing:{0 if INDIC.search(c['line']) else '-.02em'};color:{c['color']};white-space:pre\">{esc(c['text'])}</div>")
        if c["small"]:
            q = .034 * W * k
            pill = f"<b style=\"display:inline-block;margin-top:{q * .5:.1f}px;padding:{q * .45:.1f}px {q * .9:.1f}px;background:{c['ink']};color:{'#111' if c['ink'] == '#ffffff' or int(c['ink'][1:3], 16) > 128 else '#fff'}\">{esc(c['button'])}</b>" if c.get("button") else ""
            body += f"<div style=\"left:{c['at'][0] * k:.1f}px;top:{c['at'][1] * k:.1f}px;font:600 {q:.1f}px/1.3 Arial;color:{c['ink']};white-space:pre\">{'<br>'.join(map(esc, c['small']))}<br>{pill}</div>"
        body += f"</div><figcaption>{n} &nbsp;{esc(c['face']['family'])} {esc(c['face']['style'])}{', another place' if c['other'] else ''}</figcaption></figure>"
    fonts = "".join(css(c["face"], i).replace(f"font-family:f{i}", f"font-family:g{i}") for i, c in enumerate(cells, 1))
    return (f"<meta charset=utf-8><style>{fonts}body{{margin:0;background:#808080}}#s{{display:inline-grid;grid-template-columns:repeat({cols},auto);gap:14px 18px;padding:16px}}figure{{margin:0}}"
            f".ad{{position:relative;overflow:hidden;background-size:cover}}.ad>div{{position:absolute}}figcaption{{font:15px Arial;color:#fff;padding-top:5px}}</style><div id=s>{body}</div>")


ASK = ("Read each as a stranger, for two seconds: what is offered, and what does the line say about this picture? Strike every line you had to work out, then keep the face that sounds like the brand, "
       "not the loudest. Other faces: --faces \"Name-Bold,Name-Italic\". All 48 kinds you have: find_fonts.py \"your words\" --sheet. None fits? The line or the picture is wrong, not the font.")


def main(argv=None, job=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lines", nargs="+")
    ap.add_argument("--picture", action="append", default=[])
    ap.add_argument("--faces")
    ap.add_argument("--small", default="", help="\"name|price|button\": one block, the last part is the button")
    ap.add_argument("--size", default="1080x1350")
    ap.add_argument("--ground", default="#e9e4da")
    ap.add_argument("--at", default="50,50", help="which part of a picture to keep, per cent across, down")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if len(a.lines) > 9 or len(a.lines) * max(1, len(a.picture)) > 9 and len(a.lines) != len(a.picture):
        raise ValueError("nine sketches fit on a sheet: fewer lines or pictures")
    pics = [q if q.is_file() else (job or Path()) / q for q in map(Path, a.picture)]
    if miss := [str(p) for p in pics if not p.is_file()]:
        raise ValueError(f"no picture {', '.join(miss)}")
    x, y = (float(v) / 100 for v in a.at.split(","))
    out, said = draw(job, a.lines, pics, a.faces, a.size, a.small, a.ground, (x, y), a.out or (job / "concepts" if job else Path()) / "sketch.jpg")
    print("\n".join(said) + f"\nLook at {out.as_posix()}. {ASK}")


if __name__ == "__main__":
    cli(main)
