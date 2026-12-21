#!/usr/bin/env python3
"""Pinterest research library: captures -> master index -> organised images -> duplicate report -> contact sheets.

Input: JSON captures written by capture_server.py (from the board-capture snippet), each with
rows [pin_id, hash, ext, title, carousel_slides].

  py pinterest_library.py ingest  --captures research/captures --lib research/library
  py pinterest_library.py download --lib research/library [--size 736x] [--workers 4]
  py pinterest_library.py dedupe  --lib research/library [--threshold 6]
  py pinterest_library.py sheets  --lib research/library [--per 48 --cols 8 --cell 220]
  py pinterest_library.py stats   --lib research/library

Layout written under --lib:
  index.jsonl                      one record per (board, pin) with ids, links, titles, status; ingesting more captures
                                   adds to it, and a pin keeps its number, tags and note when its board is captured again
  images/<profile>/<board>/<NNNN>_<pin_id>.<ext>
  sheets/<profile>__<board>/sheet-XX.png + sheet-index.json   numbered contact sheets for inspection
  duplicates.json                  exact + perceptual duplicate groups across all boards
Images are saved for the user's private reference research only; keep source links with every record.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import USER_AGENT, cli, dhash, eprint, phash, read_json, read_jsonl, write_jsonl, write_whole  # noqa: E402


def img_url(h: str, ext: str, size: str = "736x") -> str:
    ext = {"j": "jpg", "p": "png", "g": "gif", "w": "webp"}.get(ext, ext)
    return f"https://i.pinimg.com/{size}/{h[0:2]}/{h[2:4]}/{h[4:6]}/{h}.{ext}"


def place(r) -> int:
    """Where the pin stood on the page when it was last captured. Its "order" is its number in the library and never changes."""
    return r.get("position") or r.get("order", 0)


def set_origin(rows):
    """origin = 'board' or 'suggested'. After a board's last pin Pinterest keeps loading "more ideas" pins.
    A pin id starts with its saver's account prefix, so ids from accounts holding <10% of a board's ids are
    suggestions, not the profile's own saves. Pins listed after the board's own total are suggestions too,
    which is what settles small boards; without a captured total, small boards stay uncertain. Ids that are not numeric cannot be told apart: 'board'."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["board"]].append(r)
    for v in groups.values():
        total = next((r["board_total"] for r in v if r.get("board_total")), 0)
        num = [r for r in v if (r.get("pin_id") or "").isdigit()]
        c = Counter(r["pin_id"][:-9] for r in num)
        for r in v:
            pid = r.get("pin_id") or ""
            past_end = bool(total) and place(r) > total  # Pinterest lists the board's own pins first
            r["origin"] = "suggested" if past_end or (pid.isdigit() and c[pid[:-9]] < 0.1 * len(num)) else "board"
            r.pop("maybe_not_board_pin", None)
        # Small boards without a total: the board's own pins come first, so a closing run of pins from other
        # accounts after the last pin of the main account is "more ideas".
        if not total and num:
            top, n_top = c.most_common(1)[0]
            if n_top >= 0.5 * len(num):
                last = max(place(r) for r in num if r["pin_id"][:-9] == top)
                for r in v:
                    pid = r.get("pin_id") or ""
                    if place(r) > last and pid.isdigit() and pid[:-9] != top:
                        r["origin"] = "suggested"


def cmd_ingest(a):
    lib = Path(a.lib)
    lib.mkdir(parents=True, exist_ok=True)
    index = {(r["board"], r["hash"]): r for r in read_jsonl(lib / "index.jsonl")}
    before, report = len(index), []
    last = Counter()
    for r in index.values():
        last[r["board"]] = max(last[r["board"]], r["order"])
    for f in sorted(Path(a.captures).glob("*.json")):
        d = read_json(f)
        if not isinstance(d, dict) or not isinstance(d.get("rows"), list):
            raise ValueError(f"{f} is not a capture from pinterest_board_capture.js")
        board_path = d.get("board", "").strip("/")
        parts = board_path.split("/")
        profile, board = ("" if set(x) <= {"."} or "\\" in x or ":" in x else x for x in (parts + ["", ""])[:2])  # they become folder names
        for i, r in enumerate(d.get("rows", []), 1):
            pin_id, h, ext, title = r[0], r[1], r[2], (r[3] if len(r) > 3 else "")
            if not (re.fullmatch(r"[\w-]*", pin_id or "") and re.fullmatch(r"\w+", h) and re.fullmatch(r"\w+", ext)):
                eprint(f"  skipped a row that isn't a pin in {f.name}")
                continue
            slides = r[4] if len(r) > 4 else ""
            rec = index.setdefault((board_path, h), {"order": 0})
            if not rec["order"]:
                last[board_path] += 1
                rec["order"] = last[board_path]
            rec.update({
                "board": board_path, "profile": profile, "board_slug": board, "position": i,
                "pin_id": pin_id, "pin_url": f"https://www.pinterest.com/pin/{pin_id}/" if pin_id else "",
                "hash": h, "ext": ext, "image": img_url(h, ext), "original": img_url(h, ext, "originals"),
                "title": title, "carousel_slides": int(slides) if str(slides).isdigit() else None,
                "board_url": d.get("page", ""), "board_total": d.get("board_total"),
                "captured_at": d.get("captured_at"), "source": "pinterest",
            })
            rec.setdefault("status", "discovered")
        report.append(f"{board_path}: {len(d.get('rows', []))} captured / {d.get('board_total')} on board")
    rows = list(index.values())
    set_origin(rows)
    write_jsonl(lib / "index.jsonl", rows)
    print("\n".join(report))
    print(f"{len(rows)} records ({len(rows) - before} new) -> {lib / 'index.jsonl'}")


def _dl(job):
    url, dest = job
    if dest.exists() and dest.stat().st_size > 0:
        return "skip"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Referer": "https://www.pinterest.com/"})
            with urllib.request.urlopen(req, timeout=30) as r:
                write_whole(dest, r.read())
            return "ok"
        except Exception as e:
            err = str(e)
            time.sleep(1.5 * (attempt + 1))
    return f"fail {err[:60]}"


def cmd_download(a):
    lib = Path(a.lib)
    rows = read_jsonl(lib / "index.jsonl")
    jobs = []
    for r in rows:
        ext = {"j": "jpg", "p": "png", "g": "gif", "w": "webp"}.get(r["ext"], r["ext"])
        dest = lib / "images" / r["profile"] / r["board_slug"] / f"{r['order']:04d}_{r['pin_id'] or r['hash'][:10]}.{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        r["local"] = str(dest.relative_to(lib)).replace("\\", "/")
        jobs.append((img_url(r["hash"], r["ext"], a.size), dest))
    c = Counter()
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for i, res in enumerate(ex.map(_dl, jobs), 1):
            c[res.split()[0]] += 1
            if i % 200 == 0:
                eprint(f"  {i}/{len(jobs)} {dict(c)}")
    write_jsonl(lib / "index.jsonl", rows)
    print(f"downloads: {dict(c)}")


def cmd_dedupe(a):
    import numpy as np
    from PIL import Image
    lib = Path(a.lib)
    rows = read_jsonl(lib / "index.jsonl")
    by_hash = defaultdict(list)
    for r in rows:
        by_hash[r["hash"]].append(r)
    exact = {h: [f"{x['board']}#{x['order']}" for x in v] for h, v in by_hash.items() if len(v) > 1}
    uniq = [v[0] for v in by_hash.values()]
    for r in uniq:
        if r.get("phash") or not r.get("local"):
            continue
        p = lib / r["local"]
        if p.exists():
            try:
                with Image.open(p) as im:
                    im = im.convert("RGB")
                    r["phash"], r["dhash"] = phash(im), dhash(im)
            except Exception:
                r["image_error"] = True
    near, seen = [], set()
    with_ph = [r for r in uniq if r.get("phash")]
    codes = np.array([int(r["phash"], 16) for r in with_ph], dtype=np.uint64).view(np.uint16).reshape(-1, 4)
    ones = np.array([bin(n).count("1") for n in range(65536)], dtype=np.uint8)  # differing bits of 16-bit pieces
    for i, r in enumerate(with_ph):
        if r["hash"] in seen:
            continue
        close = np.flatnonzero(ones[codes[i + 1:] ^ codes[i]].sum(axis=1) <= a.threshold) + i + 1
        grp = [with_ph[k] for k in close if with_ph[k]["hash"] not in seen]
        if grp:
            seen.update(x["hash"] for x in grp)
            near.append([f"{r['board']}#{r['order']}"] + [f"{x['board']}#{x['order']}" for x in grp])
    ph = {r["hash"]: (r.get("phash"), r.get("dhash")) for r in uniq}
    dup_of = {}
    for g in near:
        for m in g[1:]:
            dup_of[m] = g[0]
    for r in rows:
        r["phash"], r["dhash"] = ph.get(r["hash"], (None, None))
        key = f"{r['board']}#{r['order']}"
        first = by_hash[r["hash"]][0]
        r["duplicate_of"] = (f"{first['board']}#{first['order']}" if first is not r else None) or dup_of.get(key)
    write_jsonl(lib / "index.jsonl", rows)
    write_whole(lib / "duplicates.json", json.dumps({"exact_same_image": exact, "near_identical": near}, indent=1))
    nd = sum(1 for r in rows if r.get("duplicate_of"))
    print(f"{len(rows)} records, {len(uniq)} unique images, {len(exact)} exact groups, {len(near)} near-identical groups, {nd} records marked duplicate")


def cmd_sheets(a):
    from PIL import Image, ImageDraw, ImageFont
    lib = Path(a.lib)
    rows = [r for r in read_jsonl(lib / "index.jsonl") if r.get("local") and not r.get("duplicate_of")]
    try:
        font = ImageFont.truetype("arialbd.ttf", max(14, a.cell // 11))
    except OSError:
        font = ImageFont.load_default()
    groups = defaultdict(list)
    for r in rows:
        groups[r["board"]].append(r)
    for board, items in groups.items():
        items.sort(key=lambda r: r["order"])
        out = lib / "sheets" / board.replace("/", "__")
        out.mkdir(parents=True, exist_ok=True)
        idx = {}
        for s in range(0, len(items), a.per):
            chunk = items[s:s + a.per]
            nrows = (len(chunk) + a.cols - 1) // a.cols
            sheet = Image.new("RGB", (a.cols * (a.cell + 8) + 8, nrows * (a.cell + 8) + 8), "#151515")
            d = ImageDraw.Draw(sheet)
            for i, r in enumerate(chunk):
                try:
                    im = Image.open(lib / r["local"]).convert("RGB")
                except Exception:
                    continue
                im.thumbnail((a.cell, a.cell))
                x0, y0 = 8 + (i % a.cols) * (a.cell + 8), 8 + (i // a.cols) * (a.cell + 8)
                sheet.paste(im, (x0 + (a.cell - im.width) // 2, y0 + (a.cell - im.height) // 2))
                lab = str(r["order"])
                d.rectangle([x0, y0, x0 + 10 + len(lab) * a.cell // 16, y0 + a.cell // 9], fill="#ffde00")
                d.text((x0 + 4, y0 + 1), lab, fill="#000", font=font)
            name = f"sheet-{s // a.per + 1:02d}.png"
            sheet.save(out / name, optimize=True)
            idx[name] = [r["order"] for r in chunk]
        (out / "sheet-index.json").write_text(json.dumps(idx), encoding="utf-8")
        print(f"{board}: {len(items)} unique pins -> {len(idx)} sheets in {out}")


def cmd_mark(a):
    """Set status from tags/<profile>__<board>.tsv (order<TAB>codes<TAB>note): '*' in codes -> shortlisted, else analysed."""
    lib = Path(a.lib)
    rows = read_jsonl(lib / "index.jsonl")
    tags = {}
    for f in (lib / "tags").glob("*.tsv"):
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split("\t")
            if parts and parts[0].strip().isdigit():
                codes = parts[1] if len(parts) > 1 else ""
                tags[(f.stem, int(parts[0]))] = (codes, parts[2] if len(parts) > 2 else "")
    set_origin(rows)
    c = Counter()
    for r in rows:
        t = tags.get((r["board"].replace("/", "__"), r["order"]))
        if not t:
            continue
        r["tags"] = [x for x in t[0].replace("*", " ").split() if x]
        r["note"] = t[1]
        if r.get("duplicate_of"):
            r["status"] = "duplicate"
        else:
            r["status"] = "shortlisted" if "*" in t[0] else "analysed"
        c[r["status"]] += 1
    write_jsonl(lib / "index.jsonl", rows)
    print(f"{len(tags)} tag rows; marked {dict(c)}")


def cmd_stats(a):
    rows = read_jsonl(Path(a.lib) / "index.jsonl")
    by = defaultdict(Counter)
    for r in rows:
        b = by[r["board"]]
        b["captured"] += 1
        b["total"] = r.get("board_total") or 0
        b["downloaded"] += bool(r.get("local"))
        b["duplicate"] += bool(r.get("duplicate_of"))
        b["suggested"] += r.get("origin") == "suggested"
        b["st_" + r.get("status", "discovered")] += 1
    print(f"{'board':52} {'on board':>8} {'captured':>8} {'suggested':>9} {'dupes':>6} {'analysed':>8} {'shortlist':>9}")
    tot = Counter()
    for k, c in sorted(by.items()):
        an = c["st_inspected"] + c["st_analysed"] + c["st_shortlisted"]
        print(f"{k[:52]:52} {c['total']:8} {c['captured']:8} {c['suggested']:9} {c['duplicate']:6} {an:8} {c['st_shortlisted']:9}")
        tot.update(total=c['total'], captured=c['captured'], suggested=c['suggested'], duplicate=c['duplicate'], analysed=an, shortlisted=c["st_shortlisted"], downloaded=c['downloaded'])
    print(f"{'TOTAL':52} {tot['total']:8} {tot['captured']:8} {tot['suggested']:9} {tot['duplicate']:6} {tot['analysed']:8} {tot['shortlisted']:9}  (downloaded {tot['downloaded']})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("ingest", "download", "dedupe", "sheets", "mark", "stats"):
        s = sub.add_parser(name)
        s.add_argument("--lib", required=True)
        if name == "ingest":
            s.add_argument("--captures", required=True)
        if name == "download":
            s.add_argument("--size", default="736x")
            s.add_argument("--workers", type=int, default=4)
        if name == "dedupe":
            s.add_argument("--threshold", type=int, default=6)
        if name == "sheets":
            s.add_argument("--per", type=int, default=48)
            s.add_argument("--cols", type=int, default=8)
            s.add_argument("--cell", type=int, default=220)
    a = ap.parse_args()
    globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    cli(main)
