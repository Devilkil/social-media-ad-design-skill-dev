#!/usr/bin/env python3
"""Reference de-duplication by canonical URL, title and perceptual image hash.

Pins re-posted from Behance, the same campaign on three award sites, a resized
copy on a blog: these collapse into one record (the richest one is kept, the
others listed under `duplicates`). Optionally also drops anything already in
the knowledge base.

Examples:
  py reference_dedup.py research/candidates.jsonl --out research/unique.jsonl
  py reference_dedup.py a.jsonl b.jsonl --images --threshold 8 --against-kb --out research/unique.jsonl
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import KB_DIR, USER_DIR, cli, dhash, eprint, expand, hamming, load_image, normalize_url, phash, read_jsonl, write_jsonl  # noqa: E402


GENERIC = set("social media post posts poster design designs creative creatives template banner instagram facebook story stories graphic "
              "graphics branding brand identity logo mockup concept inspiration idea ideas art direction project work portfolio layout "
              "typography minimal modern photography product advertising advertisement marketing print digital new best free food fashion "
              "collection vol part series untitled image photo pin".split())


def host(u: str) -> str:
    return re.sub(r"^https://([^/]+).*", r"\1", u or "")


def title_key(t: str) -> str:
    """Key for matching the same work across sites; "" when the title is too short or generic to identify anything."""
    t = re.sub(r"[^a-z0-9 ]", " ", (t or "").lower())
    words = [w for w in t.split() if w not in {"the", "a", "an", "by", "for", "and", "of", "campaign", "ad", "ads"}]
    return " ".join(words[:8]) if len(words) >= 3 and sum(w not in GENERIC and not w.isdigit() for w in words) >= 2 else ""


def richness(r: dict) -> int:
    return sum(1 for v in r.values() if v not in ("", None, [], {}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="JSONL files with url / title / image fields")
    ap.add_argument("--out", required=True)
    ap.add_argument("--images", action="store_true", help="download/hash images to catch visual duplicates")
    ap.add_argument("--threshold", type=int, default=6, help="max Hamming distance (0-64) to call two images the same")
    ap.add_argument("--against-kb", action="store_true", help="also drop items already in the knowledge base (starter set and yours)")
    a = ap.parse_args()

    rows = [r for f in expand(a.inputs) for r in read_jsonl(f, must_exist=True)]
    eprint(f"loaded {len(rows)} rows")
    kb = read_jsonl(KB_DIR / "reference-index.jsonl") + read_jsonl(USER_DIR / "reference-index.jsonl") if a.against_kb else []
    kb_urls = {normalize_url(r.get("url", "")) for r in kb}
    kb_hashes = [r["hashes"]["phash"] for r in kb if r.get("hashes", {}).get("phash")]

    groups: list[dict] = []
    by_url: dict[str, int] = {}
    by_title: dict[str, int] = {}
    hashes: list[tuple[str, int]] = []
    dropped_kb = 0
    for r in rows:
        u = normalize_url(r.get("url", ""))
        if u and u in kb_urls:
            dropped_kb += 1
            continue
        if a.images and r.get("image") and not r.get("hashes"):
            try:
                im = load_image(r["image"])
                r["hashes"] = {"dhash": dhash(im), "phash": phash(im)}
            except Exception as e:
                r["hash_error"] = str(e)[:80]
        ph = (r.get("hashes") or {}).get("phash")
        if ph and any(hamming(ph, k) <= a.threshold for k in kb_hashes):
            dropped_kb += 1
            continue
        gi = by_url.get(u) if u else None
        tk = title_key(r.get("title", ""))
        if gi is None and tk:
            gi = by_title.get(tk)
            if gi is not None:  # two pages of one site, or two clearly different pictures, are two works
                g = groups[gi]
                other = (g["keep"].get("hashes") or {}).get("phash")
                if (u and u != normalize_url(g["keep"].get("url", "")) and host(u) == host(normalize_url(g["keep"].get("url", "")))) or (ph and other and hamming(ph, other) > 20):
                    gi = None
        if gi is None and ph:
            gi = next((i for h, i in hashes if hamming(h, ph) <= a.threshold), None)
        if gi is None:
            groups.append({"keep": r, "dups": []})
            gi = len(groups) - 1
        else:
            g = groups[gi]
            if richness(r) > richness(g["keep"]):
                g["dups"].append(g["keep"].get("url"))
                g["keep"] = r
            else:
                g["dups"].append(r.get("url"))
        if u:
            by_url[u] = gi
        if tk:
            by_title.setdefault(tk, gi)
        if ph:
            hashes.append((ph, gi))

    out = []
    for g in groups:
        k = dict(g["keep"])
        if g["dups"]:
            k["duplicates"] = sorted({d for d in g["dups"] if d and d != k.get("url")})
        out.append(k)
    write_jsonl(a.out, out)
    merged = len(rows) - len(out) - dropped_kb
    eprint(f"{len(out)} unique -> {a.out}  (merged {merged} duplicates, dropped {dropped_kb} already in KB)")


if __name__ == "__main__":
    cli(main)
