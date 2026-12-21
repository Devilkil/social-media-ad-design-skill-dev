#!/usr/bin/env python3
"""Metadata extraction: turn reference URLs into structured records.

Reads Open Graph, Twitter card, JSON-LD, <title>, author/site meta and common
award-site credit patterns ("Agency:", "Client:", "Creative Director:" ...).
Respects robots.txt and rate limits. Pages behind logins (Instagram, Pinterest
boards often) return little — the record says so in `fetch_status`.

Examples:
  py metadata_extraction.py https://www.behance.net/gallery/123/... --out research/meta.jsonl
  py metadata_extraction.py --in research/candidates.jsonl --out research/enriched.jsonl
  py metadata_extraction.py --file urls.txt
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, eprint, fetch, read_jsonl, write_jsonl  # noqa: E402

CREDIT_KEYS = ["agency", "client", "brand", "advertiser", "creative director", "executive creative director",
               "chief creative officer", "art director", "copywriter", "photographer", "director",
               "designer", "studio", "illustrator", "production", "typography", "retoucher"]
CREDIT_RE = re.compile(r"(?im)^\s*(" + "|".join(re.escape(k) for k in CREDIT_KEYS) + r")s?\s*[:\-–]\s*(.{2,90})$")


class MetaParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self.title = ""
        self._in_title = False
        self._in_ld = False
        self._ld_buf: list[str] = []
        self.ld: list = []
        self.canonical = ""
        self._skip = 0
        self.text: list[str] = []
        self.imgs: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            k = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if k and a.get("content") and k not in self.meta:
                self.meta[k] = a["content"].strip()
        elif tag == "title":
            self._in_title = True
        elif tag == "link" and a.get("rel", "").lower() == "canonical":
            self.canonical = a.get("href", "")
        elif tag == "script" and "ld+json" in a.get("type", "").lower():
            self._in_ld, self._ld_buf = True, []
        elif tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
        elif tag == "img" and len(self.imgs) < 40:
            src = a.get("src") or a.get("data-src") or ""
            if src and not src.startswith("data:"):
                self.imgs.append(src)
        elif tag in ("br", "p", "li", "div", "h1", "h2", "h3", "h4", "tr", "dt", "dd"):
            self.text.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "script" and self._in_ld:
            self._in_ld = False
            try:
                self.ld.append(json.loads("".join(self._ld_buf)))
            except Exception:
                pass
        elif tag in ("script", "style", "noscript", "svg") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif self._in_ld:
            self._ld_buf.append(data)
        elif not self._skip:
            self.text.append(data)


def flatten_ld(ld) -> list[dict]:
    out = []
    stack = list(ld) if isinstance(ld, list) else [ld]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            out.append(x)
            if "@graph" in x:
                stack.extend(x["@graph"] if isinstance(x["@graph"], list) else [x["@graph"]])
        elif isinstance(x, list):
            stack.extend(x)
    return out


def name_of(v):
    if isinstance(v, dict):
        return v.get("name", "")
    if isinstance(v, list):
        return ", ".join(filter(None, (name_of(i) for i in v)))
    return v or ""


def extract(url: str) -> dict:
    rec = {"url": url, "domain": urlparse(url).netloc.replace("www.", "")}
    try:
        body, ctype = fetch(url, accept="text/html,application/xhtml+xml")
    except PermissionError as e:
        rec["fetch_status"] = f"blocked-by-robots: {e}"
        return rec
    except Exception as e:
        hint = " (site blocks scripted access: open it in the browser pane)" if "403" in str(e) or "429" in str(e) else ""
        rec["fetch_status"] = f"failed: {e.__class__.__name__}: {str(e)[:120]}{hint}"
        return rec
    if "html" not in ctype:
        rec["fetch_status"] = f"not-html ({ctype})"
        return rec
    p = MetaParser()
    try:
        p.feed(body.decode("utf-8", "replace"))
    except Exception:
        pass
    m = p.meta
    lds = [d for ld in p.ld for d in flatten_ld(ld)]
    creative = next((d for d in lds if str(d.get("@type", "")).lower() in
                     ("creativework", "article", "newsarticle", "blogposting", "imageobject", "webpage")), {})
    rec.update({
        "title": html.unescape(m.get("og:title") or m.get("twitter:title") or p.title).strip()[:200],
        "description": html.unescape(m.get("og:description") or m.get("description") or m.get("twitter:description") or "")[:500],
        "image": urljoin(url, m.get("og:image") or m.get("twitter:image") or m.get("og:image:url") or ""),
        "site": m.get("og:site_name", ""),
        "author": name_of(creative.get("author")) or m.get("author") or m.get("article:author") or "",
        "published": creative.get("datePublished") or m.get("article:published_time") or "",
        "keywords": m.get("keywords", "")[:300],
        "canonical": urljoin(url, p.canonical) if p.canonical else "",
        "images_on_page": [urljoin(url, s) for s in p.imgs[:12]],
    })
    text = re.sub(r"[ \t]+", " ", "".join(p.text))
    credits = {}
    for k, v in CREDIT_RE.findall(text):
        k = k.lower().strip()
        if k not in credits:
            credits[k] = v.strip()
    if credits:
        rec["credits"] = credits
        rec["agency"] = credits.get("agency") or credits.get("studio", "")
        rec["brand"] = credits.get("client") or credits.get("brand") or credits.get("advertiser", "")
    if "behance.net" in rec["domain"]:
        rec.setdefault("agency", rec.get("author", ""))
    rec["fetch_status"] = "ok" if rec.get("title") else "ok-but-thin (likely JS-rendered or login wall: open in browser)"
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--file", help="text file, one URL per line")
    ap.add_argument("--in", dest="inp", help="JSONL with a 'url' field; records are enriched in place")
    ap.add_argument("--out", help="JSONL output (default stdout)")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    base_rows: list[dict] = [{"url": u} for u in a.urls]
    if a.file:
        base_rows += [{"url": l.strip()} for l in Path(a.file).read_text(encoding="utf-8").splitlines()
                      if l.strip() and not l.startswith("#")]
    if a.inp:
        base_rows += read_jsonl(a.inp, must_exist=True)
    if not base_rows:
        ap.error("nothing to read: give URLs, --file or --in")
    if a.limit:
        base_rows = base_rows[: a.limit]
    out = []
    for i, row in enumerate(base_rows, 1):
        rec = extract(row["url"])
        merged = {**row, **{k: v for k, v in rec.items() if v not in ("", [], {}, None) or k not in row}}
        out.append(merged)
        eprint(f"[{i}/{len(base_rows)}] {rec.get('fetch_status')}  {row['url'][:90]}")
    if a.out:
        write_jsonl(a.out, out)
        eprint(f"{len(out)} records -> {a.out}")
    else:
        for r in out:
            print(json.dumps(r, ensure_ascii=False))
    if out and not any(str(r.get("fetch_status")).startswith("ok") for r in out):
        eprint("nothing could be read: open these pages in the browser instead")
        sys.exit(1)


if __name__ == "__main__":
    cli(main)
