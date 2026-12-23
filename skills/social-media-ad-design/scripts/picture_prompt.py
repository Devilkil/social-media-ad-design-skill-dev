#!/usr/bin/env python3
"""A picture prompt as a form: every decision has its clause, is checked before it costs anything, and is remembered afterwards.

  py picture_prompt.py new   <job>/prompts/coat.sql [--about "raincoat, repair, Bergen"]   the empty form, with what earlier pictures taught
  py picture_prompt.py check <job>/prompts/*.sql                                           what is missing, contradicts itself or repeats your last pictures
  py picture_prompt.py log   <job>/prompts/coat.sql --verdict kept --lesson "wind did the work" [--fault "..."] [--fix "..."] [--model "..."]
                                      [--holds once|generator|trade|general]   how far the lesson reaches: one lucky picture (default), this generator only, this trade, everybody (needs --tested "...")
  py picture_prompt.py learned [words]                                                     kept and rejected experiments, yours and the skill's own

The form is a checklist, not a style. A clause holds what was decided for this brief, in things one can see; two prompts of one
week that read alike will look alike, so check compares each with the last five you logged. The generator gets the whole form
as its prompt; aspect ratio and resolution are printed separately, because generators take those as settings.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import KB_DIR, USER_DIR, cli, expand, read_jsonl  # noqa: E402

HOLDS = {"once": "one case", "generator": "this generator only", "trade": "this trade", "general": "tested on several briefs"}
LOG = USER_DIR / "pictures.jsonl"  # yours: every picture you logged
OURS = KB_DIR / "picture-experiments.jsonl"  # the skill's own experiments, wins and failures
FORM = {
    "CONCEPT": "what one sees, in one sentence, what it has to do with the claim, and what it has that the average picture of this subject lacks; then the feeling",
    "SUBJECT": "who and what exactly: how many, age, build, clothes, whose hands, what touches what; the product, its size and place",
    "ART_DIRECTION": "the kind of picture and whose eye: reportage, luxury still life, fashion story, crowded feast, plan from above, a built or computer-made world; what sets it apart from the trade",
    "COMPOSITION": "what the whole frame is built from (one form, a rhythm, lines that meet, near against far, a symmetry); what is found first and why it comes away from its ground; the four edges; where words go, if any",
    "CAMERA": "where it stands and how near, lens, what is sharp",
    "LIGHTING": "what it should show of the materials; every source with kind, side, height and strength, the leading one first; where the shadows fall, what stays dark",
    "COLOR_PALETTE": "the relation (one hue in steps, opposites with one dulled, everything loud with one family in charge), colour by thing, and the finish: shadows, whites, saturation",
    "TEXTURE": "materials close up; the trace of use that shows life",
    "BACKGROUND": "the place or set as a decision: architecture, period, material; how far away, how sharp",
    "REFERENCE_INTERPRETATION": "what you learned from a reference, in words; attach the picture itself only to correct it, for the next one of a series, or for the real product",
    "RESTRICTIONS": "only what this generator really adds here: three to six, short",
    "OUTPUT": "Aspect ratio 4:5, 2K resolution",
}
ALIAS = {"CREATIVE_CONCEPT": "CONCEPT", "IDEA": "CONCEPT", "ENVIRONMENT": "BACKGROUND", "SETTING": "BACKGROUND", "COLOUR_PALETTE": "COLOR_PALETTE", "COLOR": "COLOR_PALETTE",
         "COLOUR": "COLOR_PALETTE", "MATERIALS": "TEXTURE", "TEXTURES": "TEXTURE", "LIGHT": "LIGHTING", "FRAMING": "COMPOSITION", "NEGATIVE": "RESTRICTIONS",
         "NEGATIVE_PROMPT": "RESTRICTIONS", "REFERENCES": "REFERENCE_INTERPRETATION", "STYLE": "ART_DIRECTION"}
# What makes two pictures look alike, whatever is in them
TRAITS = {
    "distance": {"close-up": r"close.?up|macro|fills the (whole )?frame", "wide": r"wide shot|far away|small in the frame|whole (street|room|landscape)", "half figure": r"waist|half.?(figure|length)|knees? up"},
    "viewpoint": {"from above": r"overhead|from above|top.?down|bird|straight down", "from below": r"low angle|from below|knee height|ground level|worm", "eye level": r"eye.?level|straight on|head.?on"},
    "lens": {"wide lens": r"\b(1[4-9]|2\d|3[0-5]) ?mm|wide.angle|wide lens", "normal lens": r"\b(4\d|5\d) ?mm", "long lens": r"\b([7-9]\d|[1-4]\d\d) ?mm|long lens|tele"},
    "light": {"hard sun": r"hard (\w+ )?(sun|light)|direct sun|midday sun", "overcast": r"overcast|cloudy|diffuse daylight", "window": r"window", "flash": r"\bflash\b", "studio": r"studio|soft.?box|strip.?light",
              "one lamp": r"lamp|candle|bulb|street.?light", "back light": r"back.?li(t|ght)|from behind"},
    "ground": {"plain wall": r"\bwall\b|backdrop|seamless|gradient", "sky": r"\bsky\b", "water": r"\b(sea|water|harbour|lake|river)\b", "street": r"street|asphalt|road|pavement", "table": r"table|counter|worktop",
               "room": r"kitchen|bedroom|living room|workshop|interior", "land": r"field|snow|sand|forest|mountain"},
}
HOLLOW = r"\b(8k|masterpiece|stunning|breathtaking|award.winning|ultra.?realistic|hyper.?realistic|high.quality|best quality|beautiful|cinematic|premium|luxur\w+|sophisticated|professional|trending|perfect|epic|magical)\b"
CLASH = [("CAMERA", r"eye.?level", r"overhead|from above|low angle|from below", "eye level and another height"),
         ("CAMERA", r"shallow depth|f/?1\.|wide open", r"everything (is )?sharp|deep focus|f/?(11|16|22)", "shallow and deep focus"),
         ("LIGHTING", r"overcast|diffuse|shadowless", r"hard (sun|shadow|light)|direct sun", "soft and hard light")]
PEOPLE = r"\b(wom[ae]n|m[ae]n|girls?|boys?|child(ren)?|people|person|fashion model|couple|swimmers?|workers?)\b(?!['’])"  # a man's jacket has nobody in it
RATIOS = ("1:1", "3:2", "2:3", "4:3", "3:4", "4:5", "5:4", "9:16", "16:9", "21:9", "4:1", "1:4", "8:1", "1:8")


def parse(text: str) -> dict:
    """The clauses, whatever their order; a clause starts at the beginning of a line, in capitals, with a colon."""
    out, now = {}, None
    for line in text.splitlines():
        if m := re.match(r"\s*([A-Z][A-Z_ ]{3,30}):\s*(.*)", line):
            now = m[1].strip().replace(" ", "_")
            now = ALIAS.get(now, now)
            out[now], line = out.get(now, ""), m[2]
        elif re.match(r"\s*(--|CREATE\s+IMAGE)", line):
            continue
        if now:
            out[now] = f"{out[now]} {line.strip()}".strip()
    return {k: v.rstrip("; ") for k, v in out.items()}


def traits(c: dict) -> dict:
    said = {"distance": "COMPOSITION CAMERA", "viewpoint": "CAMERA COMPOSITION", "lens": "CAMERA", "light": "LIGHTING", "ground": "BACKGROUND"}
    out = {}
    for t, kinds in TRAITS.items():
        text = " ".join(c.get(k, "") for k in said[t].split())
        if hit := next((k for k, p in kinds.items() if re.search(p, text, re.I)), None):
            out[t] = hit
    return out


def settings(c: dict) -> dict:
    text = c.get("OUTPUT", "")
    ratio, size = re.search(r"\b(\d{1,2}):(\d{1,2})\b", text), re.search(r"\b([1248])k\b", text, re.I)
    return {"aspect_ratio": ratio[0] if ratio else None, "resolution": size[0].lower() if size else None}


def problems(c: dict, before: list[dict]) -> tuple[list[str], list[str]]:
    """(to put right before anything is generated, to think about)"""
    bad, think = [], []
    if gone := [k for k in FORM if not c.get(k) and k != "CONCEPT"]:
        bad.append(f"empty or missing: {', '.join(gone)}")
    if left := [k for k, v in c.items() if re.search(r"<[^>]{8,}>", v)]:
        bad.append(f"still the form's own hint: {', '.join(left)}")
    s = settings(c)
    if c.get("OUTPUT") and s["aspect_ratio"] not in RATIOS:
        bad.append("OUTPUT names no aspect ratio a generator takes, such as 4:5")
    for k, a, b, name in CLASH:
        if re.search(a, c.get(k, ""), re.I) and re.search(b, c.get(k, ""), re.I):
            bad.append(f"{k} asks for {name}")
    no = c.get("RESTRICTIONS", "")
    if re.search(r"\bno (people|persons?|humans?)\b", no, re.I) and re.search(PEOPLE, c.get("SUBJECT", ""), re.I):
        bad.append("RESTRICTIONS forbids people, SUBJECT has one")
    if (n := len([x for x in re.split(r"[,;.]\s*", no) if x.strip()])) > 7:
        think.append(f"{n} restrictions: naming a thing can bring it into the picture; keep those this generator really needs")
    body = " ".join(v for k, v in c.items() if k not in ("OUTPUT", "RESTRICTIONS"))
    if len(hollow := sorted({w.lower() for w in re.findall(HOLLOW, body, re.I)})) > 1:
        think.append(f"{', '.join(hollow)}: no camera can do these; say what one would see instead")
    if len(c.get("CONCEPT", "").split()) < 8:
        think.append("CONCEPT is a label, not something that happens" if c.get("CONCEPT") else "no CONCEPT: what does one see, in one sentence, and what has it to do with the claim?")
    if not 90 <= (w := len(body.split())) <= 330:
        think.append(f"{w} words: " + ("the generator decides the rest for you" if w < 90 else "it will drop some of them"))
    mine = traits(c)
    for old in before[-5:]:
        same = [v for k, v in mine.items() if old.get("traits", {}).get(k) == v]
        if len(same) > 3:
            think.append(f"like your '{old['name']}' ({', '.join(same)}): change two of them")
    return bad, think


def cmd_new(a):
    if a.file.exists():
        raise ValueError(f"{a.file.as_posix()} exists already")
    a.file.parent.mkdir(parents=True, exist_ok=True)
    a.file.write_text("CREATE IMAGE\n\n" + "\n\n".join(f"{k}:\n    {v if k == 'OUTPUT' else f'<{v}>'}" for k, v in FORM.items()) + ";\n", encoding="utf-8")
    print(f"Fill in {a.file.as_posix()}, then: picture_prompt.py check {a.file.as_posix()}")
    tell(a.about or a.file.stem, 4)


def cmd_check(a):
    before, wrong = read_jsonl(LOG), 0
    for f in map(Path, expand(a.files)):
        c = parse(f.read_text(encoding="utf-8"))
        bad, think = problems(c, [x for x in before if x["name"] != f.stem])
        wrong += bool(bad)
        s = settings(c)
        print(f"{'FIX' if bad else 'OK '} {f.name}: {', '.join(traits(c).values()) or 'no lens, light or viewpoint recognised'}; aspect_ratio {s['aspect_ratio']}, resolution {s['resolution'] or 'not said'}")
        for x in bad:
            print(f"  wrong: {x}")
        for x in think:
            print(f"  think: {x}")
        before.append({"name": f.stem, "traits": traits(c)})  # prompts checked together are compared with each other as well
    if wrong:
        sys.exit(1)


def cmd_log(a):
    if a.holds == "general" and not a.tested:
        raise ValueError("a lesson for everybody needs a comparison: --tested \"what was compared, on how many briefs, with what result\"; until then it holds once")
    if a.holds == "generator" and not a.model:
        raise ValueError("say which generator: --model")
    c = parse(a.file.read_text(encoding="utf-8"))
    row = {"name": a.file.stem, "date": time.strftime("%Y-%m-%d"), "model": a.model, "verdict": a.verdict, "concept": c.get("CONCEPT", ""), "traits": traits(c),
           "fault": a.fault, "fix": a.fix, "lesson": a.lesson, "holds": a.holds, "tested": a.tested}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({k: v for k, v in row.items() if v}, ensure_ascii=False) + "\n")
    print(f"logged: {row['name']} {a.verdict}")


def tell(words: str, n: int):
    """What earlier pictures taught, the nearest first; failures count as much as successes."""
    want = {w[:5] for w in re.findall(r"[a-z]{4,}", words.lower())}
    rows = [x for x in read_jsonl(LOG) + read_jsonl(OURS) if x.get("lesson")]
    near = lambda x: len(want & {w[:5] for w in re.findall(r"[a-z]{4,}", json.dumps(x, ensure_ascii=False).lower())})  # noqa: E731
    for x in sorted(rows, key=lambda x: (near(x), x.get("holds") == "general"), reverse=True)[:n]:
        level = HOLDS[x.get("holds", "once")].replace("this generator", x.get("model") or "this generator")
        print(f"- {x['verdict']}: {x['lesson']} [{level}{'; ' + x['name'] if x.get('name') else ''}]")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    n = s.add_parser("new"); n.add_argument("file", type=Path); n.add_argument("--about")
    c = s.add_parser("check"); c.add_argument("files", nargs="+")
    g = s.add_parser("log"); g.add_argument("file", type=Path); g.add_argument("--verdict", choices=["kept", "refined", "rejected"], required=True)
    g.add_argument("--lesson", required=True, help="what the next picture should do because of this one"); g.add_argument("--fault"); g.add_argument("--fix"); g.add_argument("--model")
    g.add_argument("--holds", choices=list(HOLDS), default="once"); g.add_argument("--tested")
    k = s.add_parser("learned"); k.add_argument("words", nargs="*")
    a = ap.parse_args()
    {"new": cmd_new, "check": cmd_check, "log": cmd_log, "learned": lambda a: tell(" ".join(a.words), 12)}[a.cmd](a)


if __name__ == "__main__":
    cli(main)
