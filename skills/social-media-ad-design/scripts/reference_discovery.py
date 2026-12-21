#!/usr/bin/env python3
"""Reference discovery: gather candidate creative references for a brief.

What it can do without logins (verified Dec 2026):
  rss    Design/advertising press + Behance featured feeds, filtered by your keywords.
  plan   Build a query matrix and ready-to-open search URLs for sources that need a
         browser (Pinterest, Behance search, Dribbble, Ads of the World, D&AD, Cannes,
         One Club, Savee, Designspiration, Meta Ad Library, TikTok Creative Center...).
  arena  Are.na search API. Scripted calls currently get HTTP 403 without a token;
         set ARENA_TOKEN (personal access token from are.na/settings) to use it.
  meta   Meta Ad Library API (ads_archive). Needs META_ACCESS_TOKEN with ads_read and
         an identity-verified account; political/social ads anywhere, all ads only in
         the EU/UK (platform rule). Use the browser Ad Library otherwise.

Output: JSON lines (one candidate per line) to --out (default stdout).
Every candidate records where it came from; nothing is fabricated.

Examples:
  py reference_discovery.py rss --q "poster,typography,campaign,packaging" --out research/candidates.jsonl
  py reference_discovery.py plan --brief "EV launch, premium, minimal" --industry automotive --borrow fashion,watches
  py reference_discovery.py meta --q "skincare" --country GB --out research/meta.jsonl
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import USER_DIR, cli, eprint, fetch, fetch_json, normalize_url, read_json, write_jsonl  # noqa: E402

FEEDS = {
    "behance-featured": "https://www.behance.net/feeds/projects",
    "its-nice-that": "https://feeds.feedburner.com/itsnicethat",
    "bpando": "https://bpando.org/feed/",
    "the-dieline": "https://www.thedieline.com/rss",
    "design-week": "https://www.designweek.co.uk/feed/",
    "creative-boom": "https://www.creativeboom.com/feed/",
    "adweek": "https://www.adweek.com/feed/",
    "designboom": "https://www.designboom.com/feed/",
    "creative-bloq": "https://www.creativebloq.com/feeds/all",
}
EXTRA_FEEDS_FILE = USER_DIR / "feeds.json"  # optional, yours: {"name": "feed url"}

NS = {"content": "http://purl.org/rss/1.0/modules/content/", "media": "http://search.yahoo.com/mrss/",
      "atom": "http://www.w3.org/2005/Atom", "dc": "http://purl.org/dc/elements/1.1/"}
IMG_RE = re.compile(r"<img[^>]+src=['\"]([^'\"]+)['\"]", re.I)
TAG_RE = re.compile(r"<[^>]+>")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def clean(txt: str | None, limit: int = 400) -> str:
    if not txt:
        return ""
    t = html.unescape(TAG_RE.sub(" ", txt))
    t = re.sub(r"\s+", " ", t).strip()
    return t[:limit]


def load_feeds() -> dict:
    feeds = dict(FEEDS)
    if EXTRA_FEEDS_FILE.exists():
        try:
            feeds.update(read_json(EXTRA_FEEDS_FILE))
        except Exception as e:
            eprint(f"ignoring {EXTRA_FEEDS_FILE}: {e}")
    return feeds


XML_ENTS = {"amp", "lt", "gt", "quot", "apos"}


def _fix_entities(body: bytes) -> bytes:
    """Many WordPress feeds leak HTML entities (&nbsp; &rsquo;) that strict XML rejects."""
    from html.entities import name2codepoint
    txt = body.decode("utf-8", "replace")
    txt = re.sub(r"&([a-zA-Z][a-zA-Z0-9]+);",
                 lambda m: m.group(0) if m.group(1) in XML_ENTS else
                 (f"&#{name2codepoint[m.group(1)]};" if m.group(1) in name2codepoint else ""), txt)
    return txt.encode("utf-8")


def parse_feed(name: str, body: bytes) -> list[dict]:
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        root = ET.fromstring(_fix_entities(body))
    items = root.findall(".//item") or root.findall(".//atom:entry", NS)
    out = []
    for it in items:
        def t(tag):
            el = it.find(tag, NS)
            return el.text if el is not None and el.text else ""
        link = t("link")
        if not link:
            le = it.find("atom:link", NS)
            link = le.get("href") if le is not None else ""
        desc_raw = t("content:encoded") or t("description") or t("atom:summary") or t("atom:content")
        img = ""
        for tag in ("media:content", "media:thumbnail", "enclosure"):
            el = it.find(tag, NS)
            if el is not None and el.get("url"):
                img = el.get("url")
                break
        if not img:
            m = IMG_RE.search(desc_raw or "")
            img = m.group(1) if m else ""
        cats = [c.text for c in it.findall("category") if c.text]
        out.append({
            "source": name, "title": clean(t("title") or t("atom:title"), 200), "url": link.strip(),
            "image": img, "description": clean(desc_raw), "author": clean(t("dc:creator") or t("author"), 120),
            "published": t("pubDate") or t("atom:published") or t("atom:updated"), "categories": cats,
        })
    return out


def matches(item: dict, terms: list[str]) -> list[str]:
    if not terms:
        return ["*"]
    hay = " ".join([item.get("title", ""), item.get("description", ""), " ".join(item.get("categories", []))]).lower()
    return [t for t in terms if re.search(r"\b" + re.escape(t.lower()), hay)]


def cmd_rss(a) -> list[dict]:
    feeds = load_feeds()
    chosen = a.feeds.split(",") if a.feeds else list(feeds)
    terms = [t.strip() for t in (a.q or "").split(",") if t.strip()]
    rows, report = [], []
    for name in chosen:
        url = feeds.get(name)
        if not url:
            eprint(f"unknown feed {name}; known: {', '.join(feeds)}")
            continue
        try:
            body, _ = fetch(url, accept="application/rss+xml, application/xml, text/xml")
            items = parse_feed(name, body)
        except Exception as e:
            report.append(f"{name}: FAILED ({e.__class__.__name__}: {str(e)[:80]})")
            continue
        kept = 0
        for it in items:
            hit = matches(it, terms)
            if hit:
                it.update({"matched": hit, "query": a.q or "", "discovered_at": now(), "status": "discovered"})
                rows.append(it)
                kept += 1
        report.append(f"{name}: {len(items)} items, {kept} matched")
    eprint("\n".join(report))
    return rows


# ---------------------------------------------------------------- plan
SEARCH_URLS = {
    "Pinterest": "https://www.pinterest.com/search/pins/?q={q}",
    "Behance": "https://www.behance.net/search/projects?search={q}",
    "Dribbble": "https://dribbble.com/search/{q_path}",
    "Ads of the World": "https://www.adsoftheworld.com/search?q={q}",
    "D&AD archive": "https://www.dandad.org/awards/archive?search={q}",
    "The One Club": "https://www.oneclub.org/awards/theoneshow/-archive/search?q={q}",
    "Designspiration": "https://www.designspiration.com/search/saves/?q={q}",
    "Savee": "https://savee.it/search/?q={q}",
    "Are.na": "https://www.are.na/search/{q_path}",
    "It's Nice That": "https://www.itsnicethat.com/search?q={q}",
    "Google (Cannes Lions)": "https://www.google.com/search?q={q}+cannes+lions",
    "Google (Ads of the World)": "https://www.google.com/search?q=site%3Aadsoftheworld.com+{q}",
    "Awwwards": "https://www.awwwards.com/websites/?text={q}",
}
BRAND_URLS = {
    "Meta Ad Library": "https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=ALL&q={q}&search_type=keyword_unordered",
    "TikTok Creative Center (top ads)": "https://ads.tiktok.com/business/creativecenter/inspiration/topads/pc/en",
    "Google (brand campaign)": "https://www.google.com/search?q={q}+campaign+agency",
    "Google (brand guidelines)": "https://www.google.com/search?q={q}+brand+guidelines",
}
IDEA_QUERIES = ["visual metaphor print ad", "typographic poster campaign", "minimal ad negative space",
                "surreal product advertising", "outdoor campaign award", "conceptual photography advertising"]
CRAFT_QUERIES = ["swiss grid poster", "oversized typography poster", "editorial layout campaign",
                 "split screen campaign", "extreme close up product photography", "product typography interaction"]


def cmd_plan(a) -> list[dict]:
    industry = a.industry or ""
    borrow = [b.strip() for b in (a.borrow or "").split(",") if b.strip()]
    brief_terms = [t.strip() for t in re.split(r"[,;]", a.brief or "") if t.strip()]
    queries = []
    for q in IDEA_QUERIES[:4] + CRAFT_QUERIES[:4]:
        queries.append(("idea/craft", f"{industry} {q}".strip()))
    for b in borrow:
        queries.append(("cross-industry", f"{b} campaign art direction"))
        queries.append(("cross-industry", f"{b} print ad"))
    for t in brief_terms[:4]:
        queries.append(("brief", f"{t} {industry} ad".strip()))
    if a.brand:
        queries.append(("brand", f"{a.brand} campaign"))
    rows = []
    for kind, q in queries:
        qe = urllib.parse.quote_plus(q)
        qp = urllib.parse.quote(q.replace(" ", "-"))
        for src, tmpl in SEARCH_URLS.items():
            rows.append({"kind": kind, "query": q, "source": src,
                         "url": tmpl.format(q=qe, q_path=qp), "status": "to-open"})
    if a.brand:
        qe = urllib.parse.quote_plus(a.brand)
        for src, tmpl in BRAND_URLS.items():
            rows.append({"kind": "brand", "query": a.brand, "source": src, "url": tmpl.format(q=qe), "status": "to-open"})
    if a.md:
        lines = [f"# Research plan — {a.brief or industry}", "",
                 "Open these in the browser; follow related projects, 'more by', boards and agency pages.", ""]
        cur = None
        for r in rows:
            if r["query"] != cur:
                cur = r["query"]
                lines += ["", f"## {cur}  _({r['kind']})_"]
            lines.append(f"- [{r['source']}]({r['url']})")
        Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        Path(a.md).write_text("\n".join(lines) + "\n", encoding="utf-8")
        eprint(f"wrote {a.md}")
    eprint(f"{len(queries)} queries x sources = {len(rows)} search URLs")
    return rows


# ---------------------------------------------------------------- arena
def cmd_arena(a) -> list[dict]:
    token = os.environ.get("ARENA_TOKEN")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    rows = []
    for q in [t.strip() for t in a.q.split(",") if t.strip()]:
        url = f"https://api.are.na/v2/search/blocks?q={urllib.parse.quote(q)}&per={a.per}"
        try:
            data = fetch_json(url, headers=headers, check_robots=False)
        except Exception as e:
            eprint(f"are.na '{q}': FAILED ({e}). Without ARENA_TOKEN the API currently answers 403; "
                   f"use the browser: https://www.are.na/search/{urllib.parse.quote(q)}")
            continue
        for b in data.get("blocks", []):
            img = (b.get("image") or {}).get("display", {}).get("url", "")
            src = (b.get("source") or {}).get("url", "")
            rows.append({"source": "are.na", "title": b.get("title") or b.get("generated_title", ""),
                         "url": src or f"https://www.are.na/block/{b.get('id')}", "arena_block": b.get("id"),
                         "image": img, "description": clean(b.get("description") or ""),
                         "author": (b.get("user") or {}).get("full_name", ""), "query": q,
                         "discovered_at": now(), "status": "discovered"})
        eprint(f"are.na '{q}': {len(data.get('blocks', []))} blocks")
    return rows


# ---------------------------------------------------------------- meta
def cmd_meta(a) -> list[dict]:
    token = os.environ.get("META_ACCESS_TOKEN")
    if not token:
        eprint("META_ACCESS_TOKEN not set. Use the browser Ad Library instead:\n"
               f"https://www.facebook.com/ads/library/?ad_type=all&country={a.country}&q={urllib.parse.quote_plus(a.q)}")
        return []
    params = {"search_terms": a.q, "ad_reached_countries": json.dumps([a.country]), "ad_type": "ALL",
              "ad_active_status": "ACTIVE", "limit": str(a.per), "access_token": token,
              "fields": "id,page_name,ad_creative_bodies,ad_creative_link_titles,ad_snapshot_url,ad_delivery_start_time,publisher_platforms"}
    url = f"https://graph.facebook.com/{a.api_version}/ads_archive?" + urllib.parse.urlencode(params)
    try:
        data = fetch_json(url, check_robots=False)
    except Exception as e:
        eprint(f"Meta Ad Library API failed: {e}")
        return []
    rows = []
    for ad in data.get("data", []):
        rows.append({"source": "meta-ad-library", "title": ad.get("page_name", ""),
                     "url": ad.get("ad_snapshot_url", "").split("access_token")[0].rstrip("&?"),
                     "description": clean(" | ".join(ad.get("ad_creative_bodies") or [])),
                     "headline": " | ".join(ad.get("ad_creative_link_titles") or []),
                     "platforms": ad.get("publisher_platforms"), "started": ad.get("ad_delivery_start_time"),
                     "query": a.q, "discovered_at": now(), "status": "discovered"})
    eprint(f"meta: {len(rows)} ads")
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rss", help="design press + Behance feeds filtered by keywords")
    r.add_argument("--q", help="comma-separated keywords (any match). Omit to keep everything")
    r.add_argument("--feeds", help="comma-separated feed names (default: all)")
    r.add_argument("--list", action="store_true", help="list feeds and exit")
    pl = sub.add_parser("plan", help="query matrix + search URLs for browser research")
    pl.add_argument("--brief", default="")
    pl.add_argument("--industry", default="")
    pl.add_argument("--borrow", help="donor industries, comma-separated")
    pl.add_argument("--brand", default="")
    pl.add_argument("--md", help="also write a clickable markdown plan here")
    ar = sub.add_parser("arena", help="Are.na blocks (needs ARENA_TOKEN)")
    ar.add_argument("--q", required=True)
    ar.add_argument("--per", type=int, default=40)
    me = sub.add_parser("meta", help="Meta Ad Library API (needs META_ACCESS_TOKEN)")
    me.add_argument("--q", required=True)
    me.add_argument("--country", default="GB")
    me.add_argument("--per", type=int, default=50)
    me.add_argument("--api-version", default="v21.0")
    for s in (r, pl, ar, me):
        s.add_argument("--out", help="JSONL output path (default stdout)")
        s.add_argument("--append", action="store_true")
    a = p.parse_args()
    if a.cmd == "rss" and a.list:
        for k, v in load_feeds().items():
            print(f"{k:20} {v}")
        return
    rows = {"rss": cmd_rss, "plan": cmd_plan, "arena": cmd_arena, "meta": cmd_meta}[a.cmd](a)
    seen, uniq = set(), []
    for row in rows:
        key = normalize_url(row.get("url", "")) + (row.get("source", "") if a.cmd == "plan" else "")
        if key in seen:
            continue
        seen.add(key)
        uniq.append(row)
    if not uniq:
        eprint("nothing found" + (f"; {a.out} left as it was" if a.out else ""))
        sys.exit(1)
    if a.out:
        write_jsonl(a.out, uniq, append=a.append)
        eprint(f"{len(uniq)} rows -> {a.out}")
    else:
        for row in uniq:
            print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    cli(main)
