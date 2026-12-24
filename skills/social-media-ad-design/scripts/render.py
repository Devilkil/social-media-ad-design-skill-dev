#!/usr/bin/env python3
"""Render HTML ad designs to export-ready PNGs (and a layout map for validation).

The HTML is the editable source: real text, real fonts, real CSS. render.py
opens it in headless Chromium (Playwright), waits for web fonts and images,
and captures the canvas element at exact pixel size.

Canvas: the element matching `[data-canvas]`, else `.canvas`, else the viewport.
Formats: pass one or more `--format WxH`. Before load, <html> gets
`data-format="WxH"`, `data-ratio="square|portrait|story|landscape"` and CSS
variables --w/--h, so ONE file can recompose per format with CSS, e.g.
  html[data-ratio="story"] .headline { top: 420px; font-size: 150px }
or keep one HTML file per format — both work.

Layout map (`<png>.layout.json`): every visible text block with its box, font
size/family/weight, colour and text, plus elements marked
data-role="logo|product|cta|legal|headline" — used by design_validation.py. Contrast is
measured from the rendered pixels; files and fonts that failed to load, and signs a font doesn't have, are listed under "problems".
Mark an intended edge crop with data-bleed and intended text-on-text with data-overlap.
Mark a big line in which single letters are meant to be hard to read with data-faint: more than half of it must still read.
Mark lettering that is part of a picture (a calendar's dates, a pack label) with data-art: it is not checked as copy.

Meta recommends 1440px-wide uploads: add --scale 1.3334 (1080x1350 -> 1440x1800).

Examples:
  py render.py designs/d1-1080x1350.html
  py render.py designs/d1-1080x1350x4.html      # one design four slides wide, cut into d1-1 … d1-4
  py render.py designs/d1.html --format 1080x1350 --format 1080x1920 --format 1080x1080 --thumb
  py render.py designs/*.html --outdir exports --scale 2
Requires: pip install playwright && python -m playwright install chromium
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, eprint, expand, export_stem, parse_format, sizes_for, slide_of  # noqa: E402

LAYOUT_JS = r"""
async (canvasSel) => {
  const canvas = canvasSel ? document.querySelector(canvasSel) : null;
  const root = canvas || document.body;
  const cb = canvas ? canvas.getBoundingClientRect() : {left:0, top:0, width: innerWidth, height: innerHeight, right: innerWidth, bottom: innerHeight};
  const out = {canvas: {w: cb.width, h: cb.height}, elements: [], problems: []};
  const elsewhere = (r) => root.hasAttribute('data-smad-slide') && (r.right <= cb.left || r.left >= cb.right);  // on another slide
  const vis = (el) => { const s = getComputedStyle(el); return s.visibility !== 'hidden' && s.display !== 'none'; };
  const box = (r) => ({x: Math.round(r.left - cb.left), y: Math.round(r.top - cb.top), w: Math.round(r.width), h: Math.round(r.height)});
  // type size as drawn: CSS size times every transform / SVG viewBox scale above it
  const scaleOf = (el) => {
    if (el.getScreenCTM) { const m = el.getScreenCTM(); if (m) return Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)) || 1; }
    let k = 1;
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      const t = getComputedStyle(e).transform;
      if (t && t !== 'none') { const m = new DOMMatrix(t); k *= Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)) || 1; }
    }
    return k;
  };
  const blurOf = (el) => { let b = 0; for (let e = el; e; e = e.parentElement) { const m = /blur\(([\d.]+)px\)/.exec(getComputedStyle(e).filter || ''); if (m) b += parseFloat(m[1]); } return b; };
  const opacityOf = (el) => { let o = 1; for (let e = el; e; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; };
  // any CSS colour format -> rgba()
  const cx = Object.assign(document.createElement('canvas'), {width: 1, height: 1}).getContext('2d', {willReadFrequently: true});
  const rgba = (c) => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return `rgba(${d[0]}, ${d[1]}, ${d[2]}, ${+(d[3] / 255).toFixed(3)})`; };
  const upright = (el) => {
    if (el.getScreenCTM) { const m = el.getScreenCTM(); return !!m && Math.abs(m.b) + Math.abs(m.c) < .001 && m.a > 0 && m.d > 0; }
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      const s = getComputedStyle(e), t = s.transform;
      if (s.writingMode !== 'horizontal-tb' || (s.rotate && s.rotate !== 'none')) return false;
      if (t && t !== 'none') { const m = new DOMMatrix(t); if (Math.abs(m.b) + Math.abs(m.c) > .001 || m.a < 0 || m.d < 0) return false; }
    }
    return true;
  };
  // How far the letters reach, top and bottom. A line's box only knows the font's usual height: Hindi vowel signs and
  // stacked accents go past it, and most Latin lines stay well inside. null when the text is turned.
  const reachOf = (el) => {
    if (!upright(el)) return null;
    let top = Infinity, bottom = -Infinity, n = 0;
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), g = document.createRange();
    for (let t; (t = w.nextNode()) && n < 400;) {
      const p = t.parentElement, s = getComputedStyle(p), k = scaleOf(p), lines = [];
      if (!vis(p)) continue;
      for (let i = 0; i < t.length && n < 400; i++, n++) {
        g.setStart(t, i); g.setEnd(t, i + 1); const b = g.getBoundingClientRect(), l = lines[lines.length - 1];
        if (!b.height) { if (l) l.s += t.data[i]; continue; }  // a joined sign has no box of its own
        if (l && Math.abs(b.top - l.top) < b.height / 2) l.s += t.data[i]; else lines.push({s: t.data[i], top: b.top, bottom: b.bottom});
      }
      cx.font = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
      for (const l of lines) {
        if (!l.s.trim()) continue;
        const m = cx.measureText(s.textTransform === 'uppercase' ? l.s.toUpperCase() : l.s);
        top = Math.min(top, l.top + (m.fontBoundingBoxAscent - m.actualBoundingBoxAscent) * k);
        bottom = Math.max(bottom, l.bottom - (m.fontBoundingBoxDescent - m.actualBoundingBoxDescent) * k);
      }
    }
    return bottom > top ? {top, bottom} : null;
  };
  // does an ancestor that hides its overflow cut the letters off? (without a measured reach, a line box has slack above and below)
  const clippedBy = (el, r, fs, reach) => {
    const y = reach || {top: r.top + fs * .27, bottom: r.bottom - fs * .27};
    for (let e = el; e && e !== root; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.overflowX === 'visible' && s.overflowY === 'visible') continue;
      const c = e.getBoundingClientRect();
      if (c.top - y.top > fs * .03 || y.bottom - c.bottom > fs * .03 || c.left - r.left > fs * .08 || r.right - c.right > fs * .08) return true;
    }
    return false;
  };
  // every letter (the first 400) and its box. textLength squeezes or stretches a line of SVG after a range has its boxes: there each letter is asked itself
  const lettersOf = (el) => {
    const o = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), r = document.createRange();
    const m = el.getExtentOfChar && (el.closest('[textLength]') || el.querySelector('[textLength]')) && el.getScreenCTM(), keep = m && /pre/.test(getComputedStyle(el).whiteSpace);
    let k = -1, last = ' ';
    for (let t; (t = w.nextNode()) && o.length < 400;) for (let i = 0; i < t.length && o.length < 400; i++) {
      const c = t.data[i];
      if (m && !keep && !(c + last).trim()) continue;  // a second space isn't drawn, so it has no number
      k++; last = c;
      if (!/[\p{L}\p{N}]/u.test(c)) continue;
      let b;
      if (m) {
        if (k >= el.getNumberOfChars()) break;
        const q = el.getExtentOfChar(k), at = [[q.x, q.y], [q.x + q.width, q.y], [q.x, q.y + q.height], [q.x + q.width, q.y + q.height]].map(([x, y]) => new DOMPoint(x, y).matrixTransform(m));
        const xs = at.map(p => p.x), ys = at.map(p => p.y), x = Math.min(...xs), y = Math.min(...ys);
        b = new DOMRect(x, y, Math.max(...xs) - x, Math.max(...ys) - y);
      } else { r.setStart(t, i); r.setEnd(t, i + 1); b = r.getBoundingClientRect(); }
      if (b.width > 1) o.push({t, i, b});
    }
    return o;
  };
  // share of letters partly under a later, opaque box (a button over the last line): the glyph still shows, so pixels alone miss it
  const solid = (e) => { const s = getComputedStyle(e), m = s.backgroundColor.match(/[\d.]+/g) || []; return m.length >= 3 && (m.length < 4 || +m[3] > .9) && opacityOf(e) > .9; };
  // cut: letters that lose only their tail, the "g" of August under the highlight of the line below it
  const underBox = (el, letters) => {
    let hit = 0, cut = '', node, s, k;
    const flat = upright(el);
    for (const {t, i, b} of letters) {
      if (t !== node) { node = t; s = getComputedStyle(t.parentElement); k = scaleOf(t.parentElement); cx.font = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`; }
      const x = b.x + b.width / 2, over = (y) => { for (const e of document.elementsFromPoint(x, y)) { if (e.contains(t)) return false; if (solid(e)) return true; } return false; };
      if ([.35, .55, .75].some(f => over(b.y + b.height * f))) { hit++; continue; }
      const m = cx.measureText(s.textTransform === 'uppercase' ? t.data[i].toUpperCase() : t.data[i]), tail = m.actualBoundingBoxDescent;
      if (flat && tail > .12 * parseFloat(s.fontSize) && over(b.bottom - (m.fontBoundingBoxDescent - tail * .6) * k)) cut += t.data[i];
    }
    return {under_box: letters.length ? +(hit / letters.length).toFixed(3) : 0, cut};
  };
  const seen = new Set();
  // text blocks: elements that directly own non-empty text nodes
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n, id = 0;
  const textEls = [];
  while ((n = walker.nextNode())) {
    const t = n.textContent.replace(/\s+/g, ' ').trim();
    if (!t) continue;
    const el = n.parentElement;
    if (!el || seen.has(el) || /^(script|style|title|desc|noscript|template)$/i.test(el.tagName) || !vis(el)) continue;
    seen.add(el);
    const range = document.createRange(); range.selectNodeContents(el);
    const svg = el instanceof SVGElement;
    const r = svg ? el.getBoundingClientRect() : range.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || elsewhere(r)) continue;
    const s = getComputedStyle(el), txt = (svg ? el.textContent : el.innerText).replace(/\s+/g, ' ').trim();
    const roleEl = el.closest('[data-role]'), fam = s.fontFamily.split(',')[0].replace(/["']/g, '').trim();
    const fs = parseFloat(s.fontSize) * scaleOf(el), bleed = !!el.closest('[data-bleed]'), reach = reachOf(el), letters = lettersOf(el);
    el.setAttribute('data-smad-t', id);
    const par = el.parentElement.closest('[data-smad-t]');
    textEls.push([el, out.elements.length]);
    out.elements.push({kind: 'text', id: id++, parent: par ? +par.dataset.smadT : null, role: roleEl ? roleEl.dataset.role : '', text: txt,
      box: box(r), font_size: +fs.toFixed(2), font_family: fam, stack: s.fontFamily, font_weight: s.fontWeight, color: rgba(s.color), opacity: +opacityOf(el).toFixed(3), blur: +(blurOf(el) * scaleOf(el)).toFixed(2),
      align: s.textAlign, bleed, svg, tracking: (parseFloat(s.letterSpacing) || 0) / parseFloat(s.fontSize), line_height: parseFloat(s.lineHeight) * scaleOf(el) || null, lines: r.height / ((parseFloat(s.lineHeight) || parseFloat(s.fontSize) * 1.2) * scaleOf(el)), overlap_ok: !!el.closest('[data-overlap]'), faint: !!el.closest('[data-faint]'), art: !!el.closest('[data-art]'), clipped: clippedBy(el, r, fs, reach),
      reach: reach && [Math.round(reach.top - cb.top), Math.round(reach.bottom - cb.top)],
      chars: letters.map(l => box(l.b)), ...(svg ? {under_box: 0, cut: ''} : underBox(el, letters)),
      words: txt.split(/\s+/).filter(Boolean).length});
  }
  // words that aren't text in the page: CSS content and form buttons. Read as copy, not measured (see "inside" in design_validation.py)
  out.drawn = [];
  for (const el of root.querySelectorAll('*')) {
    if (el instanceof SVGElement || !vis(el) || elsewhere(el.getBoundingClientRect())) continue;
    const say = (t, s, inside) => { if (/[\p{L}\p{N}]/u.test(t)) out.drawn.push({kind: 'text', id: `drawn${out.drawn.length}`, parent: null, role: el.closest('[data-role]')?.dataset.role || '',
      text: t.replace(/\s+/g, ' ').trim(), box: box(el.getBoundingClientRect()), art: !!el.closest('[data-art]'), inside, font_size: +(parseFloat(s.fontSize) * scaleOf(el)).toFixed(2),
      font_family: s.fontFamily.split(',')[0].replace(/["']/g, '').trim(), font_weight: s.fontWeight, color: rgba(s.color), align: s.textAlign, words: 0}); };
    for (const at of ['::before', '::after']) {
      const s = getComputedStyle(el, at), t = /^"((?:[^"\\]|\\.)*)"/.exec(s.content);
      if (t && s.display !== 'none' && s.visibility !== 'hidden') say(t[1].replace(/\\(.)/g, '$1'), s, `CSS ${at}`);
    }
    if (/^(input|textarea)$/i.test(el.tagName) && !/^(hidden|checkbox|radio|range|color|file|image)$/i.test(el.type)) say(el.value || el.placeholder || '', getComputedStyle(el), 'a form field');
  }
  // a child can own text before its parent does (<div><i>3</i>Line 3</div>): link parents once all are marked
  for (const [el, k] of textEls) { const p = el.parentElement && el.parentElement.closest('[data-smad-t]'); out.elements[k].parent = p ? +p.dataset.smadT : null; }
  for (const el of root.querySelectorAll('[data-role], svg[data-icon]')) {
    if (!vis(el)) continue;
    const r = el.getBoundingClientRect();
    if (elsewhere(r)) continue;
    out.elements.push({kind: 'role', role: el.dataset.role || 'icon', box: box(r), bleed: !!el.closest('[data-bleed]')});
  }
  out.images = [...root.querySelectorAll('img')].filter(i => vis(i) && i.naturalWidth && !elsewhere(i.getBoundingClientRect())).slice(0, 12).map(i => ({src: (i.getAttribute('src') || '').slice(-60), box: box(i.getBoundingClientRect())}));
  // How far each side of a picture is stretched beyond its own pixels: a small file blown up looks soft, two different
  // numbers mean it lost its proportions. Drawings (SVG) and turned pictures are left out.
  out.pictures = [];
  for (const e of [root, ...root.querySelectorAll('*')]) {
    if (out.pictures.length > 23 || e instanceof SVGElement) continue;
    const s = getComputedStyle(e), back = e.tagName === 'IMG' ? null : (/^url\("([^"]*)"\)$/.exec(s.backgroundImage) || [])[1], url = back || (e.tagName === 'IMG' && (e.currentSrc || e.src));
    if (!url || /\.svg([?#]|$)|^data:image\/svg/i.test(url) || !vis(e) || !upright(e)) continue;
    const k = scaleOf(e), r = e.getBoundingClientRect(), v = (...p) => p.reduce((a, q) => a + parseFloat(s[q]) * k, 0);
    if (elsewhere(r)) continue;
    const i = back ? Object.assign(new Image(), {src: back}) : e;
    try { await i.decode(); } catch { continue; }
    const pad = back ? 0 : 1, w = r.width - v('borderLeftWidth', 'borderRightWidth') - pad * v('paddingLeft', 'paddingRight'), h = r.height - v('borderTopWidth', 'borderBottomWidth') - pad * v('paddingTop', 'paddingBottom');
    let x = w / i.naturalWidth, y = h / i.naturalHeight;
    const fit = back ? s.backgroundSize : s.objectFit, one = {cover: Math.max(x, y), contain: Math.min(x, y), 'scale-down': Math.min(x, y, k), none: k, auto: k}[fit];
    if (one) x = y = one;
    else if (back) {
      const [a, b = 'auto'] = fit.split(' '), of = (t, full, n) => t === 'auto' ? null : (t.endsWith('%') ? parseFloat(t) / 100 * full : parseFloat(t) * k) / n;
      const p = of(a, w, i.naturalWidth), q = of(b, h, i.naturalHeight);
      x = p ?? q ?? k; y = q ?? p ?? k;
    }
    if (x > 0 && y > 0) out.pictures.push({name: /^data:/.test(url) ? 'a picture' : decodeURIComponent(url.split(/[?#]/)[0].split('/').pop()), scale: [+x.toFixed(3), +y.toFixed(3)], art: !!e.closest('[data-art]')});
  }
  for (const i of root.querySelectorAll('img')) if (vis(i) && i.complete && !i.naturalWidth) out.problems.push({kind: 'image', what: (i.getAttribute('src') || '(no src)').slice(0, 120)});
  out.problems = [...new Map(out.problems.map(p => [p.kind + p.what, p])).values()];
  return out;
}
"""

# Forces only the glyph fill, so borders, icons and shapes that use currentColor stay put.
FILL_CSS = ("*{transition:none!important;animation-play-state:paused!important;caret-color:transparent!important;text-shadow:none!important;"
            "-webkit-text-stroke-color:transparent!important;text-decoration-color:transparent!important}")


GENERIC = re.compile(r"(serif|sans-serif|monospace|cursive|fantasy|system-ui|ui-[\w-]+|-apple-system|blinkmacsystemfont|math|emoji)$", re.I)
# Stand-ins that Linux and macOS draw to the same widths as the typeface that was asked for
SAME_FACE = ("arial helvetica liberationsans arimo", "timesnewroman times liberationserif tinos", "couriernew courier liberationmono cousine", "georgia gelasio", "calibri carlito", "cambria caladea")
# The pieces of a line a typeface can lack: each other script as a whole, and every sign on its own (a missing rupee sign is common in display faces)
PIECES_JS = r"""([id, on]) => {
  document.getElementById('smad-probe')?.remove();
  if (!on) return [];
  const el = document.querySelector(`[data-smad-t="${id}"]`), s = getComputedStyle(el), box = document.createElement('div');
  box.id = 'smad-probe'; box.style.cssText = 'position:fixed;left:0;top:0;visibility:hidden;white-space:nowrap';
  for (const k of ['fontFamily', 'fontWeight', 'fontStyle', 'fontSize', 'fontStretch', 'fontVariationSettings', 'textTransform']) box.style[k] = s[k];
  const names = ['Devanagari', 'Bengali', 'Gurmukhi', 'Gujarati', 'Oriya', 'Tamil', 'Telugu', 'Kannada', 'Malayalam', 'Sinhala', 'Arabic', 'Hebrew', 'Thai', 'Cyrillic', 'Greek', 'Han', 'Hiragana', 'Katakana', 'Hangul'];
  let rest = el.textContent; const out = [];
  const take = (name, re) => { const m = rest.match(re); if (m) { out.push([name, m.join(' ').slice(0, 60)]); rest = rest.replace(re, ' '); } };
  for (const n of names) take(`${n} letters`, new RegExp(`\\p{Script=${n}}+`, 'gu'));
  take('digits', /[0-9]+/g); take('Latin letters', /[A-Za-z]+/g);
  for (const c of new Set(rest)) if (!/[\s\p{Cf}\p{M}\p{Extended_Pictographic}]/u.test(c)) out.push([c, c]);
  out.splice(24);
  for (const [i, [, t]] of out.entries()) { const e = document.createElement('span'); e.dataset.smadP = i; e.textContent = t; box.append(e, ' '); }
  document.body.append(box);
  void box.offsetWidth;  // lay it out now, or the browser has no fonts to report yet
  return out;
}"""


def check_fonts(page, layout: dict) -> None:
    """Ask the browser which typefaces it really drew each line with. A brand font that isn't there, Hindi in a face
    without Hindi, or one sign borrowed from another face all look "almost right" and are easy to miss."""
    def key(s):
        return re.sub(r"[\W_]+", "", s.lower())

    def is_face(used, name):
        k, got = key(name), {key(used["familyName"]), key(used.get("postScriptName", ""))}
        group = next((set(g.split()) for g in SAME_FACE if k in g.split()), {k})
        return bool(got & group) or key(used.get("postScriptName", "")).startswith(k)
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]

    def drawn_with(selector):
        node = cdp.send("DOM.querySelector", {"nodeId": root, "selector": selector})["nodeId"]
        return [f for f in cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"] if "emoji" not in f["familyName"].lower()] if node else []
    loaded = {key(f) for f in page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")}
    # @font-face {font-family: House; src: local("Arial")}: House is Arial, not a face that failed to load
    local = {key(f): names for f, names in page.evaluate("""() => { const o = {};
      for (const sheet of document.styleSheets) { let rules = []; try { rules = sheet.cssRules; } catch { continue; }  // another site's sheet
        for (const r of rules) if (r instanceof CSSFontFaceRule) (o[r.style.getPropertyValue('font-family').replace(/["']/g, '').trim()] ||= [])
          .push(...[...r.style.getPropertyValue('src').matchAll(/local\\((["']?)(.*?)\\1\\)/g)].map(m => m[2])); }
      return o; }""").items()}
    found = {}
    for e in layout["elements"]:
        if e["kind"] != "text":
            continue
        stack = [f.strip(" \"'") for f in e.pop("stack").split(",")]
        used = drawn_with(f'[data-smad-t="{e["id"]}"]')
        named = [n for f in stack if not GENERIC.match(f) for n in (f, *local.get(key(f), []))]
        if not used or GENERIC.match(stack[0]):
            continue
        strange = [f for f in used if not f["isCustomFont"] and not any(is_face(f, n) for n in named)]
        there = key(stack[0]) in loaded or any(is_face(f, stack[0]) for f in used)
        if not there and (strange or re.search(r"[A-Za-z]", e["text"])):
            found[f"{stack[0]} (drawn in {used[0]['familyName']})"] = None
        elif strange:
            lacks = {}
            for i, (piece, _) in enumerate(page.evaluate(PIECES_JS, [e["id"], True])):
                other = [f for f in drawn_with(f'[data-smad-p="{i}"]') if f["familyName"] in {x["familyName"] for x in strange}]
                if other:
                    lacks.setdefault(other[0]["familyName"], []).append(piece)
            page.evaluate(PIECES_JS, [e["id"], False])
            for other, what in lacks.items():
                found[f"{stack[0]} has no {', '.join(what[:6])}: drawn in {other} instead"] = None
    layout["problems"] = [{"kind": "font", "what": w} for w in found] + layout["problems"]
    cdp.detach()


def measure_text(page, shoot, layout: dict, scale: float) -> None:
    """Measure each text block from pixels: the page without its text, with black text and with white text.
    Where black and white differ there is a glyph; comparing the real render with the text-free one at
    those pixels gives the contrast a viewer sees, whatever mix of opacity, gradients, colour formats or
    overlays produced it. Also finds text blocks whose letters touch."""
    import numpy as np
    from visual_analysis import read_letters
    texts = [e for e in layout["elements"] if e["kind"] == "text"]
    if not texts:
        return
    real = shoot()
    page.evaluate("""css => { const s = document.createElement('style'); s.id = 'smad-fill'; document.head.append(s);
      window.__fill = (c, ids) => { const only = ids && `:is(${ids.map(i => `[data-smad-t="${i}"]`)})`; s.textContent = css + (!only ? `*{-webkit-text-fill-color:${c}!important}svg text,svg tspan{fill:${c}!important}`
        : `*{-webkit-text-fill-color:transparent!important}svg text,svg tspan{fill:transparent!important}${only},${only} *{-webkit-text-fill-color:${c}!important}svg text${only},svg tspan${only},${only} text,${only} tspan{fill:${c}!important}`); };
      for (const e of document.querySelectorAll('*')) if ((getComputedStyle(e).webkitBackgroundClip || '').includes('text')) e.style.setProperty('background-image', 'none', 'important'); }""", FILL_CSS)

    def fill(colour, only=None):
        page.evaluate("([c, o]) => window.__fill(c, o)", [colour, only])
        return shoot().astype(np.int16)
    bare, black, white = fill("transparent"), fill("#000"), fill("#fff")
    cover = np.abs(white - black).max(axis=2)
    H, W = cover.shape

    def window(b, pad=0):
        x0, y0 = int(max(0, b["x"] * scale - pad)), int(max(0, b["y"] * scale - pad))
        return slice(y0, int(min(H, (b["y"] + b["h"]) * scale + pad)) + 1), slice(x0, int(min(W, (b["x"] + b["w"]) * scale + pad)) + 1)

    # blocks that come close are measured apart, so one line's letters don't count as the other's
    fam = {e["id"]: e.get("parent") for e in texts}

    def related(a, b):
        for x, y in ((a, b), (b, a)):
            while x is not None:
                if x == y:
                    return True
                x = fam[x]
        return False

    def area(e):
        b, r = e["box"], e.get("reach")
        if not r:
            return b
        y0, y1 = min(b["y"], r[0]), max(b["y"] + b["h"], r[1])
        return {"x": b["x"], "w": b["w"], "y": y0, "h": y1 - y0}

    def cross(p, q):  # what two windows (top, bottom, left, right) share, None when they don't meet
        t, b, l, r = max(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), min(p[3], q[3])
        return (t, b, l, r) if t < b and l < r else None
    A = np.array([[b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]] for b in map(area, texts)])
    touch = (A[:, None, 0] < A[None, :, 2]) & (A[None, :, 0] < A[:, None, 2]) & (A[:, None, 1] < A[None, :, 3]) & (A[None, :, 1] < A[:, None, 3])
    pairs = [(texts[i], texts[j]) for i, j in np.argwhere(np.triu(touch, 1)) if not related(texts[i]["id"], texts[j]["id"])]
    zones = {}  # the windows a block's letters can be in, those of the blocks inside it included
    for e in texts:
        x0, y0, x1, y1 = np.array([[b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]] for b in [area(e), *e["chars"]]]).T
        ys, xs = window({"x": x0.min(), "y": y0.min(), "w": x1.max() - x0.min(), "h": y1.max() - y0.min()}, e["font_size"] * scale / 2)
        i = e["id"]
        while i is not None:
            zones.setdefault(i, []).append((ys.start, ys.stop, xs.start, xs.stop))
            i = fam[i]
    # Blocks far from each other share a photograph: a wall of 120 chalked numbers took 160 of them, 84 seconds, one or two blocks at a time
    shots = []
    for i in dict.fromkeys(e["id"] for pair in pairs for e in pair):
        free = next((g for g in shots if not any(cross(p, q) for j in g for p in zones[i] for q in zones[j])), None)
        if free is not None:
            free.append(i)
        elif len(shots) < 16:
            shots.append([i])
    alone = {}
    for g in shots:
        alone.update(dict.fromkeys(g, np.abs(fill("#fff", g) - fill("#000", g)).max(axis=2)))

    for e in texts:
        ys, xs = window(area(e))
        letters = e.pop("chars", [])
        mine = alone.get(e["id"], cover)
        c = mine[ys, xs]
        got = read_letters(real[ys, xs], bare[ys, xs], c, e["font_size"] * scale)
        if not got:
            e["measured"] = {"visible": False}
            continue
        x, y, w, h = got.pop("ink")
        got["lost_at"] = [round((xs.start + got["lost_at"][0]) / scale), round((ys.start + got["lost_at"][1]) / scale)]
        gone = sum(1 for b in letters if not mine[window(b)].size or mine[window(b)].max() < 0.25 * c.max())
        e["measured"] = {"visible": True, "ink": {"x": round((xs.start + x) / scale, 1), "y": round((ys.start + y) / scale, 1), "w": round(w / scale, 1), "h": round(h / scale, 1)},
                         "hidden_letters": round(gone / max(1, len(letters)), 3), **got}

    # letters touching letters
    def ink(i, at):
        """This block's letters in that window, without those of the others on its photograph."""
        out = np.zeros((at[1] - at[0], at[3] - at[2]), bool)
        for t, b, l, r in filter(None, (cross(z, at) for z in zones[i])):
            out[t - at[0]:b - at[0], l - at[2]:r - at[2]] = alone[i][t:b, l:r] > 60
        return out
    hits = []
    for a, b in pairs:
        if a["id"] not in alone or b["id"] not in alone:
            continue
        r = max(1, int(min(a["font_size"], b["font_size"]) * scale * .06))
        hull = [(max(0, min(z[0] for z in Z) - r), min(H, max(z[1] for z in Z) + r), max(0, min(z[2] for z in Z) - r), min(W, max(z[3] for z in Z) + r)) for Z in (zones[a["id"]], zones[b["id"]])]
        at = cross(*hull)
        if not at:
            continue
        mine = ink(a["id"], at)
        grown = mine.copy()
        for k in range(1, r + 1):  # cheap dilation: letters closer than ~6% of the smaller size count as touching
            grown[k:] |= mine[:-k]; grown[:-k] |= mine[k:]; grown[:, k:] |= mine[:, :-k]; grown[:, :-k] |= mine[:, k:]
        if int((grown & ink(b["id"], at)).sum()) > 4:
            hits.append({"a": a["text"][:40], "b": b["text"][:40], "ok": a["overlap_ok"] or b["overlap_ok"]})
    layout["overlaps"] = hits


# Steadier output (a few edge pixels can still differ by a shade between runs): one raster thread, no GPU raster, and plain grey edge smoothing (no coloured LCD fringes in an export).
RASTER = ["--disable-lcd-text", "--disable-gpu", "--disable-gpu-rasterization", "--num-raster-threads=1", "--disable-partial-raster",
          "--font-render-hinting=none", "--force-color-profile=srgb"]


def ratio_name(w: int, h: int) -> str:
    r = w / h
    if abs(r - 1) < 0.05:
        return "square"
    if r < 0.66:
        return "story"
    if r < 1:
        return "portrait"
    return "landscape"


UNQUOTED_CLOSE = re.compile(r"""\s[\w:-]+=[^\s"'>=]+/>""")


def lint_source(html_path: Path) -> list[str]:
    """In HTML an unquoted value swallows the slash of '/>' (fill=white/> means fill="white/"), so the SVG
    element never closes and everything after it nests inside it: masks hide all, filters turn to noise."""
    try:
        text = html_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [f"{html_path.name}:{text.count(chr(10), 0, m.start()) + 1}: unquoted value before '/>' ({m.group().strip()}); quote it"
            for m in UNQUOTED_CLOSE.finditer(text)][:5]


def local_files(urls: list[str], html_path: Path) -> list[str]:
    """file: URLs a page loaded -> paths relative to its folder, without the page itself."""
    import os
    from urllib.parse import urlsplit
    from urllib.request import url2pathname
    here = html_path.resolve()
    out = []
    for u in dict.fromkeys(urls):
        p = Path(url2pathname(urlsplit(u).path)).resolve()
        if p != here:
            try:
                out.append(Path(os.path.relpath(p, here.parent)).as_posix())
            except ValueError:  # another drive on Windows
                out.append(p.as_posix())
    return out


PATIENCE = 30_000  # ms for a page to load


def render(html_path: Path, fmt: str, outdir: Path, scale: float, thumb: bool, browser, art: bool = False) -> Path:
    size, slide, slides = slide_of(fmt)
    w, h = parse_format(size)
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale)
    page = ctx.new_page()
    failed: list[str] = []
    used: list[str] = []  # local CSS, images and fonts, so check.py notices when one of them changes
    remote: list[str] = []
    page.on("request", lambda r: used.append(r.url) if r.url.startswith("file:") else remote.append(r.url) if r.url.startswith("http") else None)
    page.on("requestfailed", lambda r: failed.append(r.url))
    page.on("response", lambda r: failed.append(r.url) if r.status >= 400 else None)
    set_fmt = (f"(()=>{{const d=document.documentElement; if(!d) return;"
               f"d.dataset.format='{w}x{h}'; d.dataset.ratio='{ratio_name(w, h)}';"
               f"d.style.setProperty('--w','{w}px'); d.style.setProperty('--h','{h}px'); d.style.setProperty('--slides','{slides}');}})()")
    # set early for page scripts that read it, and again after parse (the <html> element doesn't exist yet at init)
    page.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>{set_fmt});")
    open_: list[str] = []
    page.on("request", lambda r: open_.append(r.url))
    for end in ("requestfinished", "requestfailed"):
        page.on(end, lambda r: r.url in open_ and open_.remove(r.url))
    from playwright.sync_api import TimeoutError as TooSlow
    try:
        page.goto(html_path.resolve().as_uri(), wait_until="load", timeout=PATIENCE)
        page.evaluate(set_fmt)
        if remote:  # half a second of silence on the network; a page with only local files doesn't need it
            page.wait_for_load_state("networkidle", timeout=PATIENCE)
    except TooSlow:
        raise ValueError(f"{html_path.name} was still loading after {PATIENCE // 1000} seconds"
                         f"{': ' + ', '.join(u[-90:] for u in open_[:3]) if open_ else ''}. Save remote pictures and fonts beside the design and use the copies") from None
    page.evaluate("document.fonts.ready")
    # a picture set to load late (loading="lazy") and lying off the canvas never starts by itself: waiting for it hung for ever
    page.evaluate("Promise.race([new Promise(r => setTimeout(r, 15000)), Promise.all([...document.images].map(i => {i.loading = 'eager'; return i.complete ? 0 : new Promise(r => { for (const e of ['load', 'error']) i.addEventListener(e, r) })}))])")
    page.wait_for_timeout(150)
    sel = None
    for cand in ("[data-canvas]", ".canvas"):
        if page.query_selector(cand):
            sel = cand
            break
    if slides > 1 and not sel:
        raise ValueError(f"{html_path.name}: a carousel needs one data-canvas element, {slides} slides wide")
    png = outdir / f"{export_stem(html_path.stem, fmt)}.png"
    if sel:
        bb = page.query_selector(sel).bounding_box()
        if abs(bb["width"] - w * slides) > 1 or abs(bb["height"] - h) > 1:
            eprint(f"  warning: canvas is {bb['width']:.0f}x{bb['height']:.0f}, expected {w * slides}x{h} — size it with var(--w)/var(--h) or fixed px")
        if slides > 1:  # a window one slide wide over the wide design
            page.evaluate("""([sel, x, w, h]) => { const c = document.querySelector(sel), box = document.createElement('div');
              box.dataset.smadSlide = ''; box.style.cssText = `position:relative;width:${w}px;height:${h}px;overflow:hidden`;
              c.before(box); box.append(c); Object.assign(c.style, {position: 'absolute', left: -x + 'px', top: '0', margin: '0'}); }""", [sel, (slide - 1) * w, w, h])
            sel = "[data-smad-slide]"
        page.query_selector(sel).screenshot(path=str(png))
    else:
        page.screenshot(path=str(png), clip={"x": 0, "y": 0, "width": w, "height": h})
    layout = page.evaluate(LAYOUT_JS, sel)

    def shoot():
        import io
        import numpy as np
        from PIL import Image
        raw = page.query_selector(sel).screenshot() if sel else page.screenshot(clip={"x": 0, "y": 0, "width": w, "height": h})
        return np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"))
    check_fonts(page, layout)
    known = {p["what"].split("/")[-1] for p in layout["problems"]}
    for u in dict.fromkeys(failed):
        name = u.split("?")[0].split("/")[-1]
        kind = "font" if re.search(r"fonts\.|\.(woff2?|ttf|otf)", u) else "image" if re.search(r"\.(png|jpe?g|webp|gif|svg|avif)(\?|$)", u, re.I) else "file"
        if name not in known and not name.startswith("favicon"):
            layout["problems"].append({"kind": kind, "what": u[-120:]})
    measure_text(page, shoot, layout, scale)
    layout["elements"] += layout.pop("drawn")
    for pr in layout["problems"]:
        eprint(f"  warning: {pr['what']}" if " has no " in pr["what"] else f"  warning: {pr['kind']} did not load: {pr['what']}")
    layout.update({"format": size, **({"slide": [slide, slides]} if slides > 1 else {}), "source": str(html_path), "scale": scale,
                   "deps": local_files(used, html_path)})
    png.with_suffix(".layout.json").write_text(json.dumps(layout, indent=1), encoding="utf-8")
    if art:  # everything except live text, for the artwork layer under editable type in Photoshop or Figma
        page.evaluate("document.getElementById('smad-fill')?.remove()")  # the contrast probe's own override
        page.add_style_tag(content="*:not([data-art]):not([data-art] *){color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;"
                                   "-webkit-text-stroke:0!important;caret-color:transparent!important}"
                                   "text:not([data-art] text){fill:transparent!important;stroke:none!important}")
        page.wait_for_timeout(50)
        artp = png.with_name(png.stem + "-art.png")
        (page.query_selector(sel).screenshot(path=str(artp)) if sel
         else page.screenshot(path=str(artp), clip={"x": 0, "y": 0, "width": w, "height": h}))
    if thumb:
        from PIL import Image
        im = Image.open(png)
        tw = 360
        im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS).save(png.with_name(png.stem + "-thumb.png"))
    ctx.close()
    return png


def launch_browser(p):
    """Bundled Chromium first; then installed Edge/Chrome; then any Chromium already in the Playwright cache."""
    import os
    errors = []
    try:
        return p.chromium.launch(args=RASTER)
    except Exception as e:
        errors.append(f"bundled: {str(e).splitlines()[0][:100]}")
    for ch in ("msedge", "chrome"):
        try:
            return p.chromium.launch(args=RASTER, channel=ch)
        except Exception as e:
            errors.append(f"{ch}: {str(e).splitlines()[0][:80]}")
    roots = [Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")),
             Path.home() / "AppData/Local/ms-playwright", Path.home() / ".cache/ms-playwright",
             Path.home() / "Library/Caches/ms-playwright"]
    pats = ["chromium-*/chrome-win*/chrome.exe", "chromium-*/chrome-linux*/chrome",
            "chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium"]
    for root in roots:
        if root and root.is_dir():
            for pat in pats:
                for exe in sorted(root.glob(pat), reverse=True):
                    try:
                        return p.chromium.launch(args=RASTER, executable_path=str(exe))
                    except Exception as e:
                        errors.append(f"{exe.parent.parent.name}: {str(e).splitlines()[0][:60]}")
    sys.exit("could not start a browser:\n  " + "\n  ".join(errors) +
             "\nRun: python -m playwright install chromium")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", nargs="+")
    ap.add_argument("--format", action="append", help="WxH, repeatable (default: the size in the file's name, else 1080x1350)")
    ap.add_argument("--outdir", default="exports")
    ap.add_argument("--scale", type=float, default=1.0, help="device scale (2 = @2x export)")
    ap.add_argument("--thumb", action="store_true", help="also write a 360px-wide phone-scale preview")
    ap.add_argument("--art", action="store_true", help="also write <name>-art.png: the design without its live text, for Photoshop or Figma")
    a = ap.parse_args()
    asked = ["x".join(map(str, parse_format(f))) for f in a.format or []]
    files = [Path(p) for p in expand(a.html)]
    jobs = [(f, fmt) for f in files for fmt in sizes_for(f, files, asked)]
    names = {}
    for f, fmt in jobs:
        name = export_stem(f.stem, fmt)
        if names.setdefault(name, f) != f:
            sys.exit(f"{f} and {names[name]} would both export {name}.png: rename one")
    outdir = Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("playwright missing: pip install playwright && python -m playwright install chromium")
    with sync_playwright() as p:
        browser = launch_browser(p)
        for f in files:
            for warn in lint_source(f):
                print("WARN", warn, file=sys.stderr)
        for f, fmt in jobs:
            print(render(f, fmt, outdir, a.scale, a.thumb, browser, a.art))
        browser.close()
    # an agent that was handed this command made its ads with it, and never saw a check (3 of 12 in the benchmark of 22 December 2026)
    job = next((d.parent for d in {f.resolve().parent for f in files} if d.name == "designs"), None)
    print(f"Only rendered, not checked. Next: check.py design {job.as_posix()}" if job else
          "Only rendered, not checked. An ad starts with check.py start <job>, its page goes to <job>/designs/, and check.py design <job> renders and checks it in one call.")


if __name__ == "__main__":
    cli(main)
