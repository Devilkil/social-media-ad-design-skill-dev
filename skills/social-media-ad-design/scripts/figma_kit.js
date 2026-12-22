// Builds one campaign in Figma from what layer_spec.py --script figma wrote in front of this file as `const SPEC = [...]`.
// One page and one section per campaign: a frame per format, live text, colours as variables, a text style per role, the lines marked
// data-group="sign-off" as one auto-layout component with a variant per format. A second run changes nothing and only reads back;
// SPEC[0].replace = true builds it again. The answer compares every layer with the approved render.
const C = SPEC[0].campaign, W0 = SPEC[0].replace;
const rep = {campaign: C, built: false, replacedFonts: [], skipped: SPEC.flatMap(s => (s.left || []).map(l => ({format: s.format, ...l}))), differences: [], pictures: [], nodes: {}, readback: []};
const norm = s => String(s).toLowerCase().replace(/[\s_-]/g, '');
const fmt = s => s.format || `${s.frame.w}x${s.frame.h}`;
const fname = s => `${C} / ${s.direction || s.frame.name.replace(/[-_ ]?\d+x\d+$/, '')} / ${fmt(s)}`;

let page = figma.root.children.find(p => p.name === C);
if (!page) page = figma.root.children.find(p => p.children.some(n => n.type === 'SECTION' && n.name === C));
if (!page) try { page = figma.createPage(); page.name = C; } catch (e) { page = figma.currentPage; rep.page = `no page of its own (${String(e.message || e).slice(0, 90)}): built on "${page.name}"`; }
await figma.setCurrentPageAsync(page);
let section = page.children.find(n => n.type === 'SECTION' && n.name === C);
if (section && W0) { section.remove(); section = null; }

const V = figma.variables;
let coll = (await V.getLocalVariableCollectionsAsync()).find(c => c.name === C);
const vars = [];
if (coll) for (const id of coll.variableIds) vars.push(await V.getVariableByIdAsync(id));
const rgb = h => ({r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255, b: parseInt(h.slice(5, 7), 16) / 255});
const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v * 255).toString(16).padStart(2, '0')).join('');

const fonts = {};
for (const f of await figma.listAvailableFontsAsync()) (fonts[norm(f.fontName.family)] ||= []).push(f.fontName);
const WEIGHT = {thin: 100, hairline: 100, extralight: 200, ultralight: 200, light: 300, regular: 400, '': 400, medium: 500, semibold: 600, demibold: 600, bold: 700, extrabold: 800, ultrabold: 800, black: 900, heavy: 900};
async function font(family, weight, italic) {
  const want = +weight || 400;
  let list = fonts[norm(family)], why = '';
  if (!list) { list = fonts.inter; why = 'family not available'; }
  const scored = list.map(f => {
    const st = norm(f.style), it = st.includes('italic'), w = WEIGHT[st.replace('italic', '')];
    return {f, w, d: w === undefined ? 1e6 : Math.abs(w - want) + (it !== !!italic ? 5000 : 0)};
  }).sort((a, b) => a.d - b.d);
  const got = scored[0];
  if (!why && (got.w !== want || got.d >= 5000)) why = 'style not available';
  if (why) {
    const r = {wanted: `${family} ${want}${italic ? ' italic' : ''}`, used: `${got.f.family} ${got.f.style}`, why};
    if (!rep.replacedFonts.some(x => x.wanted === r.wanted)) rep.replacedFonts.push(r);
  }
  await figma.loadFontAsync(got.f);
  return got.f;
}

async function build() {
  // one variable per distinct colour, named by role
  const use = {};
  const count = (c, k, n) => { if (c) { use[c] ||= {field: 0, ink: 0, shape: 0}; use[c][k] += n; } };
  for (const s of SPEC) {
    s.frame.background ||= '#ffffff';
    count(s.frame.background, 'field', 1);
    for (const l of s.layers) {
      if (l.type === 'shape') { count(l.colour, 'shape', 1); count(l.stroke && l.stroke.colour, 'shape', 1); }
      if (l.type === 'text') for (const r of l.runs || [{start: 0, end: l.text.length, colour: l.colour}]) count(r.colour, 'ink', r.end - r.start);
    }
  }
  if (!coll) coll = V.createVariableCollection(C);
  const mode = coll.modes[0].modeId;
  const byInk = Object.keys(use).sort((a, b) => use[b].ink - use[a].ink);
  const field = Object.keys(use).find(c => use[c].field);
  const ink = byInk.find(c => c !== field && use[c].ink);
  const names = vars.map(v => v.name);
  for (const c of [field, ink, ...byInk.filter(c => c !== field && c !== ink)]) {
    if (!c || vars.some(v => hex(v.valuesByMode[mode]) === c)) continue;
    const base = c === field ? 'field' : c === ink ? 'ink' : use[c].field ? 'field-2' : 'accent';
    let n = base, i = 2;
    while (names.includes(n)) n = `${base}-${i++}`;
    const v = V.createVariable(n, coll, 'COLOR');
    v.setValueForMode(mode, rgb(c));
    v.scopes = ['FRAME_FILL', 'SHAPE_FILL', 'TEXT_FILL', 'STROKE_COLOR'];
    vars.push(v); names.push(n);
  }
  const paint = c => V.setBoundVariableForPaint({type: 'SOLID', color: rgb(c)}, 'color', vars.find(v => hex(v.valuesByMode[mode]) === c));

  const styles = await figma.getLocalTextStylesAsync();
  async function style(name, fn, l) {
    let s = styles.find(x => x.name === name);
    if (!s) { s = figma.createTextStyle(); s.name = name; styles.push(s); }
    s.fontName = fn;
    s.fontSize = l.size;
    s.lineHeight = l.leading ? {unit: 'PIXELS', value: l.leading} : {unit: 'AUTO'};
    s.letterSpacing = {unit: 'PERCENT', value: (l.tracking || 0) * 100};
    return s;
  }
  async function text(s, l, used) {
    const role = l.role || l.name.split(' / ')[0];
    const looks = [l.font, l.weight, !!l.italic, l.size, l.leading, l.tracking].join();  // lines that look the same share one style
    used[role] ||= [];
    if (!used[role].includes(looks)) used[role].push(looks);
    const nth = used[role].indexOf(looks);
    const fn = await font(l.font, l.weight, l.italic);
    const t = figma.createText();
    t.name = l.name;
    t.fontName = fn;
    t.characters = l.text;
    await t.setTextStyleIdAsync((await style(`${C}/${fmt(s)}/${role}${nth ? '-' + (nth + 1) : ''}`, fn, l)).id);
    t.textAutoResize = 'WIDTH_AND_HEIGHT';
    t.textAlignHorizontal = (l.align || 'left').toUpperCase();
    t.fills = [paint(l.colour)];
    for (const r of l.runs || []) {
      if (r.colour !== l.colour) t.setRangeFills(r.start, r.end, [paint(r.colour)]);
      if (r.font !== l.font || r.weight !== l.weight || r.italic !== !!l.italic) t.setRangeFontName(r.start, r.end, await font(r.font, r.weight, r.italic));
    }
    if (l.opacity !== undefined) t.opacity = l.opacity;
    return t;
  }
  const side = l => l.align === 'right' ? 1 : l.align === 'center' ? 0.5 : 0;
  const across = l => ['MIN', 'CENTER', 'MAX'][side(l) * 2];
  const place = (n, l) => { n.x = l.x + (l.w - n.width) * side(l); n.y = l.y + (l.h - n.height) / 2; };

  // turn a node round the same points as the page did, innermost first
  const turn = (n, l) => {
    if (!l.turn) return;
    let a = 0, x = n.x, y = n.y;
    for (const [t, px, py] of l.turn) {
      const c = Math.cos(t), s = Math.sin(t), dx = x - px, dy = y - py;
      x = px + c * dx - s * dy; y = py + s * dx + c * dy; a += t;
    }
    n.relativeTransform = [[Math.cos(a), -Math.sin(a), x], [Math.sin(a), Math.cos(a), y]];
  };

  section = figma.createSection();
  section.name = C;
  page.appendChild(section);
  rep.built = true;

  // the lines at the foot: one auto-layout component, one variant per format
  const comps = [], foot = {}, used = {};
  for (const s of SPEC) {
    const u = used[fmt(s)] = {};
    const lines = s.layers.filter(l => l.group === 'sign-off' && l.type === 'text').sort((a, b) => a.y - b.y);
    if (!lines.length) continue;
    const comp = figma.createComponent();
    comp.name = `format=${fmt(s)}`;
    comp.layoutMode = 'VERTICAL';
    comp.primaryAxisSizingMode = comp.counterAxisSizingMode = 'AUTO';
    comp.counterAxisAlignItems = across(lines[0]);
    comp.fills = [];
    comp.clipsContent = false;
    const gaps = lines.slice(1).map((l, i) => l.y - lines[i].y - lines[i].h);
    const gap = gaps.length ? Math.min(...gaps) : 0;
    comp.itemSpacing = gap;
    for (let i = 0; i < lines.length; i++) {
      const t = await text(s, lines[i], u), extra = i ? gaps[i - 1] - gap : 0;
      if (extra < 0.5) { comp.appendChild(t); continue; }
      const w = figma.createFrame();
      w.name = 'gap';
      w.layoutMode = 'VERTICAL';
      w.primaryAxisSizingMode = w.counterAxisSizingMode = 'AUTO';
      w.paddingTop = extra;
      w.fills = [];
      w.clipsContent = false;
      w.appendChild(t);
      comp.appendChild(w);
    }
    section.appendChild(comp);
    comps.push(comp);
    const x = Math.min(...lines.map(l => l.x)), y = lines[0].y, last = lines[lines.length - 1];
    foot[fmt(s)] = {comp, l: {x, y, w: Math.max(...lines.map(l => l.x + l.w)) - x, h: last.y + last.h - y, align: lines[0].align}};
  }
  let set = null;
  if (comps.length) {
    set = figma.combineAsVariants(comps, section);
    set.name = 'sign-off';
    set.layoutMode = 'HORIZONTAL';
    set.primaryAxisSizingMode = set.counterAxisSizingMode = 'AUTO';
    set.itemSpacing = set.paddingLeft = set.paddingRight = set.paddingTop = set.paddingBottom = 40;
    rep.nodes.signOff = set.id;
  }

  let x = 100, tall = 0;
  for (const s of SPEC) {
    const {w: W, h: H, background} = s.frame;
    const frame = figma.createFrame();
    frame.name = fname(s);
    frame.resize(W, H);
    frame.fills = [paint(background)];
    frame.clipsContent = true;
    section.appendChild(frame);
    frame.x = x; frame.y = 100; x += W + 120; tall = Math.max(tall, H);
    let placed = false;
    for (const l of s.layers) {
      if (l.group === 'sign-off' && l.type === 'text') {
        if (placed) continue;
        placed = true;
        const f = foot[fmt(s)], n = f.comp.createInstance();
        frame.appendChild(n);
        place(n, f.l);
        n.constraints = {horizontal: across(f.l), vertical: 'MAX'};
      } else if (l.type === 'text') {
        const t = await text(s, l, used[fmt(s)]);
        frame.appendChild(t);
        place(t, l);
        turn(t, l);
        t.constraints = {horizontal: across(l), vertical: l.y > H * 0.66 ? 'MAX' : 'MIN'};
      } else if (l.type === 'image' || l.type === 'shape') {
        const n = l.ellipse ? figma.createEllipse() : figma.createRectangle();
        n.name = l.name;
        n.resize(l.w, l.h);
        frame.appendChild(n);
        n.x = l.x; n.y = l.y;
        if (l.radius) n.cornerRadius = l.radius;
        if (l.opacity !== undefined) n.opacity = l.opacity;
        if (l.stroke) {
          n.strokes = [paint(l.stroke.colour)];
          n.strokeAlign = 'INSIDE';
          ['strokeTopWeight', 'strokeRightWeight', 'strokeBottomWeight', 'strokeLeftWeight'].forEach((k, i) => { n[k] = l.stroke.sides[i]; });
          if (l.stroke.dash) n.dashPattern = l.stroke.dash.map(v => v * l.stroke.sides.find(v => v));
        }
        if (l.shadow) n.effects = [{type: l.shadow.inner ? 'INNER_SHADOW' : 'DROP_SHADOW', color: {...rgb(l.shadow.colour), a: l.shadow.alpha}, offset: {x: l.shadow.x, y: l.shadow.y}, radius: l.shadow.blur, spread: l.shadow.spread, visible: true, blendMode: 'NORMAL'}];
        if (l.type === 'shape') n.fills = l.colour ? [paint(l.colour)] : [];
        else if (l.data) n.fills = [{type: 'IMAGE', scaleMode: 'FILL', imageHash: figma.createImage(figma.base64Decode(l.data)).hash}];
        else n.fills = [{type: 'SOLID', color: {r: 0.5, g: 0.5, b: 0.5}}];
        turn(n, l);
        const full = l.w >= W - 1;
        n.constraints = {horizontal: full ? 'STRETCH' : 'SCALE', vertical: full && l.h >= H - 1 ? 'STRETCH' : 'SCALE'};
      } else if (l.type === 'svg') {
        const n = figma.createNodeFromSvg(l.svg);
        n.name = l.name;
        n.fills = [];
        const wanted = [...l.svg.matchAll(/<text\b[^>]*>/g)].map(m => k => (m[0].match(new RegExp(` ${k}="([^"]*)"`)) || [])[1]);
        const words = n.findAll(x => x.type === 'TEXT');  // an imported drawing loses its typeface without a word
        for (let i = 0; i < Math.min(words.length, wanted.length); i++) if (wanted[i]('font-family')) words[i].fontName = await font(wanted[i]('font-family'), wanted[i]('font-weight'));
        frame.appendChild(n);
        n.x = l.x; n.y = l.y;
        if (l.opacity !== undefined) n.opacity = l.opacity;
        turn(n, l);
        n.constraints = {horizontal: 'SCALE', vertical: 'SCALE'};
      } else rep.skipped.push({format: fmt(s), layer: l.name, why: `type ${l.type} not supported`});
    }
  }
  if (set) { set.x = x; set.y = 100; x += set.width + 100; }
  section.resizeWithoutConstraints(x, Math.max(tall, set ? set.height : 0) + 200);
  section.x = Math.max(-200, ...page.children.filter(n => n !== section).map(n => n.x + n.width)) + 200; section.y = 0;
}
if (!section) await build();

// read the built nodes back and compare them with the spec
const varName = {}, styleName = {};
for (const id of coll.variableIds) { const v = await V.getVariableByIdAsync(id); varName[id] = v.name; rep.nodes['var ' + v.name] = `${id} ${hex(v.valuesByMode[coll.modes[0].modeId])}`; }
for (const s of await figma.getLocalTextStylesAsync()) styleName[s.id] = s.name;
rep.nodes.page = page.id; rep.nodes.section = section.id;
const bound = p => p && p.boundVariables && p.boundVariables.color ? varName[p.boundVariables.color.id] : null;
const colourOf = p => p && p.color ? hex(p.color) : null;
const r1 = v => Math.round(v * 10) / 10;
for (const s of SPEC) {
  const F = fmt(s), frame = section.children.find(n => n.name === fname(s));
  if (!frame) { rep.skipped.push({format: F, why: 'frame missing'}); continue; }
  rep.nodes[F] = frame.id;
  const all = frame.findAll(() => true), o = frame.absoluteBoundingBox;
  const diff = (layer, what, spec, got) => rep.differences.push({format: F, layer, what, spec, figma: got});
  if (colourOf(frame.fills[0]) !== s.frame.background || !bound(frame.fills[0])) diff('frame', 'fill', s.frame.background, [colourOf(frame.fills[0]), bound(frame.fills[0])]);
  for (const l of s.layers) {
    const n = all.find(x => x.name === l.name);
    if (!n) { rep.skipped.push({format: F, layer: l.name, why: 'not found'}); continue; }
    const b = n.absoluteBoundingBox, box = [r1(b.x - o.x), r1(b.y - o.y), r1(b.width), r1(b.height)];
    if (!l.turn && box.some((v, i) => Math.abs(v - [l.x, l.y, l.w, l.h][i]) > 3)) diff(l.name, 'box', [l.x, l.y, l.w, l.h], box);
    const row = {format: F, name: l.name, id: n.id, box};
    if (l.type === 'image') {
      row.imageFill = n.fills[0].type === 'IMAGE';
      if (!row.imageFill) rep.pictures.push({nodeId: n.id, src: l.src});
    } else if (l.type === 'svg') {
      row.parts = n.findAll(x => x.type === 'VECTOR' || x.type === 'TEXT').length;
      if (!row.parts) diff(l.name, 'drawing', 'editable shapes', 'nothing');
    } else if (l.type === 'shape') {
      row.fill = l.colour ? bound(n.fills[0]) : 'line only';
      if (l.colour && !row.fill || l.colour && colourOf(n.fills[0]) !== l.colour) diff(l.name, 'fill', l.colour, [colourOf(n.fills[0]), row.fill]);
    } else {
      const segs = n.getStyledTextSegments(['fills', 'fontName']);
      row.font = [...new Set(segs.map(g => `${g.fontName.family} ${g.fontName.style}`))].join(' + ');
      row.size = n.fontSize;
      row.leading = n.lineHeight.unit === 'PIXELS' ? r1(n.lineHeight.value) : 'auto';
      row.tracking = Math.round(n.letterSpacing.value * 100) / 100;
      row.text = n.characters;
      row.style = styleName[n.textStyleId] || null;
      row.fills = segs.map(g => `${g.start}-${g.end} ${bound(g.fills[0])}`).join(', ');
      if (n.characters !== l.text) diff(l.name, 'line breaks or text', l.text, n.characters);
      if (row.size !== l.size) diff(l.name, 'size', l.size, row.size);
      if (l.leading && Math.abs(row.leading - l.leading) > 0.5) diff(l.name, 'leading', l.leading, row.leading);
      if (Math.abs(row.tracking - (l.tracking || 0) * 100) > 0.05) diff(l.name, 'tracking %', (l.tracking || 0) * 100, row.tracking);
      if (!row.style) diff(l.name, 'text style', 'bound', null);
      for (const run of l.runs || [{start: 0, colour: l.colour}]) {
        const g = segs.find(g => g.start <= run.start && run.start < g.end);
        if (colourOf(g.fills[0]) !== run.colour || !bound(g.fills[0])) diff(l.name, 'colour', run.colour, [colourOf(g.fills[0]), bound(g.fills[0])]);
      }
    }
    rep.readback.push(row);
  }
  const inst = frame.children.find(n => n.type === 'INSTANCE');
  if (inst) rep.nodes[`${F} sign-off`] = `${inst.id} of ${(await inst.getMainComponentAsync()).name}`;
}
rep.textStyles = Object.values(styleName).filter(n => n.startsWith(C + '/'));
rep.counts = {pages: figma.root.children.length, sectionChildren: section.children.length, variables: coll.variableIds.length};
return rep;
