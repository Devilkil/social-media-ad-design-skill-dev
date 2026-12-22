#!/usr/bin/env python3
"""Brand memory: what each client has fixed, approved, rejected and taught you, kept between jobs.

Stored per brand in ~/.social-media-ad-design/brands/<brand>.json (SMAD_HOME moves it), never inside the skill.

  py brand_memory.py init "Mitti Nursery" --colours "#e8643a,#2b170e,#f6efe2" --fonts "Young Serif,Nanum Pen Script" \
        --voice "dry, warm, a little dark" --avoid "elevate,green thumb,plant parent"
  py brand_memory.py feedback "Mitti Nursery" "Too cute. They want the gardener's honesty, not jokes." --verdict reject --campaign diwali-25 --tags tone
  py brand_memory.py rule "Mitti Nursery" "Never show a pot without soil on it"
  py brand_memory.py approve "Mitti Nursery" --campaign graveyard --what "plant labels as gravestones; Young Serif headline top left"
  py brand_memory.py result "Mitti Nursery" --campaign graveyard --what "price in the headline vs a question" --a 412/19800 --b 268/20100
        a real test: clicks (or sales) / people shown, for A and B. Says whether the difference is real or could be luck
  py brand_memory.py brief "Mitti Nursery"         short summary to read before any new job (costs few tokens)
  py brand_memory.py check "Mitti Nursery" exports/x.layout.json [more…]   fonts, colours and banned words against memory
  py brand_memory.py list

check exits 1 on a breach of a fixed rule (wrong font, colour far from the palette, a banned word).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import USER_DIR, cli, expand, read_json, read_layout  # noqa: E402

DIR = USER_DIR / "brands"
EDGE_L, EDGE_R = r"(?<![\w\u0900-\u0dff])", r"(?![\w\u0900-\u0dff])"  # \b misses Indian words that end in a vowel sign


def slug(name: str) -> str:
    # letters, digits and the vowel signs that belong to them, in any script: मिट्टी and माटी are different clients
    name = unicodedata.normalize("NFC", name).lower()
    s = re.sub(r"-+", "-", "".join(c if unicodedata.category(c)[0] in "LMN" else "-" for c in name)).strip("-")
    if not s:
        raise ValueError("brand name needs letters or digits")
    return s


def path(name):
    return DIR / f"{slug(name)}.json"


def load(name, must=True):
    p = path(name)
    if not p.exists():
        if must:
            raise ValueError(f"no memory for {name!r}; start one with: brand_memory.py init \"{name}\"")
        return {"name": name, "fixed": {"colours": [], "fonts": [], "avoid_words": [], "voice": "", "logo": ""},
                "rules": [], "approved": [], "feedback": []}
    return read_json(p)


def save(d):
    DIR.mkdir(parents=True, exist_ok=True)
    p = path(d["name"])
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)
    return p


def split(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]


def hex_rgb(h):
    h = h.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"colour {h!r} must be a hex value like #e8643a")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgba(s):
    m = re.findall(r"[\d.]+", s or "")
    return tuple(int(float(x)) for x in m[:3]) if len(m) >= 3 else None


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** .5


def cmd_init(a):
    d = load(a.brand, must=False)
    f = d["fixed"]
    if a.colours:
        [hex_rgb(c) for c in split(a.colours)]
        f["colours"] = split(a.colours)
    for k, v in (("fonts", a.fonts), ("avoid_words", a.avoid)):
        if v:
            f[k] = split(v)
    for k, v in (("voice", a.voice), ("logo", a.logo)):
        if v:
            f[k] = v
    print(f"saved {save(d)}")


def cmd_feedback(a):
    d = load(a.brand)
    d["feedback"].append({"date": str(date.today()), "campaign": a.campaign or "", "verdict": a.verdict,
                          "note": a.note, "tags": split(a.tags)})
    save(d)
    print(f"{len(d['feedback'])} feedback notes for {d['name']}")


def cmd_rule(a):
    d = load(a.brand)
    if a.text not in d["rules"]:
        d["rules"].append(a.text)
    save(d)
    print(f"{len(d['rules'])} rules for {d['name']}")


def cmd_approve(a):
    d = load(a.brand)
    d["approved"].append({"date": str(date.today()), "campaign": a.campaign or "", "what": a.what})
    save(d)
    print(f"{len(d['approved'])} approved pieces for {d['name']}")


def verdict(a: str, b: str) -> tuple[str, bool]:
    """Two-sided test of two rates given as hits/shown. A small sample can't teach anything, so say so."""
    def rate(s):
        m = re.fullmatch(r"\s*(\d[\d,]*)\s*/\s*(\d[\d,]*)\s*", s)
        x, n = (int(g.replace(",", "")) for g in m.groups()) if m else (0, 0)
        if not n or x > n:
            raise ValueError(f"write {s!r} as clicks/people shown, e.g. 412/19800")
        return x, n
    (xa, na), (xb, nb) = rate(a), rate(b)
    pa, pb, pool = xa / na, xb / nb, (xa + xb) / (na + nb)
    se = math.sqrt(pool * (1 - pool) * (1 / na + 1 / nb))
    p = math.erfc(abs(pa - pb) / se / math.sqrt(2)) if se else 1.0
    line = f"A {pa:.2%}, B {pb:.2%}"
    if xa + xb < 20:
        return f"{line}: too few responses to tell ({xa + xb}; wait for at least 20)", False
    if p < .05:
        hi, lo, w = (pa, pb, "A") if pa > pb else (pb, pa, "B")
        return f"{line}: {w} won" + (f", {hi / lo - 1:.0%} better" if lo else "") + f" (chance of luck {'under 0.1%' if p < .001 else f'{p:.1%}'})", True
    need = 7.85 * (pa * (1 - pa) + pb * (1 - pb)) / (pa - pb) ** 2 if pa != pb else 0
    more = f"; a gap this size needs about {float(f'{need:.2g}'):,.0f} people per ad" if need > max(na, nb) else ""
    return f"{line}: no clear winner, could be luck{more}", False


def cmd_result(a):
    d = load(a.brand)
    text, clear = verdict(a.a, a.b)
    d.setdefault("results", []).append({"date": str(date.today()), "campaign": a.campaign or "", "what": a.what, "result": text, "clear": clear})
    save(d)
    print(text)


def cmd_brief(a):
    d = load(a.brand)
    f = d["fixed"]
    out = [f"# {d['name']}: brand memory"]
    if f.get("colours"):
        out.append(f"Colours: {', '.join(f['colours'])}")
    if f.get("fonts"):
        out.append(f"Fonts: {', '.join(f['fonts'])}")
    if f.get("voice"):
        out.append(f"Voice: {f['voice']}")
    if f.get("logo"):
        out.append(f"Logo: {f['logo']}")
    if f.get("avoid_words"):
        out.append(f"Never say: {', '.join(f['avoid_words'])}")
    if d["rules"]:
        out += ["Rules:"] + [f"- {r}" for r in d["rules"]]
    rej = [x for x in d["feedback"] if x["verdict"] == "reject"][-a.last:]
    ok = [x for x in d["feedback"] if x["verdict"] != "reject"][-a.last:]
    if rej:
        out += ["Rejected before (don't repeat):"] + [f"- {x['date']} {x['campaign']}: {x['note']}" for x in rej]
    if ok:
        out += ["Liked or asked for:"] + [f"- {x['date']} {x['campaign']}: {x['note']}" for x in ok]
    won = [x for x in d.get("results", []) if x["clear"]][-a.last:]
    if won:
        out += ["Proved with real people (outranks opinions, also ours):"] + [f"- {x['what']}: {x['result']}" for x in won]
    if d["approved"]:
        out += ["Approved work (keep the system, don't copy the execution):"] + [f"- {x['campaign']}: {x['what']}" for x in d["approved"][-a.last:]]
    tags = {}
    for x in d["feedback"]:
        for t in x["tags"]:
            tags[t] = tags.get(t, 0) + 1
    rep = [t for t, n in tags.items() if n >= 2]
    if rep:
        out.append(f"Raised more than once: {', '.join(rep)}. Treat these as rules.")
    print("\n".join(out))


def cmd_check(a):
    d = load(a.brand)
    f = d["fixed"]
    pal = [hex_rgb(c) for c in f.get("colours", [])]
    fonts = {x.lower() for x in f.get("fonts", [])}
    same = lambda t: unicodedata.normalize("NFC", t).lower()  # noqa: E731  ज़ typed as one character or as two
    avoid = [same(w) for w in f.get("avoid_words", [])]
    bad = 0
    for p in expand(a.layouts):
        L = read_layout(p)
        issues = []
        for e in L.get("elements", []):
            if e.get("kind") != "text" or not e.get("text"):
                continue
            fam = (e.get("font_family") or "").lower()
            if fonts and fam not in fonts and not e.get("art") and not e.get("inside"):  # inside a smart object the face isn't known
                issues.append(("ERROR", f"font {e['font_family']} isn't a brand font: \"{e['text'][:40]}\""))
            c = rgba(e.get("color"))
            if pal and c and min(dist(c, q) for q in pal) > a.tolerance and not e.get("art"):
                issues.append(("WARN", f"text colour rgb{c} is off the palette: \"{e['text'][:40]}\""))
            low = same(e["text"])
            for w in avoid:
                if re.search(EDGE_L + re.escape(w) + EDGE_R, low):
                    issues.append(("ERROR", f"banned word \"{w}\" in \"{e['text'][:50]}\""))
        if not any(e.get("role") == "logo" for e in L.get("elements", [])):
            issues.append(("WARN", "no element marked data-role=logo"))
        bad += any(l == "ERROR" for l, _ in issues)
        print(f"{'FAIL' if any(l == 'ERROR' for l, _ in issues) else 'PASS'}  {p}")
        for l, m in issues:
            print(f"   {l}  {m}")
    if d["rules"]:
        print("Also check by eye: " + "; ".join(d["rules"]))
    sys.exit(1 if bad else 0)


def cmd_list(a):
    for p in sorted(DIR.glob("*.json")) if DIR.exists() else []:
        d = read_json(p)
        print(f"{d['name']}: {len(d['rules'])} rules, {len(d['feedback'])} feedback, {len(d['approved'])} approved")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    i = s.add_parser("init")
    i.add_argument("brand")
    for k in ("colours", "fonts", "voice", "avoid", "logo"):
        i.add_argument(f"--{k}")
    fb = s.add_parser("feedback")
    fb.add_argument("brand")
    fb.add_argument("note")
    fb.add_argument("--verdict", choices=["approve", "reject", "note"], default="note")
    fb.add_argument("--campaign")
    fb.add_argument("--tags")
    r = s.add_parser("rule")
    r.add_argument("brand")
    r.add_argument("text")
    ap2 = s.add_parser("approve")
    ap2.add_argument("brand")
    ap2.add_argument("--campaign")
    ap2.add_argument("--what", required=True)
    rs = s.add_parser("result")
    rs.add_argument("brand")
    rs.add_argument("--what", required=True, help="what A was vs what B was, in one line")
    rs.add_argument("--a", required=True, help="clicks/people shown, e.g. 412/19800")
    rs.add_argument("--b", required=True)
    rs.add_argument("--campaign")
    b = s.add_parser("brief")
    b.add_argument("brand")
    b.add_argument("--last", type=int, default=5)
    c = s.add_parser("check")
    c.add_argument("brand")
    c.add_argument("layouts", nargs="+")
    c.add_argument("--tolerance", type=float, default=60, help="RGB distance allowed from the nearest brand colour")
    s.add_parser("list")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    cli(main)
