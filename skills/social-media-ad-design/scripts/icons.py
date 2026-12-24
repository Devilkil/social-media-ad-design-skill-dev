#!/usr/bin/env python3
"""Icons, hand marks and paper shapes for the facts of an ad: which one fits, and how to place it.

  py icons.py "Battery lasts 12 hours, 5 km to the station, free returns"   # the icons that fit each fact
  py icons.py --brief <job>/research/brief.md                                # the facts of the brief that an icon could carry
  py icons.py --svg clock,bed-double,circle --pen 1.6                        # the drawings themselves, to paste into HTML or Figma
  py icons.py --all                                                          # every name

In Photoshop the kit draws them by name: icon("icon | 12 h", "clock", x, y, 64, {color: INK}), facts() a whole row, mark("mark | price", "circle",
price) round a word, callout() a line from a part to its label (references/editable-output.md §1).
221 line icons are from Lucide (ISC and MIT licences, icons-LICENSE.txt); the 20 marks and shapes were drawn for this skill.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, read_words  # noqa: E402

UNITS = [(r"\d\s*(?:h|hrs?)\b|\b\d{1,2}(?::\d\d|\.\d\d)?\s*(?:am|pm)\b|\b\d{1,2}:\d\d\b", "hours"), (r"\d\s*min\b|minutes?\b", "minutes"), (r"\d\s*(?:km|miles?)\b", "km"),
         (r"\d\s*(?:kg|g)\b", "kg"), (r"\d\s*(?:ml|l|litres?|liters?)\b", "litre"), (r"\d\s*(?:cm|mm)\b", "cm"), (r"\d\s*(?:m²|m2|sqm|sq\.? ?(?:ft|m)|qm)", "sqm"), (r"\bbhk\b", "bedroom"),
         (r"\d\s*°|\bdegrees?\b", "temperature"), (r"%\s*off\b|\boff\b", "discount"), (r"[₹$€£]\s?\d|\d\s?[₹€£]|\brs\.? ?\d", "price"), (r"\d\s*(?:w|kw|kwh|v)\b", "watt"), (r"\d\s*mah\b", "battery"),
         (r"\d\s*(?:gb|tb)\b", "gb"), (r"\d\s*mp\b", "megapixel"), (r"\bspf\b", "spf"), (r"\bkm/h\b|\bkmh\b|\bkph\b|\bmph\b", "speed"),
         (r"\b(?:jan|feb|mar|apr|may|june?|july?|aug|sep|oct|nov|dec)[a-z]*\.? \d|\d(?:st|nd|rd|th)?\.? (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", "date")]
DULL = set("a an and are as at be by for from has have in into is it its of on or our per that the this to up we with you your free all any every each only most very can do does will than them they their one new".split()) - {"free"}

AMOUNT = {"free", "day", "hour", "minute", "year", "km", "date", "month"}  # in "returns within 30 days" the return is the fact


def drawings() -> dict:
    return json.loads(Path(__file__).with_name("icons.json").read_text(encoding="utf-8"))


def stem(w: str) -> str:
    return w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w


def words(t: str) -> list[str]:
    return [stem(w) for w in re.findall(r"[^\W\d_]{2,}(?:-[^\W\d_]+)*", t.lower()) if w not in DULL]


def phrases(text: str) -> list[str]:
    """A text cut into its single facts. 4.8 kg, ₹1,249 and 10:30 stay whole."""
    return [p.strip(" -*•\"'“”") for p in re.split(r"(?<!\d)[.,:](?!\d)|(?<=\d)[.,:](?=\s|$)|[.,:](?=\s)|[;\n|()•·]|\s[-–—]\s|\s(?:and|und|plus|with)\s", text) if len(p.strip()) > 2]


def fits(phrase: str, icons: dict, n: int = 3) -> list[tuple[str, float]]:
    """The icons that say it, best first. A word many icons share counts for less; a unit (km, h, ₹) counts like a word."""
    own = {k: ({stem(w) for w in k.split("-")}, {stem(w) for w in v["w"].split()}) for k, v in icons.items()}
    common: dict = {}
    for a, b in own.values():
        for w in a | b:
            common[w] = common.get(w, 0) + 1
    said = set(words(phrase)) | {stem(u) for pat, u in UNITS if re.search(pat, phrase, re.I)}
    said |= {part for w in said for part in w.split("-") if len(part) > 4}
    got = {k: sum((1.4 if w in a else 1) * (.6 if w in AMOUNT else 1) / math.sqrt(common[w]) for w in said if w in a | b) for k, (a, b) in own.items()}
    best = sorted(((k, round(v, 2)) for k, v in got.items() if v > .3), key=lambda x: -x[1])
    return [x for x in best if x[1] >= .55 * best[0][1]][:n]


FACT = re.compile(r"\d[\d.,:]*|\b(?:two|three|four|five|six|seven|eight|nine|ten|twelve|free|(?:level|class|grade) (?-i:[A-Z]))\b", re.I)


def of_brief(text: str, most: int = 6) -> list[tuple[str, list[str]]]:
    """The facts in a brief an icon could carry: a number, a level or something free in them, and a drawing that says it. Each fact once,
    in its shortest wording. Not the format, the budget or the phone number."""
    icons, out = drawings()["icons"], []
    for p in phrases(text):
        p = re.sub(r"^(?:the|a|an|our) ", "", p)
        said = {x.lower() for x in FACT.findall(p)}
        if not said or len(p.split()) > 12 or re.search(r"\d{3,4}\s?[x×]\s?\d{3,4}|https?:|@|\+\d{2}|\d{7}|\b(?:instagram|feed|story|format|post|ad|audience|aged?|slides?)\b", p, re.I):
            continue
        f = [x for x in fits(p, icons, 2) if x[1] > .4]
        same = next((o for o in out if o[2] & said), None)
        if same and (not f or len(p) >= len(same[0])):
            continue
        if f and same:
            out[out.index(same)] = (p, [k for k, _ in f], said)
        elif f:
            out.append((p, [k for k, _ in f], said))
    return [(p, k) for p, k, _ in out][:most]


def svg(name: str, d: dict, size: int, pen: float, colour: str) -> str:
    if name in d["icons"]:
        return (f'<svg data-icon="{name}" viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="{colour}" stroke-width="{pen:g}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                f'<path d="{d["icons"][name]["d"]}"/></svg>')
    if name not in d["marks"]:
        raise ValueError(f"no drawing called {name}: py icons.py \"what the fact says\", or --all")
    m = d["marks"][name]
    w, h = m["size"]
    return (f'<svg data-mark="{name}" viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}" preserveAspectRatio="none" fill="{colour}" fill-rule="evenodd" aria-hidden="true">'
            + "".join(f'<path d="{x}"/>' for x in m["d"]) + "</svg>")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("facts", nargs="*", help="the facts in plain words, separated by commas")
    ap.add_argument("--brief", help="read the facts from this file")
    ap.add_argument("--svg", metavar="NAMES", help="print these as SVG, names separated by commas")
    ap.add_argument("--size", type=int, default=64, help="px, for --svg")
    ap.add_argument("--pen", type=float, default=1.6, help="width of the line on a field of 24: 1.3 beside light type, 2 beside bold")
    ap.add_argument("--color", default="currentColor")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    d = drawings()
    if a.all:
        print("icons: " + ", ".join(d["icons"]) + "\nmarks: " + "; ".join(f"{k} ({v['w']})" for k, v in d["marks"].items()))
    elif a.svg:
        print("\n".join(svg(n.strip(), d, a.size, a.pen, a.color) for n in a.svg.split(",") if n.strip()))
    elif a.brief:
        got = of_brief(read_words(Path(a.brief)))
        print("\n".join(f"{p}: {', '.join(k)}" for p, k in got) or "no fact with a number in this brief: icons would be decoration, leave them out")
    elif a.facts:
        for p in phrases(", ".join(a.facts)):
            f = fits(p, d["icons"])
            print(f"{p}: " + (", ".join(k for k, _ in f) or "no icon says this. Let the number or the word stand alone"))
    else:
        raise ValueError("say the facts (\"12 hours, free returns\"), or use --brief, --svg or --all")


if __name__ == "__main__":
    cli(main)
