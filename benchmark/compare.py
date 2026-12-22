#!/usr/bin/env python3
"""Blind comparison of several makers on the same briefs (blind.py does the same for two).

Run folder:  <run>/<brief>/<maker>.png   one ad per maker and brief, all the same size
             <run>/<brief>/<maker>.json  optional: {"tokens": n, "calls": n, "seconds": n}
  python3 compare.py make <run> --sheets 3   writes <run>/<brief>/sheet-1.jpg ...: the ads in a new random order on each, numbered,
                                             and <run>/key.json, which no judge may see
  python3 compare.py score <run>             reads <run>/<brief>/votes/*.json, each {"judge": "...", "kind": "ai" or "person",
                                             "sheet": 1, "order": [3, 1, 2]} with the numbers on the sheet from best to weakest
AI judges and people are never added together.
"""
import argparse
import itertools
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def briefs(run: Path) -> dict[str, list[str]]:
    out = {}
    for b in sorted(p for p in run.iterdir() if p.is_dir()):
        makers = sorted(p.stem for p in b.glob("*.png"))
        if len(makers) > 1:
            out[b.name] = makers
    return out


def make(run: Path, sheets: int, height: int = 1000) -> None:
    key, rnd = {}, random.SystemRandom()
    try:
        font = ImageFont.truetype("arial.ttf", 44)
    except OSError:
        font = ImageFont.load_default()
    for b, makers in briefs(run).items():
        ims = {m: Image.open(run / b / f"{m}.png").convert("RGB") for m in makers}
        ims = {m: i.resize((round(i.width * height / i.height), height), Image.LANCZOS) for m, i in ims.items()}
        used, key[b] = set(), {}
        for n in range(1, sheets + 1):
            while True:  # a new order for every sheet, as long as there is one: the first place must not help the same maker twice
                order = makers[:]
                rnd.shuffle(order)
                if tuple(order) not in used or len(used) >= math.factorial(len(makers)):
                    break
            used.add(tuple(order))
            row = len(order) if len(order) < 5 else math.ceil(len(order) / 2)  # five in one line get too small to judge
            rows = [order[i:i + row] for i in range(0, len(order), row)]
            wide = max(sum(ims[m].width + 40 for m in r) for r in rows) + 40
            sheet = Image.new("RGB", (wide, len(rows) * (height + 110)), "white")
            d = ImageDraw.Draw(sheet)
            for j, r in enumerate(rows):
                x, y = 40, j * (height + 110)
                for i, m in enumerate(r, j * row + 1):
                    d.text((x, y + 20), str(i), fill="black", font=font)
                    sheet.paste(ims[m], (x, y + 80))
                    x += ims[m].width + 40
            sheet.save(run / b / f"sheet-{n}.jpg", quality=92)
            key[b][str(n)] = order
    (run / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print(f"{len(key)} briefs, {sheets} sheets each. The key is in {run / 'key.json'}: keep it from the judges.")


def chance(wins: int, n: int) -> float:
    """Two-sided sign test: how often a fair coin would be at least as one-sided."""
    k = max(wins, n - wins)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n) if n else 1.0


def score(run: Path) -> None:
    key, votes, bad = json.loads((run / "key.json").read_text(encoding="utf-8")), {}, 0
    for b, orders in key.items():
        for f in sorted((run / b / "votes").glob("*.json")) if (run / b / "votes").is_dir() else []:
            v = json.loads(f.read_text(encoding="utf-8"))
            order = orders.get(str(v.get("sheet")))
            if not order or sorted(v.get("order", [])) != list(range(1, len(order) + 1)) or v.get("kind") not in ("ai", "person"):
                bad += 1
                print(f"left out, not a full ranking: {f}")
                continue
            votes.setdefault(v["kind"], []).append((b, v.get("judge", f.stem), [order[i - 1] for i in v["order"]]))
    if not votes:
        sys.exit("No votes yet.")
    for kind, title in (("ai", "AI judges"), ("person", "People")):
        rows = votes.get(kind)
        if not rows:
            print(f"\n{title}: no votes")
            continue
        makers = sorted({m for _, _, r in rows for m in r})
        print(f"\n{title}: {len(rows)} rankings by {len({j for _, j, _ in rows})} judges on {len({b for b, _, _ in rows})} briefs")
        print("| Maker | Mean place | First | Last |\n|---|---|---|---|")
        place = {m: [r.index(m) + 1 for _, _, r in rows if m in r] for m in makers}
        for m in sorted(makers, key=lambda m: sum(place[m]) / len(place[m])):
            last = sum(1 for _, _, r in rows if r[-1] == m)
            print(f"| {m} | {sum(place[m]) / len(place[m]):.2f} | {place[m].count(1)} | {last} |")
        print("Pairs, by brief (a brief counts once, for whoever most judges put higher):")
        for a, c in itertools.combinations(makers, 2):
            won = lost = 0
            for b in key:
                d = sum(1 if r.index(a) < r.index(c) else -1 for x, _, r in rows if x == b and a in r and c in r)
                won, lost = won + (d > 0), lost + (d < 0)
            print(f"  {a} {won} : {lost} {c}   chance {chance(won, won + lost):.2f}")
    cost = {}
    for b, makers in briefs(run).items():
        for m in makers:
            f = run / b / f"{m}.json"
            if f.is_file():
                cost.setdefault(m, []).append(json.loads(f.read_text(encoding="utf-8")))
    if cost:
        print("\n| Maker | Ads | Tokens | Calls | Minutes |\n|---|---|---|---|---|")
        for m, c in sorted(cost.items()):
            mean = {k: sum(x.get(k, 0) for x in c) / len(c) for k in ("tokens", "calls", "seconds")}
            print(f"| {m} | {len(c)} | {mean['tokens']:,.0f} | {mean['calls']:.0f} | {mean['seconds'] / 60:.1f} |")
    if bad:
        print(f"\n{bad} votes left out.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("make", "score"))
    ap.add_argument("run", type=Path)
    ap.add_argument("--sheets", type=int, default=3, help="how many random orders to make per brief")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    make(a.run, a.sheets) if a.what == "make" else score(a.run)


if __name__ == "__main__":
    main()
