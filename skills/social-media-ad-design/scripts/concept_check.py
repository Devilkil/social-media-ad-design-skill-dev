#!/usr/bin/env python3
"""Conceptual originality: is this IDEA already common, even if the picture would look different?

originality_check.py compares pixels. This compares what the idea says. For each concept it reports:
  - the most similar studied ads (the notes in knowledge-base/), with a similarity score
  - worn-out executions it repeats, from the category's row in knowledge-base/saturation-map.md
  - directions in the same set that are too close to each other
Verdicts: FRESH, FAMILIAR (look at the matches and sharpen), WORN (replace the idea).

Write each concept as one or two plain sentences: what we see and what it means. Example:
  py concept_check.py --category coffee "A cup of coffee drawn as a battery charging up"
  py concept_check.py --file concepts/concepts.md --category "real estate"   (one concept per "- " line or "## " heading)
  py concept_check.py --json ...
Exit code 1 if any concept is WORN. It is a word-level check: an idea described in very different words can
slip through, and two different ideas sharing many words can look close. Read the matches before acting.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import KB_DIR, USER_DIR, cli, read_jsonl, read_words  # noqa: E402
from pin_search import FILL, SUBJECTS, laid_out, search, words_of  # noqa: E402
from semantic import Finder, build_idf, cosine, coverage, damp, related, stem, tokens, vector  # noqa: E402

SAT = KB_DIR / "saturation-map.md"
VAGUE = FILL | set("day new best local online india indian firm company shop store business service premium app public care planning training centre center".split())  # says nothing about the trade


def library():
    rows = []
    for f in ("pinterest-shortlist.jsonl", "research-shortlist.jsonl"):
        rows += [r for r in read_jsonl(KB_DIR / f) if r.get("note")]
    rows += [{"note": r.get("why", "") + " " + r.get("approach", ""), "url": r.get("url", ""), "ref": r.get("id", "")}
             for r in read_jsonl(USER_DIR / "reference-index.jsonl")]
    return rows


def table():
    """The map's rows as written: category, what everyone does, open space."""
    rows = [[x.strip() for x in line.strip().strip("|").split("|")] for line in SAT.read_text(encoding="utf-8").splitlines()]
    return [tuple(c) for c in rows if len(c) == 3 and c[0] != "Category" and not set(c[0]) <= set("-")]


def saturation():
    out = []
    for name, worn, space in table():
        cell = re.sub(r"\([^)]*\)|:\s+(?:about|nearly|\d).*", "", worn)  # counts and examples in brackets are not executions
        items = [i.strip(" .\"'") for i in re.split(r",|;| and (?=[a-z])", cell)]
        out.append((name, [i for i in items if len(tokens(i)) >= 1], space))
    return out


def plain(category: str) -> str:
    """The row's name without its other names: "Coffee (cafe, espresso)" is Coffee."""
    return re.sub(r"\s*\(.*?\)", "", category)


def rows_for(category, sat):
    """Rows of the map for this trade, best first: one that names it (3), one from the same trade (a tyre shop is car service: 2),
    one that is only related (1). A word found in few rows says more than one found in many ("dog" in "dog food")."""
    if not category:
        return sat
    trend = [r for r in sat if r[0].lower().startswith("trend")]
    same = [r for r in sat if category.strip().lower() in (r[0].lower(), plain(r[0]).lower())]
    if same:
        return same + trend

    asked = f" {' '.join(words_of(category))} "  # "retirement housing" is one trade of its own, not a bit of finance and a bit of property
    whole = [r for r in sat if r not in trend and any(" " in n.strip() and f" {' '.join(words_of(n))} " in asked for n in re.split(r"[,()]", r[0]))]
    if whole:
        return whole + trend

    def words(t):
        joined = " ".join(re.sub("-", "", w) for w in re.findall(r"\w+(?:-\w+)+", t))  # co-working is coworking; bike-taxi is also a taxi
        return [w for w in words_of(f"{t} {joined}") if len(w) > 1 and w not in VAGUE]
    rows = [(r, set(words(plain(r[0]))), set(words(r[0]))) for r in sat if r not in trend]
    alone = [{" ".join(words_of(n)) for n in re.split(r"[,()]", r[0])} for r, _, _ in rows]  # "food" is Restaurants, food, not Pet food; a bank is no power bank
    trades = [set(words(names)) for names, _, _ in SUBJECTS]
    seen_near = [set(words(near.replace("_", " "))) for _, near, _ in SUBJECTS]

    def fits(word):
        """How well each row fits one word, by the strongest kind of match any row has."""
        for hit in ({i: 4.5 if word in alone[i] else 3.0 if word in name else 2.9 for i, (_, name, also) in enumerate(rows) if word in also},
                    {i: 2.5 for i, (_, _, also) in enumerate(rows) if any(same_root(word, w) for w in also)}):
            if hit:
                return hit
        for groups, value in ((trades, 2.0), (seen_near, 1.5)):
            mine = [trades[g] for g, names in enumerate(groups) if word in names]
            hit = {i: value * max(len(name & g) / len(name) for g in mine) for i, (_, name, _) in enumerate(rows) if mine and name}
            if any(hit.values()):
                return {i: v for i, v in hit.items() if v}
        near = related(word)
        return {i: len(near & name) / len(name) for i, (_, name, _) in enumerate(rows) if near & name}

    out = []
    for part in re.split(r"[,;/&+]|\band\b", category):
        score = {}
        for word in dict.fromkeys(words(part)):
            hit = fits(word)
            for i, v in hit.items():
                score[i] = score.get(i, 0) + v / len(hit) ** .5
        top = max(score.values(), default=0)
        out += [i for i in sorted(score, key=lambda i: -score[i]) if score[i] >= max(.6, .7 * top)][:3]
    return [rows[i][0] for i in dict.fromkeys(out)] + trend


def same_root(a: str, b: str) -> bool:
    """photographer/photography, finance/financial"""
    n = len(os.path.commonprefix([a, b]))
    return min(len(a), len(b)) >= 6 and n >= 5 and n >= min(len(a), len(b)) - 2


def no_row(category, rows) -> str:
    """Say so when the category isn't in the saturation map: silence would look like "nothing is worn here"."""
    if not category or any(not r.lower().startswith("trend") for r in rows):
        return ""
    return f"no saturation row for \"{category}\": only general trends and the studied ads were compared, so look at that category's ads yourself"


FIRST = re.compile(r"^[\W\d_]*first (?:thought|idea)s?\b[\W\d_]*", re.I)


def first_thoughts(p: Path):
    """The ideas that came first ("First thought: ..." lines, or a "First thoughts" list) and the file without them."""
    t, first, rest, inside = read_words(p), [], [], False
    if p.suffix == ".json":
        return [], t
    for line in t.splitlines():
        m = FIRST.match(line)
        if m:
            said = line[m.end():].strip(" *_")
            inside = not said  # a heading: its list follows
            first += [said] if said else []
        elif inside and re.match(r"^\s*(?:[-*•]|\d+[.)])\s+\S", line):
            first.append(re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line))
        else:
            inside = inside and not line.strip()
            rest.append(line)
    return first, "\n".join(rest)


# "- what we see. Fact: what only this brand can state. Odd: what is out of place. Line: the words. Why: what it means"
PART = r"(?:fact|odd|line|headline|tie|why|means|we see|approach|said differently|in other words)"
# The ten ways to make a post, in the order of references/design-approaches.md, with what else people call them
APPROACHES = {"typography-led": r"typo|\btype\b|lettering", "editorial": r"editorial|magazine", "conceptual": r"concept", "minimal": r"minimal", "storytelling": r"story",
              "experimental": r"experiment", "mixed media": r"mixed|collage", "visual treatment": r"treatment", "product photograph": r"product|still.?life", "design system": r"system|series"}
NO_PICTURE = ("typography-led", "editorial", "experimental", "design system")  # the letters, the page or the rule carry the idea


def approach_of(concept: str) -> str | None:
    """The approach a direction names: one of APPROACHES, "?" for any other word, None when it names none."""
    m = re.search(r"\bapproach\W{0,3}:\W{0,3}([^.;:(\n]+)", concept, re.I)
    return next((k for k, p in APPROACHES.items() if re.search(p, m[1], re.I)), "?") if m else None


def chosen(p: Path, n: int) -> list[int]:
    """The directions a "Chosen: 2" line names, counted from 0; none when there is no such line."""
    m = re.search(r"^\W*(?:chosen|built|pick(?:ed)?)\b[^\d\n]{0,20}(\d+(?:[ ,&+]+(?:and )?\d+)*)", read_words(p), re.I | re.M)
    return [int(x) - 1 for x in re.findall(r"\d+", m[1]) if 0 < int(x) <= n] if m else []


def built(p: Path, concepts: list[str]) -> list[str]:
    """The approaches that were built: of the directions a "Chosen: 2" line names (several posts: "Chosen: 1, 3"), or the one all share."""
    ways = [approach_of(c) for c in concepts]
    named = [ways[i] for i in chosen(p, len(ways))] or (ways[:1] if len(set(ways)) == 1 else [])
    return [w for w in dict.fromkeys(named) if w and w != "?"]


def has_reason(concept: str) -> bool:
    """A picture earns its place with a fact only this brand can state, or with something out of place. Up to 1.10 only the second counted, and ads became riddles."""
    return bool(re.search(r"\b(?:fact|odd)\W{0,3}:\W{0,3}(?!none\b)\w", concept, re.I))


RETOLD = re.compile(rf"\b(?:said differently|in other words)\W{{0,3}}:\W{{0,3}}(.*?)(?=\b{PART}\W{{0,3}}:|\(E\d|$)", re.I | re.S)


def retold_of(concept: str) -> str:
    """The same idea once more, in other plain English words ("Said differently: ..."): what the search needs to find its twin."""
    m = RETOLD.search(concept)
    return m[1].strip(" *_") if m else ""


def picture_of(concept: str) -> str:
    """A direction without its labels and its headline: the words of a line look like other ads' subjects."""
    t = re.sub(r"\bapproach\W{0,3}:[^.;:(\n]*[.;]?", " ", RETOLD.sub(" ", concept), flags=re.I)
    t = re.sub(rf"\b(?:head)?line\W{{0,3}}:.*?(?=\b{PART}\W{{0,3}}:|\(E\d|$)", " ", t, flags=re.I | re.S)
    t = re.sub(rf"\b{PART}\W{{0,3}}:", " ", t, flags=re.I)
    return t if len(t.strip()) >= 8 else concept


# "- What it means: ..." describes the idea above it; "- **The roster**: a cup in line ..." is an idea of its own
ABOUT = re.compile(r"^\W*(?:what|why|how|idea(?! ?\d)|insight|meaning|means|headline|copy|line|cta|visual|picture|image|lane|layout|type|typography|colou?r|medium|viewpoint|mechanism|engine"
                   r"|fact|odd|approach|said|scroll|brand|product|format|risk|verdict|nearest|concept check|audience|source)\w*\b[^:?.]{0,50}[:?]", re.I)


def points(t: str) -> list[str]:
    """The points of a list, one string each; "Odd: ..." and "Line: ..." may stand on lines of their own below it."""
    out, base = [], None
    for l in t.splitlines():
        m = re.match(r"^(\s*)(?:[-*•]|\d+[.)])\s+(?=\S)", l)
        base = len(m[1]) if m and base is None else base
        if m and len(m[1]) <= base:
            out.append(l[m.end():])
        elif out and out[-1] is not None and (l[:1].isspace() and l.strip() or re.match(rf"\W*{PART}\W{{0,3}}:", l, re.I)):
            out[-1] += " " + (l[m.end():] if m else l.strip())
        elif out:
            out.append(None)  # a gap: what follows isn't part of the point above
    return [l for l in out if l]


def parse_file(p: Path):
    t = first_thoughts(p)[1]
    if p.suffix == ".json":
        d = json.loads(t)
        return [x if isinstance(x, str) else " ".join(str(v) for v in x.values()) for x in d]
    heads = re.split(r"^#{2,3} ", t, flags=re.M)
    if len(heads) > 2:
        out = []
        for h in heads[1:]:
            own = [x for x in points(h.partition("\n")[2]) if not ABOUT.match(x)]
            out += own if len(own) > 1 else [" ".join([l for l in h.split("\n") if l.strip()][:9])]  # a list of ideas, or one card
        return out
    lines = points(t)
    return lines or [l.strip() for l in t.splitlines() if len(l.split()) >= 4 and not l.startswith("#")]


def cached_lib_vectors(lib, enc):
    import hashlib
    import numpy as np
    from _common import cached
    notes = [r["note"] for r in lib]
    key = hashlib.sha256("\n".join(notes).encode("utf-8")).digest()
    return cached("embed-lib", key, lambda: enc(notes).tolist())[0]


def comparable(c: str) -> bool:
    """The library's notes are in English: a sentence mostly in another script has nothing to match, which is not FRESH."""
    letters = [ch for ch in c if ch.isalpha()]
    return len(tokens(c)) >= 3 and sum(ch.isascii() or "\u00c0" <= ch <= "\u024f" for ch in letters) >= .5 * len(letters)


# Words in the studied notes that describe how an ad looks, not what its idea is
LOOK = {stem(w) for w in "red dark blue white black yellow green pink orange navy beige grey bold huge big small tiny giant type photo poster headline copy text logo minimal series woman man people hand".split()}


def share_of(note: dict, own: set) -> float:
    """How much of a studied ad's idea is inside this concept (rare words count more). Unlike cosine it doesn't fade
    when the concept is described at length. On the labelled ideas: repeats mostly over .5, unusual ideas never."""
    hit = own & note.keys()
    return sum(note[t] for t in hit) / sum(note.values()) if len(hit) >= 2 else 0.0


def check(concepts, category, top=5, embed=False, first=(), said=()):
    """first: the ideas that came to mind first. Separate runs of one model often have the same idea for the same brief
    (5 of 7 briefs in the benchmark), so a direction that repeats one is FAMILIAR even when no studied ad is close.
    said: each idea once more in other plain English words, or "". The studied notes are short English sentences: an idea told
    in its own way, or in Hindi, shares no word with the note of the ad it repeats. This line finds it (60 retold ads: among the
    first eight 3% without, 93% with). It decides which ads are shown, not the verdict: whether one works the same way is read, not counted."""
    lib = library()
    idf = build_idf([r["note"] for r in lib] + concepts)
    sat = rows_for(category, saturation())
    said = [*said, *[""] * (len(concepts) - len(said))]
    told = [f"{c} {s}" for c, s in zip(concepts, said)]
    # Words shared by the category or by most of the options describe the product, not the idea: damp them.
    shared = set(tokens(category or ""))
    # Its wider world ("plate" for food) is muted less: it can be the idea itself.
    world = {w for t in shared for w in related(t)}
    if len(concepts) > 1:
        cnt = {}
        for c in told:
            for t in set(tokens(c)):
                cnt[t] = cnt.get(t, 0) + 1
        shared |= {t for t, n in cnt.items() if n > len(concepts) / 2}
    world -= shared

    def weigh(text):
        return damp(damp(vector(text, idf), shared), world, .45)

    finder = Finder(lib) if any(said) else None
    toks = [set(tokens(r["note"])) - shared for r in lib]
    notes = [(weigh(r["note"]), ts, {t: idf.get(t, idf[""]) for t in ts - LOOK}) for r, ts in zip(lib, toks)]
    cv, fv, E = [weigh(c) for c in concepts], [weigh(f) for f in first], None
    if embed:
        from semantic import embedder
        enc = embedder()
        if enc is None:
            print("embeddings unavailable (sentence-transformers or the model not installed): word matching only", file=sys.stderr)
        else:
            import numpy as np
            E = enc(concepts) @ np.asarray(cached_lib_vectors(lib, enc)).T

    def against(text, meaning=None):
        """How close each studied ad is. A score built from one shared word or from loosely related ones (hour/clock)
        isn't the same idea: count a match only when two of the words themselves meet."""
        q, own, out = weigh(text), set(tokens(text)) - shared, []
        total = sum(idf.get(t, idf[""]) for t in own) or 1
        for i, (v, ts, note) in enumerate(notes):
            both = share_of(note, own) * sum(idf.get(t, idf[""]) for t in own & ts) / total
            s = min(cosine(q, v), 1.25 * both ** .5)  # two everyday words in common (house, street) are not a common idea
            if meaning is not None:  # meaning across languages; embedding cosines run ~.25 higher than word cosines
                s = max(s, float(meaning[i]) - .25)
            out.append(max(s, .7 * share_of(note, own)) if meaning is not None or len(own & ts) >= 2 else min(s, .3))
        return out

    res = []
    for i, c in enumerate(concepts):
        own = set(tokens(c)) - shared
        sims = sorted(zip(against(c, None if E is None else E[i]), lib), key=lambda x: -x[0])[:top]
        worn = []
        for cat, items, _ in sat:
            for it in items:
                cov = max(coverage(it, c), coverage(it, c, loose=True) if len(set(tokens(it)) & set(tokens(c))) >= 2 else 0)
                if cov < 1 and not category:  # every trade's list: a SIM card as a door is not any card on any door, its rarest word must be there
                    rare = max(tokens(it), key=lambda t: idf.get(t, idf[""]), default="")
                    if rare not in tokens(c) and not related(rare) & set(tokens(c)):
                        continue
                # one word (keyhole, umbrellas) is worn in its own category, not in every other one
                if cov >= 0.66 and (len(tokens(it)) >= 2 or (category and cov == 1 and len(tokens(it)[0]) > 3 and
                                                                (len(it.split()) == 1 or it.lower() in c.lower()))):
                    worn.append({"category": plain(cat), "execution": it, "match": round(cov, 2)})
        peers = [j + 1 for j in range(len(concepts)) if j != i and cosine(cv[i], cv[j]) >= 0.45]
        again = [f for f, v in zip(first, fv) if cosine(cv[i], v) >= .3 and len(own & set(tokens(f))) >= 2]
        top_sim = sims[0][0] if sims else 0
        close = [s for s, _ in sims if s >= 0.42]
        near = [s for s in close if s >= 0.6]  # a shared audience (parents, office workers) alone lands around 0.5
        verdict = "UNCHECKED" if not comparable(told[i]) else "WORN" if worn or len(near) >= 2 else "FAMILIAR" if close or top_sim >= 0.38 or peers or again else "FRESH"
        res.append({"concept": c, "verdict": verdict, "worn_executions": worn[:5], "too_close_to_directions": peers, "first_thought": again[:1],
                    "nearest": [{"score": round(s, 2), "note": r["note"][:160], "url": r.get("url", "")} for s, r in sims],
                    "to_read": [{"note": r["note"][:160], "url": r.get("url", "")} for _, r in (finder.best(told[i]) if said[i] else [])],
                    "open_space": [o for cat, _, o in sat if not cat.lower().startswith("trend")][:2]})
    return res, len(lib), [plain(r[0]) for r in sat]


def near_ads(category: str, like: str, n: int = 6):
    """Ads of the same trade that had an idea, the nearest situation first, at most two per engine. The last two places are
    for ads marked strong in the third study, whose layout is known: with a word of this trade, or else from the wider one."""
    rows = [r for f in ("pinterest-shortlist.jsonl", "research-shortlist.jsonl") for r in read_jsonl(KB_DIR / f) if r.get("note")]
    trade = re.sub(r"\b(?:flats?|apartments?)\b", "property", category, flags=re.I)  # "flat colour" is in half the notes
    found = search(rows, trade, 160, 160)[0]
    ideas = [r for r in found if r.get("engine")][:80]
    named = [r for r in ideas if not r.get("related")]
    fits = dict(zip(map(id, rows), Finder(rows).scores(like)))
    near = [r.get("trade") for r in (ideas or found)[:20]]
    wide, votes = Counter(near).most_common(1)[0] if near else ("", 0)
    strong = [r for r in rows if r.get("strong") and r["trade"] == wide and votes >= .4 * len(near)]  # "pottery class" finds cars of a class
    here = {r["ref"] for r in found}
    strong = sorted(strong, key=lambda r: (r["ref"] not in here, -fits[id(r)]))[:2]
    out = []
    for r in sorted(named if len(named) >= 3 else ideas, key=lambda r: (-fits[id(r)], r["engine"] == "E1")):
        if len(out) < n - len(strong) and sum(x["engine"] == r["engine"] for x in out) < 2:
            out.append(r)
    return out + strong


def rules_for(text: str, offer: bool = False):
    """Rows of the table in references/ad-rules.md that fit this trade."""
    rows = []
    for line in (KB_DIR.parent / "references" / "ad-rules.md").read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 3 and c[0].startswith("**"):
            rows.append((c[0].replace("**", ""), c[1], c[2]))

    def names(row):
        return {n.strip().lower() for n in re.split(r"[,()]", row)} - {""}

    # "pizza" isn't in this table; the map of trades knows that it belongs to "Restaurants, food"
    known = [r for r in rows_for(text, table()) if not r[0].lower().startswith("trend")][:2] if text else []
    trade = set().union(*(names(plain(r[0])) for r in known))
    said = set(words_of(text or "")) - VAGUE
    named = [r for r in rows if any(w == x or same_root(w, x) for w in said for x in words_of(r[0]))]
    if "pet food" in trade:  # the food rules are for people's food
        named = [r for r in named if not r[0].startswith("Food")]
    return [r for r in rows if r in named or names(r[0]) & trade or (offer and r[0].startswith("Any offer"))]


INDIA = r"\u20b9|\brs\.? ?\d|\brupees?\b|\bindian?\b|\bhindi\b|\b(?:mumbai|delhi|bengaluru|bangalore|pune|chennai|kolkata|hyderabad|ahmedabad|jaipur|kochi|goa|lucknow|surat|indore|gurgaon|noida)\b"


def home(brief: str) -> bool:
    """Does the brief name India: a price in rupees, a city?"""
    return bool(re.search(INDIA, brief, re.I))


def abroad(brief: str) -> bool:
    """Does the brief say that the ad runs outside India? Only then are the Indian rules left out."""
    other = (r"[\u20ac\u00a3$\u00a5]|\beuros?\b|\bdollars?\b|\b(?:usa|united states|canada|uk|england|scotland|ireland|australia|new zealand|germany|austria|switzerland|france|spain|portugal|italy|netherlands|belgium|denmark|sweden|norway|"
             r"finland|poland|japan|brazil|mexico|south africa|nigeria|kenya|singapore|indonesia|dubai|london|berlin|hamburg|vienna|zurich|paris|madrid|barcelona|lisbon|porto|rome|milan|amsterdam|brussels|copenhagen|stockholm|oslo|"
             r"helsinki|dublin|new york|chicago|los angeles|toronto|vancouver|melbourne|sydney|hobart|brisbane|perth|auckland|wellington|cape town|johannesburg|lagos|nairobi|tokyo|jakarta|rotterdam|galicia|bergen|leeds|manchester|sheffield|birmingham|bristol|glasgow|edinburgh|munich|cologne|lyon|marseille|turin|naples|seville|valencia|ghent|antwerp|utrecht|gothenburg|warsaw|krakow|prague|budapest|athens|istanbul|san francisco|austin|seattle|boston|montreal|adelaide|cairo|accra|seoul|osaka|bangkok|manila)\b")
    return bool(re.search(other, brief, re.I)) and not home(brief)


def sheet(category: str, like: str, offer: bool = False, brief: str = "") -> str:
    """One page to read before any idea is written: what is worn and what exists in this trade, its ad rules, and where ideas come from."""
    out = []
    rows = [r for r in rows_for(category, table()) if not r[0].lower().startswith("trend")][:2]
    said = set(words_of(category)) - VAGUE
    for name, worn, space in rows:  # a darning shop gets the car workshops' row: both repair
        near = sum(any(w == x or same_root(w, x) for x in words_of(name)) for w in said) * 2 < len(said)
        out += [f"Worn in {plain(name)}{' (nearest trade on file; skip these two lines if it is not yours)' if near else ''}: {worn}", f"Rarely seen there: {space}"]
    if not rows:
        out.append(no_row(category, []))
    ads = near_ads(category, like or category)
    if ads:
        out.append("Ads that already exist in this trade. Learn the mechanism (E1 to E29 are its kinds, references/pinterest-ad-intelligence.md §1), don't repeat the ad:")
        out += [f"- {r['note'][:150]} [{r['engine']}]" if r.get("engine") else f"- {r['note'][:150]}. Why it works: {r['why']}. Laid out: {'; '.join(laid_out(r).split(' | ')[:3])}" for r in ads]
    return "\n".join(out + rules_said(category, offer, brief))


def rules_said(category: str, offer: bool = False, brief: str = "") -> list[str]:
    """What the law and the platform want to see on an ad of this trade."""
    out, rules = [], [] if abroad(brief) else rules_for(category, offer)
    if abroad(brief):
        out.append("It doesn't run in India, so the Indian rules on file are left out. Property, health, finance, food claims, alcohol: ask the client what the law there wants on the ad.")
    elif not rules_for(category):
        out.append("No ad rules listed for this trade. If it is regulated (property, coaching, medicines, food, funds, insurance, money games, alcohol): references/ad-rules.md")
    for name, must, never in rules:
        out.append(f"{'Ad rules in India' if home(brief) else 'If the ad runs in India'}, {plain(name).lower()}. " + " ".join(x for x in (f"Must: {must}." if must else "", f"May not: {never}." if never else "") if x))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("concept", nargs="*")
    ap.add_argument("--file")
    ap.add_argument("--category", help="client category, to read its saturation-map row (e.g. coffee, real estate)")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--embed", action="store_true", help="also match by meaning with local multilingual embeddings, if installed (never downloads)")
    a = ap.parse_args()
    if not a.file and len(a.concept) == 1 and re.search(r"\.(md|txt)$", a.concept[0].strip(), re.I):
        a.file = a.concept.pop().strip()  # a path is where the ideas are, not an idea
    concepts = list(a.concept) + (parse_file(Path(a.file)) if a.file else [])
    if not concepts:
        ap.error("give at least one concept, or --file")
    res, n, cats = check(concepts, a.category, a.top, a.embed, first_thoughts(Path(a.file))[0] if a.file else ())
    if a.json:
        print(json.dumps({"compared": n, "categories": cats, "results": res}, ensure_ascii=False, indent=1))
    else:
        print(f"compared with {n} studied ads; saturation rows: {', '.join(cats) or 'none'}")
        print(f"{no_row(a.category, cats)}\n")
        for i, r in enumerate(res, 1):
            print(f"{i}. {r['verdict']}  {r['concept'][:110]}")
            if r["verdict"] == "UNCHECKED":
                print("   nothing to compare: write it as one plain English sentence (what we see, what it means), even if the ad is in another language\n")
                continue
            for w in r["worn_executions"]:
                print(f"   worn in {w['category']}: {w['execution']}")
            if r["too_close_to_directions"]:
                print(f"   too close to direction(s) {r['too_close_to_directions']}: make them differ in idea, not look")
            if r["first_thought"]:
                print(f"   your first thought: {r['first_thought'][0][:110]}")
            near = [m for m in r["nearest"][:3] if m["score"] > .3]  # .3 and under share one word at most
            for m in near:
                print(f"   {m['score']:.2f}  {m['note'][:110]}  {m['url']}")
            if not near:
                print("   nothing close among the studied ads")
            if r["verdict"] != "FRESH" and r["open_space"]:
                print(f"   open space: {r['open_space'][0][:160]}")
            print()
    sys.exit(1 if any(r["verdict"] in ("WORN", "UNCHECKED") for r in res) else 0)


if __name__ == "__main__":
    cli(main)
