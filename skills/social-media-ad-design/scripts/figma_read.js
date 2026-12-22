// What a rendered HTML ad is made of, for layer_spec.py --script figma: every picture, shape and text block with its real line breaks and
// colours, and under "left" what a Figma layer can't take over as it is (gradients, shadows, drawings), so that it is said, not dropped.
() => {
const C = document.querySelector('[data-canvas],.canvas') || document.body, cb = C.getBoundingClientRect(), out = [], left = [], done = new Set();
const hex = c => { const m = c.match(/[\d.]+/g); return m && (m.length < 4 || +m[3] > 0) ? '#' + m.slice(0, 3).map(v => (+v | 0).toString(16).padStart(2, '0')).join('') : null; };
const box = r => ({x: +(r.left - cb.left).toFixed(1), y: +(r.top - cb.top).toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1)});
const blockOf = e => { while (e !== C && getComputedStyle(e).display.startsWith('inline')) e = e.parentElement; return e; };
const fam = s => s.fontFamily.split(',')[0].replace(/["']/g, '').trim();
// the ground behind a few words of a line lies under that line, although the page names it later
const under = (el, layer) => { const b = blockOf(el), at = done.has(b) ? out.findIndex(l => l.of === b) : -1; at < 0 ? out.push(layer) : out.splice(at, 0, layer); };
// a turned element is measured upright; Figma turns it again round the same point
const turns = new Map();
for (const el of C.querySelectorAll('*')) {
  const m = el.closest('svg') ? null : getComputedStyle(el).transform.match(/^matrix\((.+)\)$/);
  const [a, b, c, d] = m ? m[1].split(',').map(Number) : [1, 0, 0, 1];
  if (Math.abs(b) > .001 && Math.abs(a - d) < .001 && Math.abs(b + c) < .001 && Math.abs(a * a + b * b - 1) < .002) turns.set(el, Math.atan2(b, a));
}
for (const [el] of turns) { const s = getComputedStyle(el), [x, y] = [s.transformOrigin, new DOMMatrix(s.transform)]; el.dataset.shift = `${y.e} ${y.f}`; el.dataset.origin = x; el.style.setProperty('transform', `translate(${y.e}px,${y.f}px)`, 'important'); el.style.setProperty('rotate', 'none', 'important'); }
const turnOf = el => { const t = []; for (let e = el; e && e !== C; e = e.parentElement) if (turns.has(e)) { const q = e.getBoundingClientRect(), [ox, oy] = e.dataset.origin.split(' ').map(parseFloat); t.push([+turns.get(e).toFixed(5), +(q.left - cb.left + ox).toFixed(1), +(q.top - cb.top + oy).toFixed(1)]); } return t.length ? t : undefined; };
const px = v => parseFloat(v) || 0;
const shadowOf = v => { const m = v.match(/^(rgba?\([^)]+\)) (-?[\d.]+)px (-?[\d.]+)px ([\d.]+)px(?: (-?[\d.]+)px)?( inset)?$/); if (!m) return null; const n = m[1].match(/[\d.]+/g); return {colour: hex(m[1]), alpha: n[3] === undefined ? 1 : +n[3], x: +m[2], y: +m[3], blur: +m[4], spread: +(m[5] || 0), inner: !!m[6]}; };
const drawing = svg => {  // the page's CSS does not travel with a drawing, so each part gets its own values
  const c = svg.cloneNode(true), q = svg.getBoundingClientRect(), from = [svg, ...svg.querySelectorAll('*')], to = [c, ...c.querySelectorAll('*')];
  from.forEach((e, i) => { const s = getComputedStyle(e); for (const k of ['fill', 'fill-opacity', 'fill-rule', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'stroke-dasharray', 'opacity', 'font-family', 'font-size', 'font-weight', 'letter-spacing', 'text-anchor']) {
    const v = k === 'font-family' ? fam(s) : s.getPropertyValue(k), plain = {'fill-opacity': '1', 'fill-rule': 'nonzero', 'stroke': 'none', 'stroke-width': '1px', 'stroke-linecap': 'butt', 'stroke-linejoin': 'miter', 'stroke-dasharray': 'none', 'opacity': '1', 'letter-spacing': 'normal', 'text-anchor': 'start'}[k];
    if (/^(font|letter|text)/.test(k) && !/^(text|tspan)$/i.test(e.tagName) || /^(g|defs|svg|stop|linearGradient|radialGradient)$/i.test(e.tagName) && k !== 'opacity') continue;
    if (v && v !== plain) to[i].setAttribute(k, v); } to[i].removeAttribute('class'); to[i].removeAttribute('style'); });
  c.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); c.setAttribute('width', q.width); c.setAttribute('height', q.height);
  return c.outerHTML.replace(/<!--.*?-->/gs, '').replace(/\s+/g, ' ').replace(/(\d\.\d\d)\d+/g, '$1');
};
for (const el of [C, ...C.querySelectorAll('*')]) {
  const s = getComputedStyle(el); if (s.display === 'none' || s.visibility === 'hidden') continue;
  const group = el.closest('[data-group]')?.dataset.group, r = el.getBoundingClientRect();
  if (el.tagName === 'IMG') { out.push({type: 'image', name: 'image / ' + el.getAttribute('src').split('/').pop().replace(/\.\w+$/, ''), src: el.src, turn: turnOf(el), ...box(r)}); continue; }
  const what = [[s.backgroundImage !== 'none', 'gradient or background picture'], [s.boxShadow !== 'none' && !shadowOf(s.boxShadow) || s.textShadow !== 'none', 'shadow'], [s.filter !== 'none' || s.backdropFilter !== 'none', 'filter'],
    [s.mixBlendMode !== 'normal', 'blend mode ' + s.mixBlendMode], [/matrix/.test(s.transform) && !/^matrix\(1, 0, 0, 1,/.test(s.transform), 'scaled or skewed'], [s.clipPath !== 'none', 'clipped shape'], [s.display === 'inline' && el.textContent.trim() && px(s.paddingLeft) + px(s.paddingRight) > 2, 'space around words inside a line'],
    [el.tagName === 'CANVAS' || el.tagName === 'VIDEO', el.tagName.toLowerCase()],
    ...['::before', '::after'].map(p => [!['none', 'normal'].includes(getComputedStyle(el, p).content), 'drawn with ' + p])].filter(x => x[0]).map(x => x[1]);
  if (el.tagName === 'svg' && !el.parentElement.closest('svg')) {
    const art = drawing(el), odd = art.match(/<(filter|mask|pattern|image|foreignObject)\b/);
    if (odd || art.length > 9000) what.push(odd ? `drawing with a ${odd[1]}` : 'drawing too long to send as code');
    else out.push({type: 'svg', name: 'drawing / ' + (el.className.baseVal || el.id || 'svg'), svg: art, opacity: +s.opacity, turn: turnOf(el), ...box(r)});
  }
  if (what.length && !el.closest('svg svg, svg *')) left.push({layer: (el.className?.baseVal ?? el.className) || el.tagName.toLowerCase(), why: what.join(', ')});
  if (el.closest('svg')) continue;
  const bg = hex(s.backgroundColor);
  const edge = ['Top', 'Right', 'Bottom', 'Left'].map(k => s[`border${k}Style`] === 'none' ? 0 : px(s[`border${k}Width`])), side = ['Top', 'Right', 'Bottom', 'Left'][edge.findIndex(v => v)];
  const line = side && hex(s[`border${side}Color`]), shade = s.boxShadow !== 'none' ? shadowOf(s.boxShadow) : null;
  if (el !== C && (bg || line) && r.width && r.height) under(el, {type: 'shape', name: 'shape / ' + (el.className || el.tagName.toLowerCase()), colour: bg || undefined, radius: px(s.borderTopLeftRadius), opacity: +s.opacity,
    stroke: line ? {colour: line, sides: edge, dash: /dash/.test(s[`border${side}Style`]) ? (edge.find(v => v) < 3 ? [3, 2] : [2, 1]) : /dot/.test(s[`border${side}Style`]) ? [1, 1] : undefined} : undefined, shadow: shade || undefined, turn: turnOf(el), ...box(r)});
  if (el === C) continue;
  if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
  const b = blockOf(el); if (done.has(b)) continue; done.add(b);
  const bs = getComputedStyle(b), size = parseFloat(bs.fontSize), lh = parseFloat(bs.lineHeight) || null;
  const w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT), g = document.createRange();
  let text = '', top = null, runs = [], first = null, L = 1e9, R = -1e9, T = 1e9, B = -1e9, lines = 1, brk = false;
  for (let n; (n = w.nextNode());) {
    if (n.nodeType === 1) { if (n.tagName === 'BR') brk = true; continue; }
    if (blockOf(n.parentElement) !== b) continue;  // a block inside this one is a layer of its own
    const ps = getComputedStyle(n.parentElement), run = {colour: hex(ps.color), font: fam(ps), weight: ps.fontWeight, italic: ps.fontStyle === 'italic'};
    for (let i = 0; i < n.length; i++) {
      let c = n.data[i]; if (/[ \t\r\n]/.test(c)) c = ' ';
      g.setStart(n, i); g.setEnd(n, i + 1); const q = g.getBoundingClientRect();
      if (!q.width || (c === ' ' && (!text || text.endsWith(' ') || text.endsWith('\n') || brk))) continue;
      if (top !== null && (brk || q.top - top > q.height / 2)) { text = text.replace(/ $/, '') + '\n'; lines++; }
      brk = false; top = q.top;
      if (ps.textTransform === 'uppercase') c = c.toUpperCase();
      const last = runs[runs.length - 1], at = text.length;
      if (last && JSON.stringify([last.colour, last.font, last.weight, last.italic]) === JSON.stringify(Object.values(run))) last.end = at + 1;
      else runs.push({start: at, end: at + 1, ...run});
      text += c;
      if (c !== ' ') { L = Math.min(L, q.left); R = Math.max(R, q.right); T = Math.min(T, q.top); B = Math.max(B, q.bottom); }
    }
  }
  if (!text) continue;
  const h = lh ? lines * lh : B - T, y = lh ? (T + B) / 2 - h / 2 : T;
  const role = b.closest('[data-role]')?.dataset.role || group || (/^H\d/.test(b.tagName) ? 'headline' : 'body');
  const main = runs.slice().sort((a, c) => (c.end - c.start) - (a.end - a.start))[0];
  out.push({type: 'text', of: b, name: `${role} / ${text.replace(/\n/g, ' ').slice(0, 24)}`, role, group, text, x: +(L - cb.left).toFixed(1), y: +(y - cb.top).toFixed(1), w: +(R - L).toFixed(1), h: +h.toFixed(1),
    font: main.font, weight: main.weight, italic: main.italic, size, colour: main.colour, opacity: +bs.opacity, tracking: (parseFloat(bs.letterSpacing) || 0) / size, leading: lh,
    align: bs.textAlign === 'center' ? 'center' : /right|end/.test(bs.textAlign) ? 'right' : 'left', turn: turnOf(b), runs: runs.length > 1 ? runs : undefined});
}
return {background: hex(getComputedStyle(C).backgroundColor) || '#ffffff', layers: out.map(({of, ...l}) => l), left};
}
