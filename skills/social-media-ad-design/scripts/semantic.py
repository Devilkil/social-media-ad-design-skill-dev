"""Meaning-level text matching without model downloads: stemming, a hand-built concept map and TF-IDF.

Used by concept_check.py (is this idea already done?) and by the other checks. Words in one concept group count
as related, so "bed" finds "mattress" and "late" finds "clock". It is approximate: it finds ideas described in
similar words, not every idea that means the same thing.
"""
from __future__ import annotations

import math
import re
from functools import lru_cache
from collections import Counter

STOP = set("""the a an and or of to in on for with by is it this that as at from be are was its into their his her
they them you your we our us he she i me my not no but so if then than out up down over under very just only also
one two three some any all each more most less few can will would should could has have had do does did who whom
which what when where why how there here about after before while like as such per via onto off own same too""".split())

# Each group: words that point at the same idea territory in ads. Keep groups narrow; broad ones flatten the search.
GROUPS = """
sleep bed mattress pillow duvet blanket nap insomnia dream bedtime snore sheep tired yawn
time clock hour minute watch late early wait queue deadline calendar alarm schedule
money price cost cash coin wallet bill rupee dollar salary loan save saving discount cheap expensive budget
phone mobile smartphone screen app notification scroll swipe text message whatsapp chat
traffic jam car road commute drive driver bus metro train taxi lane highway
food meal eat eating hungry plate kitchen cook cooking recipe dinner lunch breakfast snack
coffee espresso caffeine cup mug cafe brew
tea chai kettle
drink beverage soda cola juice bottle can sip thirst
water drop rain wet splash ocean sea wave pool swim
heat hot sun summer sweat fire flame burn
cold ice frozen freeze winter snow frost fridge
love heart romance couple date dating kiss valentine wedding marriage
family mother mom father dad parent child kid baby son daughter grandparent home
friend friendship together share sharing group gang
work office job desk meeting boss career employee laptop deadline
school study student exam teacher education learn university homework
health doctor hospital clinic medicine pill pain body patient care
skin face beauty cream glow wrinkle acne makeup lipstick
hair shampoo barber salon bald
body fitness gym workout muscle run running runner sport training athlete
shoe sneaker foot feet step walk boot
dog cat pet puppy paw animal
plant garden tree leaf flower grow seed soil
city street building house apartment property real estate key door room wall
travel trip holiday vacation hotel flight plane luggage passport beach tourist
light lamp bulb bright dark shadow night
sound noise music loud quiet silence ear hear listen song
eye see vision glasses look sight blind
lie truth honest fake real flaw mistake error wrong
fear scared danger risk safe safety security lock protect shield
clean dirty stain dust wash soap mess
old age ageing elderly young youth memory nostalgia past retro
fast speed quick slow delay instant
small tiny mini huge giant big scale
win lose game play competition match score
festival diwali holi eid christmas new year celebration party
gift present wrap surprise
paper print newspaper letter document form note label receipt
word type letter headline sentence line copy
"""
_MAP: dict[str, set[str]] = {}


def stem(t: str) -> str:
    if len(t) > 4 and t.endswith(("ies", "ie")):  # movie, movies
        return t[:-3 if t[-1] == "s" else -2] + "y"
    if len(t) > 5 and t.endswith("ing"):
        t = t[:-3]
        return t[:-1] if len(t) > 3 and t[-1] == t[-2] else t
    if len(t) > 4 and re.search(r"(ss|x|z|ch|sh)es$", t):
        return t[:-2]
    return t[:-1] if len(t) > 3 and t.endswith("s") and not re.search(r"(ss|us|is)$", t) else t


for _g in GROUPS.strip().split("\n"):
    _s = {stem(w) for w in _g.split()}
    for _w in _s:
        _MAP.setdefault(_w, set()).update(_s)


@lru_cache(maxsize=65536)  # the studied notes are read again for every idea
def _tokens(s: str) -> tuple:
    return tuple(stem(t) for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in STOP and len(t) > 1)


def tokens(s: str) -> list[str]:
    return list(_tokens(s or ""))


def related(t: str) -> set[str]:
    return _MAP.get(t, set()) - {t}


@lru_cache(maxsize=65536)
def _terms(s: str, expand: float) -> tuple:
    v: Counter = Counter()
    for t in _tokens(s):
        v[t] += 1.0
        for r in related(t):
            v[r] += expand
    return tuple(v.items())


def vector(s: str, idf: dict | None = None, expand: float = 0.35) -> dict[str, float]:
    """Term weights; related words get a share of the weight so near-synonyms meet."""
    terms = _terms(s or "", expand)
    if idf:
        top = idf.get("", 1.0)  # an unseen word is as rare as it gets; build_idf stores the maximum once
        return {t: w * idf.get(t, top) for t, w in terms}
    return dict(terms)


def build_idf(docs: list[str]) -> dict[str, float]:
    df: Counter = Counter()
    for d in docs:
        df.update(set(tokens(d)))
    n = max(len(docs), 1)
    idf = {t: math.log((n + 1) / (c + 0.5)) for t, c in df.items()}
    idf[""] = max(idf.values(), default=1.0)
    return idf


def cosine(a: dict, b: dict) -> float:
    if not a or not b:
        return 0.0
    dot = sum(w * b.get(t, 0.0) for t, w in a.items())
    na = math.sqrt(sum(w * w for w in a.values()))
    nb = math.sqrt(sum(w * w for w in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def found_by(query: set, note: list, idf: dict, mean: float) -> float:
    """How well a note answers a line of search words: each word that meets counts by its rarity, a long note a little less (BM25).
    The line may hold many words for one thing, so unlike cosine this doesn't fall when most of them miss."""
    n = Counter(note)
    return sum(idf.get(t, idf[""]) * f * 2.2 / (f + .6 + .6 * len(note) / mean) for t, f in n.items() if t in query)


class Finder:
    """Finds studied ads by what they mean. A note is one short line about one picture; its field "also" holds the words somebody
    else would use for it: other names of the things, the human situation, the feeling, the trade."""

    def __init__(self, rows: list[dict]):
        self.rows = rows
        self.notes = [tokens(r["note"]) for r in rows]
        self.also = [[t for t in tokens(r.get("also", "")) if t not in n] for r, n in zip(rows, map(set, self.notes))]
        self.idf = build_idf([f"{r['note']} {r.get('also', '')}" for r in rows])
        self.mean = sum(map(len, self.notes)) / max(len(rows), 1) or 1

    def scores(self, text: str) -> list[float]:
        q = set(tokens(text))
        near = {r for t in q for r in related(t)} - q
        return [sum(w * (found_by(x, n, self.idf, self.mean) + .5 * found_by(x, a, self.idf, 20)) for x, w in ((q, 1), (near, .3)))
                for n, a in zip(self.notes, self.also)]

    def best(self, text: str, n: int = 8) -> list[tuple[float, dict]]:
        return [x for x in sorted(zip(self.scores(text), self.rows), key=lambda x: -x[0])[:n] if x[0] > 0]


def coverage(item: str, text: str, loose: bool = False) -> float:
    """Share of an item's content words found in text. Strict by default: the same word (after stemming).
    loose=True also counts a related word, which suits search but over-matches when judging repetition."""
    it = [t for t in tokens(item) if len(t) > 2]
    if not it:
        return 0.0
    tx = set(tokens(text))
    hit = sum(1 for t in it if t in tx or (loose and related(t) & tx))
    return hit / len(it)


def damp(v: dict, words: set, factor: float = 0.15) -> dict:
    """Lower the weight of words every option shares (the product, the category), so the idea decides."""
    return {t: w * (factor if t in words else 1.0) for t, w in v.items()}


def embedder():
    """Optional multilingual embeddings, only if sentence-transformers and a model are already on this machine.
    Never downloads. Model from SMAD_EMBED_MODEL (default paraphrase-multilingual-MiniLM-L12-v2). None if absent."""
    import os
    try:
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer(os.environ.get("SMAD_EMBED_MODEL", "paraphrase-multilingual-MiniLM-L12-v2"),
                                local_files_only=True)
    except Exception:
        return None
    return lambda texts: m.encode(list(texts), normalize_embeddings=True)
