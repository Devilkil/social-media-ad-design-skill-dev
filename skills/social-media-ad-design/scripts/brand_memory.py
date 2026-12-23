#!/usr/bin/env python3
"""Brand memory: what each client has fixed, approved, rejected and taught you, kept between jobs.

Stored per brand in ~/.social-media-ad-design/brands/<brand>.json (SMAD_HOME moves it), never inside the skill.

  py brand_memory.py init "Mitti Nursery" --colours "#e8643a,#2b170e,#f6efe2" --fonts "Young Serif,Nanum Pen Script" \
        --voice "dry, warm, a little dark" --avoid "elevate,green thumb,plant parent" \
        --position "plants that survive you, against nurseries that sell perfection" --audience "first flat, killed three plants" \
        --feeling "forgiven" --photos "hard sun, real soil, no hands" --layout "one plant, cut by the frame" --type "large, plain, one size" \
        --culture "Pune, Marathi and English" --limits "no health claims" --free "ground colour, crop, language of the line"
        only what the client's own material or an approval shows; everything outside --free counts as fixed
  py brand_memory.py feedback "Mitti Nursery" "Too cute. They want the gardener's honesty, not jokes." --verdict reject --campaign diwali-25 --tags tone
        --picture scene.png keeps a small copy of the picture they liked or refused: brief then lays them side by side
  py brand_memory.py rule "Mitti Nursery" "Never show a pot without soil on it"
  py brand_memory.py approve "Mitti Nursery" --campaign graveyard --what "plant labels as gravestones; Young Serif headline top left"
  py brand_memory.py result "Mitti Nursery" --campaign graveyard --what "price in the headline vs a question" --a 412/19800 --b 268/20100
        a real test: clicks (or sales) / people shown, for A and B. Says whether the difference is real or could be luck
  py brand_memory.py trend "Mitti Nursery" --what "graveyard, feed" --weeks "412/19800 371/20100 254/19500 198/20400"
        clicks / people shown, week by week, oldest first: is the ad wearing out, or is it luck?
  py brand_memory.py lessons                      what was said more than once, with the same client or with several
  py brand_memory.py promote "Say the price in the headline of a sale" --because "price" --tested "blind pairs on 6 briefs: 5 of 6"
        a general rule for every client: only with 3 jobs of 2 clients behind it and a comparison that proved it; --retire "why" takes it back
        --trade "skincare": it holds for that trade only (2 clients are enough) and shows up only there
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
from semantic import related, tokens  # noqa: E402

DIR = USER_DIR / "brands"
GENERAL = USER_DIR / "lessons.json"  # what holds for every client, without their names
PROFILE = {"position": "Stands for", "audience": "Talks to", "feeling": "Should leave behind", "photos": "Photographs", "type": "Letters", "layout": "Layouts",
           "culture": "Culture", "limits": "Limits", "free": "May change"}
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
    for k in PROFILE:
        if v := getattr(a, k):
            d.setdefault("profile", {})[k] = v
    print(f"saved {save(d)}")


def keep(name: str, f: Path, n: int) -> str:
    """A small copy, so that the job's folder may go."""
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    im.thumbnail((700, 700))
    to = DIR / f"{slug(name)}-pictures" / f"{n}.jpg"
    to.parent.mkdir(parents=True, exist_ok=True)
    im.save(to, quality=85)
    return to.name


def board(d) -> Path | None:
    """The last pictures the client spoke about: what they took above, what they refused below, their words under each."""
    from PIL import Image, ImageDraw
    from close_look import font
    folder = DIR / f"{slug(d['name'])}-pictures"
    had = [x for x in d["feedback"] if x.get("picture") and (folder / x["picture"]).exists()]
    rows = [("YES", [x for x in had if x["verdict"] == "approve"][-5:]), ("NO", [x for x in had if x["verdict"] == "reject"][-5:])]
    rows = [r for r in rows if r[1]]
    if not rows:
        return None
    w, h = 300, 440
    out = Image.new("RGB", (max(len(r) for _, r in rows) * w + 60, len(rows) * h), "#808080")
    d2 = ImageDraw.Draw(out)
    for y, (word, row) in enumerate(rows):
        d2.text((8, y * h + 12), word, font=font(22), fill="white")
        for i, x in enumerate(row):
            im = Image.open(folder / x["picture"])
            im.thumbnail((w - 14, 330))
            out.paste(im, (60 + i * w, y * h + 10))
            line, at = "", y * h + 346
            for t in [*x["note"].split(), None]:
                if t is None or d2.textlength(f"{line} {t}", font=font(16)) > w - 18:
                    d2.text((60 + i * w, at), line, font=font(16), fill="white")
                    line, at = "", at + 20
                    if at > (y + 1) * h - 20:
                        break
                line = f"{line} {t or ''}".strip()
    to = folder / "board.jpg"
    out.save(to, quality=88)
    return to


def cmd_feedback(a):
    d = load(a.brand)
    if a.picture and a.verdict == "note":
        raise ValueError("say whether they took it or refused it: --verdict approve or reject")
    before = [x for x in d["feedback"] if x.get("campaign") != (a.campaign or "") and (alike(x["note"], a.note) or set(x["tags"]) & set(split(a.tags)))]
    d["feedback"].append({"date": str(date.today()), "campaign": a.campaign or "", "verdict": a.verdict,
                          "note": a.note, "tags": split(a.tags),
                          **({"picture": keep(d["name"], a.picture, len(d["feedback"]) + 1)} if a.picture else {})})
    save(d)
    print(f"{len(d['feedback'])} feedback notes for {d['name']}")
    if before:
        print(f"They said this before ({before[-1]['date']} {before[-1]['campaign']}: {before[-1]['note']}). Ask if it is a rule, then: brand_memory.py rule \"{d['name']}\" \"...\"")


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


def rate(s: str) -> tuple[int, int]:
    m = re.fullmatch(r"\s*(\d[\d,]*)\s*/\s*(\d[\d,]*)\s*", s)
    x, n = (int(g.replace(",", "")) for g in m.groups()) if m else (0, 0)
    if not n or x > n:
        raise ValueError(f"write {s!r} as clicks/people shown, e.g. 412/19800")
    return x, n


def verdict(a: str, b: str) -> tuple[str, bool]:
    """Two-sided test of two rates given as hits/shown. A small sample can't teach anything, so say so."""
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


def alike(a: str, b: str) -> bool:
    """Do two remarks ask for the same thing? Two shared words (or related ones), or most of the shorter one."""
    a, b = set(tokens(a)), set(tokens(b))
    a, b = (a, b) if len(a) <= len(b) else (b, a)
    met = sum(1 for t in a if t in b or related(t) & b)
    return met >= 2 and met >= .4 * len(a)


def cmd_trend(a):
    """Is an ad wearing out? A trend test over the weeks (Cochran-Armitage), so one bad week isn't called fatigue."""
    d = load(a.brand)
    weeks = [rate(w) for w in a.weeks.split()]
    if len(weeks) < 3:
        raise ValueError("a trend needs three weeks or more, oldest first: \"412/19800 371/20100 254/19500\"")
    X, N = sum(x for x, _ in weeks), sum(n for _, n in weeks)
    p = X / N
    top = sum(i * (x - n * p) for i, (x, n) in enumerate(weeks))
    var = p * (1 - p) * (sum(i * i * n for i, (_, n) in enumerate(weeks)) - sum(i * n for i, (_, n) in enumerate(weeks)) ** 2 / N)
    luck = math.erfc(abs(top) / math.sqrt(var) / math.sqrt(2)) if var > 0 else 1.0
    first, last = weeks[0][0] / weeks[0][1], weeks[-1][0] / weeks[-1][1]
    line = f"{' -> '.join(f'{x / n:.2%}' for x, n in weeks)}"
    if X < 30:
        text, clear = f"{line}: too few responses to tell ({X}; wait for at least 30)", False
    elif luck < .05 and last < first:
        text, clear = f"{line}: wearing out, {1 - last / first:.0%} down (chance of luck {'under 0.1%' if luck < .001 else f'{luck:.1%}'}). Same idea, new execution: change the picture and the first words, keep the system", True
    elif luck < .05:
        text, clear = f"{line}: still rising, leave it alone", True
    else:
        text, clear = f"{line}: no trend, this much movement is normal; don't change a running ad for it", False
    d.setdefault("results", []).append({"date": str(date.today()), "campaign": a.campaign or "", "what": a.what, "result": text, "clear": clear})
    save(d)
    print(text)


def remarks() -> list[dict]:
    """Every remark of every client, with whose it was and for which job."""
    out = []
    for p in sorted(DIR.glob("*.json")) if DIR.exists() else []:
        d = read_json(p)
        out += [{**x, "brand": d["name"], "job": (d["name"], x.get("campaign") or x["date"])} for x in d["feedback"]]
    return out


def general() -> list[dict]:
    return read_json(GENERAL) if GENERAL.exists() else []


def cmd_lessons(a):
    left, groups = remarks(), []
    while left:
        head = left.pop(0)
        same = [x for x in left if alike(x["note"], head["note"]) or set(x["tags"]) & set(head["tags"])]
        left = [x for x in left if x not in same]
        groups.append([head, *same])
    seen = False
    for g in sorted(groups, key=lambda g: -len({x["job"] for x in g})):
        jobs, brands = {x["job"] for x in g}, {x["brand"] for x in g}
        if len(jobs) < 2:
            continue
        seen = True
        print(f"- {len(jobs)} jobs, {len(brands)} client{'s' * (len(brands) > 1)}: " + " / ".join(f"{x['note'][:70]} ({x['verdict']})" for x in g[:4]))
        print("  " + ("with one client: ask if it is their rule (brand_memory.py rule)" if len(brands) == 1 else "could hold for everybody: test it on briefs, then promote it" if len(jobs) >= 3 else "not enough yet for a general rule: one more job"))
    if not seen:
        print("Nothing was said in two jobs yet. One remark is one person's taste on one day: it stays with that job.")
    for x in general():
        print(f"{'rule for ' + x['trade'] if x.get('trade') else 'general rule'} {x['version']}{' (retired: ' + x['retired'] + ')' if x.get('retired') else ''}: {x['rule']} [{x['tested']}]")


def cmd_promote(a):
    """A rule for every client. One client's taste, or one lucky result, must not become everybody's law."""
    rules = general()
    if a.retire:
        old = next((x for x in rules if x["rule"] == a.rule and not x.get("retired")), None)
        if not old:
            raise ValueError("no active general rule with these words; see brand_memory.py lessons")
        old["retired"] = f"{date.today()}, {a.retire}"
    else:
        found = [x for x in remarks() if alike(x["note"], a.rule) or a.because and (alike(x["note"], a.because) or a.because in x["tags"])]
        jobs, brands = {x["job"] for x in found}, {x["brand"] for x in found}
        if len(jobs) < (2 if a.trade else 3) or len(brands) < 2:
            raise ValueError(f"{len(jobs)} jobs of {len(brands)} clients say so: a general rule needs 3 jobs of 2 clients, a trade's rule 2 of 2. Keep it with the client (brand_memory.py rule) until then")
        if not a.tested:
            raise ValueError("test it first: the same briefs with and without the rule, judged blind; then say what came out with --tested \"...\"")
        rules.append({"rule": a.rule, "version": f"{len(rules) + 1}, {date.today()}", "tested": a.tested, "jobs": len(jobs), "clients": len(brands), **({"trade": a.trade} if a.trade else {}),
                      "evidence": [f"{x['date']} {x['verdict']}" for x in found]})  # no names, no quotes: the next client may read this
    GENERAL.parent.mkdir(parents=True, exist_ok=True)
    tmp = GENERAL.with_suffix(".tmp")
    tmp.write_text(json.dumps(rules, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(GENERAL)
    print(f"{sum(not x.get('retired') for x in rules)} general rules")


def cmd_brief(a):
    d = load(a.brand)
    f = d["fixed"]
    out = [f"# {d['name']}: brand memory"]
    out += [f"{name}: {d['profile'][k]}" for k, name in PROFILE.items() if d.get("profile", {}).get(k)]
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
    if seen := board(d):
        out.append(f"Look at {seen.as_posix()}: pictures they took (above) and refused (below). Say in one line what the two rows differ in before you direct a new one; "
                   "meet that taste with another idea, never the same picture again.")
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
    for k in ("colours", "fonts", "voice", "avoid", "logo", *PROFILE):
        i.add_argument(f"--{k}")
    fb = s.add_parser("feedback")
    fb.add_argument("brand")
    fb.add_argument("note")
    fb.add_argument("--verdict", choices=["approve", "reject", "note"], default="note")
    fb.add_argument("--campaign")
    fb.add_argument("--tags")
    fb.add_argument("--picture", type=Path)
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
    tr = s.add_parser("trend")
    tr.add_argument("brand")
    tr.add_argument("--what", required=True)
    tr.add_argument("--weeks", required=True, help="clicks/people shown per week, oldest first, with spaces between")
    tr.add_argument("--campaign")
    s.add_parser("lessons")
    pr = s.add_parser("promote")
    pr.add_argument("rule")
    pr.add_argument("--because", help="the remarks behind it: a tag, or a few of their words")
    pr.add_argument("--tested", help="what was compared, on how many briefs, with what result")
    pr.add_argument("--trade", help="one industry instead of everybody")
    pr.add_argument("--retire", metavar="WHY")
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
