#!/usr/bin/env python3
"""Pinterest ingest: turn pinterest_capture.js output into reference candidates.

Workflow (browser pane, no scraping outside what the page shows you):
  1. Open https://www.pinterest.com/search/pins/?q=<query>  (tick "Less AI" when offered)
  2. Scroll to load pins; run scripts/pinterest_capture.js with the browser javascript tool
  3. Save the returned JSON to research/pinterest-<slug>.json
  4. py pinterest_ingest.py research/pinterest-<slug>.json --query "<query>" --out research/candidates.jsonl --append
  5. py reference_board.py research/candidates.jsonl --source pinterest --out research/boards/pinterest
     → Read each board image and note the numbered pins worth shortlisting
Several captures can be passed at once. Duplicates (same image across sizes) are merged.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote_plus

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, eprint, expand, read_json, read_jsonl, write_jsonl  # noqa: E402


def image_key(u: str) -> str:
    return re.sub(r"/(\d+x|originals)/", "/", u or "").rsplit(".", 1)[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("captures", nargs="+", help="JSON files saved from pinterest_capture.js")
    ap.add_argument("--query", default="", help="search query the capture came from (default: read from page URL)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--append", action="store_true")
    a = ap.parse_args()
    existing = {image_key(r.get("image", "")) for r in read_jsonl(a.out)} if a.append else set()
    rows, seen = [], set(existing)
    for f in expand(a.captures):
        data = read_json(f)
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise ValueError(f"{f} is not a capture from pinterest_capture.js")
        page = data.get("page", "")
        q = a.query or (re.search(r"[?&]q=([^&]+)", page) or [None, ""])[1]
        q = unquote_plus(q)  # चाय arrives as %E0%A4%9A...
        n = 0
        for it in data.get("items", []):
            k = image_key(it.get("image", ""))
            if not k or k in seen:
                continue
            seen.add(k)
            n += 1
            rows.append({
                "source": "pinterest", "query": q, "page": page,
                "url": it.get("pin_url") or it.get("outbound") or it.get("image"),
                "pin_url": it.get("pin_url", ""), "outbound": it.get("outbound", ""),
                "image": it.get("image"), "original": it.get("original", ""),
                "title": it.get("title") or it.get("alt") or "", "gated": it.get("gated", False),
                "ratio": it.get("ratio"), "status": "discovered",
                "attribution": "needs tracing to original creator" if not it.get("outbound") else "outbound link captured",
                "discovered_at": data.get("captured_at") or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            })
        eprint(f"{f}: {len(data.get('items', []))} pins, {n} new; related searches: {', '.join(data.get('related_searches', [])[:8])}")
    if not rows and not a.append:
        raise ValueError(f"no pins in these captures; {a.out} was not written")
    write_jsonl(a.out, rows, append=a.append)
    eprint(f"{len(rows)} candidates -> {a.out}")


if __name__ == "__main__":
    cli(main)
