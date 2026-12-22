// Stand-in for the part of Figma's Plugin API that figma_kit.js uses, so its logic is tested without an account. Not Figma's layout
// engine: letters are half as wide as they are high, so text boxes differ; what the kit builds, names, binds and reports does not.
//   node tests/figma_stand_in.js ad.figma.js            builds it, then runs it again, then with replace, and prints the three reports
const fs = require('fs');
let id = 0;
const loaded = new Set(), fk = f => f.family + '|' + f.style;
const fonts = ['Inter|Regular', 'Inter|Bold', 'Inter|Medium', 'Anton|Regular', 'DM Sans|Regular', 'DM Sans|Medium', 'DM Sans|Bold'].map(s => ({fontName: {family: s.split('|')[0], style: s.split('|')[1]}}));
class N {
  constructor(type) { Object.assign(this, {type, id: `1:${++id}`, name: type, children: [], parent: null, x: 0, y: 0, w: 100, h: 100, fills: [], opacity: 1}); }
  appendChild(n) { if (n.parent) n.parent.children.splice(n.parent.children.indexOf(n), 1); n.parent = this; this.children.push(n); }
  remove() { this.parent.children.splice(this.parent.children.indexOf(this), 1); }
  resize(w, h) { this.w = w; this.h = h; }
  resizeWithoutConstraints(w, h) { this.w = w; this.h = h; }
  findAll(f) { return this.children.flatMap(c => [...(f(c) ? [c] : []), ...c.findAll(f)]); }
  flow() {  // auto layout, both directions, hugging
    if (!this.layoutMode) return;
    const v = this.layoutMode === 'VERTICAL', pl = this.paddingLeft || 0, pt = this.paddingTop || 0, gap = this.itemSpacing || 0;
    const cross = Math.max(0, ...this.children.map(c => v ? c.width : c.height));
    let at = v ? pt : pl;
    for (const c of this.children) {
      const k = {MIN: 0, CENTER: .5, MAX: 1}[this.counterAxisAlignItems || 'MIN'], off = (cross - (v ? c.width : c.height)) * k;
      c.x = v ? pl + off : at; c.y = v ? at : pt + off; at += (v ? c.height : c.width) + gap;
    }
    const main = at - (this.children.length ? gap : 0);
    this.w = v ? cross + pl * 2 : main + (this.paddingRight || 0); this.h = v ? main + (this.paddingBottom || 0) : cross + pt * 2;
  }
  get width() { this.flow(); return this.w; }
  get height() { this.flow(); return this.h; }
  get absoluteBoundingBox() {
    let x = 0, y = 0;
    for (let n = this; n && n.type !== 'PAGE'; n = n.parent) { n.parent?.flow?.(); x += n.x; y += n.y; }
    return {x, y, width: this.width, height: this.height};
  }
  createInstance() {
    const copy = n => { const c = n instanceof T ? new T() : new N(n.type); const {id: i, children, parent, ...rest} = n; Object.assign(c, rest); for (const k of children) c.appendChild(copy(k)); return c; };
    const c = copy(this); c.type = 'INSTANCE'; c.main = this; return c;
  }
  async getMainComponentAsync() { return this.main; }
}
class T extends N {
  constructor() { super('TEXT'); this._f = {family: 'Inter', style: 'Regular'}; this._c = ''; this.seg = []; this.lineHeight = {unit: 'AUTO'}; this.letterSpacing = {unit: 'PERCENT', value: 0}; this.fontSize = 12; }
  need(f) { if (!loaded.has(fk(f))) throw Error('unloaded font ' + fk(f)); }
  set fontName(f) { this.need(f); this._f = f; }  get fontName() { return this._f; }
  set characters(c) { this.need(this._f); this._c = c; }  get characters() { return this._c; }
  set fills(p) { this.seg = [...(this._c || ' ')].map(() => ({fills: p, fontName: null})); this._p = p; }  get fills() { return this._p || []; }
  setRangeFills(a, b, p) { for (let i = a; i < b; i++) this.seg[i] = {...this.seg[i], fills: p}; }
  setRangeFontName(a, b, f) { this.need(f); for (let i = a; i < b; i++) this.seg[i] = {...this.seg[i], fontName: f}; }
  async setTextStyleIdAsync(i) { const s = styles.find(s => s.id === i); this.textStyleId = i; for (const k of ['fontName', 'fontSize', 'lineHeight', 'letterSpacing']) this[k] = s[k]; }
  getStyledTextSegments() { const out = []; this.seg.forEach((s, i) => { const g = {fills: s.fills, fontName: s.fontName || this._f}, l = out[out.length - 1]; if (l && JSON.stringify([l.fills, l.fontName]) === JSON.stringify([g.fills, g.fontName])) l.end = i + 1; else out.push({...g, start: i, end: i + 1}); }); return out; }
  get width() { return Math.max(...this._c.split('\n').map(l => l.length)) * this.fontSize * .5; }
  get height() { return this._c.split('\n').length * (this.lineHeight.value || this.fontSize * 1.2); }
  flow() {}
}
const pagesFull = process.argv[3] === 'full';  // a free plan has three pages
const styles = [], colls = [], vars = [];
const root = new N('DOCUMENT'), mk = t => new N(t);
const first = mk('PAGE'); first.name = 'Page 1'; root.appendChild(first);
let current = first;
const onPage = n => (current.appendChild(n), n);
const figma = {
  root,
  get currentPage() { return current; },
  createPage() { if (pagesFull) throw Error('The Starter plan only comes with 3 pages.'); const p = mk('PAGE'); root.appendChild(p); return p; },
  async setCurrentPageAsync(p) { current = p; },
  createSection: () => onPage(mk('SECTION')), createFrame: () => onPage(mk('FRAME')), createComponent: () => onPage(mk('COMPONENT')),
  createNodeFromSvg(s) { if (!/^<svg[^>]* width="[\d.]+"/.test(s)) throw Error('no size in the drawing'); const f = onPage(mk('FRAME')); [f.w, f.h] = [...s.matchAll(/ (?:width|height)="([\d.]+)"/g)].slice(0, 2).map(m => +m[1]); for (const m of s.matchAll(/<(path|rect|circle|ellipse|line|polygon|polyline|text)\b/g)) f.appendChild(m[1] === 'text' ? new T() : mk('VECTOR')); return f; },
  createText: () => onPage(new T()), createRectangle: () => onPage(mk('RECTANGLE')), createEllipse: () => onPage(mk('ELLIPSE')),
  combineAsVariants(list, parent) { const s = mk('COMPONENT_SET'); parent.appendChild(s); list.forEach(c => s.appendChild(c)); return s; },
  async listAvailableFontsAsync() { return fonts; },
  async loadFontAsync(f) { if (!fonts.some(x => fk(x.fontName) === fk(f))) throw Error('no font ' + fk(f)); loaded.add(fk(f)); },
  async getLocalTextStylesAsync() { return [...styles]; },
  createTextStyle() { const s = {id: `S:${++id}`}; styles.push(s); return s; },
  createImage: () => ({hash: 'h'}), base64Decode: s => Buffer.from(s, 'base64'),
  variables: {
    async getLocalVariableCollectionsAsync() { return colls; },
    createVariableCollection(name) { const c = {name, modes: [{modeId: 'm'}], variableIds: []}; colls.push(c); return c; },
    createVariable(name, c) { const v = {id: `V:${++id}`, name, valuesByMode: {}, setValueForMode(m, x) { this.valuesByMode[m] = x; }}; vars.push(v); c.variableIds.push(v.id); return v; },
    async getVariableByIdAsync(i) { return vars.find(v => v.id === i); },
    setBoundVariableForPaint(p, f, v) { return {...p, boundVariables: {color: {id: v.id}}}; },
  },
};
const AsyncFunction = (async () => {}).constructor;
const code = fs.readFileSync(process.argv[2], 'utf8');
if (code.length > 50000) throw Error('too long for use_figma');
const run = change => new AsyncFunction('figma', change ? code.replace('const C = SPEC[0]', change + ';const C = SPEC[0]') : code)(figma);
const home = () => root.children[root.children.length - 1];
const count = () => [root.children.length, home().findAll(() => true).length, styles.length, vars.length];
(async () => {
  const first = await run(), a = count(), again = await run(), b = count(), replaced = await run('SPEC[0].replace = true'), c = count();
  const tree = n => ({type: n.type, name: n.name, font: n.type === 'TEXT' ? n.fontName.family : undefined, at: n.relativeTransform && n.relativeTransform.flat().map(v => +v.toFixed(3)), strokes: n.strokes && [n.strokeTopWeight, n.strokeRightWeight, n.strokeBottomWeight, n.strokeLeftWeight], effects: n.effects && n.effects.map(e => e.type), children: n.type === 'INSTANCE' ? undefined : n.children.map(tree)});
  console.log(JSON.stringify({first, again: again.built, replaced: replaced.built, counts: [a, b, c], variables: vars.map(v => v.name), styles: styles.map(s => s.name), tree: tree(home())}));
})().catch(e => { console.error(e); process.exit(1); });
