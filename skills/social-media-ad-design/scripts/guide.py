#!/usr/bin/env python3
"""Ask the guides one question instead of reading them.

  py guide.py "how large may the logo be"  ["another question" ...]   [--words 350]

Prints the paragraphs, list points and table rows of references/ that answer it, with their file and section. A whole guide costs
2,000 to 3,000 tokens and stays in the conversation for the rest of the job; an answer costs about 400.
"""
from __future__ import annotations

import argparse
import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli  # noqa: E402
from semantic import build_idf, found_by, related, stem, tokens  # noqa: E402

HERE = Path(__file__).resolve().parent.parent
ASKING = {stem(w) for w in "may must can could should need want do make get use give look like way best good right many much large big long next ad ads".split()}  # in every question, in no answer


@lru_cache(maxsize=1)
def blocks() -> list[dict]:
    """Every paragraph, list point and table row, with the headings above it and, for a row, the names of its columns."""
    out = []
    for f in sorted((HERE / "references").glob("*.md")) + [HERE / "templates" / "picture-and-build.md"]:
        title, head, cols, code = "", "", "", False
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("```"):
                code = not code
                continue
            if m := re.match(r"^(#+) +(.*)", line) if not code else None:
                title, head, cols = (m[2], "", "") if len(m[1]) == 1 else (title, m[2], "")
                continue
            t = line.strip()
            if not t or re.fullmatch(r"[|:\- ]+", t):
                continue
            row = t.startswith("|")
            if row and not cols:
                cols = t
                continue
            cols = cols if row else ""
            if out and not row and not re.match(r"[-*•] |\d+\. ", t) and out[-1]["file"] == f.name and out[-1]["head"] == head and not out[-1]["row"] and out[-1]["open"]:
                out[-1]["text"] += "\n" + t  # a line of the same paragraph or code
                continue
            out.append({"file": f.name, "title": title, "head": head, "cols": cols, "text": t, "row": row, "open": True})
        if out:
            out[-1]["open"] = False
    return out


def answer(question: str, words: int = 350) -> list[dict]:
    """The blocks that fit best, the best first, up to about so many words."""
    B = blocks()
    text = [tokens(f"{b['head']} {b['head']} {b['title']} {b['cols']} {b['text']}") for b in B]
    idf = build_idf([f"{b['head']} {b['title']} {b['text']}" for b in B])
    own = set(tokens(question)) - ASKING
    near = {r for t in own for r in related(t)} - own
    mean = sum(map(len, text)) / len(text)
    whole = sum(idf.get(t, idf[""]) for t in own) or 1
    score = [(found_by(own, t, idf, mean) + .25 * found_by(near, t, idf, mean)) * (.3 + sum(idf.get(w, idf[""]) for w in own & set(t)) / whole) for t in text]
    out, n = [], 0
    for i in sorted(range(len(B)), key=lambda i: -score[i]):
        long = len(B[i]["text"].split())
        if out and (n + long > words or score[i] <= 0 or len(out) > 2 and score[i] < .4 * out[0]["score"]):
            break
        out.append({**B[i], "score": round(score[i], 1), "at": i})
        n += long
    return out


def show(found: list[dict]) -> str:
    out, last = [], None
    for b in sorted(found, key=lambda b: (-max(x["score"] for x in found if (x["file"], x["head"]) == (b["file"], b["head"])), b["at"])):
        place = (b["file"], b["head"])
        if place != last:
            out.append(f"[{b['file']}{' § ' + b['head'] if b['head'] else ''}]")
            if b["cols"]:
                out.append(b["cols"])
        out.append(b["text"])
        last = place
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="+")
    ap.add_argument("--words", type=int, default=350)
    a = ap.parse_args()
    for q in a.question:
        found = answer(q, a.words)
        print((f"## {q}\n" if len(a.question) > 1 else "") + (show(found) if found and found[0]["score"] > 0 else "nothing in the guides about that"))


if __name__ == "__main__":
    cli(main)
