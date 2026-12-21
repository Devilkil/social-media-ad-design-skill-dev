#!/usr/bin/env python3
"""Knowledge base: a searchable reference library that grows with every job.

Storage: ~/.social-media-ad-design/reference-index.jsonl for what you add (set SMAD_HOME to move it), searched
together with the starter set in knowledge-base/ (one reference per line: links,
credits, tags, your analysis, measured visual facts, perceptual hashes — never
the artwork itself). Search is TF-IDF over all text fields with filters, plus
visual similarity (perceptual hash + palette distance) for "find more like this".

Commands:
  add      add a reference (auto visual analysis + duplicate check if --image given)
  import   bulk-add from JSONL (e.g. a curated research shortlist)
  search   text search with filters
  similar  visually similar references to an image
  show     print one record
  stats    counts by industry / approach / layout / source
  export   write the index as Markdown (for reading or sharing)

Examples:
  py kb.py add --url https://… --brand Heinz --agency Rethink --industry food --approach "visual metaphor" \
      --layout "negative-space" --typography "none" --why "…" --principle "…" --image shot.png --tags ketchup,minimal
  py kb.py search "oversized typography launch" --industry automotive --limit 10
  py kb.py similar exports/d3-1080x1350.png
"""
from __future__ import annotations

import argparse
import json
import math
import re
import os
import sys
import time
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import positive, KB_DIR, USER_DIR, _fail, cli, eprint, hamming, load_image, normalize_url, read_jsonl  # noqa: E402

SHIPPED = KB_DIR / "reference-index.jsonl"  # comes with the skill, read only
INDEX = USER_DIR / "reference-index.jsonl"  # the user's own additions, kept through updates
FIELDS = ["url", "title", "brand", "agency", "designer", "campaign", "year", "industry", "objective", "approach",
          "layout", "typography", "palette_notes", "photography", "composition", "techniques", "observations",
          "why", "principle", "timeless_or_trend", "source", "status", "tags"]
TEXT_WEIGHTS = {"why": 2, "principle": 2, "approach": 2, "layout": 2, "techniques": 2, "industry": 1.5,
                "typography": 1.5, "photography": 1.5, "composition": 1.5, "observations": 1, "title": 1,
                "brand": 1, "agency": 1, "campaign": 1, "tags": 2, "palette_notes": 1}
TOK = re.compile(r"[a-z0-9]+")
STOP = set("the a an and or of to in on for with by is it this that as at from be are was its into".split())


def all_rows() -> list[dict]:
    return read_jsonl(SHIPPED) + read_jsonl(INDEX)


@contextmanager
def locked(timeout=60):
    """One writer at a time, so parallel adds can't overwrite each other."""
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    lock = INDEX.with_suffix(".lock")
    t0 = time.time()
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):  # Windows reports a lock being deleted as PermissionError
            try:
                if time.time() - lock.stat().st_mtime > 120:  # left behind by a crash
                    lock.unlink()
                    continue
            except OSError:
                pass
            if time.time() - t0 > timeout:
                raise OSError(f"the knowledge base is locked by another process; if none is running, delete {lock}")
            time.sleep(0.03)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def append_records(recs: list[dict]):
    """Add lines without rewriting the file: existing lines, readable or not, are never touched."""
    old = INDEX.read_bytes() if INDEX.exists() else b""
    with INDEX.open("ab") as f:
        if old and not old.endswith(b"\n"):
            f.write(b"\n")
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs).encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())


def next_id(rows) -> int:
    return max([int(m.group(1)) for r in rows if (m := re.match(r"ref-(\d+)$", str(r.get("id", ""))))] + [len(rows)]) + 1


def stem(t: str) -> str:
    """shoes -> shoe, batteries -> battery; leaves glass, focus and this alone."""
    if len(t) > 4 and t.endswith("ies"):
        return t[:-3] + "y"
    if len(t) > 4 and re.search(r"(ss|x|z|ch|sh)es$", t):
        return t[:-2]
    return t[:-1] if len(t) > 3 and t.endswith("s") and not re.search(r"(ss|us|is)$", t) else t


def tokens(s: str) -> list[str]:
    return [stem(t) for t in TOK.findall((s or "").lower()) if t not in STOP and len(t) > 1]


def doc_text(r: dict) -> list[str]:
    out = []
    for f, w in TEXT_WEIGHTS.items():
        v = r.get(f, "")
        if isinstance(v, list):
            v = " ".join(map(str, v))
        out += tokens(str(v)) * int(round(w * 2))
    pal = r.get("visual", {}).get("palette", [])
    out += tokens(" ".join(p.get("name", "") for p in pal))
    out += tokens(" ".join(r.get("visual", {}).get("reading", [])))
    return out


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def visual_for(image: str):
    from visual_analysis import analyze
    im = load_image(image)
    v = analyze(im, path="")
    hashes = v.pop("hashes")
    v.pop("path", None)
    return v, hashes


def find_dup(rows, url, ph, thr=6):
    nu = normalize_url(url) if url else ""
    for r in rows:
        if nu and normalize_url(r.get("url", "")) == nu:
            return r, "same URL"
        rp = (r.get("hashes") or {}).get("phash")
        if ph and rp and hamming(ph, rp) <= thr:
            return r, f"visually near-identical (phash distance {hamming(ph, rp)})"
    return None, ""


def analyse_image(rec: dict):
    """Slow part, done before taking the lock."""
    if rec.get("image") and not rec.get("visual"):
        try:
            rec["visual"], rec["hashes"] = visual_for(rec["image"])
        except Exception as e:
            rec["visual_error"] = str(e)[:100]
            eprint(f"warning: image could not be read, saved without visual data: {rec['image']}")


def add_record(rec: dict, rows: list, force=False) -> tuple[bool, str]:
    dup, why = find_dup(rows, rec.get("url"), (rec.get("hashes") or {}).get("phash"))
    if dup and not force:
        return False, f"duplicate of {dup.get('id')} ({why})"
    rec["id"] = rec.get("id") or f"ref-{next_id(rows):05d}"
    rec["added"] = rec.get("added") or now()
    if isinstance(rec.get("tags"), str):
        rec["tags"] = [t.strip() for t in rec["tags"].split(",") if t.strip()]
    if rec.get("image", "").startswith(("C:", "/", ".")) or re.match(r"^[A-Za-z]:\\", rec.get("image", "")):
        rec["image_local_note"] = "local analysis copy; not stored in KB"
        rec.pop("image")
    rows.append(rec)
    return True, rec["id"]


def cmd_add(a):
    rec = {f: getattr(a, f) for f in FIELDS if getattr(a, f, None)}
    if a.image:
        rec["image"] = a.image
    if rec.get("image") and not re.match(r"https?://", str(rec["image"])) and not Path(rec["image"]).exists():
        raise FileNotFoundError(2, "missing", str(rec["image"]))
    if rec.get("url") and not re.match(r"https?://", rec["url"]):
        raise ValueError(f"--url must start with http:// or https://, got {rec['url']!r}")
    analyse_image(rec)
    with locked():
        ok, msg = add_record(rec, all_rows(), a.force)
        if ok:
            append_records([rec])
    print(("added " if ok else "skipped: ") + msg)


def cmd_import(a):
    new = [{k: v for k, v in r.items() if v not in ("", None)} for r in read_jsonl(a.file, must_exist=True)]
    for rec in new:
        analyse_image(rec)
    added = skipped = 0
    with locked():
        rows = all_rows()
        n = len(rows)
        for rec in new:
            ok, msg = add_record(rec, rows, a.force)
            added += ok
            skipped += not ok
            if not ok:
                eprint(f"skip {rec.get('url', '')[:70]}: {msg}")
        append_records(rows[n:])
    print(f"imported {added}, skipped {skipped}; index now {len(rows)}")


def passes(r, a):
    for f in ("industry", "approach", "layout", "source", "status", "timeless_or_trend"):
        want = getattr(a, f, None)
        if want and want.lower() not in str(r.get(f, "")).lower():
            return False
    if getattr(a, "tag", None) and a.tag.lower() not in [t.lower() for t in r.get("tags", [])]:
        return False
    return True


def cmd_search(a):
    rows = [r for r in all_rows() if passes(r, a)]
    if not rows:
        print("no references match the filters")
        return
    docs = [Counter(doc_text(r)) for r in rows]
    N = len(docs)
    df = Counter(t for d in docs for t in d)
    idf = {t: math.log((N + 1) / (c + 0.5)) + 1 for t, c in df.items()}
    q = Counter(tokens(a.query))

    def vec(c):
        return {t: (1 + math.log(n)) * idf.get(t, math.log(N + 1) + 1) for t, n in c.items()}
    qv = vec(q)
    qn = math.sqrt(sum(v * v for v in qv.values())) or 1
    scored = []
    for r, d in zip(rows, docs):
        dv = vec(d)
        dn = math.sqrt(sum(v * v for v in dv.values())) or 1
        s = sum(qv[t] * dv.get(t, 0) for t in qv) / (qn * dn)
        if s > 0 or not a.query.strip():
            scored.append((s, r))
    scored.sort(key=lambda x: -x[0])
    for s, r in scored[: a.limit]:
        print_row(r, s)
    if not scored:
        print("no matches — try broader words, or add references from this job")


def palette_dist(p1, p2):
    def rgb(h):
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    if not p1 or not p2:
        return 1.0
    tot = 0
    for c in p1[:4]:
        best = min(math.dist(rgb(c["hex"]), rgb(d["hex"])) for d in p2[:4])
        tot += best * c["share"]
    return tot / 441


def cmd_similar(a):
    v, h = visual_for(a.image)
    rows = [r for r in all_rows() if r.get("hashes")]
    scored = []
    for r in rows:
        hd = hamming(h["phash"], r["hashes"]["phash"]) / 64
        pd = palette_dist(v["palette"], r.get("visual", {}).get("palette"))
        comp = abs(v["negative_space"] - r["visual"].get("negative_space", 0)) + abs(v["complexity"] - r["visual"].get("complexity", 0))
        scored.append((0.45 * hd + 0.35 * pd + 0.2 * comp, r))
    scored.sort(key=lambda x: x[0])
    if not scored:
        print("no references with visual data yet — add some with --image")
    for d, r in scored[: a.limit]:
        print_row(r, 1 - d)


def print_row(r, score=None):
    s = f"{score:.2f}  " if score is not None else ""
    head = " · ".join(filter(None, [r.get("brand"), r.get("campaign") or r.get("title"), r.get("agency"), str(r.get("year", "") or "")]))
    print(f"{s}[{r.get('id')}] {head}")
    meta = " | ".join(filter(None, [r.get("industry"), r.get("approach"), r.get("layout"), r.get("typography")]))
    if meta:
        print(f"      {meta}")
    if r.get("principle") or r.get("why"):
        print(f"      → {r.get('principle') or r.get('why')}")
    print(f"      {r.get('url', '')}")


def cmd_show(a):
    for r in all_rows():
        if r.get("id") == a.id:
            print(json.dumps(r, indent=2, ensure_ascii=False))
            return
    sys.exit(_fail(f"no reference with id {a.id}"))


def cmd_stats(a):
    rows = all_rows()
    print(f"{len(rows)} references ({len(read_jsonl(INDEX))} added by you in {INDEX})")
    for f in ("industry", "approach", "layout", "source", "timeless_or_trend", "status"):
        c = Counter(str(r.get(f) or "—") for r in rows)
        print(f"\n{f}:")
        for k, n in c.most_common(12):
            print(f"  {n:4}  {k}")


def cmd_export(a):
    rows = all_rows()
    lines = ["# Reference library", "", f"{len(rows)} references. Generated {now()}.", ""]
    for ind in sorted({r.get("industry", "other") or "other" for r in rows}):
        lines += [f"## {ind}", ""]
        for r in [r for r in rows if (r.get("industry") or "other") == ind]:
            t = " · ".join(filter(None, [r.get("brand"), r.get("campaign") or r.get("title"), r.get("agency"), str(r.get("year", "") or "")]))
            lines.append(f"- **[{t}]({r.get('url', '')})** — {r.get('approach', '')}; {r.get('layout', '')}")
            if r.get("principle"):
                lines.append(f"  - Principle: {r['principle']}")
            if r.get("why"):
                lines.append(f"  - Why it works: {r['why']}")
        lines.append("")
    Path(a.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {a.out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ad = sub.add_parser("add")
    for f in FIELDS:
        ad.add_argument(f"--{f.replace('_', '-')}", dest=f)
    ad.add_argument("--image", help="local path or URL, used for analysis/hash only")
    ad.add_argument("--force", action="store_true")
    im = sub.add_parser("import")
    im.add_argument("file")
    im.add_argument("--force", action="store_true")
    se = sub.add_parser("search")
    se.add_argument("query", nargs="?", default="")
    si = sub.add_parser("similar")
    si.add_argument("image")
    for p in (se, si):
        p.add_argument("--limit", type=positive, default=12)
    for f in ("industry", "approach", "layout", "source", "status", "tag", "timeless_or_trend"):
        se.add_argument(f"--{f.replace('_', '-')}", dest=f)
    sh = sub.add_parser("show")
    sh.add_argument("id")
    sub.add_parser("stats")
    ex = sub.add_parser("export")
    ex.add_argument("--out", default="reference-library.md")
    a = ap.parse_args()
    {"add": cmd_add, "import": cmd_import, "search": cmd_search, "similar": cmd_similar, "show": cmd_show,
     "stats": cmd_stats, "export": cmd_export}[a.cmd](a)


if __name__ == "__main__":
    cli(main)
