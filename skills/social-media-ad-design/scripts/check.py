#!/usr/bin/env python3
"""One call per stage: the checks a job needs, with short output and a record that they ran.

  py check.py start    <job> --depth fast --category coffee --like "a night nurse on her third cup" [--brand "Ata Mama"]
  py check.py concepts <job>                          # reads <job>/concepts/concepts.md, or --file; --category if start wasn't used
  py check.py sketch   <job> "A line" "Another" --picture a.png --small "Name|price|button"   # headlines on the photo, in several faces and places
  py check.py pick     <job> a.png b.png               # new pictures side by side before one is chosen; or --from <folder> --new 2 waits for them
  py check.py photo    <job> <picture> --fill corner   # clean or grow a photograph in Photoshop; --make "what it shows" for a new one
  py check.py design   <job> [files]                  # every .html and .psd in <job>/designs, each at the size in its name, or --format 1080x1920
  py check.py product  <job> --ok "compared by eye"    # when design can't prove that the product is the client's (assets/client/)
  py check.py read     <job> "what the reader said the ad means" --understood yes --by subagent [--design a.html]
  py check.py review   <job> --by cd=8,ad=7,audience=9 [--blocker "claim needs proof"]
  py check.py gate     <job> --tools <calls made so far>

start makes the folders, sets the budget and prints one page: the trade's ad rules, the brand's memory, what judges said about
finished ads, and the tools to build with. The idea is the designer's own. At professional and advanced depth, or with --study,
it prints what is worn in the trade and which ads exist, and the ideas are checked before the page on building comes. A revision
or a new format of an approved ad needs no ideas: check.py budget <job> --depth fast --revision is enough.

design renders every HTML file (skipping files unchanged since their last render), validates each PNG, runs the
copy, styling and image slop checks, compares numbers and offers with research/brief.md and the product with the client's own
pictures in <job>/assets/client/, notes copy that Meta or Indian ad rules reject, writes a 200 px thumbnail for the two-second
test and one sheet to inspect the ad by (-close.png), and prints only problems.

Every stage writes a receipt to <job>/checks.json, tied to the content of the files it saw. gate refuses delivery
(exit 1) when a mandatory check is missing, failed, or older than the design it covers; when a design in the job was
never checked; when exports/ holds a picture that isn't one of the checked designs (a copy in another size or file type
is fine); when the ad makes a claim the brief doesn't; or when no usage was logged. A job over its budget gets a note to
pass on, and usage the agent couldn't measure is reported as UNMEASURED, never as zero. Mandatory at every depth: budget,
design, read.
Professional and Advanced also need concepts and review (creative-review.md §3 says by whom). To drop a design, delete its HTML file.
"""
from __future__ import annotations

import argparse
import contextlib
import base64
import hashlib
import json
import os
import re
import sys
import textwrap
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SIZE_IN_NAME, USER_DIR, cli, expand, read_jsonl, read_words, write_whole  # noqa: E402

DEPTH_BUDGET = {"fast": {"tools": 30}, "professional": {"tools": 45}, "advanced": {"tools": 80}}


REVIEWERS = {"cd": "creative director", "ad": "art director", "type": "typographer", "photo": "photographer", "copy": "copy chief", "strategy": "strategist",
             "audience": "audience reader", "culture": "culture and risk", "brand": "brand guardian"}
STUDY = ("professional", "advanced")  # up to 1.12 every job was told what to avoid before its first idea; ads made without that beat ours in three blind tests
CRAFT = "ad|type|photo"  # whichever the ad depends on
NEEDS = {"professional": ["cd", CRAFT, "audience"], "advanced": ["cd", CRAFT, "copy|strategy", "audience", "culture", "brand"]}


def receipts(job: Path) -> dict:
    f = job / "checks.json"
    if not f.exists():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        raise ValueError(f"{f} is damaged: delete it and run the checks again") from None


def save(job: Path, kind: str, data):
    """data: the new receipt, or a function that makes it from the one before. One writer at a time, so calls made side by side all count."""
    job.mkdir(parents=True, exist_ok=True)
    lock, t0 = job / "checks.lock", time.time()
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):  # Windows reports a lock being deleted as PermissionError
            with contextlib.suppress(OSError):
                if time.time() - lock.stat().st_mtime > 10:  # writing takes milliseconds: this run was stopped halfway
                    lock.unlink()
            if time.time() - t0 > 20:
                raise ValueError(f"can't write to {job.as_posix()}: {lock.name if lock.exists() else 'the folder'} is locked") from None
            time.sleep(.03)
    try:
        r = receipts(job)
        r[kind] = {**(data(r.get(kind, {})) if callable(data) else data), "at": round(time.time())}
        write_whole(job / "checks.json", json.dumps(r, ensure_ascii=False, indent=1))
    finally:
        lock.unlink(missing_ok=True)


def cmd_concepts(a):
    import concept_check
    job, began = Path(a.job), receipts(Path(a.job)).get("start", {})
    if not a.file and len(a.concepts) == 1 and re.search(r"\.(md|txt)$", a.concepts[0].strip(), re.I):
        a.file = a.concepts.pop().strip()  # a path is where the ideas are, not an idea
    file = Path(a.file) if a.file else None if a.concepts else job / "concepts" / "concepts.md"
    if file and not a.file and not file.is_file():
        raise ValueError(f"no concepts: write {file.as_posix()}, or give --file or the concepts as arguments, one plain sentence each")
    category = a.category or began.get("category")
    cs = [c for c in (concept_check.parse_file(file) if file else a.concepts) if len(c.strip()) >= 8]
    if not cs:
        raise ValueError("no concepts: give --file or the concepts as arguments, one plain sentence each")
    first = concept_check.first_thoughts(file)[0] if file else []
    said = [concept_check.retold_of(c) for c in cs]
    res, n, cats = concept_check.check([concept_check.picture_of(c) for c in cs], category, first=first, said=said)
    ways = [concept_check.approach_of(c) for c in cs] if file else []
    plain = [str(i) for i, (c, w) in enumerate(zip(cs, ways), 1) if not concept_check.has_reason(c) and w not in concept_check.NO_PICTURE]
    nameless, alike = [str(i) for i, w in enumerate(ways, 1) if w in (None, "?")], len(ways) > 1 and len(set(ways)) == 1
    untold = [str(i) for i, s in enumerate(said, 1) if len(s.split()) < 8] if file else []
    ready = not plain and not nameless and not alike and not untold and not {"WORN", "UNCHECKED"} & {r["verdict"] for r in res}
    shown = receipts(job).get("concepts", {}).get("page", False) or began.get("page", False)
    for i, r in enumerate(res, 1):
        near = r["nearest"][0] if r["nearest"] else None
        extra = f"  nearest {near['score']}: {near['note'][:110]}" if r["verdict"] != "FRESH" and near and near["score"] > .3 else ""
        worn = f"  worn: {r['worn_executions'][0]['execution']}" if r["worn_executions"] else ""
        again = f"  <- your first thought, so every AI's: {r['first_thought'][0][:60]}" if r["first_thought"] else ""
        if r["verdict"] == "UNCHECKED":
            worn, extra = "  <- write it as one plain English sentence, so there is something to compare", ""
        print(f"{i}. {r['verdict']:8} {r['concept'][:70]}{worn}{again}{extra}")
        if r["to_read"] and r["verdict"] != "WORN":
            print("   existing ads that may work the same way: " + " / ".join(textwrap.shorten(x["note"], 105, placeholder="…") for x in r["to_read"]))
    save(job, "concepts", {"count": len(cs), "verdicts": [r["verdict"] for r in res], "compared": n,
                           "file": rel(file, job) if file else None, "texts": cs if file else None, "page": shown or ready, "approaches": ways})
    print(f"compared with {n} ads{f' and {len(first)} first thought(s)' if first else ''}." + (" Replace WORN." if any(r["verdict"] == "WORN" for r in res) else "")
          + (" FAMILIAR: if the ad after \"nearest\" works the same way, change the mechanism; if it only shares words, keep the idea." if any(r["verdict"] == "FAMILIAR" for r in res) else ""))
    if any(r["to_read"] for r in res):
        print("Read those ads: does one use the same kind of thing in the same way to say the same? Then the idea exists, in whatever words or picture: change the mechanism. "
              "Sharing a thing or a trade isn't enough. Tell the client the closest one and what is different.")
    if untold:
        print(f"{', '.join(untold)}: no \"Said differently:\" line, so an ad that has this idea in other words stays unseen. Add 20 to 40 plain English words: each main thing by "
              "two or three other names, what is done with it, what it means in two ways, the trade. Then run this again.")
    if plain:
        print(f"{', '.join(plain)}: neither a fact only this brand can state nor anything out of place in the picture: a stock photo with a line on it. Add \"Fact: ...\" (a number, "
              "a place, a time, a way of making, true and in the brief) or \"Odd: ...\", then run this again for the page on picture and build.")
    if nameless:
        print(f"{', '.join(nameless)}: no approach named. A picture with a line on it is one of ten ways to make a post: add \"Approach: ...\", the one the idea asks for "
              f"({', '.join(concept_check.APPROACHES)}; when to use which: references/design-approaches.md), then run this again.")
    elif alike:
        print(f"all {len(ways)} directions are {ways[0]}: one way of making the post, {len(ways)} times. Give at least one idea another approach, then run this again.")
    elif again := [w for w in dict.fromkeys(ways) if w in [x for r in recent(job)[-2:] for x in r.get("approach", "").split(", ")]]:
        print(f"note: {' and '.join(again)}: your last two jobs were made that way too. Between two equal ideas, take the other approach.")
    if concept_check.no_row(category, cats):
        print("note: " + concept_check.no_row(category, cats))
    if began and file and file.stat().st_mtime < began["began"] + 2:
        print("note: these ideas were written before the start page could be read. Read it, then write them again or say why they stand.")
    elif began and not first:
        print("note: no \"First thought:\" lines, so nobody checked that these aren't the ideas every AI has first.")
    if ready and not shown:
        print("\n" + once(ways, job))


def studied(job: Path | None) -> bool:
    """Does this job look at what exists before it has ideas?"""
    r = receipts(job) if job else {}
    return bool(r.get("start", {}).get("study", r.get("budget", {}).get("depth") in (None, "", *STUDY)))


def once(ways, job: Path) -> str:
    """The page in full for the first job, and for others made in the same hours only what is different: three jobs in a row printed 36 KB."""
    page, own = picture_and_build(ways, job), job / "concepts" / "layout-and-build.md"
    own.parent.mkdir(parents=True, exist_ok=True)
    own.write_text(page, encoding="utf-8")
    seen = USER_DIR / "page.json"
    try:
        last = json.loads(seen.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        last = {}
    if last.get("job") != job.resolve().as_posix() and time.time() - last.get("time", 0) < 3 * 3600 and Path(last.get("page", "")).is_file():
        before = set(Path(last["page"]).read_text(encoding="utf-8").splitlines())
        new = [x for x in page.splitlines() if x.strip() and (x not in before or x.startswith("LOOK FIRST"))]
        return (f"The same page as for {Path(last['job']).name}: read it there. Only this is different here:\n" + "\n".join(new)
                + f"\nThat page isn't in front of you? Read {own.as_posix()} now.")
    USER_DIR.mkdir(parents=True, exist_ok=True)
    seen.write_text(json.dumps({"job": job.resolve().as_posix(), "time": time.time(), "page": own.resolve().as_posix()}), encoding="utf-8")
    return page


def picture_and_build(ways=(), job: Path | None = None) -> str:
    """What a job needs once its idea stands, printed then and once: fresh agents opened no page of references/, or seven.
    How to generate a picture is left out when the job has photographs."""
    import icons
    import pin_search
    skill = Path(__file__).resolve().parent.parent
    t = (skill / "templates" / "picture-and-build.md").read_text(encoding="utf-8").strip()
    study = studied(job)
    if not study:  # one page, and the idea comes with it
        t = (skill / "templates" / "idea-sheet.md").read_text(encoding="utf-8").strip() + "\n\n" + t
    t = re.sub(r"\[study\]\n(.*?)\[end\]\n?", lambda m: m[1] if study else "", t, flags=re.S)
    about = dict(re.findall(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", (skill / "references" / "design-approaches.md").read_text(encoding="utf-8"), flags=re.M | re.S))
    said = [f"{w.upper()}\n{about[w].strip()}" for w in dict.fromkeys(ways) if w in about]
    t = t.replace("<APPROACHES>", "\n".join(said) if said else "Keep the approach the ad has (all ten: references/design-approaches.md).")
    t = t.replace("<FINISH>", about["Before you call it finished"].strip())
    ps = photoshop_here() == "open"
    has = job and any(f.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".tif"} for d in (job / "assets", job / "assets" / "client") if d.is_dir() for f in d.iterdir())
    t = re.sub(r"\[generate\]\n(.*?)\[end\]\n", lambda m: "" if has else m[1], t, flags=re.S)
    t = re.sub(r"\[photoshop\]\n(.*?)\[html\]\n(.*?)\[end\]\n", lambda m: m[1 if ps else 2], t, flags=re.S)
    facts = icons.of_brief(brief_of(job)) if job else []
    trade = receipts(job).get("start", {}).get("category") if job else None
    near = pin_search.examples(trade, len(facts) > 1) if trade else []
    where = lambda r: "; ".join(x for x in pin_search.laid_out(r).split(" | ")[:2]) + (f"; with {', '.join(pin_search.WITH[w] for w in r['with'])}" if r.get("with") else "")  # noqa: E731
    t = t.replace("<EXAMPLES>\n", ("LOOK FIRST at three strong ads, for where things stand and how they are finished, never for the idea:\n" + "".join(
        f"- {r['note']} ({where(r)}){': ' + r['why'] if r.get('why') else ''}\n" for r in near) + "pin_search.py, beside check.py: --refs \"" + ",".join(r["ref"] for r in near) + f"\" --board {job.as_posix()}/research/layouts.jpg\n\n") if near else "")
    t = t.replace("<ICONS>", f"In this brief: {'; '.join(f'{p} ({k[0]})' for p, k in facts)}. " if len(facts) > 1 else "")
    return (t if ps else re.sub(r"^\*\*Kit:\*\*.*\n?", "", t, flags=re.M)).replace("<SKILL>", skill.as_posix())


def rel(p: Path, job: Path) -> str:
    """Path as stored in a receipt: relative to the job where possible, so a job folder can be moved."""
    try:
        return Path(os.path.relpath(p.resolve(), job.resolve())).as_posix()
    except ValueError:  # another drive on Windows
        return p.resolve().as_posix()


def digest(html: Path, deps=()) -> str:
    """Content of the page and of every local file it loaded (CSS, images, fonts)."""
    h = hashlib.sha256(html.read_bytes())
    for d in deps:
        f = html.parent / d
        h.update(d.encode("utf-8") + (hashlib.sha256(f.read_bytes()).digest() if f.is_file() else b"missing"))
    return h.hexdigest()[:16]


def file_hash(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def checker() -> str:
    """The scripts that measure a design: a result from another version of them is not reused."""
    return hashlib.sha256(b"".join((Path(__file__).parent / f).read_bytes() for f in ("design_validation.py", "photoshop_layout.py", "render.py"))).hexdigest()[:16]


SIG = (20, 25)


def signature(png: Path, box=None) -> str:
    """The ad (or the part in box) as a reader sees it in two seconds: a tiny grey picture. Small fixes keep it, a new headline doesn't."""
    from PIL import Image
    with Image.open(png) as im:
        if box:
            im = im.crop((max(0, round(box["x"])), max(0, round(box["y"])), min(im.width, round(box["x"] + box["w"])), min(im.height, round(box["y"] + box["h"]))))
        return base64.b64encode(im.convert("L").resize(SIG, Image.BOX).tobytes()).decode()


def looks_same(a: str, b: str) -> bool:
    x, y = base64.b64decode(a), base64.b64decode(b)
    return len(x) == len(y) and max(abs(i - j) for i, j in zip(x, y)) <= 24


def same_picture(a: Path, b: Path) -> bool:
    """One picture saved twice: another size or file type moves no 8-pixel patch by more than about 10 grey levels, one
    changed digit moves one by 60 (measured on 18 real ads)."""
    from PIL import Image, ImageChops
    try:
        with Image.open(a) as x, Image.open(b) as y:
            if abs(x.width * y.height - y.width * x.height) > .01 * x.width * y.height:
                return False
            w = min(720, x.width, y.width)
            size = w, round(w * x.height / x.width)
            d = ImageChops.difference(*(i.convert("L").resize(size, Image.LANCZOS) for i in (x, y)))
    except OSError:
        return False
    return d.resize((max(1, size[0] // 8), max(1, size[1] // 8)), Image.BOX).getextrema()[1] <= 16


PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".tif", ".tiff", ".bmp", ".avif")


def strays(job: Path, checked: set) -> list[str]:
    """Pictures in exports/ that are neither a checked design nor a copy of one: easy to publish by mistake."""
    out, done = [], [job / p for p in checked if (job / p).is_file()]
    for f in sorted((job / "exports").rglob("*")):
        own = re.search(r"-(200|close|strip|art|product\d*)$", f.stem) or "photoshop" in f.relative_to(job / "exports").parts[:-1]
        if f.suffix.lower() in PICTURES and not own and rel(f, job) not in checked and not any(same_picture(f, d) for d in done):
            out.append(rel(f, job))
    return out


def ad_lines(png: Path) -> list[str]:
    lay = png.with_suffix(".layout.json")
    return [e["text"] for e in json.loads(lay.read_text(encoding="utf-8"))["elements"] if e["kind"] == "text" and not e.get("art")] if lay.exists() else []


def claims(png: Path, brief: str) -> dict:
    """Offers, prices and proof in the ad's own copy that the brief doesn't contain."""
    from claims import compare
    return compare(ad_lines(png), brief)


def not_there(job: Path, files: dict, brief: str) -> dict:
    """{design: what the brief demands and the ad doesn't show}, all slides of a carousel together."""
    from claims import missing
    said, button = {}, set()
    for r in files.values():
        lay = (job / r["png"]).with_suffix(".layout.json")
        if lay.is_file():
            said.setdefault(r["src"], []).extend(ad_lines(job / r["png"]))
            if any(e.get("role") == "cta" for e in json.loads(lay.read_text(encoding="utf-8"))["elements"]):
                button.add(r["src"])
    return {src: gone for src, lines in said.items() if (gone := missing(lines, src in button, brief))}


def ad_rules(job: Path, files: dict, brief: str) -> list[str]:
    """Copy that gets an ad rejected or fined, and lines its category needs: once per design, all slides together."""
    from claims import rules
    lines = {}
    for r in files.values():
        if (job / r["png"]).is_file():
            lines.setdefault(r["src"], []).extend(ad_lines(job / r["png"]))
    said = {}
    for src, ls in lines.items():
        for x in rules(ls, brief):
            said.setdefault(f"\"{x['words']}\" {x['why']}" if x["words"] else x["why"], []).append(Path(src).name)
    return [f"{', '.join(names)}: {what} (references/ad-rules.md)" for what, names in said.items()]


OFFER = re.compile(r"[₹$€£]\s?\d|\d\s?% off|\b(?:rs|inr|eur|usd|aed|cad)\.? ?\d|\boffers?\b|discount|\bsale\b|\bbuy (?:one|\d+),? get\b"
                   r"|(?<![-\w])(?<!sugar )(?<!dairy )(?<!gluten )(?<!lactose )(?<!pain )(?<!cruelty )(?<!alcohol )free\b(?! (?:of|from)\b)", re.I)


def offer_in(brief: str):
    """Does the brief sell an offer? "Brand awareness, no offer" doesn't."""
    return OFFER.search(re.sub(r"\b(?:no|not an?|without(?: an?| any)?)\s+(?:\w+\s+)?(?:offers?|discounts?|sales?)\b", " ", re.sub(r"[₹$€£]\s?\d", " ", brief), flags=re.I))


def buried_offers(job: Path, files: dict, brief: str) -> list[str]:
    """An ad that sells an offer and sets it as its smallest line: all four blind judges named this fault first."""
    out = []
    for r in files.values() if offer_in(brief) else ():
        lay = (job / r["png"]).with_suffix(".layout.json")
        lines = [e for e in json.loads(lay.read_text(encoding="utf-8"))["elements"] if e["kind"] == "text" and not e.get("inside") and e.get("role") not in ("legal", "product")] if lay.is_file() else []
        deal = max((e for e in lines if OFFER.search(e["text"])), key=lambda e: e["font_size"], default=None)
        rest = [e["font_size"] for e in lines if not OFFER.search(e["text"])]
        if deal and len(set(rest)) > 1 and deal["font_size"] <= 1.25 * min(rest):
            out.append(f"\"{deal['text'][:50]}\" is what this ad sells and it is no larger than the smallest line on it ({deal['font_size']:.0f}px). Make it the second thing people read ({Path(r['src']).name})")
    return out


LOOKS = USER_DIR / "looks.jsonl"  # one line per delivered job, so the next one can look different


def look(png: Path) -> dict:
    """What people would remember: the colour the ad sits on and the typeface of its largest line."""
    from PIL import Image
    from slop_check import field
    with Image.open(png) as im:
        name, hexed = field(im)
    lay = png.with_suffix(".layout.json")
    text = [e for e in json.loads(lay.read_text(encoding="utf-8"))["elements"] if e["kind"] == "text" and not e.get("inside")] if lay.exists() else []
    top = max(text, key=lambda e: e.get("font_size") or 0, default={})
    out = {"field": name, "hex": hexed, "font": top.get("font_family") or ""}
    if text:
        from campaign_check import places
        out["places"] = places(json.loads(lay.read_text(encoding="utf-8")))
    return out


def recent(job: Path) -> list[dict]:
    """How the last five other jobs looked, the newest last."""
    return list({r["job"]: r for r in read_jsonl(LOOKS) if r["job"] != job.resolve().name}.values())[-5:] if LOOKS.exists() else []


def repeats(job: Path, png: Path) -> list[str]:
    """Notes when this ad looks like two or more of the last five jobs."""
    last, now, out = recent(job), look(png), []
    for k, what in (("field", "background"), ("font", "headline typeface")):
        same = [r["job"] for r in last if r.get(k) == now[k] and now[k] not in ("", "mixed")]
        if len(same) >= 2:
            out.append(f"{now[k]} {what} again, like {', '.join(same)}. Right for the same brand; otherwise take it from this product")
    if now.get("places"):
        from campaign_check import meet
        for k, what in (("logo", "logo"), ("cta", "call to action")):
            same = [r["job"] for r in last if meet(now["places"][k], (r.get("places") or {}).get(k, []))]
            if len(same) >= 2:
                out.append(f"the {what} sits where it sat in {', '.join(same)}. If that is one brand's system, keep it; otherwise tie it to something in this picture")
    return out


def find_brief(job: Path) -> Path | None:
    return next((f for f in (job / "research" / "brief.md", job / "brief.md") if f.is_file()), None)


def brief_of(job: Path) -> str:
    bf = find_brief(job)
    return read_words(bf) if bf else ""


def live(job: Path, files: dict) -> dict:
    """Design receipts whose source file still exists."""
    return {k: r for k, r in files.items() if r.get("src") and (job / r["src"]).is_file()}


def client_pictures(job: Path) -> list[Path]:
    """The client's own photographs, in assets/client/."""
    return [f for f in sorted((job / "assets" / "client").glob("*")) if f.suffix.lower() in PICTURES]


def same_product(job: Path, png: Path, was: dict | None) -> dict | None:
    """Is each product in this ad still the client's? Compared again only when the ad or one of the client's pictures changed."""
    packs = client_pictures(job)
    if not packs:
        return None
    key = hashlib.sha256("".join(f.name + file_hash(f) for f in packs).encode()).hexdigest()[:16] + file_hash(png)
    if was and was.get("key") == key:
        return was
    from product_check import best_of, is_scene, sheet
    scenes = [f for f in packs if is_scene(f)]  # people and places: 7 of 20 benchmark makers were stopped here for keeping them in this folder
    packs = [f for f in packs if f not in scenes]
    lay = png.with_suffix(".layout.json")
    spots = [e["box"] for e in json.loads(lay.read_text(encoding="utf-8"))["elements"] if e["kind"] == "role" and e.get("role") == "product"] if lay.exists() else []
    found = []
    for n, b in enumerate(spots if packs else (), 1):
        f, r = best_of(packs, png, [b[k] for k in "xywh"])
        s = sheet(r, png.with_name(f"{png.stem}-product{n if len(spots) > 1 else ''}.png"))
        found.append({"pack": f.name, "verdict": r["verdict"], "problems": r["problems"], "sheet": rel(s, job), "sig": signature(png, b)})
    return {"key": key, "found": found, "packs": [f.name for f in packs], "scenes": [f.name for f in scenes] if spots else []}


def unproven(job: Path, key: str, design: dict) -> list[dict]:
    """The products in this ad that are neither the same as the client's nor confirmed by eye since they last changed."""
    ok = receipts(job).get("product", {}).get(key, {}).get("saw", [])
    return [x for x in (design.get("product") or {}).get("found", []) if x["verdict"] != "SAME" and not any(looks_same(x["sig"], s) for s in ok)]


def psd(f: Path) -> bool:
    return f.suffix.lower() in (".psd", ".psb")


def board(pictures: list[Path], out: Path) -> Path:
    """One picture to look at instead of one per format: every design side by side, none enlarged."""
    from PIL import Image
    rows, gap = [[]], 24
    for f in pictures:
        with Image.open(f) as im:
            k = min(1, 900 / im.height, 2400 / im.width)
            tile = im.convert("RGB").resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        if rows[-1] and sum(t.width + gap for t in rows[-1]) + tile.width > 2500:
            rows.append([])
        rows[-1].append(tile)
    sheet = Image.new("RGB", (max(sum(t.width + gap for t in r) for r in rows) + gap, sum(max(t.height for t in r) + gap for r in rows) + gap), "#808080")
    y = gap
    for r in rows:
        x = gap
        for t in r:
            sheet.paste(t, (x, y))
            x += t.width + gap
        y += max(t.height for t in r) + gap
    sheet.save(out)
    return out


def drawn(job: Path) -> list[Path]:
    """The designs of a job: every .html, and every .psd that wasn't built from one."""
    return [f for f in sorted((job / "designs").glob("*")) if f.suffix.lower() in (".html", ".htm") or (psd(f) and not f.with_suffix(".html").exists())]


def cmd_photo(a):
    """Clean a photograph in Photoshop before it goes into the ad."""
    import photoshop_layout
    job = Path(a.job)
    if bool(a.make) == bool(a.picture) or a.make and (a.fill or a.plain or a.cut):
        raise ValueError("name the picture to clean, or give --make \"what the photograph shows\" for a new one, not both")
    if a.cut:
        if a.fill or a.grow or a.plain or a.name:
            raise ValueError("--cut stands alone, and each cut has its own name: --cut 120,300,600,900=tomato. Clean the picture first, then cut")
        known = receipts(job).get("photos", {})
        names = [c.rpartition("=")[2] + ".png" for c in a.cut]
        if taken := [n for n in names if (job / "assets" / n).exists() and known.get(n, {}).get("from") != Path(a.picture).resolve().as_posix()]:
            raise ValueError(f"{(job / 'assets' / taken[0]).as_posix()} is another picture: give the cut-out another name")
        said, seen = photoshop_layout.cut_out(Path(a.picture), a.cut, job / "assets")
        ai = known.get(Path(a.picture).name, {}).get("ai", False)
        save(job, "photos", lambda was: {**was, **{n: {"from": Path(a.picture).resolve().as_posix(), "ai": ai} for n in names}})
        print(f"{said}\nLook at {seen.as_posix()} (each on a light and a dark ground: a rim of the old background, a missing leaf or handle?). Place them with snip() or image().")
        return
    if a.make:
        outs = [job / "assets" / f"{a.name or 'scene'}-{n}.png" for n in (1, 2)]
        if any(o.exists() for o in outs) and not a.name:
            raise ValueError(f"{outs[0].as_posix()} exists: call the new pictures something else with --name")
        said, seen = photoshop_layout.make(a.make, outs, a.grow or "1080x1350")
        save(job, "photos", lambda was: {**was, **{o.name: {"from": "Photoshop, Generative Fill", "ai": True} for o in outs}})
        print(f"{said}\nsaved in {outs[0].parent.as_posix()}. Look at {seen.as_posix()} (each one large, then as small as a phone shows it: if the one odd thing doesn't read "
              "there, make another before you build). Generative Fill is good at things and places and weak at faces and hands: look at those at full size.")
        return
    src = Path(a.picture)
    out = job / "assets" / f"{a.name or src.stem}.png"
    known = receipts(job).get("photos", {})
    if out.exists() and not a.name and known.get(out.name, {}).get("from") != src.resolve().as_posix():
        raise ValueError(f"{out.as_posix()} is another picture: call the clean one something else with --name")
    said, seen = photoshop_layout.photo(src, out, a.fill or [], a.grow, a.at, a.plain)
    ai = "corner" in (a.fill or []) or (src.resolve().parent == out.resolve().parent and known.get(src.name, {}).get("ai", False))
    save(job, "photos", lambda was: {**was, out.name: {"from": src.resolve().as_posix(), "ai": ai}})
    print(f"{said}\nsaved {out.as_posix()}. Look at {seen.as_posix()} ({'before left, after right' if a.fill else ''}{'; ' if a.fill and a.grow else ''}{'the grown picture, and larger what is new' if a.grow else ''}"
          "; far right as small as a phone shows it: if the one odd thing doesn't read there, make another picture before you build).")


def cmd_pick(a):
    """New pictures side by side on one sheet, with their measured weak points, before one is chosen."""
    import pick_picture
    job = Path(a.job)
    files = [Path(p) for p in a.pictures] or (pick_picture.arrivals(Path(a.folder), a.new, receipts(job).get("pick", {}).get("seen", 0)) if a.folder else [])
    if not files:
        raise ValueError("name the pictures, or --from <the folder the generator saves in>: then it waits for them")
    save(job, "pick", {"seen": max(f.stat().st_mtime for f in files)})
    print(f"Look at {pick_picture.sheet(files[-4:], Path(a.job) / 'assets' / 'pick.jpg').as_posix()}\n{pick_picture.QUESTIONS}\nNext: check.py photo {a.job} <the one> --fill corner --name scene")


def cmd_sketch(a):
    import sketch
    sketch.main(a.rest, Path(a.job))


def undrawn(job: Path) -> list[Path]:
    """Photoshop scripts to draw: newer than their PSD (or than every PSD, when one script draws several), or a picture or shared script they name is."""
    d = job / "designs"
    parts = [p for folder in (d, job / "assets") if folder.is_dir() for p in folder.iterdir() if p.is_file() and p.suffix != ".psd"]
    out, code, every = [], {f: f.read_text(encoding="utf-8", errors="replace") for f in sorted(d.glob("*.jsx"))}, list(d.glob("*.psd"))
    several = [p for p in every if not p.with_suffix(".jsx").exists()] or every  # a PSD with a script of its own says nothing about the others
    for f in code:
        if any(f.name in c for other, c in code.items() if other != f):
            continue  # shared by the others; draws nothing itself
        made = [f.with_suffix(".psd")] if f.with_suffix(".psd").exists() else several
        if not made or max(p.stat().st_mtime for p in parts if p == f or p.name in code[f]) > max(p.stat().st_mtime for p in made):
            out.append(f)
    return out


def cmd_design(a):
    import design_validation
    import photoshop_layout
    import slop_check
    from PIL import Image
    from close_look import close_look
    from _common import export_stem, parse_format, sizes_for, slide_of
    from photoshop_layout import page, sizes
    job = Path(a.job)
    out = Path(a.outdir) if a.outdir else job / "exports"
    asked = ["x".join(map(str, parse_format(f))) for f in a.format or []]
    given, fresh = [Path(p) for p in expand(a.designs)], set()
    for f in [f for f in given if f.suffix.lower() == ".jsx"] if given else undrawn(job):
        began = time.time()
        print(photoshop_layout.build(f))
        for p in [f.with_suffix(".psd")] if f.with_suffix(".psd").exists() else [p for p in f.parent.glob("*.psd") if not p.with_suffix(".jsx").exists()]:
            if p.stat().st_mtime > began - .1:  # Windows' clock ticks every 16 ms. As old as the script it was drawn from: one edited while Photoshop was drawing is newer, and drawn again
                os.utime(p, (began, began))
                fresh.add(p.resolve())
    files = [f for f in given if f.suffix.lower() != ".jsx"] or drawn(job)
    if given and (late := [f.stem for f in undrawn(job)]):  # their old PSD would pass as "unchanged"
        print(f"Changed but not drawn again: {', '.join(late)}. Draw them with: check.py design {a.job}")
    if not files:
        raise ValueError(f"no .html, .psd or .jsx in {(job / 'designs').as_posix()}")
    for f in files:
        if psd(f) and os.environ.get("SMAD_PHOTOSHOP") != "off" and (photoshop_layout.behind(f) or f.resolve() in fresh and photoshop_layout.broken(f)):
            print(photoshop_layout.export_again(f))  # changed by hand, or damaged as it was written
    if odd := [f.name for f in files if not psd(f) and f.suffix.lower() not in (".html", ".htm")]:
        raise ValueError(f"give the design itself, .html or .psd, not {', '.join(odd[:4])}: a picture can't be checked for its text")
    out.mkdir(parents=True, exist_ok=True)
    old = live(job, receipts(job).get("design", {}).get("files", {}))
    brief = brief_of(job)
    todo, results = [], {}
    taken = {r["png"]: r["src"] for r in old.values()}
    for f in files:
        src = rel(f, job)
        was = [] if asked or psd(f) else [k.rsplit("@", 1)[1] for k, r in old.items() if r["src"] == src and "#" not in k]
        fmts = sizes(f) if psd(f) else sizes_for(f, files, asked or ([] if SIZE_IN_NAME.search(f.stem) else was))
        for fmt in dict.fromkeys([*fmts, *was]):  # every size this page was checked at before
            key, target = f"{src}@{fmt}", rel(out / f"{export_stem(f.stem, fmt)}.png", job)
            if taken.setdefault(target, src) != src:
                raise ValueError(f"{src} and {taken[target]} would both export {target}: rename one")
            prev = old.get(key)
            png = job / prev["png"] if prev else None
            if prev and png.is_file() and not a.force and prev.get("by") == checker() and prev["hash"] == digest(f, prev["deps"]) and prev["png_hash"] == file_hash(png):
                results[key] = {**prev, "reused": True}  # unchanged since the last render: no browser
            else:
                todo.append((f, fmt, key, src))
    for f, fmt, key, src in [t for t in todo if psd(t[0])]:  # Photoshop already drew these
        png = page(f.resolve(), fmt, out)
        results[key] = {"src": src, "png": rel(png, job), "deps": [], "hash": digest(f), "png_hash": file_hash(png), "by": checker()}
    todo = [t for t in todo if not psd(t[0])]
    if todo:
        import render as R
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = R.launch_browser(p)
            for f, fmt, key, src in todo:
                for warn in R.lint_source(f):
                    print(f"  lint {f.name}: {warn}")
                png = R.render(f, fmt, out, 1.0, False, browser)
                deps = json.loads(png.with_suffix(".layout.json").read_text(encoding="utf-8")).get("deps", [])
                results[key] = {"src": src, "png": rel(png, job), "deps": deps, "hash": digest(f, deps), "png_hash": file_hash(png), "by": checker()}
            browser.close()
    bad, looks = 0, [job / r["png"] for k, r in results.items() if "#" not in k]
    from claims import demanded
    full = len(demanded(brief)) > 4  # five things the client insists on don't fit into 25 words
    for key, r in results.items():
        png = job / r["png"]
        if "state" not in r:
            with Image.open(png) as im:
                ratio = im.width / im.height
                th = im.copy()
            th.thumbnail((200, 400))
            th.save(png.with_name(png.stem + "-200.png"))
            close_look(png)
            v = design_validation.validate(png, slide_of(key.rsplit("@", 1)[1])[0], "story" if ratio < .6 else "landscape" if ratio > 1.3 else "feed", None)
            s = slop_check.check(png)
            sh = {"score": 0, "findings": []} if psd(Path(r["src"])) else slop_check.check(job / r["src"])
            order = {"ERROR": 0, "WARN": 1}
            r.update(errors=v["errors"], warnings=v["warnings"], slop=max(s["score"], sh["score"]),
                     issues=[f"{i['level']} {i['check']}: {i['msg']}" for i in sorted(v["issues"], key=lambda i: order.get(i["level"], 2))][:8],
                     logo=not any(i["check"] == "logo" for i in v["issues"]), slop_notes=list(dict.fromkeys(f"{x['found']}: {x['why']}" for x in sorted(s["findings"] + sh["findings"], key=lambda x: -x["weight"])))[:4])
            if full and (v["stats"].get("words") or 99) <= 42 and (n := [i for i in r["issues"] if i.startswith("WARN copy load")]):
                r["issues"].remove(n[0])
                r["warnings"] -= 1
            r["state"] = "FAIL" if r["errors"] or r["slop"] >= 6 else "PASS"
        r["claims"], r["product"] = claims(png, brief), same_product(job, png, r.get("product"))
    for src in {r["src"] for k, r in results.items() if "#" in k}:  # slides of one carousel carry the logo once, and are looked at together
        slides = [r for k, r in results.items() if r["src"] == src]
        if any(r.get("logo") for r in slides):
            for r in slides:
                r["warnings"] -= sum(i.startswith("WARN logo:") for i in r["issues"])
                r["issues"] = [i for i in r["issues"] if not i.startswith("WARN logo:")]
        ims = [Image.open(job / r["png"]).convert("RGB") for r in slides]
        w, h = 480, round(480 * ims[0].height / ims[0].width)
        strip = Image.new("RGB", (len(ims) * (w + 6) - 6, h), "#ff00ff")
        for n, im in enumerate(ims):
            strip.paste(im.resize((w, h), Image.LANCZOS), (n * (w + 6), 0))
        f = (job / slides[0]["png"]).with_name(re.sub(r"-1-\d+x\d+$", "", Path(slides[0]["png"]).stem) + "-strip.png")
        strip.save(f)
        looks.append(f)
    gone = not_there(job, results, brief)
    for key, r in results.items():
        png, c = job / r["png"], r["claims"]
        reused = r.pop("reused", False)
        wrong = unproven(job, key, r)
        fail = r["state"] == "FAIL" or bool(c["unbacked"]) or r["src"] in gone or any(x["verdict"] == "DIFFERENT" for x in wrong)
        bad += fail
        print(f"{'FAIL' if fail else 'PASS'} {key}  {r['errors']}E {r['warnings']}W slop {r['slop']}  thumb {png.stem}-200.png"
              + ("  (unchanged, reused)" if reused else ""))
        for i in r["issues"]:  # a layer carries its mark in its name
            print("   " + (re.sub(r"\bdata-(bleed|overlap|faint|art)\b", r"[\1] in the layer's name", i.replace('no element marked data-role="logo"', 'no layer called "logo | ..."')) if psd(Path(r["src"])) else i))
        for n in r["slop_notes"]:
            print(f"   slop: {n}")
        if r["src"] in gone:
            print(f"   MISSING, and the brief says it must be on it: {'; '.join(gone[r['src']])}. A button is a layer \"cta | ...\" or data-role=\"cta\". Left out on purpose? "
                  "Say why in brackets behind it in research/brief.md, and tell the user")
        if c["unbacked"]:
            print(f"   CLAIM not in the brief: {', '.join(c['unbacked'])}. Remove it, or add it to research/brief.md under "
                  "\"To confirm with the client\" and tell the user")
        for x in wrong:
            print(f"   PRODUCT {'not the same as' if x['problems'] else 'not proven to be'} the client's {x['pack']}: {'; '.join(x['problems']) or 'the ad shows no such photograph of it'}. "
                  f"Look at {(job / x['sheet']).as_posix()}, part by part. " + ("Fix it, or if it is meant: " if x["problems"] else "If it is the same product from another side: ")
                  + f"check.py product {job.as_posix()} --ok \"why\"")
        if (p := r["product"]) and not p["found"] and p.get("packs", True):
            print("   assets/client/ holds the client's product, but nothing in this ad is marked as the product, so it wasn't compared (a layer \"product | ...\", data-role=\"product\")")
        elif p and not p["found"] and p["scenes"]:
            print(f"   the product wasn't compared: {', '.join(p['scenes'][:3])} in assets/client/ shows a scene. To compare it, cut the product out (check.py photo {job.as_posix()} <picture> --cut) and put the cut-out there")
        if c["numbers"]:
            print(f"   number not in the brief, make sure it's true: {', '.join(c['numbers'])}")
    redrawn = {r["src"] for r in results.values() if psd(Path(r["src"]))}
    save(job, "design", lambda was: {"files": {**{k: r for k, r in live(job, was.get("files", {})).items() if r["src"] not in redrawn}, **results}})
    for n in dict.fromkeys(n for r in results.values() for n in repeats(job, job / r["png"])):
        print(f"look: {n}")
    for n in ad_rules(job, results, brief):
        print(f"rule: {n}")
    for n in buried_offers(job, results, brief):
        print(f"offer: {n}")
    from claims import dates
    if when := dates([e["text"] for r in results.values() for f in [(job / r["png"]).with_suffix(".layout.json")] if f.exists()
                    for e in json.loads(f.read_text(encoding="utf-8"))["elements"] if e["kind"] == "text"]):  # also the ones printed in a picture
        print(f"date: {'; '.join(when)}. As meant? And does anybody who will see it mourn on that day?")
    sheets = [f.with_name(f.stem + "-close.png") for f in looks]
    if len(looks) > 1:
        print(f"Look at {board(looks, job / 'look.png').as_posix()} (all {len(looks)} at once), then at the -close.png of each: its letters, edges and joins at full size.")
    else:
        print(f"Look at {(sheets[0] if sheets[0].is_file() else looks[0]).as_posix()}: the whole, as small as on a phone, and its letters, edges and joins at full size. No other crop is needed.")
    print("Cover the headline: does the picture say why it is there? If not, change one of the two. Then run the two-second test on the -200 thumbnails.")
    sys.exit(1 if bad else 0)


def cmd_product(a):
    """Somebody compared the product by eye and it is right, or the difference is meant."""
    job = Path(a.job)
    files = live(job, receipts(job).get("design", {}).get("files", {}))
    open_ = {k: r for k, r in files.items() if unproven(job, k, r)
             and (not a.design or Path(a.design).stem in (Path(r["src"]).stem, Path(r["png"]).stem))}
    if not open_:
        raise ValueError("nothing to confirm: no checked design shows a product that differs from assets/client/")
    if len(a.ok.split()) < 3:
        raise ValueError("say in a few words what you compared and why it is right")
    save(job, "product", lambda was: {**was, **{k: {"why": a.ok, "saw": [x["sig"] for x in r["product"]["found"]]} for k, r in open_.items()}})
    print(f"recorded for {named(open_)}. The delivery note has to say it.")


def cmd_read(a):
    job = Path(a.job)
    files = live(job, receipts(job).get("design", {}).get("files", {}))
    if not files:
        raise ValueError("no checked design to read: run check.py design first")
    if a.design:  # the design or its picture, with or without the ending
        names = {k: {n for f in (r["src"], r["png"]) for n in (Path(f).name, Path(f).stem)} for k, r in files.items()}
        if odd := [d for d in a.design if not any(Path(d).name in n for n in names.values())]:
            raise ValueError(f"not a checked design: {', '.join(odd)}. Checked: {', '.join(sorted({Path(r['png']).stem for r in files.values()}))}")
        files = {k: r for k, r in files.items() if names[k] & {Path(d).name for d in a.design}}
    if len(a.said.strip()) < 8:
        raise ValueError("write what the reader said the ad means, in their words")
    seen = {}
    for k, r in files.items():
        seen[k] = {"sig": signature(job / r["png"]), "said": a.said, "understood": a.understood == "yes", "by": a.by}
    save(job, "read", lambda was: {"designs": {**was.get("designs", {}), **seen}})
    print(f"recorded for {len(files)} design(s)" + ("" if a.understood == "yes" else ": not understood, simplify before delivery"))


def cmd_review(a):
    scores = {}
    for part in a.by.split(","):
        k, _, v = part.partition("=")
        if k.strip() not in REVIEWERS or not re.fullmatch(r"\d+(\.\d+)?", v.strip()) or not 1 <= float(v) <= 10:
            raise ValueError(f"write --by as reviewer=score from 1 to 10, e.g. cd=8,ad=7,audience=9. Reviewers: {', '.join(REVIEWERS)}")
        scores[k.strip()] = float(v)
    job = Path(a.job)
    sigs = {k: signature(job / r["png"]) for k, r in live(job, receipts(job).get("design", {}).get("files", {})).items() if (job / r["png"]).is_file()}
    raised = [{"by": list(scores), "what": a.blocker}] if a.blocker else []
    save(job, "review", lambda was: {"scores": {**was.get("scores", {}), **scores}, "saw": sigs,
                                     "blockers": [b for b in was.get("blockers", []) if not set(b["by"]) & set(scores)] + raised})  # after a fix, only the areas that changed run again
    print("recorded " + ", ".join(f"{REVIEWERS[k]} {v:g}" for k, v in scores.items()))


def cmd_budget(a):
    if not (a.depth or a.tools or a.tokens):
        raise ValueError("give --depth fast|professional|advanced, or --tools / --tokens")
    b = dict(DEPTH_BUDGET.get(a.depth, {})) if a.depth else {}
    if a.tools:
        b["tools"] = a.tools
    if a.tokens:
        b["tokens"] = a.tokens
    if getattr(a, "revision", False):
        b["revision"] = True
    save(Path(a.job), "budget", {"depth": a.depth, **b} if a.depth else lambda was: {"depth": "", **was, **b})  # more calls don't cancel the reviews
    print(f"budget: {b}")
    if b.get("revision"):
        print(picture_and_build())


def photoshop_here() -> str:
    """'open', 'closed', or '' without Photoshop. Windows only: the way to a Mac's Photoshop is written but was never tried, so there it has to be asked for."""
    if os.environ.get("SMAD_PHOTOSHOP") == "off" or sys.platform != "win32":
        return ""
    import winreg
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "Photoshop.Application"))
    except OSError:
        return ""
    from photoshop_layout import in_photoshop
    try:
        in_photoshop("1", 5, wait=0)
    except ValueError as e:
        return "closed" if "isn't open" in str(e) else "open"  # busy, or a dialog waits for an answer
    return "open"


NO_TRADE = re.compile(r"\W*(?:(?:see|read|from|in|per|the|a|an|my|your|this|as|clients?|s|briefs?|unknown|none|n/?a|tbd|todo|category|trade|later|ads?|x+)\W*)*", re.I)


def cmd_start(a):
    import concept_check
    if NO_TRADE.fullmatch(a.category):
        raise ValueError(f"--category {a.category!r} names no trade. Read the brief first, then say it in plain words, such as \"sunscreen\" or \"dentist\": the page is made for that trade")
    job = Path(a.job)
    for d in ("research", "concepts", "designs", "exports"):
        (job / d).mkdir(parents=True, exist_ok=True)
    cmd_budget(a)
    bf = find_brief(job)
    if not bf:
        print("Save the request in the user's own words as research/brief.md: the ad may only claim what is in it.")
    import brand_memory
    from semantic import related, tokens
    trade = {w for t in tokens(a.category) for w in {t} | related(t)}
    if held := [x["rule"] for x in brand_memory.general() if not x.get("retired") and (not x.get("trade") or trade & set(tokens(x["trade"])))]:
        print("Proved with several clients: " + "; ".join(held[-5:]) + ".")
    if a.brand:
        if brand_memory.path(a.brand).exists():
            brand_memory.cmd_brief(argparse.Namespace(brand=a.brand, last=5))
        else:
            print(f"No memory of {a.brand} yet. Once the user approves the ad, save what can never change: brand_memory.py init \"{a.brand}\" "
                  "--colours \"#b01f1b red\" --fonts \"...\" --voice \"...\" --avoid \"...\" --logo path --position \"...\" --photos \"...\" --free \"what may change\"")
    study = a.study or a.depth in STUDY
    offer = bool(offer_in(brief_of(job)))
    print(concept_check.sheet(a.category, a.like or "", offer, brief_of(job)) if study else "\n".join(concept_check.rules_said(a.category, offer, brief_of(job))))
    log = USER_DIR / "job-log.md"
    past = [x.split("|")[-1].strip() for x in log.read_text(encoding="utf-8", errors="replace").replace("\0", "").splitlines() if x.count("|") >= 2][-5:] if log.exists() else []
    if past:
        print("Your last jobs, so that this one looks like none of them: " + " / ".join(textwrap.shorten(x, 80, placeholder="…") for x in past))
    if study and (used := [w for r in recent(job) for w in r.get("approach", "").split(", ") if w]):
        print(f"Approaches of your last jobs: {', '.join(used)}. Not used lately: {', '.join(x for x in concept_check.APPROACHES if x not in used)}.")
    if ps := photoshop_here():
        print("Photoshop is open here: build the ad there, in layers (references/editable-output.md §1), unless the user wants HTML." if ps == "open" else
              "Photoshop is on this computer but closed: ask the user to open it if they want the ad in layers, otherwise build in HTML.")
    began = receipts(job).get("start", {}).get("began") or time.time()
    save(job, "start", {"category": a.category, "like": a.like or "", "study": study, "page": not study, "began": began})
    if study:
        t = (Path(__file__).resolve().parent.parent / "templates" / "idea-sheet.md").read_text(encoding="utf-8")
        print(re.sub(r"\[study\]\n(.*?)\[end\]\n?", r"\1", t, flags=re.S).strip().replace("<job>", job.as_posix()))
    else:
        print("\n" + once([], job).replace("<job>", job.as_posix()))


def usage(job: Path):
    f = job / "cost.jsonl"
    if not f.exists():
        return None
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    def tot(k):
        vals = [r.get(k) for r in rows if r.get(k) is not None]
        return sum(vals) if vals else None
    return {"tools": tot("tools"), "tokens": (tot("in") or 0) + (tot("out") or 0) if tot("in") is not None else None}


def log_calls(job: Path, tools: int):
    """All calls of the job so far. A later gate replaces the number of an earlier one."""
    if tools < 0:
        raise ValueError("usage can't be negative")
    f = job / "cost.jsonl"
    rows = [r for r in (read_jsonl(f) if f.exists() else []) if r.get("by") != "gate"]
    rows.append({"t": round(time.time()), "step": "all", "by": "gate", "tools": max(0, tools - sum(r.get("tools") or 0 for r in rows))})
    job.mkdir(parents=True, exist_ok=True)
    f.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def named(keys) -> str:
    """designs/x.psd@1080x1350#1/5 … #5/5 as one item: designs/x.psd (5 slides)."""
    n = {}
    for k in keys:
        n.setdefault(k.split("#")[0], []).append(k)
    return ", ".join(k if len(v) == 1 and "#" not in v[0] else f"{k} (slide{'s' if len(v) > 1 else ''} {', '.join(x.split('#')[1].split('/')[0] for x in v)})" for k, v in n.items())


def cmd_gate(a):
    job = Path(a.job)
    r = receipts(job)
    problems, notes = [], []
    c = r.get("concepts")
    if not c and r.get("budget", {}).get("revision"):
        notes.append("the idea wasn't checked: this job revises an ad that existed before")
    elif not c:
        if studied(job):
            problems.append("concept check not run (check.py concepts)")
    else:
        if "UNCHECKED" in c["verdicts"]:
            problems.append("a concept couldn't be compared: write it as one plain English sentence and check again")
        from concept_check import chosen
        f = job / c["file"] if c.get("file") else None
        taken = chosen(f, len(c["verdicts"])) if f and f.is_file() else []  # a worn idea that nobody builds stops nothing
        if "WORN" in ([c["verdicts"][i] for i in taken] or c["verdicts"]) and not a.accept_worn:
            (problems if studied(job) else notes).append("a WORN concept was built" if taken else "a WORN concept is still in the set: replace it, or write \"Chosen: 2\" if you built another one")
        if c.get("file") and (job / c["file"]).is_file():
            from concept_check import parse_file
            if [x for x in parse_file(job / c["file"]) if len(x.strip()) >= 8] != c["texts"]:
                notes.append("the concepts file changed after its check; if the idea changed, run check.py concepts again")
    files = r.get("design", {}).get("files", {})
    now = live(job, files)
    if not now:
        problems.append("designs not checked (check.py design)")
    reads = r.get("read", {}).get("designs", {})
    unread, stale, own, brief = [], [], [], brief_of(job)
    problems += [f"{src} lacks what the brief says must be on it: {'; '.join(what)}" for src, what in not_there(job, now, brief).items()]
    for k, d in now.items():
        png = job / d["png"]
        if d["hash"] != digest(job / d["src"], d["deps"]) or not png.is_file() or file_hash(png) != d["png_hash"]:
            problems.append(f"{k} changed after its check: run check.py design again")
            continue
        if d["state"] == "FAIL":
            problems.append(f"{k} failed validation or slop (fix it, or delete the file if it was dropped)")
        for m in claims(png, brief)["unbacked"]:
            problems.append(f"{k} claims \"{m}\", which isn't in {'the brief' if find_brief(job) else 'a brief (save the request as research/brief.md)'}")
        left = unproven(job, k, d)
        problems += [f"{k}: the product isn't {'the same as' if x['problems'] else 'proven to be'} the client's {x['pack']}{': ' + '; '.join(x['problems']) if x['problems'] else ''} (see {x['sheet']})" for x in left]
        if not left and any(x["verdict"] != "SAME" for x in (d.get("product") or {}).get("found", [])):
            notes.append(f"product in {k} compared by eye, not proven: {r['product'][k]['why']}")
        if (p := d.get("product")) and not p["found"] and p.get("packs", True):
            notes.append(f"assets/client/ holds {', '.join((p.get('packs') or [f.name for f in client_pictures(job)])[:3])}, but nothing in {k} is marked as the product, so nobody compared it")
        elif p and not p["found"] and p["scenes"]:
            notes.append(f"the product in {k} wasn't compared with the client's: assets/client/ holds only photographs of scenes")
        rd = reads.get(k)
        if not rd:
            unread.append(k)
        elif not looks_same(rd["sig"], signature(png)):
            stale.append(k)
        elif not rd["understood"]:
            problems.append(f"two-second test: {k} not understood")
        elif rd["by"] == "self":
            own.append(k)
    notes += [f"rule: {n}" for n in ad_rules(job, now, brief)]
    if unread:
        problems.append(f"two-second test not recorded for {named(unread)} (check.py read)")
    if stale:
        problems.append(f"{named(stale)} looks different since the two-second test: run it again")
    made = "".join(f.read_text(encoding="utf-8", errors="replace") for f in (job / "designs").glob("*") if f.suffix.lower() in (".jsx", ".html", ".htm"))
    ai = [n for n, p in r.get("photos", {}).items() if isinstance(p, dict) and p.get("ai") and n in made]
    if ai:
        notes.append(f"made by AI: {', '.join(ai)}. Say so in the delivery note, and set the platform's AI label when it is posted")
    if own:
        notes.append(f"two-second test of {named(own)} was done by the maker, not an independent reader")
    checked = {d["src"] for d in now.values()}
    skipped = [f.name for f in drawn(job) if rel(f, job) not in checked]
    if skipped:
        problems.append(f"never checked: {', '.join(skipped)} (check it, or delete or move it if it was dropped)")
    deeper = [rel(f, job) for f in sorted((job / "designs").glob("*/**/*")) if f.suffix.lower() in (".html", ".htm", ".psd", ".psb") and rel(f, job) not in checked]
    other = [rel(f, job) for f in sorted((job / "exports").rglob("*")) if f.is_file() and "photoshop" not in f.parts and f.suffix.lower() not in (*PICTURES, ".json", ".html")]
    if deeper or other:
        notes.append(f"no check has looked at {', '.join((deeper + other)[:4])}{' …' if len(deeper + other) > 4 else ''}: don't deliver it as checked")
    extra = strays(job, {d["png"] for d in now.values()}) if now else []
    old = [f for f in extra if f in {d.get("png") for d in files.values()}]
    if old:
        notes.append(f"left over from a dropped design, don't deliver: {', '.join(old[:4])}{' …' if len(old) > 4 else ''}")
        extra = [f for f in extra if f not in old]
    if extra:
        problems.append(f"no checked design looks like {', '.join(extra[:4])}{' …' if len(extra) > 4 else ''}: check the design it came from, or move it out of exports/")
    depth = r.get("budget", {}).get("depth", "")
    if "budget" not in r:
        problems.append("no depth or budget set (check.py budget <job> --depth fast)")
    rv = r.get("review", {})
    missing = [" or ".join(REVIEWERS[x] for x in need.split("|")) for need in NEEDS.get(depth, []) if not set(need.split("|")) & set(rv.get("scores", {}))]
    if missing:
        problems.append(f"{depth} depth needs a review by: {', '.join(missing)} (check.py review)")
    low = [f"{REVIEWERS[x]} {v:g}" for x, v in rv.get("scores", {}).items() if v < 7]
    if low:
        problems.append(f"reviewed below 7: {', '.join(low)}")
    unseen = [k for k, d in now.items() if NEEDS.get(depth) and rv and (job / d["png"]).is_file()
              and not (rv.get("saw", {}).get(k) and looks_same(rv["saw"][k], signature(job / d["png"])))]
    if unseen:
        problems.append(f"no reviewer has seen the current {named(unseen)}: rerun the reviewers whose area changed (check.py review)")
    problems += [f"reviewer blocker: {b['what']} (fix it, then review again by {', '.join(REVIEWERS[x] for x in b['by'])})" for b in rv.get("blockers", [])]
    b = r.get("budget")
    if a.tools is not None:
        log_calls(job, a.tools)
    u = usage(job)
    if b and u is None and getattr(a, "accept_unmeasured", False):
        notes.append("usage UNMEASURED, accepted: the budget couldn't be checked"); b = None
    if b:
        if u is None:
            problems.append("budget set but no usage logged: add --tools <calls made so far> (tokens, if the agent shows them: "
                            "job_cost.py log <job> --step all --in N --out N) or --accept-unmeasured")
        else:
            for k in ("tools", "tokens"):
                if b.get(k) and u.get(k) is None:
                    notes.append(f"{k} UNMEASURED")
                elif b.get(k) and u[k] > b[k]:
                    notes.append(f"over budget: {k} {u[k]} > {b[k]}. Nothing to fix now: tell the user")
    if not problems:
        LOOKS.parent.mkdir(parents=True, exist_ok=True)
        rows = [x for x in (read_jsonl(LOOKS) if LOOKS.exists() else []) if x["job"] != job.resolve().name]
        way = None
        if c and c.get("file") and (job / c["file"]).is_file():
            from concept_check import built
            way = built(job / c["file"], c["texts"])
            if not way and any(c.get("approaches") or []):
                notes.append(f"which direction did you build? Write \"Chosen: 2\" into {c['file']} and run the gate again, so that the next job can take another approach")
        rows.append({"job": job.resolve().name, **look(job / next(iter(now.values()))["png"]), **({"approach": ", ".join(way)} if way else {})})
        LOOKS.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows[-50:]), encoding="utf-8")
    print(("PASS" if not problems else "FAIL") + f"  {job}")
    for p in problems:
        print(f"   missing/failed: {p}")
    if late := undrawn(job):
        notes.append(f"changed since it was last drawn (the script, or a picture it uses): {', '.join(f.name for f in late[:4])}. If the change belongs in the ad, run check.py design again")
    for n in notes:
        print(f"   note: {n}")
    sys.exit(1 if problems else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("concepts"); c.add_argument("job"); c.add_argument("concepts", nargs="*"); c.add_argument("--file"); c.add_argument("--category")
    d = s.add_parser("design"); d.add_argument("job"); d.add_argument("designs", nargs="*", help=".html or .psd files; default: all in <job>/designs"); d.add_argument("--format", action="append")
    d.add_argument("--outdir"); d.add_argument("--force", action="store_true")
    f = s.add_parser("photo"); f.add_argument("job"); f.add_argument("picture", nargs="?"); f.add_argument("--make", metavar="PROMPT", help="two new pictures from words, by Photoshop alone, in the shape of --grow (1080x1350)"); f.add_argument("--fill", action="append", help="x,y,width,height in pixels or per cent, or 'corner' for a generator's logo; 'x,y,w,h: words' puts something new there")
    f.add_argument("--grow", help="another shape, 1080x1920: Photoshop generates what is missing"); f.add_argument("--at", type=float, default=.5, help="where the old picture sits: 0 top or left, 1 bottom or right"); f.add_argument("--name")
    f.add_argument("--cut", action="append", help="x,y,width,height=name or all=name: that object on a clear ground, as assets/name.png (repeatable)")
    f.add_argument("--plain", action="store_true", help="fill the spots without AI: instant and free, for small marks on an even surface")
    k = s.add_parser("pick"); k.add_argument("job"); k.add_argument("pictures", nargs="*"); k.add_argument("--from", dest="folder", help="wait for the next pictures in this folder"); k.add_argument("--new", type=int, default=2, help="how many to wait for")
    h = s.add_parser("sketch", add_help=False); h.add_argument("job"); h.add_argument("rest", nargs=argparse.REMAINDER)
    o = s.add_parser("product"); o.add_argument("job"); o.add_argument("--ok", required=True, help="what you compared by eye and why it is right"); o.add_argument("--design", help="only this file")
    r = s.add_parser("read"); r.add_argument("job"); r.add_argument("said"); r.add_argument("--understood", choices=["yes", "no"], required=True)
    r.add_argument("--by", choices=["subagent", "person", "self"], required=True)
    r.add_argument("--design", action="append", help="only this file (repeatable); default: every checked design")
    v = s.add_parser("review"); v.add_argument("job"); v.add_argument("--by", required=True, help="cd=8,ad=7,audience=9"); v.add_argument("--blocker")
    b = s.add_parser("budget"); b.add_argument("job"); b.add_argument("--depth", choices=list(DEPTH_BUDGET)); b.add_argument("--tools", type=int); b.add_argument("--tokens", type=int)
    b.add_argument("--revision", action="store_true", help="a new version or format of an ad that exists: no idea check")
    t = s.add_parser("start"); t.add_argument("job"); t.add_argument("--depth", choices=list(DEPTH_BUDGET)); t.add_argument("--study", action="store_true", help="look at what is worn and what exists before the first idea (always at professional and advanced)"); t.add_argument("--category", required=True, help="the trade: coffee, real estate, term insurance")
    t.add_argument("--like", help="the human situation in one sentence"); t.add_argument("--brand", help="a returning client"); t.add_argument("--tools", type=int); t.add_argument("--tokens", type=int)
    g = s.add_parser("gate"); g.add_argument("job"); g.add_argument("--tools", type=int, help="tool calls made in this job so far"); g.add_argument("--accept-unmeasured", action="store_true"); g.add_argument("--accept-worn", action="store_true", help="keep a WORN idea on purpose; say why to the user")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    cli(main)
