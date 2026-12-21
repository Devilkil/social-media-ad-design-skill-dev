#!/usr/bin/env python3
"""Anti-AI-slop check: the tells that make an ad read as generated or templated, in copy and in the HTML/CSS.

  py slop_check.py designs/x.html                 checks the copy inside the design and its styling
  py slop_check.py --text "Elevate your mornings"  checks a line of copy
  py slop_check.py concepts/concepts.md            checks headlines and body copy in a text file
  py slop_check.py exports/x.layout.json           uses the rendered text, fonts and colours
  py slop_check.py exports/x.png                    looks at the rendered pixels (palette, gradients, symmetry) plus its layout map
Add --json for machine output. Exit 1 when the score reaches 6 (clearly generic), else 0.

Each finding has a weight: 3 = almost always generic, 2 = usually, 1 = only in quantity. It flags habits, not
taste: a gradient or a centred layout can be the idea. Remove what you can't defend, and say why you kept the rest.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, expand, is_thumb  # noqa: E402

# Copy tells. (pattern, weight, why)
COPY = [
    (r"\belevat(e|es|ing)\b", 3, "'elevate' is the most common AI ad verb"),
    (r"\bunlock(s|ing)?\b", 2, "'unlock' is a stock benefit verb"),
    (r"\bunleash", 3, "'unleash' is a stock benefit verb"),
    (r"\bredefin(e|es|ing)\b", 2, "'redefine' claims without showing"),
    (r"\bgame[- ]?changer", 3, "cliché"),
    (r"\bseamless(ly)?\b", 2, "'seamless' is filler"),
    (r"\bnext level\b|\blevel up\b", 2, "cliché"),
    (r"\blike never before\b", 3, "cliché"),
    (r"\bwhere \w+(?: \w+)? meets \w+", 3, "'where X meets Y' formula"),
    (r"\b(more|not) (than )?just an?\b", 2, "'not just a…' formula (crowded in real estate and food)"),
    (r"\bembrac(e|es|ing)\b", 2, "'embrace' is filler"),
    (r"\bignite", 2, "'ignite' is filler"),
    (r"\btransform(s|ing)? your\b", 2, "'transform your' formula"),
    (r"\brevolutioni[sz]", 2, "'revolutionise' claims without showing"),
    (r"\bcutting[- ]edge\b|\bstate[- ]of[- ]the[- ]art\b|\binnovative\b", 2, "empty superlative"),
    (r"\bperfect blend\b|\bsymphony of\b|\btapestry\b", 3, "AI cliché"),
    (r"\bsay (goodbye|hello) to\b", 2, "'say goodbye to' formula"),
    (r"\bit'?s time to\b", 1, "'it's time to' is weak"),
    (r"\bthe future of\b", 2, "'the future of' is vague"),
    (r"\bindulge\b", 1, "'indulge' is food-ad filler"),
    (r"\bdive into\b|\bdelve\b", 3, "AI tell"),
    (r"\bin a world where\b", 3, "trailer cliché"),
    (r"\bdiscover the\b|\bexperience the\b", 1, "'discover/experience the' is weak"),
    (r"\byour (journey|story) (starts|begins)\b", 3, "cliché"),
    (r"\bcrafted (for|with)\b|\bdesigned for you\b", 1, "vague 'crafted for'"),
    (r"\bpremium quality\b|\bhigh[- ]quality\b|\bbest[- ]in[- ]class\b", 2, "claim with no proof"),
    (r"\bready to [a-z ]+\?", 2, "rhetorical 'Ready to…?' opener"),
    (r"\bfeel the difference\b|\btaste the difference\b", 2, "cliché"),
    (r"\bshop now\b|\blearn more\b", 1, "default button text; often no CTA is better"),
]
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2728\u2B50\u2705\U0001F680]")

# Styling tells in HTML/CSS. (pattern, weight, why)
CSS = [
    (r"linear-gradient\([^)]*(#(?:6|7|8|9|a)[0-9a-f]{2}[c-f][0-9a-f]{2}|purple|violet|indigo|#(?:4f46e5|6366f1|7c3aed|8b5cf6|a855f7))", 3, "purple/indigo gradient: the default AI palette"),
    (r"backdrop-filter\s*:\s*blur", 3, "glassmorphism"),
    (r"background-clip\s*:\s*text", 2, "gradient text"),
    (r"text-shadow\s*:\s*0 0 \d+px", 2, "glow text"),
    (r"animation\s*:[^;]*(float|pulse|bounce)", 1, "decorative motion"),
]
DEFAULT_FONTS = {"inter", "poppins", "montserrat", "roboto", "open sans", "lato", "arial", "helvetica", "system-ui", "sans-serif"}


def copy_findings(text: str):
    out = []
    low = text.lower()
    for pat, w, why in COPY:
        for m in re.finditer(pat, low):
            out.append({"area": "copy", "weight": w, "found": text[m.start():m.end()], "why": why})
    em = EMOJI.findall(text)
    if em:
        out.append({"area": "copy", "weight": 2 if len(em) > 1 else 1, "found": "".join(em[:5]), "why": "emoji in ad copy"})
    if text.count("!") >= 2:
        out.append({"area": "copy", "weight": 1, "found": f"{text.count('!')} exclamation marks", "why": "shouting"})
    if len(re.findall(r"\u2014", text)) >= 3:
        out.append({"area": "copy", "weight": 1, "found": "many em dashes", "why": "AI rhythm"})
    for m in re.finditer(r"\b(\w+), (\w+),? and (\w+)\b", text):
        if all(re.search(r"(ful|ive|ous|less|able|ant|ent|ing|ed|ish)$|^(bold|fresh|pure|smooth|rich|clean|simple|modern|smart|fast|easy)$", x.lower()) for x in m.groups()):
            out.append({"area": "copy", "weight": 2, "found": m.group(0), "why": "list of three adjectives"})
    return out


def css_findings(html: str):
    out = []
    low = html.lower()
    for pat, w, why in CSS:
        n = len(re.findall(pat, low))
        if n:
            out.append({"area": "style", "weight": w, "found": f"{n}x", "why": why})
    radius = [int(x) for x in re.findall(r"border-radius\s*:\s*(\d+)px", low)]
    if len([r for r in radius if r >= 16]) >= 2 and "box-shadow" in low:
        out.append({"area": "style", "weight": 2, "found": "rounded cards with shadows", "why": "looks like a web page, not an ad"})
    pills = re.findall(r"border-radius\s*:\s*(?:999|9999|100|50)px", low)
    if pills:
        out.append({"area": "style", "weight": 1, "found": f"{len(pills)} pill shape(s)", "why": "pill buttons and badges read as UI"})
    fams = {f.strip().strip("'\"").lower() for m in re.findall(r"font-family\s*:\s*([^;}\"]+)", low) for f in m.split(",")[:1]}
    fams |= {f.replace("+", " ").lower() for f in re.findall(r"family=([A-Za-z+]+)", html)}
    if fams and fams <= DEFAULT_FONTS:
        out.append({"area": "type", "weight": 2, "found": ", ".join(sorted(fams)), "why": "only default UI fonts: no type voice chosen"})
    centred = len(re.findall(r"text-align\s*:\s*center", low)) + len(re.findall(r"(justify-content|align-items|place-items)\s*:\s*center", low))
    if centred >= 4:
        out.append({"area": "layout", "weight": 1, "found": f"{centred} centring rules", "why": "everything centred is the default layout"})
    if len(set(re.findall(r"#[0-9a-f]{6}\b", low))) > 12:
        out.append({"area": "colour", "weight": 1, "found": f"{len(set(re.findall(r'#[0-9a-f]{6}', low)))} colours", "why": "too many colours"})
    return out


def layout_findings(d: dict):
    out = []
    els = [e for e in d.get("elements", []) if e.get("kind") == "text" and not e.get("art")]
    fams = {(e.get("font_family") or "").lower() for e in els}
    if fams and fams <= DEFAULT_FONTS:
        out.append({"area": "type", "weight": 2, "found": ", ".join(sorted(fams)), "why": "only default UI fonts"})
    if els and sum(e.get("align") == "center" for e in els) / len(els) > 0.8 and len(els) >= 3:
        out.append({"area": "layout", "weight": 1, "found": "all text centred", "why": "default layout"})
    return out, " \n".join(e.get("text", "") for e in els)


def image_findings(path: Path):
    """Look at the rendered pixels: the visual habits of generated ads, measured, not guessed."""
    import numpy as np
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB")
    if min(im.size) < 64:
        raise ValueError(f"image is too small to check ({im.width}x{im.height})")
    im.thumbnail((360, 360))
    a = np.asarray(im).astype(float) / 255
    hsv = np.asarray(im.convert("HSV")).astype(float)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    out = []
    sat = s > .35
    if sat.mean() > .15 and ((h > 245) & (h < 300) & sat).sum() / sat.sum() > .35:
        out.append({"area": "colour", "weight": 2, "found": "violet/indigo dominates", "why": "the default AI-ad palette"})
    g = np.asarray(im.convert("L").filter(ImageFilter.FIND_EDGES)).astype(float) / 255
    flat = g < .02
    corners = [a[:20, :20].mean((0, 1)), a[:20, -20:].mean((0, 1)), a[-20:, :20].mean((0, 1)), a[-20:, -20:].mean((0, 1))]
    spread = max(np.abs(c1 - c2).sum() for c1 in corners for c2 in corners)
    H, W = a.shape[:2]
    def smooth_ramp(line):  # colour changes a lot along the line, in small even steps
        d = np.abs(np.diff(line, axis=0)).sum(1)
        tot = np.abs(line[-1] - line[0]).sum()
        chroma = lambda c: c.max() - c.min()
        # a colour-to-colour blend (not a photo's light fall-off or a vignette)
        return tot > .3 and chroma(line[0]) > .25 and chroma(line[-1]) > .25 and d.max() < tot / 4 and d.sum() < tot * 2.2
    k = np.linspace(0, 1, 48)
    diag = np.array([a[int(x * (H - 1)), int(x * (W - 1))] for x in k])
    vert = np.array([a[int(x * (H - 1)), 4] for x in k])
    top = np.array([a[4, int(x * (W - 1))] for x in k])
    if flat.mean() > .55 and spread > .3 and (smooth_ramp(diag) or smooth_ramp(vert) or smooth_ramp(top)):
        out.append({"area": "colour", "weight": 2, "found": "smooth full-frame gradient", "why": "a gradient standing in for an idea"})
    sym = 1 - np.abs(a - a[:, ::-1, :]).mean() * 4
    if sym > .9:
        out.append({"area": "layout", "weight": 1, "found": f"mirror-symmetric ({sym:.2f})", "why": "centred template composition"})
    busy = g.mean()
    glow = ((v > .92) & (s > .25)).mean()
    if glow > .12 and busy < .05:
        out.append({"area": "image", "weight": 1, "found": "large soft glows", "why": "neon-glow look"})
    return out


def visible_text(html: str) -> str:
    t = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", html)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"&nbsp;|&amp;|&#\d+;", " ", t)


def check(path=None, text=None):
    f = []
    if text is not None:
        f += copy_findings(text)
    if path:
        p = Path(path)
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            f += image_findings(p)
            lay = p.with_name(p.stem + ".layout.json")
            if lay.exists():  # render.py writes the text and fonts next to the PNG
                lf, txt = layout_findings(json.loads(lay.read_text(encoding="utf-8")))
                f += lf + copy_findings(txt)
            raw = None
        else:
            raw = p.read_text(encoding="utf-8")
        if raw is None:
            pass
        elif p.suffix == ".json":
            lf, txt = layout_findings(json.loads(raw))
            f += lf + copy_findings(txt)
        elif p.suffix in (".html", ".htm", ".svg"):
            f += css_findings(raw) + copy_findings(visible_text(raw))
        else:
            f += copy_findings(raw)
    score = sum(x["weight"] for x in f)
    verdict = "GENERIC" if score >= 6 else "CHECK" if score >= 3 else "CLEAN"
    return {"file": str(path) if path else None, "score": score, "verdict": verdict, "findings": f}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--text")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.files and a.text is None:
        ap.error("give a file or --text")
    res = ([check(text=a.text)] if a.text is not None else []) + [check(p) for p in expand(a.files) if not is_thumb(p)]
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for r in res:
            print(f"{r['verdict']} (score {r['score']})  {r['file'] or 'text'}")
            for x in sorted(r["findings"], key=lambda x: -x["weight"]):
                print(f"   {x['weight']}  {x['area']:6} {x['found'][:50]:<30} {x['why']}")
    sys.exit(1 if any(r["score"] >= 6 for r in res) else 0)


if __name__ == "__main__":
    cli(main)
