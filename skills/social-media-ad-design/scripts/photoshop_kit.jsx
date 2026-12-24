/* Build an ad natively in Photoshop with one script, and export what check.py needs to check it. No HTML involved.

   Write designs/tin-1080x1350.jsx (the size is in the name; tin-1080x1350x4 is one design cut into four carousel slides):
     $.evalFile(File("<SKILL>/scripts/photoshop_kit.jsx"));
     ad($.fileName, function () {                                       // makes tin-1080x1350.psd next to this script
       rect("background | field", 0, 0, 1080, 1350, "#0e7c45");
       group("product", function () {
         shape("product | tin", R(240, 420, 600, 640, 40), "#f4c20d");
         shape("rivets", [O(270, 450, 24, 24), O(786, 450, 24, 24)], "#0b3d26");     // one layer, many parts
       });
       var a = text("headline-1 | sold out", "SOLD OUT BY 11", 80, 96, {font: "Anton-Regular", fit: 920, color: "#ffffff"});
       text("body-1", "Baked once, at 5 am.", 80, a.bottom + 32, {font: "MonaSans-Bold", size: 44, color: "#ffffff"});
     });
   and run it with one photoshop_execute_script call (document_id null, timeout_ms 180000):
     return $.evalFile(File("<job>/designs/tin-1080x1350.jsx"));

   Later calls sit on top. x, y is where the letters or the shape begin, measured, not a line box: no guessing at ascents.
   Layer names start with a role: headline, body, cta, logo, product, legal, price. Tags at the end of a name do what the
   data- attributes do in HTML: [bleed] may be cut off, [overlap] may touch, [art] is lettering inside a drawing,
   [faint] is a big line in which single letters are meant to be hard to read.
   Every Photoshop command takes about a tenth of a second, so draw one layer per part a person would name, not per rectangle.
   Never changes or closes a document it did not make. ExtendScript is ES3 (no JSON, trim, forEach, arrow functions), and it reads a || b && c and
   a ? b : c ? d : e the wrong way round: put parentheses in both. */

var smad = (function () {
  var S = stringIDToTypeID, C = charIDToTypeID, PX = charIDToTypeID("#Pxl"), PC = charIDToTypeID("#Prc"), NO = DialogModes.NO;
  var doc, tree, here;  // here: the layers and groups drawn so far at this level; groups are made at the end
  var held = {};  // the words inside smart objects the kit made, by the id of their contents
  var strange = [];  // letters a face doesn't have, which Photoshop silently drew in another one
  var home = typeof $ === "undefined" ? "" : String($.fileName).replace(/[^\/\\]*$/, ""), drawings = null;  // icons.json lies beside this file
  var wears = false, now = "", lamps = {};  // whether any paint was worn; the layer being drawn, for error messages; the light pictures already placed

  function hex(c) {
    var h = String(c).replace("#", "");
    if (h.length === 3) h = h.replace(/(.)/g, "$1$1");
    if (!/^[0-9a-f]{6}$/i.test(h)) throw new Error("not a colour: " + c + " (write #rrggbb; a gradient is a list of colours, for shapes only)");
    return [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16)];
  }
  function rgbc(c) {
    var v = c instanceof Array ? c : hex(c), d = new ActionDescriptor();
    d.putDouble(C("Rd  "), v[0]); d.putDouble(C("Grn "), v[1]); d.putDouble(C("Bl  "), v[2]);
    return d;
  }
  function px(v) { return new UnitValue(v, "px"); }
  function box(l) {
    var b = l.boundsNoEffects || l.bounds, x = b[0].as("px"), y = b[1].as("px"), r = b[2].as("px"), t = b[3].as("px");
    return {x: x, y: y, w: r - x, h: t - y, right: r, bottom: t, layer: l};
  }
  /* the whole file of a placed picture, its clear border included: where its four corners lie now */
  function sheet(l) {
    var r = new ActionReference(), q, i, a = [], n = [], p = []; r.putIdentifier(C("Lyr "), l.id);
    q = executeActionGet(r).getObjectValue(S("smartObjectMore")).getList(S("transform"));
    for (i = 0; i < 8; i += 2) { a.push(q.getDouble(i)); n.push(q.getDouble(i + 1)); }
    a.sort(function (s, t) { return s - t; }); n.sort(function (s, t) { return s - t; });
    return {x: a[0], y: n[0], w: a[3] - a[0], h: n[3] - n[0], right: a[3], bottom: n[3], layer: l};
  }
  function target(d, cls) { var r = new ActionReference(); r.putEnumerated(C(cls), C("Ordn"), C("Trgt")); d.putReference(C("null"), r); return d; }
  function pick(ids) {
    var r = new ActionReference(), d = new ActionDescriptor();
    for (var i = 0; i < ids.length; i++) r.putIdentifier(C("Lyr "), ids[i]);
    d.putReference(C("null"), r); d.putBoolean(C("MkVs"), false); executeAction(C("slct"), d, NO);
  }

  /* o, for every layer: opacity 0-1 (or per cent: 46), blend ("multiply", "screen", "softlight" ...), rotate (degrees), blur (px, stays editable),
     shade [dx, dy, colour] (hard painted shadow), lift [dx, dy, blur, colour, opacity] (the soft shadow of paper lying on paper), stroke [px, colour], outline [px, colour] (only the line, empty inside), clip (only shows inside the layer below),
     halftone (a picture as printed dots, that many px apart; [9, 30] turns them by 30 degrees, [9, 45, 210, 1.3] keeps
     everything lighter than 210 free of dots, such as a sky, and opens the middle tones), ink (one colour for a picture's darks:
     with blend "multiply" it looks printed on what is below),
     worn (paint on a real surface: 40 = gone where the photo below is darker than grey level 40, whole again 40 levels up; [40, 120] sets
     both; [235, 200] = dark paint, gone on the light scratches) */
  function shift(l, dx, dy) {  // l must be the active layer
    if (!dx && !dy) return;
    var d = target(new ActionDescriptor(), "Lyr "), o = new ActionDescriptor();
    o.putUnitDouble(C("Hrzn"), PX, dx); o.putUnitDouble(C("Vrtc"), PX, dy); d.putObject(C("T   "), C("Ofst"), o); executeAction(C("move"), d, NO);
  }
  function settle(l, name, o, keep) {
    if (o && o.outline && !/\[outline\]/i.test(name)) name += " [outline]";
    if (l.name !== name) l.name = name;
    if (o) {
      if (o.halftone) halftone(o.halftone instanceof Array ? o.halftone : [o.halftone, 45]);
      if (o.blur) {
        var said = wordsOf([l.id]); executeAction(S("newPlacedLayer"), undefined, NO); l = doc.activeLayer; held[contentsOf(l).id] = said;
        l.applyGaussianBlur(o.blur); l.name = name;
      }
      if (o.rotate) l.rotate(o.rotate, AnchorPosition.MIDDLECENTER);
      if (o.opacity != null) l.opacity = o.opacity > 1 ? o.opacity : o.opacity * 100;
      if (o.blend) l.blendMode = BlendMode[o.blend.toUpperCase()];
      if (o.shade || o.stroke || o.lift || o.outline) effects(o);
      if (o.outline) l.fillOpacity = 0;
      if (o.worn) { worn(o.worn instanceof Array ? o.worn : [o.worn, o.worn + 40]); wears = true; }
      if (o.clip) l.grouped = true;
    }
    if (!keep) here.push(l.id);
    return l;
  }

  function halftone(v) {  // printed dots, v[0] px from one to the next, on the angle v[1]; the active layer must be a picture
    if (v[2]) {  // everything lighter than v[2] prints no dots at all; v[3] opens (over 1) or closes the middle tones
      var g = new ActionDescriptor(), a = new ActionDescriptor(), s = new ActionList(), n = new ActionList(), c = new ActionReference();
      c.putEnumerated(C("Chnl"), C("Chnl"), C("Cmps")); a.putReference(C("Chnl"), c); n.putInteger(0); n.putInteger(v[2]); a.putList(C("Inpt"), n); a.putDouble(C("Gmm "), v[3] || 1);
      s.putObject(C("LvlA"), a); g.putList(C("Adjs"), s); executeAction(C("Lvls"), g, NO);
    }
    var d = new ActionDescriptor(), k = ["Rd  ", "Yllw", "Grn ", "Cyn ", "Bl  ", "Mgnt"], w = [40, 60, 40, 60, 20, 80], i;
    for (i = 0; i < 6; i++) d.putInteger(C(k[i]), w[i]);
    d.putBoolean(S("useTint"), false); executeAction(S("blackAndWhite"), d, NO);  // grey first, or every colour gets dots of its own
    d = new ActionDescriptor(); d.putInteger(C("Rds "), Math.max(4, Math.round(v[0] * .7)));
    for (i = 1; i < 5; i++) d.putInteger(C("Ang" + i), v[1]);
    executeAction(C("ClrH"), d, NO);
  }

  function worn(v) {  // "Blend If" of the active layer, on the grey of what lies below it
    var d = target(new ActionDescriptor(), "Lyr "), at = new ActionDescriptor(), list = new ActionList(), r = new ActionDescriptor(), ch = new ActionReference();
    var light = v[0] > v[1], to = light ? [0, 0, v[1], v[0]] : [v[0], v[1], 255, 255], keys = ["SrcB", "Srcl", "SrcW", "Srcm", "DstB", "Dstl", "DstW", "Dstt"];
    ch.putEnumerated(C("Chnl"), C("Chnl"), C("Gry ")); r.putReference(C("Chnl"), ch);
    for (var i = 0; i < 8; i++) r.putInteger(C(keys[i]), i < 4 ? (i < 2 ? 0 : 255) : to[i - 4]);
    list.putObject(C("Blnd"), r); at.putList(C("Blnd"), list); d.putObject(C("T   "), C("Lyr "), at); executeAction(C("setd"), d, NO);
  }

  // ---- outlines, in SVG path data: M L H V C Q Z, capital or small letters
  function R(x, y, w, h, r) {  // rectangle; r: one radius or [top left, top right, bottom right, bottom left]
    var q = r instanceof Array ? r : [r || 0, r || 0, r || 0, r || 0], k = .4477, X = x + w, Y = y + h, a = q[0], b = q[1], c = q[2], d = q[3];
    if (!a && !b && !c && !d) return ["M", x, y, "H", X, "V", Y, "H", x, "Z"].join(" ");
    return ["M", x + a, y, "H", X - b, "C", X - b * k, y, X, y + b * k, X, y + b, "V", Y - c, "C", X, Y - c * k, X - c * k, Y, X - c, Y,
            "H", x + d, "C", x + d * k, Y, x, Y - d * k, x, Y - d, "V", y + a, "C", x, y + a * k, x + a * k, y, x + a, y, "Z"].join(" ");
  }
  function O(x, y, w, h) {  // oval; leave h out for a circle
    h = h || w;
    var a = w / 2, b = h / 2, k = .5523, X = x + a, Y = y + b;
    return ["M", X, y, "C", X + a * k, y, x + w, Y - b * k, x + w, Y, "C", x + w, Y + b * k, X + a * k, y + h, X, y + h,
            "C", X - a * k, y + h, x, Y + b * k, x, Y, "C", x, Y - b * k, X - a * k, y, X, y, "Z"].join(" ");
  }

  function subpaths(name, d, o) {
    var tok = String(d).match(/[a-zA-Z]|-?(?:\d*\.\d+|\d+\.?)(?:e-?\d+)?/g) || [], i = 0, x = 0, y = 0, sx = 0, sy = 0, subs = [], pts = null, cmd = "";
    var k = (o && o.scale) || 1, kx = k instanceof Array ? k[0] : k, ky = k instanceof Array ? k[1] : k, ax = o && o.at ? o.at[0] : 0, ay = o && o.at ? o.at[1] : 0;
    function n() { var v = parseFloat(tok[i++]); if (isNaN(v)) throw new Error("\"" + name + "\": a number is missing after " + cmd); return v; }
    function P(a, b) { return [a * kx + ax, b * ky + ay]; }
    function point(a, b) { pts.push({a: P(a, b), i: null, o: null}); }
    while (i < tok.length) {
      if (/[a-zA-Z]/.test(tok[i])) cmd = tok[i++];
      var c = cmd.toUpperCase(), rel = cmd !== c, bx = rel ? x : 0, by = rel ? y : 0;
      if (c === "Z") { x = sx; y = sy; if (pts) pts.shut = true; pts = null; continue; }
      if (c === "M") { x = bx + n(); y = by + n(); sx = x; sy = y; pts = []; subs.push(pts); point(x, y); cmd = rel ? "l" : "L"; continue; }
      if (!pts) { pts = []; subs.push(pts); point(x, y); }
      var last = pts[pts.length - 1];
      if (c === "L") { x = bx + n(); y = by + n(); point(x, y); }
      else if (c === "H") { x = bx + n(); point(x, y); }
      else if (c === "V") { y = by + n(); point(x, y); }
      else if (c === "C") {
        last.o = P(bx + n(), by + n()); var h2 = P(bx + n(), by + n());
        x = bx + n(); y = by + n(); point(x, y); pts[pts.length - 1].i = h2;
      } else if (c === "Q") {
        var qx = bx + n(), qy = by + n(), ex = bx + n(), ey = by + n(); last.o = P(x + (qx - x) * 2 / 3, y + (qy - y) * 2 / 3);
        point(ex, ey); pts[pts.length - 1].i = P(ex + (qx - ex) * 2 / 3, ey + (qy - ey) * 2 / 3); x = ex; y = ey;
      } else throw new Error("\"" + name + "\": " + cmd + " is not supported in an outline (M L H V C Q Z)");
    }
    for (var s = 0; s < subs.length; s++) {
      var q = subs[s], a = q[0], z = q[q.length - 1];
      if (q.length > 2 && Math.abs(a.a[0] - z.a[0]) + Math.abs(a.a[1] - z.a[1]) < .02) { a.i = z.i; q.pop(); q.shut = true; }  // closed on its first point
    }
    if (!subs.length) throw new Error("\"" + name + "\" has no outline");
    return subs;
  }

  /* What fills a shape: "#0e7c45", or a gradient as a list of colours like CSS: ["#d3e0e4", "#f6fafa 80%"], with alpha as
     ["#00000000", "#000000cc"]. o.angle: 0 left to right (default), 90 upwards, -90 downwards; or o.radial: from the centre out. */
  function fill(colour, o) {
    var f = new ActionDescriptor(), g = new ActionDescriptor(), cs = new ActionList(), as = new ActionList(), n = colour.length - 1, i;
    if (!(colour instanceof Array)) { f.putObject(C("Clr "), C("RGBC"), rgbc(colour)); return {type: S("solidColorLayer"), look: f}; }
    if (n < 1) throw new Error("a gradient needs two colours or more");
    for (i = 0; i <= n; i++) {
      var m = /^\s*(#?[0-9a-f]{3,6})([0-9a-f]{2})?(?:\s+([\d.]+)%)?\s*$/i.exec(colour[i]), s = new ActionDescriptor(), a = new ActionDescriptor();
      if (!m) throw new Error("not a gradient colour: " + colour[i] + " (write #rrggbb or #rrggbbaa, then maybe a place such as 40%)");
      var at = Math.round((m[3] ? m[3] / 100 : i / n) * 4096);
      s.putObject(C("Clr "), C("RGBC"), rgbc(m[1])); s.putEnumerated(C("Type"), C("Clry"), C("UsrS")); s.putInteger(C("Lctn"), at); s.putInteger(C("Mdpn"), 50); cs.putObject(C("Clrt"), s);
      a.putUnitDouble(C("Opct"), PC, m[2] ? parseInt(m[2], 16) / 2.55 : 100); a.putInteger(C("Lctn"), at); a.putInteger(C("Mdpn"), 50); as.putObject(C("TrnS"), a);
    }
    g.putString(C("Nm  "), "Custom"); g.putEnumerated(C("GrdF"), C("GrdF"), C("CstS")); g.putDouble(C("Intr"), 4096); g.putList(C("Clrs"), cs); g.putList(C("Trns"), as);
    f.putBoolean(C("Dthr"), true); f.putUnitDouble(C("Angl"), C("#Ang"), (o && o.angle) || 0);
    f.putEnumerated(C("Type"), C("GrdT"), C(o && o.radial ? "Rdl " : "Lnr ")); f.putObject(C("Grad"), C("Grdn"), g);
    return {type: S("gradientLayer"), look: f};
  }
  /* One layer from one outline or a list of them. Inside one string, a second outline cuts a hole. o also takes at [x, y], scale (or [across, down]),
     and pen: draw the outline as a line that many px wide with round ends, empty inside; open where it has no Z. dash [4, 3]: strokes and gaps, in widths of the pen. */
  function shape(name, data, colour, o) {
    var list = new ActionList(), parts = data instanceof Array ? data : [data], pen = o && o.pen, all = new ActionList(), s; now = name;
    function P(v) { var a = new ActionDescriptor(); a.putUnitDouble(C("Hrzn"), PX, v[0]); a.putUnitDouble(C("Vrtc"), PX, v[1]); return a; }
    for (var i = 0; i < parts.length; i++) {
      var subs = subpaths(name, parts[i], o), lone = parts.length + subs.length < 3;
      for (s = 0; pen && !lone && s < subs.length; s++) if (!subs[s].shut) subs[s] = back(subs[s]);
      for (s = 0; s < subs.length; s++) {
        var c = new ActionDescriptor(), holder = new ActionList(), sub = new ActionDescriptor(), pts = new ActionList();
        c.putEnumerated(S("shapeOperation"), S("shapeOperation"), S(s ? "xor" : "add")); sub.putBoolean(C("Clsp"), !pen || !lone || !!subs[s].shut);
        for (var j = 0; j < subs[s].length; j++) {
          var p = new ActionDescriptor(), q = subs[s][j];
          p.putObject(C("Anch"), C("Pnt "), P(q.a));
          if (q.i || q.o) { p.putObject(C("Bwd "), C("Pnt "), P(q.i || q.a)); p.putObject(C("Fwd "), C("Pnt "), P(q.o || q.a)); p.putBoolean(C("Smoo"), false); }
          pts.putObject(C("Pthp"), p);
        }
        sub.putList(C("Pts "), pts); (pen ? all : holder).putObject(C("Sbpl"), sub); c.putList(C("SbpL"), pen ? all : holder); if (!pen || (i === parts.length - 1 && s === subs.length - 1)) list.putObject(C("PaCm"), c);
      }
    }  // lines all lie in one part: as parts of their own Photoshop would join them, and draw only the outer edge
    var ref = new ActionReference(), d = new ActionDescriptor(), l = new ActionDescriptor(), f = fill(colour, o), pc = new ActionDescriptor(), st = new ActionDescriptor();
    ref.putClass(S("contentLayer")); d.putReference(C("null"), ref);
    l.putString(C("Nm  "), name); l.putObject(C("Type"), f.type, f.look);
    pc.putList(S("pathComponents"), list); l.putObject(C("Shp "), S("pathClass"), pc);
    st.putInteger(S("strokeStyleVersion"), 2); st.putBoolean(S("strokeEnabled"), !!pen); st.putBoolean(S("fillEnabled"), !pen);
    if (pen) line(st, pen, colour, o.dash);
    l.putObject(S("strokeStyle"), S("strokeStyle"), st);  // or the user's last stroke setting comes along
    d.putObject(C("Usng"), S("contentLayer"), l); executeAction(C("Mk  "), d, NO);
    return settle(doc.activeLayer, name, o);
  }
  function line(st, pen, colour, dash) {
    var c = new ActionDescriptor(), gaps = new ActionList(), i;
    st.putUnitDouble(S("strokeStyleLineWidth"), PX, pen); st.putUnitDouble(S("strokeStyleLineDashOffset"), S("pointsUnit"), 0); st.putDouble(S("strokeStyleMiterLimit"), 100);
    st.putEnumerated(S("strokeStyleLineCapType"), S("strokeStyleLineCapType"), S("strokeStyleRoundCap")); st.putEnumerated(S("strokeStyleLineJoinType"), S("strokeStyleLineJoinType"), S("strokeStyleRoundJoin"));
    st.putEnumerated(S("strokeStyleLineAlignment"), S("strokeStyleLineAlignment"), S("strokeStyleAlignCenter")); st.putBoolean(S("strokeStyleScaleLock"), false); st.putBoolean(S("strokeStyleStrokeAdjust"), false);
    for (i = 0; dash && i < dash.length; i++) gaps.putUnitDouble(S("noneUnit"), dash[i]);
    st.putList(S("strokeStyleLineDashSet"), gaps); st.putEnumerated(S("strokeStyleBlendMode"), C("BlnM"), C("Nrml")); st.putUnitDouble(S("strokeStyleOpacity"), PC, 100);
    c.putObject(C("Clr "), C("RGBC"), rgbc(colour)); st.putObject(S("strokeStyleContent"), S("solidColorLayer"), c); st.putDouble(S("strokeStyleResolution"), 72);
  }
  function rect(name, x, y, w, h, colour, o) { return shape(name, R(x, y, w, h, o && o.r), colour, o); }
  function oval(name, x, y, w, h, colour, o) { return shape(name, O(x, y, w, h), colour, o); }

  function back(p) {  // an open line to its end and back: beside other lines Photoshop would close it with a straight one
    for (var q = p.slice(0), n = p.length, i = n - 2; i > 0; i--) q.push({a: p[i].a, i: p[i].o, o: p[i].i});
    q[0] = {a: p[0].a, i: p[0].o, o: p[0].o}; if (n > 1) q[n - 1] = {a: p[n - 1].a, i: p[n - 1].i, o: p[n - 1].i};
    return q;
  }

  // ---- type
  function fontOf(name) {
    var f = fontOf.seen || (fontOf.seen = {}), i;
    if (f[name]) return f[name];
    try { return f[name] = app.fonts.getByName(name); } catch (e) {}
    throw new Error("font not installed: " + name);  // Photoshop would silently draw another
  }
  /* x, y: top left of the letters themselves (top right with align "right", top middle with "center").
     str: one string, or parts with their own looks: ["Sold out by ", ["11", {color: "#ff0"}]].
     o: font (PostScript name), size, or fit (letters exactly this wide), tall (140: letters drawn out to 140 per cent of their height, so that two
        lines fill a page), color, tracking (1/1000 em), leading (px), align, caps,
        box [w, h] (wraps, y is still the top of the letters), arc -100..100, taper -100..100 (lettering on a road), and settle's;
        base: true makes y the line the letters stand on, so that a logo and small print of different sizes sit level.
        onto: [[x, y], [x, y], [x, y], [x, y]] paints the words on a road, a wall or a van seen at an angle: where the corners of the words go
        in the picture, from the top left clockwise. Text stays live, x and y are not used.
     Returns {x, y, w, h, right, bottom, base, size, layer} to place the next line from. */
  /* The same words at the size that fits: letters grow or shrink by k, the line spacing stays as it was asked for. */
  function fitted(parts, o, size, k) {
    var q = [], n = {}, own, i, j;
    for (i = 0; i < parts.length; i++) {
      if (!(parts[i] instanceof Array) || !parts[i][1]) { q.push(parts[i]); continue; }
      own = {};
      for (j in parts[i][1]) own[j] = parts[i][1][j];
      if (own.size) own.size *= k;
      q.push([parts[i][0], own]);
    }
    for (j in o) n[j] = o[j];
    n.fit = null; n.size = size * k;
    return [q, n];
  }
  function text(name, str, x, y, o) {
    o = o || {};
    now = name;
    if (!o.font) throw new Error("\"" + name + "\": give a font by its PostScript name");
    var parts = str instanceof Array ? str : [str], all = "", asked = [], ranges = new ActionList(), size = o.size || 100, t = new ActionDescriptor(), at = new ActionDescriptor(), spaced = false, i;
    for (i = 0; i < parts.length; i++) {
      var own = parts[i] instanceof Array ? parts[i][1] : {}, s = String(parts[i] instanceof Array ? parts[i][0] : parts[i]).replace(/\r?\n/g, "\r"), from = all.length;
      var get = function (k, d) { return own[k] != null ? own[k] : (o[k] != null ? o[k] : d); };
      all += s;
      var f = fontOf(get("font")), g = new ActionDescriptor(), st = new ActionDescriptor(), sz = own.size || size;
      st.putString(S("fontPostScriptName"), f.postScriptName); st.putString(C("FntN"), f.family); st.putString(C("FntS"), f.style);
      st.putUnitDouble(C("Sz  "), PX, sz); st.putInteger(C("Trck"), get("tracking", 0)); st.putObject(C("Clr "), C("RGBC"), rgbc(get("color", "#000")));
      st.putBoolean(S("autoLeading"), !get("leading")); if (get("tall")) st.putDouble(C("VrtS"), get("tall"));
      if (get("leading")) { spaced = true; st.putUnitDouble(C("Ldng"), PX, get("leading")); }
      if (get("caps")) st.putEnumerated(S("fontCaps"), S("fontCaps"), S("allCaps"));
      g.putInteger(C("From"), from); g.putInteger(C("T   "), all.length); g.putObject(C("TxtS"), C("TxtS"), st); ranges.putObject(C("Txtt"), g);
      asked.push({from: from, to: all.length, ps: f.postScriptName, family: f.family});
    }
    var ref = new ActionReference(), d = new ActionDescriptor(), pl = new ActionList(), pr = new ActionDescriptor(), pst = new ActionDescriptor();
    at.putUnitDouble(C("Hrzn"), PC, x / doc.width.as("px") * 100); at.putUnitDouble(C("Vrtc"), PC, (y + size) / doc.height.as("px") * 100);
    t.putString(C("Nm  "), name); t.putString(C("Txt "), all); t.putObject(C("TxtC"), C("Pnt "), at); t.putEnumerated(C("AntA"), C("Annt"), C("AnSm"));
    if (o.box) {
      var sl = new ActionList(), sh = new ActionDescriptor(), b4 = new ActionDescriptor();
      b4.putDouble(C("Top "), 0); b4.putDouble(C("Left"), 0); b4.putDouble(C("Btom"), o.box[1]); b4.putDouble(C("Rght"), o.box[0]);
      sh.putEnumerated(C("TEXT"), C("TEXT"), S("box")); sh.putObject(S("bounds"), C("Rctn"), b4); sl.putObject(S("textShape"), sh); t.putList(S("textShape"), sl);
    }
    t.putList(C("Txtt"), ranges);
    pst.putEnumerated(C("Algn"), C("Alg "), C({right: "Rght", center: "Cntr"}[o.align] || "Left"));
    pr.putInteger(C("From"), 0); pr.putInteger(C("T   "), all.length); pr.putObject(S("paragraphStyle"), S("paragraphStyle"), pst); pl.putObject(S("paragraphStyleRange"), pr); t.putList(S("paragraphStyleRange"), pl);
    ref.putClass(C("TxLr")); d.putReference(C("null"), ref); d.putObject(C("Usng"), C("TxLr"), t); executeAction(C("Mk  "), d, NO);

    var l = doc.activeLayer, ti = l.textItem, b;
    if (o.fit && spaced && !o.arc && !o.arch) {  // scaling the layer would scale the line spacing with it: three lines ended up on top of each other
      var q = fitted(parts, o, size, o.fit / box(l).w);
      l.remove();
      return text(name, q[0], x, y, q[1]);
    }
    lacking(runsOf(l), all, asked, strange);
    if (o.fit) {
      var k = o.fit / box(l).w; size *= k;
      if (parts.length > 1 || o.leading) l.resize(k * 100, k * 100, AnchorPosition.TOPLEFT); else ti.size = px(size);
    }
    if (o.onto) { lay(l, o.onto); l = settle(l, name, o); b = box(l); b.size = size; b.base = b.bottom; return b; }
    if (o.arc || o.taper) { ti.warpStyle = WarpStyle.ARC; ti.warpBend = o.arc || 0; ti.warpVerticalDistortion = o.taper || 0; }
    if (o.arch) {  // beyond 35 this warp folds the middle letters over: a designer's RACKETT read RACKFTT
      ti.warpStyle = WarpStyle.SHELLLOWER; ti.warpDirection = Direction.HORIZONTAL; ti.warpBend = -Math.min(o.arch, 35); ti.warpHorizontalDistortion = 0; ti.warpVerticalDistortion = 0;
      l.resize((o.fit || box(l).w) / box(l).w * 100, (o.high || box(l).h * (o.fit || box(l).w) / box(l).w) / box(l).h * 100, AnchorPosition.TOPLEFT);
    }
    if (o.arc && o.fit) l.resize(o.fit / box(l).w * 100, o.fit / box(l).w * 100, AnchorPosition.TOPLEFT);
    var foot = o.box ? null : ti.position[1].as("px"), top_ = box(l).y;  // before it is turned or blurred
    l = settle(l, name, o); b = box(l);
    shift(l, x - (o.align === "right" ? b.right : (o.align === "center" ? b.x + b.w / 2 : b.x)), y - (o.base && foot != null ? b.y + foot - top_ : b.y));
    b = box(l); b.size = size; b.base = foot == null ? b.bottom : b.y + foot - top_;
    return b;
  }
  function warp(across, down) {  // the active text layer; one step instead of four through its properties
    var d = target(new ActionDescriptor(), "TxLr"), t = new ActionDescriptor(), w = new ActionDescriptor();
    w.putEnumerated(S("warpStyle"), S("warpStyle"), S("warpArc")); w.putDouble(S("warpValue"), 0); w.putDouble(S("warpPerspective"), across); w.putDouble(S("warpPerspectiveOther"), down);
    w.putEnumerated(S("warpRotate"), C("Ornt"), C("Hrzn")); t.putObject(S("warp"), S("warp"), w); d.putObject(C("T   "), C("TxLr"), t); executeAction(C("setd"), d, NO);
  }
  /* One warp for the perspective (down the road or along the wall, whichever is stronger), then scale, skew and turn to meet the corners. */
  function lay(l, q) {
    var a = box(l), cx = a.x + a.w / 2, my = a.y + a.h / 2, V = 40, ex, ey, at, to, b, k, i, d, o, p;
    function sub(m, n) { return [m[0] - n[0], m[1] - n[1]]; }
    function mid(m, n) { return [(m[0] + n[0]) / 2, (m[1] + n[1]) / 2]; }
    function mean(m, mw, n, nw) { return [(m[0] / mw + n[0] / nw) / 2, (m[1] / mw + n[1] / nw) / 2]; }
    var r = sub(q[1], q[2]), f = sub(q[3], q[2]), s = [q[0][0] - q[1][0] + q[2][0] - q[3][0], q[0][1] - q[1][1] + q[2][1] - q[3][1]], den = r[0] * f[1] - f[0] * r[1];
    var g = (s[0] * f[1] - f[0] * s[1]) / den, h = (r[0] * s[1] - s[0] * r[1]) / den;  // how fast the surface runs away, to the right and downwards
    to = mid(mid(q[0], q[1]), mid(q[2], q[3]));
    if (Math.abs(h) >= Math.abs(g)) {
      warp(0, V); var low = box(l).w / a.w - 1; warp(0, -V); var high = box(l).w / a.w - 1;  // how much each edge grows
      k = 1 / (1 + h); i = Math.abs(low + k * high) < .002 ? 0 : (k - 1) / (low + k * high); warp(0, Math.max(-100, Math.min(100, V * i)));
      ex = mean(sub(q[1], q[0]), a.w * (1 - high * i), sub(q[2], q[3]), a.w * (1 + low * i));
      ey = sub(mid(q[2], q[3]), mid(q[0], q[1])); ey = [ey[0] / a.h, ey[1] / a.h]; at = [cx, my];
    } else {
      k = 1 / (1 + g); i = (k - 1) / (k + 1); warp(100 * i, 0); b = box(l);
      k = b.h / a.h; var yc = (b.y - a.y * k) / (1 - k), kr = i > 0 ? k : 2 - k, kl = 2 - kr, yr = yc + (my - yc) * kr, yl = yc + (my - yc) * kl;  // the edge that grew, the one that shrank
      if (Math.abs(k - 1) < .002) { kr = kl = 1; yr = yl = my; }  // one letter on a nearly straight wall: nothing grew that could be measured
      ey = mean(sub(q[3], q[0]), a.h * kl, sub(q[2], q[1]), a.h * kr);
      ex = sub(mid(q[1], q[2]), mid(q[0], q[3])); ex = [(ex[0] - ey[0] * (yr - yl)) / a.w, (ex[1] - ey[1] * (yr - yl)) / a.w]; at = [cx, (yl + yr) / 2];
    }
    b = box(l); var c = [b.x + b.w / 2, b.y + b.h / 2], t = Math.atan2(ex[1], ex[0]), cs = Math.cos(t), sn = Math.sin(t), high_ = cs * ey[1] - sn * ey[0], lean = cs * ey[0] + sn * ey[1];
    d = target(new ActionDescriptor(), "Lyr "); o = new ActionDescriptor(); p = new ActionDescriptor();
    d.putEnumerated(C("FTcs"), C("QCSt"), S("QCSIndependent")); o.putUnitDouble(C("Hrzn"), PX, c[0]); o.putUnitDouble(C("Vrtc"), PX, c[1]); d.putObject(C("Pstn"), C("Pnt "), o);
    d.putUnitDouble(C("Wdth"), PC, Math.sqrt(ex[0] * ex[0] + ex[1] * ex[1]) * 100); d.putUnitDouble(C("Hght"), PC, high_ * 100);
    p.putUnitDouble(C("Hrzn"), C("#Ang"), Math.atan2(lean, high_) * 180 / Math.PI); p.putUnitDouble(C("Vrtc"), C("#Ang"), 0); d.putObject(C("Skew"), C("Pnt "), p);
    at = sub(at, c); r = new ActionDescriptor(); r.putUnitDouble(C("Hrzn"), PX, to[0] - (ex[0] * at[0] + ey[0] * at[1] + c[0])); r.putUnitDouble(C("Vrtc"), PX, to[1] - (ex[1] * at[0] + ey[1] * at[1] + c[1])); d.putObject(C("Ofst"), C("Ofst"), r);
    d.putUnitDouble(C("Angl"), C("#Ang"), t * 180 / Math.PI); executeAction(C("Trnf"), d, NO);
  }
  /* Lines that all fill the same width, like painted signs: one text layer each. Returns the last line's box. */
  function stack(name, lines, x, y, width, gap, o) {
    var b, k, q = {};
    for (k in o) q[k] = o[k];
    q.fit = width;
    for (var i = 0; i < lines.length; i++) b = text(name + "-" + (i + 1) + " | " + lines[i], lines[i], x, i ? (/[^\u0000-\u024f\u2000-\u20cf]/.test(lines[i - 1]) || (!q.caps && /[gjpqy]/.test(lines[i - 1])) ? b.bottom : b.base) + gap : y, q);  // the tail of a comma is no reason for a wider gap
    return b;
  }

  function effects(o) {  // on the active layer
    var e = new ActionDescriptor(), set = new ActionDescriptor(), ref = new ActionReference();
    function on(d) { d.putBoolean(C("enab"), true); d.putBoolean(S("present"), true); d.putBoolean(S("showInDialog"), true); d.putEnumerated(C("Md  "), C("BlnM"), C("Nrml")); d.putUnitDouble(C("Opct"), PC, 100); return d; }
    e.putUnitDouble(C("Scl "), PC, 100);
    if (o.shade) {
      var dx = o.shade[0], dy = o.shade[1], dist = Math.sqrt(dx * dx + dy * dy), n = Math.max(1, Math.min(10, Math.ceil(dist / 2))), list = new ActionList();
      for (var i = 1; i <= n; i++) {  // several close copies make one solid block shade
        var d = on(new ActionDescriptor());
        d.putObject(C("Clr "), C("RGBC"), rgbc(o.shade[2])); d.putBoolean(C("uglg"), false);
        d.putUnitDouble(C("lagl"), C("#Ang"), Math.atan2(dy, -dx) * 180 / Math.PI); d.putUnitDouble(C("Dstn"), PX, dist * i / n);
        d.putUnitDouble(C("Ckmt"), PX, 0); d.putUnitDouble(C("blur"), PX, 0); d.putUnitDouble(C("Nose"), PC, 0); d.putBoolean(C("AntA"), true); d.putBoolean(S("layerConceals"), true);
        list.putObject(C("DrSh"), d);
      }
      e.putList(S("dropShadowMulti"), list);
    }
    if (o.lift) {
      var v = o.lift, s = on(new ActionDescriptor());
      s.putEnumerated(C("Md  "), C("BlnM"), C("Mltp")); s.putObject(C("Clr "), C("RGBC"), rgbc(v[3] || "#000000")); s.putUnitDouble(C("Opct"), PC, (v[4] || .35) * 100); s.putBoolean(C("uglg"), false);
      s.putUnitDouble(C("lagl"), C("#Ang"), Math.atan2(v[1], -v[0]) * 180 / Math.PI); s.putUnitDouble(C("Dstn"), PX, Math.sqrt(v[0] * v[0] + v[1] * v[1]));
      s.putUnitDouble(C("Ckmt"), PX, 0); s.putUnitDouble(C("blur"), PX, v[2]); s.putUnitDouble(C("Nose"), PC, 0); s.putBoolean(C("AntA"), false); s.putBoolean(S("layerConceals"), true);
      e.putObject(C("DrSh"), C("DrSh"), s);
    }
    if (o.stroke || o.outline) {
      var f = on(new ActionDescriptor()), line = o.stroke || o.outline;
      f.putEnumerated(C("Styl"), C("FStl"), C("OutF")); f.putEnumerated(C("PntT"), C("FrFl"), C("SClr"));
      f.putUnitDouble(C("Sz  "), PX, line[0]); f.putObject(C("Clr "), C("RGBC"), rgbc(line[1])); e.putObject(C("FrFX"), C("FrFX"), f);
    }
    ref.putProperty(C("Prpr"), C("Lefx")); ref.putEnumerated(C("Lyr "), C("Ordn"), C("Trgt"));
    set.putReference(C("null"), ref); set.putObject(C("T   "), C("Lefx"), e); executeAction(C("setd"), set, NO);
  }

  // ---- icons, hand marks, facts
  function drawing(kind, key) {
    if (!drawings) { var f = new File(home + "icons.json"); f.encoding = "UTF-8"; if (!f.open("r")) throw new Error("icons.json is missing beside photoshop_kit.jsx"); drawings = eval("(" + f.read() + ")"); f.close(); }
    if (!drawings[kind][key]) throw new Error("no " + (kind === "icons" ? "icon" : "mark") + " called \"" + key + "\". icons.py, beside this kit, names what there is: py icons.py \"12 hours, free delivery\"");
    return drawings[kind][key];
  }
  function withs(o, more) { var q = {}, k; for (k in o) q[k] = o[k]; for (k in more) q[k] = more[k]; return q; }
  /* A line icon, size px high, by its name in icons.json. o.color; o.pen: the width of its line, as thin as the stems of the type beside it (default a fourteenth of its size). */
  function icon(name, key, x, y, size, o) {
    var d = drawing("icons", key).d, k = size / 20;  // drawn on a field of 24 with 2 free on each side
    return box(shape(name, d, (o && o.color) || "#000000", withs(o, {at: [x - 2 * k, y - 2 * k], scale: k, pen: (o && o.pen) || size / 14})));
  }
  /* A mark by hand (circle, underline, strike, arrow, tick ...) or a paper shape (tag, ticket, seal, torn, bubble), filled with o.color.
     mark("mark | round the price", "circle", 80, 700, 300) keeps its proportions; give h too and it is stretched.
     mark("mark | price", "circle", price) goes round, under or through what text() returned. */
  function mark(name, key, x, y, w, h, o) {
    var m = drawing("marks", key), z = m.size, b = x;
    if (typeof h === "object") { o = h; h = null; }
    if (typeof x === "object") {
      o = y;
      if (/^underline/.test(key)) { w = b.w * 1.04; h = Math.min(w * z[1] / z[0], b.h * .3); x = b.x - b.w * .02; y = b.bottom + b.h * .1; }
      else if (key === "strike") { w = b.w * 1.12; h = b.h * .34; x = b.x - b.w * .06; y = b.y + b.h * .33; }
      else { w = b.w + b.h * 1.1; h = b.h * 2.1; x = b.x - b.h * .55; y = b.y - b.h * .52; }
    }
    if (!h) h = w * z[1] / z[0];
    return box(shape(name, m.d, (o && o.color) || "#000000", withs(o, {at: [x, y], scale: [w / z[0], h / z[1]]})));
  }
  /* Two to five facts of the brief in one row, or with o.down in one column: [["battery-full", "12 h", "of music"], ["", "4.8 kg", "with the bag"]].
     Each an icon (or ""), the fact, and what it is about. o: font (the fact), light (the words under it), size, small, color, accent (icons), icon (their size),
     pen, rule (colour of hairlines between them). Too wide: all of them get smaller together. Returns {x, y, w, h, right, bottom}. */
  function facts(name, list, x, y, w, o) {
    var n = list.length, size = o.size || 48, small = o.small || Math.max(26, Math.round(size * .56)), ic = o.icon || Math.round(size * (o.down ? 1.3 : 1.1)), gap = o.gap || size * (o.down ? .55 : .8), any = false, i, was = here.length, wide = 0, bottom = y, right = x, tall = 0;
    if (n > 5) throw new Error(name + ": " + n + " facts. Nobody reads more than five; keep the ones that decide");
    for (i = 0; i < n; i++) any = any || !!list[i][0];
    var cw = o.down ? w : w / n, room = o.down ? w - (any ? ic + gap : 0) : cw - (n > 1 ? gap : 0);
    var g = group(name, function () {
      for (i = 0; i < n; i++) {
        var f = list[i], tx = o.down ? x + (any ? ic + gap : 0) : x + i * cw, ty = o.down ? bottom : y + (any ? ic + size * .5 : 0), high = size * .72 + (f[2] ? size * .3 + small * .72 : 0), a, b;
        if (o.down) { high = Math.max(high, any ? ic : 0); ty += (high - size * .72 - (f[2] ? size * .3 + small * .72 : 0)) / 2; }
        if (f[0]) icon("icon | " + f[0], f[0], o.down ? x : tx, o.down ? bottom + (high - ic) / 2 : y, ic, {color: o.accent || o.color, pen: o.pen});
        a = text("body | " + f[1], f[1], tx, ty, {font: o.font, size: size, color: o.color, tracking: o.tracking || 0});
        b = f[2] ? text("body | " + f[1] + ", " + f[2], f[2], tx, ty + size * 1.02, {font: o.light || o.font, size: small, color: o.color, leading: o.leading}) : a;
        wide = Math.max(wide, a.w, b.w); right = Math.max(right, a.right, b.right); tall = Math.max(tall, b.bottom);
        if (o.down) {
          bottom = Math.max(bottom + high, b.bottom);
          if (i < n - 1) { if (o.rule) rect("rule", x, Math.round(bottom + gap * .6), w, 2, o.rule); bottom += gap * 1.2; }
        }
      }
      if (!o.down) { bottom = tall; for (i = 1; o.rule && i < n; i++) rect("rule", Math.round(x + i * cw - gap * .5), y, 2, bottom - y, o.rule); }
    });
    if (wide > room + 1) {
      var ids = idsOf(here.slice(was)); here.length = was; pick(ids); executeAction(C("Dlt "), target(new ActionDescriptor(), "Lyr "), NO); top();
      var k = room / wide * .99;
      if (size * k < 24) throw new Error(name + ": the words are too long for " + n + " facts in " + w + " px. Shorten them, drop one, or stand them in a column (down: true)");
      return facts(name, list, x, y, w, withs(o, {size: size * k, small: Math.max(24, small * k), icon: ic * k, gap: gap * k}));
    }
    return {x: x, y: y, w: right - x, h: bottom - y, right: right, bottom: bottom, kids: g.kids, name: name};
  }
  /* A thin line from the exact spot of a thing to a short label: callout("callout | sole", [610, 840], [820, 700], ["Cork", "grows back in 9 years"], {font: FACE, color: INK}).
     The words stand beside the line's end, on the side it points to. o: font, light, size, color, pen, dot (its radius; 0: none). */
  function callout(name, from, to, words, o) {
    var pen = o.pen || 2.5, dot = o.dot == null ? pen * 2.4 : o.dot, size = o.size || 32, two = words instanceof Array, small = o.small || Math.max(26, size * .75), dx = to[0] - from[0], dy = to[1] - from[1], end;
    var upright = Math.abs(dx) < Math.abs(dy) * .25, align = upright ? "center" : (dx < 0 ? "right" : "left"), high = size * .72 + (two ? size * .3 + small * .72 : 0);
    var x = to[0] + (upright ? 0 : (dx < 0 ? -size * .4 : size * .4)), y = upright ? (dy < 0 ? to[1] - high - size * .4 : to[1] + size * .4) : to[1] - high / 2;
    group(name, function () {
      shape("line", "M" + from.join(" ") + "L" + to.join(" "), o.color, {pen: pen});
      if (dot) oval("dot", from[0] - dot, from[1] - dot, dot * 2, dot * 2, o.color);
      end = text("body | " + (two ? words[0] : words), two ? words[0] : words, x, y, {font: o.font, size: size, color: o.color, align: align});
      if (two) end = text("body | " + words[1], words[1], x, y + size * 1.02, {font: o.light || o.font, size: small, color: o.color, align: align, leading: o.leading});
    });
    return end;
  }

  // ---- pictures, groups, copies
  /* A picture as an embedded smart object, w px wide with its top left at x, y. Give h too and it is cropped to fill the box.
     o.show [x, y, w, h]: only this part of the ad shows it, the rest is masked: for strips, or a crop that isn't the middle.
     A path like "../assets/tin.png" counts from the design's folder. */
  function image(name, file, x, y, w, h, o) {
    var f = new File(file), d = new ActionDescriptor(), l, b, k; now = name;
    if (!f.exists) throw new Error("image not found: " + f.fsName);
    d.putPath(C("null"), f); d.putEnumerated(C("FTcs"), C("QCSt"), C("Qcsa")); executeAction(C("Plc "), d, NO);
    l = doc.activeLayer; b = o && o.whole ? sheet(l) : box(l); k = h ? Math.max(w / b.w, h / b.h) : w / b.w;
    l.resize(k * 100, k * 100, AnchorPosition.TOPLEFT); b = o && o.whole ? sheet(l) : box(l);
    shift(l, h ? x - (b.w - w) / 2 - b.x : x - b.x, h ? y - (b.h - h) / 2 - b.y : y - b.y);
    var s = (o && o.show) || (h && [x, y, w, h]);
    if (s) {
      doc.selection.select([[s[0], s[1]], [s[0] + s[2], s[1]], [s[0] + s[2], s[1] + s[3]], [s[0], s[1] + s[3]]]);
      var m = new ActionDescriptor(), at = new ActionReference();
      m.putClass(C("Nw  "), C("Chnl")); at.putEnumerated(C("Chnl"), C("Chnl"), C("Msk ")); m.putReference(C("At  "), at); m.putEnumerated(C("Usng"), C("UsrM"), C("RvlS")); executeAction(C("Mk  "), m, NO);
    }
    l = settle(l, name, o);
    if (o && o.ink) grade(o.ink, "#ffffff", {clip: true, name: "ink"});
    return l;
  }
  /* A cut-out (PNG with transparency, from check.py photo --cut) as a piece of paper cut with scissors, for collages: a rim of paper, edge px wide,
     that follows it in short straight snips, and a soft shadow. o.paper: its colour; o.edge (default 9); o.lift; o.rotate turns both. */
  function snip(name, file, x, y, w, o) {
    o = o || {};
    var turn = o.rotate, k, q = {}, l, p, r, d, i;
    for (k in o) if (k !== "rotate" && k !== "lift") q[k] = o[k];
    l = image(name, file, x, y, w, null, q); here.pop(); doc.activeLayer = l;
    d = new ActionDescriptor(); r = new ActionReference(); r.putProperty(C("Chnl"), C("fsel")); d.putReference(C("null"), r);
    r = new ActionReference(); r.putEnumerated(C("Chnl"), C("Chnl"), C("Trsp")); r.putIdentifier(C("Lyr "), l.id); d.putReference(C("T   "), r); executeAction(C("setd"), d, NO);
    doc.selection.expand(px(o.edge || 9));
    d = new ActionDescriptor(); r = new ActionReference(); r.putClass(C("Path")); d.putReference(C("null"), r); r = new ActionReference(); r.putProperty(C("csel"), C("fsel")); d.putReference(C("From"), r);
    d.putUnitDouble(C("Tlrn"), PX, 3.2); executeAction(C("Mk  "), d, NO);  // coarse on purpose: scissors don't follow every hair. selection.makeWorkPath() fails inside one undo step
    var u = new ActionDescriptor(), f = fill(o.paper || "#f6f3ec"); d = new ActionDescriptor(); r = new ActionReference(); r.putClass(S("contentLayer")); d.putReference(C("null"), r);
    u.putObject(C("Type"), f.type, f.look); d.putObject(C("Usng"), S("contentLayer"), u); executeAction(C("Mk  "), d, NO);
    p = doc.activeLayer; p.name = name + ", paper edge";
    for (i = doc.pathItems.length - 1; i >= 0; i--) if (doc.pathItems[i].kind === PathKind.WORKPATH) doc.pathItems[i].remove();
    effects({lift: o.lift || [5, 9, 14, "#0b1020", .4]});
    p.move(l, ElementPlacement.PLACEAFTER); here.push(p.id, l.id);
    if (turn) {  // both about the middle of the paper
      var c = box(p); pick([p.id, l.id]); d = target(new ActionDescriptor(), "Lyr "); r = new ActionDescriptor();
      d.putEnumerated(C("FTcs"), C("QCSt"), S("QCSIndependent")); r.putUnitDouble(C("Hrzn"), PX, c.x + c.w / 2); r.putUnitDouble(C("Vrtc"), PX, c.y + c.h / 2); d.putObject(C("Pstn"), C("Pnt "), r);
      d.putUnitDouble(C("Angl"), C("#Ang"), turn); executeAction(C("Trnf"), d, NO);
    }
    top(); return p;
  }
  function idsOf(list) { var a = [], i; for (i = 0; i < list.length; i++) if (typeof list[i] === "number") a.push(list[i]); else a = a.concat(idsOf(list[i].kids)); return a; }
  function group(name, fn) {
    var up = here, g = {name: name, kids: []}; here = g.kids;
    try { fn(); } finally { here = up; }
    if (g.kids.length) here.push(g);
    return g;
  }
  function makeGroups(list) {
    for (var i = 0; i < list.length; i++) if (typeof list[i] !== "number") {
      makeGroups(list[i].kids); pick(list[i].kids);
      var r = new ActionReference(), f = new ActionReference(), d = new ActionDescriptor(), u = new ActionDescriptor();
      r.putClass(S("layerSection")); d.putReference(C("null"), r); f.putEnumerated(C("Lyr "), C("Ordn"), C("Trgt")); d.putReference(C("From"), f);
      u.putString(C("Nm  "), list[i].name); d.putObject(C("Usng"), S("layerSection"), u); executeAction(C("Mk  "), d, NO);
      list[i] = doc.activeLayer.id;
    }
  }
  function layerOf(v, what) {  // text() returns a box with its layer, the others the layer itself
    if (v && v.kids) throw new Error(what + "(\"" + v.name + "\"): a group is only made at the end; wrap it first: smart(group(...))");
    if (!v || (!v.layer && !v.id)) throw new Error(what + "() needs what text(), shape(), image(), smart() or copy() returned");
    return v.layer || v;
  }
  /* A group (or layer) as one smart object. Its copies all change together when it is edited. */
  function smart(g) {
    if (!g || !g.kids) g = layerOf(g, "smart");
    var name = g.name, ids = g.kids ? idsOf(g.kids) : [g.id], said = wordsOf(ids);  // the layer itself is gone after this
    for (var i = here.length - 1; i >= 0; i--) if (here[i] === g || here[i] === g.id) here.splice(i, 1);
    pick(ids); executeAction(S("newPlacedLayer"), undefined, NO);
    held[contentsOf(doc.activeLayer).id] = said;
    var l = settle(doc.activeLayer, name); top();
    return l;
  }
  function top() { doc.activeLayer = doc.layers[0]; }  // new layers land above the active one, so the last one drawn must be active
  /* A copy on top of everything drawn so far, its top left at x, y, k times the size. */
  function copy(l, name, x, y, k, o) {
    var c = layerOf(l, "copy").duplicate(doc, ElementPlacement.PLACEATBEGINNING), b; doc.activeLayer = c;
    if (k && k !== 1) c.resize(k * 100, k * 100, AnchorPosition.TOPLEFT);
    b = box(c); shift(c, x - b.x, y - b.y);
    return settle(c, name, o);
  }
  /* Print on a card, page or sign that stands at an angle: draw it straight, with its top left corner at x, y; everything
     fn draws is then turned about that corner. Degrees clockwise. Text stays live. */
  function turned(x, y, degrees, fn) {
    var from = here.length, d = target(new ActionDescriptor(), "Lyr "), p = new ActionDescriptor();
    fn(); pick(idsOf(here.slice(from)));
    d.putEnumerated(C("FTcs"), C("QCSt"), S("QCSIndependent")); p.putUnitDouble(C("Hrzn"), PX, x); p.putUnitDouble(C("Vrtc"), PX, y);
    d.putObject(C("Pstn"), C("Pnt "), p); d.putUnitDouble(C("Angl"), C("#Ang"), degrees); executeAction(C("Trnf"), d, NO); top();
  }
  /* A see-through layer made by scene.py (shadow, crumbs, light): lies where places.jsx beside the picture says. */
  function put(name, file, o) {
    var f = new File(file), list = new File(f.parent + "/places.jsx"), n = decodeURI(f.name), at; now = name;
    if (!list.exists) throw new Error("no places.jsx beside " + f.fsName + ": only layers made by scene.py know their place, use image()");
    $.evalFile(list); at = AT[n];
    if (!at) throw new Error("places.jsx has no place for " + n + ": run its scene script again");
    return image(name, file, at[0], at[1], at[2], null, o);
  }
  /* The light of the photograph on the layer drawn last, a painted word or a printed name: shadow, folds and plaster cross it as they cross the ground.
     file: made by scene.py light(). strength 0 to 100: small lines need less, about 40. One picture serves every word. */
  function lit(file, strength) {
    var d = app.activeDocument, l = d.activeLayer, name = "light | on " + l.name.replace(/^[^|]*\|\s*/, "").replace(/\s*\[[^\]]*\]/g, ""), o = {clip: true, blend: "multiply", opacity: strength || 100}, was = lamps[file];
    if (!was) return lamps[file] = image(name, file, 0, 0, d.width.as("px"), null, o);
    var b = box(was); return copy(was, name, b.x, b.y, 1, o);
  }
  /* Bends a smart object like a sheet: a word pressed by a weight, a label round a bottle, print on cloth. grid: 4 rows of 4 points [x, y] on the page,
     from the top left; the corners are where its corners go, the others pull like handles. Without a grid it gives the points where nothing bends,
     to be moved: var g = bend(l); g[1][1] += 40; g[2][1] += 40; bend(l, g). */
  function bend(l, grid) {
    l = layerOf(l, "bend"); pick([l.id]);
    var b = box(l), i, p, d = target(new ActionDescriptor(), "Lyr "), w = new ActionDescriptor(), r = new ActionDescriptor(), e = new ActionDescriptor(), m = new ActionList();
    if (!grid) { for (i = 0, grid = []; i < 16; i++) grid.push([b.x + b.w * (i % 4) / 3, b.y + b.h * Math.floor(i / 4) / 3]); top(); return grid; }
    if (grid.length !== 16) throw new Error(now + ": bend() needs 16 points, 4 rows of 4, got " + grid.length);
    d.putEnumerated(C("FTcs"), C("QCSt"), C("Qcsa")); w.putEnumerated(S("warpStyle"), S("warpStyle"), S("warpCustom")); w.putDouble(S("warpValue"), 0);
    w.putDouble(S("warpPerspective"), 0); w.putDouble(S("warpPerspectiveOther"), 0); w.putEnumerated(S("warpRotate"), C("Ornt"), C("Hrzn"));
    r.putUnitDouble(C("Top "), PX, b.y); r.putUnitDouble(C("Left"), PX, b.x); r.putUnitDouble(C("Btom"), PX, b.y + b.h); r.putUnitDouble(C("Rght"), PX, b.x + b.w);
    w.putObject(S("bounds"), C("Rctn"), r); w.putInteger(S("uOrder"), 4); w.putInteger(S("vOrder"), 4);
    for (i = 0; i < 16; i++) { p = new ActionDescriptor(); p.putUnitDouble(C("Hrzn"), PX, grid[i][0]); p.putUnitDouble(C("Vrtc"), PX, grid[i][1]); m.putObject(S("rationalPoint"), p); }
    e.putList(S("meshPoints"), m); w.putObject(S("customEnvelopeWarp"), S("customEnvelopeWarp"), e); d.putObject(S("warp"), S("warp"), w); executeAction(C("Trnf"), d, NO); top();
    return l;
  }
  /* Outline of an arrow to the right, for shape(): x and the middle y, length, thickness, half the height of its head. */
  function arrow(x, y, w, t, h) {
    var s = t * .707, p = x + w, f = function (v) { return v.toFixed(1); };
    return [R(x, y - t / 2, w - s, t), "M" + f(p - h) + " " + f(y - h) + "L" + f(p) + " " + f(y) + "L" + f(p - h) + " " + f(y + h) + "L" + f(p - h - s) + " " + f(y + h - s) + "L" + f(p - 2 * s) + " " + f(y) + "L" + f(p - h - s) + " " + f(y - h + s) + "Z"];
  }
  /* The picture goes behind the letters here and stays in front of them everywhere else: a leg through an O, a hand round an F.
     l: the picture; letters: what text() or shape() returned; parts: one box [x, y, w, h] or several, each round the piece of a letter
     that should be in front. End a box where letter and picture don't meet, or its edge shows as a cut. */
  function behind(l, letters, parts) {
    l = layerOf(l, "behind"); letters = layerOf(letters, "behind");
    if (!(parts[0] instanceof Array)) parts = [parts];
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i], d = new ActionDescriptor(), sel = new ActionReference(), from = new ActionReference(), q = new ActionReference(), black = new SolidColor();
      sel.putProperty(C("Chnl"), C("fsel")); d.putReference(C("null"), sel);
      from.putEnumerated(C("Chnl"), C("Chnl"), C("Trsp")); from.putIdentifier(C("Lyr "), letters.id); d.putReference(C("T   "), from); executeAction(C("setd"), d, NO);
      doc.selection.select([[p[0], p[1]], [p[0] + p[2], p[1]], [p[0] + p[2], p[1] + p[3]], [p[0], p[1] + p[3]]], SelectionType.INTERSECT, 0, false);
      pick([l.id]); q.putIdentifier(C("Lyr "), l.id);
      if (executeActionGet(q).getBoolean(S("hasUserMask"))) {
        var c = new ActionDescriptor(); black.rgb.red = black.rgb.green = black.rgb.blue = 0;
        executeAction(C("slct"), masked(c), NO); doc.selection.fill(black);
      } else {
        var m = new ActionDescriptor(), at = new ActionReference();
        m.putClass(C("Nw  "), C("Chnl")); at.putEnumerated(C("Chnl"), C("Chnl"), C("Msk ")); m.putReference(C("At  "), at); m.putEnumerated(C("Usng"), C("UsrM"), C("HdSl")); executeAction(C("Mk  "), m, NO);
      }
      doc.selection.deselect();
    }
    top();
    return l;
  }
  function masked(d) { var r = new ActionReference(); r.putEnumerated(C("Chnl"), C("Chnl"), C("Msk ")); d.putReference(C("null"), r); d.putBoolean(C("MkVs"), false); return d; }
  function drop(l) { l = layerOf(l, "drop"); for (var i = here.length - 1; i >= 0; i--) if (here[i] === l.id) here.splice(i, 1); pick([l.id]); executeAction(C("Dlt "), target(new ActionDescriptor(), "Lyr "), NO); top(); }
  // The points of a tone curve from black to white. One that has reached white or black stays there: with another point behind it Photoshop's
  // spline swings past, and the picture came out whiter than the paper it lies on.
  function tones(c) {
    var n = c.length;
    return (n && c[0][1] <= 5 ? [] : [[0, 0]]).concat(c).concat(n && c[n - 1][1] >= 250 ? [] : [[255, 255]]);
  }
  /* A film grade over everything below, or with {clip: true} over the one layer below, as adjustment layers that stay editable.
     dark and light: what black and white become ("#161c1e", "#f7f2ea": soft blacks with a hue, no glaring white). o.sat: -100..100.
     o.curve: tones in between, [[96, 88], [170, 182]] adds contrast. */
  function grade(dark, light, o) {
    o = o || {};
    var lo = hex(dark), hi = hex(light), list = new ActionList(), ch = ["Rd  ", "Grn ", "Bl  "], t = new ActionDescriptor(), i, j, name = (o.name || "grade"), tone = tones(o.curve || []);
    for (i = 0; i < 3; i++) {
      var c = new ActionDescriptor(), r = new ActionReference(), pts = new ActionList(), q = tone;
      r.putEnumerated(C("Chnl"), C("Chnl"), C(ch[i])); c.putReference(C("Chnl"), r);
      for (j = 0; j < q.length; j++) { var p = new ActionDescriptor(); p.putDouble(C("Hrzn"), q[j][0]); p.putDouble(C("Vrtc"), lo[i] + (hi[i] - lo[i]) * q[j][1] / 255); pts.putObject(C("Pnt "), p); }
      c.putList(C("Crv "), pts); list.putObject(C("CrvA"), c);
    }
    t.putList(C("Adjs"), list);
    if (o.sat) {
      var h = new ActionDescriptor(), a = new ActionDescriptor(), hs = new ActionList();
      a.putInteger(C("H   "), 0); a.putInteger(C("Strt"), o.sat); a.putInteger(C("Lght"), 0); hs.putObject(C("Hst2"), a); h.putBoolean(C("Clrz"), false); h.putList(C("Adjs"), hs);
      settle(adjust(C("HStr"), h), name + " | saturation", {clip: o.clip});
    }
    return settle(adjust(C("Crvs"), t), name + " | tone", {clip: o.clip});
  }
  function adjust(type, how) {
    var d = new ActionDescriptor(), r = new ActionReference(), u = new ActionDescriptor();
    r.putClass(S("adjustmentLayer")); d.putReference(C("null"), r); u.putObject(C("Type"), type, how); d.putObject(C("Usng"), S("adjustmentLayer"), u); executeAction(C("Mk  "), d, NO);
    return doc.activeLayer;
  }
  /* White flecks where ink or toner didn't take: photocopies, risographs, old newsprint. amount: per cent of the surface, 1 to 12. */
  function flecks(amount, o) {
    var l = doc.artLayers.add(), k = new SolidColor(); k.rgb.red = k.rgb.green = k.rgb.blue = 0;
    doc.selection.selectAll(); doc.selection.fill(k); doc.selection.deselect();
    l.applyAddNoise(100, NoiseDistribution.GAUSSIAN, true); l.applyGaussianBlur(.5); var g = Math.log(Math.max(1, amount)); l.threshold(Math.round(187 - 13 * g - 3.4 * g * g)); l.applyGaussianBlur(.4); l.blendMode = BlendMode.SCREEN;
    return settle(l, "texture | flecks", o);
  }
  /* Fine grain over everything below: takes the plastic look off flat colour. 3 to 6 is plenty. */
  function grain(amount, o) {
    var l = doc.artLayers.add(), k = new SolidColor(); k.rgb.red = k.rgb.green = k.rgb.blue = 128;
    doc.selection.selectAll(); doc.selection.fill(k); doc.selection.deselect();
    l.applyAddNoise(amount, NoiseDistribution.GAUSSIAN, true); l.blendMode = BlendMode.SOFTLIGHT;
    return settle(l, "texture | grain", o);
  }

  // ---- what check.py reads
  function quote(s) {
    for (var o = "\"", i = 0, c; i < s.length; i++) {
      c = s.charCodeAt(i);
      if (c === 34 || c === 92) o += "\\" + s.charAt(i);
      else if (c < 32 || c > 126) o += "\\u" + ("0000" + c.toString(16)).slice(-4);
      else o += s.charAt(i);
    }
    return o + "\"";
  }
  function json(v) {
    var a = [], k;
    if (v === null || v === undefined || (typeof v === "number" && !isFinite(v))) return "null";
    if (typeof v === "string") return quote(v);
    if (typeof v !== "object") return String(v);
    if (v.raw) return v.raw;
    if (v instanceof Array) { for (k = 0; k < v.length; k++) a.push(json(v[k])); return "[" + a.join(", ") + "]"; }
    for (k in v) a.push(quote(k) + ": " + json(v[k]));
    return "{" + a.join(", ") + "}";
  }
  // every size, face and colour in a text layer, with the scale a free transform added
  function runsOf(l) {
    var r = new ActionReference(); r.putIdentifier(C("Lyr "), l.id);
    var key = executeActionGet(r).getObjectValue(S("textKey")), k = 1, runs = [], i;
    if (key.hasKey(S("transform"))) {
      var m = key.getObjectValue(S("transform")), v = function (n) { return m.hasKey(S(n)) ? m.getDouble(S(n)) : 0; };
      k = Math.sqrt(Math.abs(v("xx") * v("yy") - v("xy") * v("yx"))) || 1;
    }
    var L = key.getList(S("textStyleRange"));
    for (i = 0; i < L.count; i++) {
      var q = L.getObjectValue(i), s = q.getObjectValue(S("textStyle")), base = s.hasKey(S("baseParentStyle")) ? s.getObjectValue(S("baseParentStyle")) : s;
      var has = function (n) { return s.hasKey(S(n)) ? s : (base.hasKey(S(n)) ? base : null); }, g = function (n, type, d) { var w = has(n); return w ? w[type](S(n)) : d; };
      var c = has("color") ? has("color").getObjectValue(S("color")) : null, auto = g("autoLeading", "getBoolean", true);
      runs.push({from: q.getInteger(S("from")), to: q.getInteger(S("to")), size: g("size", "getUnitDoubleValue", 12) * k,
        ps: g("fontPostScriptName", "getString", ""), family: g("fontName", "getString", ""), style: g("fontStyleName", "getString", ""), found: g("fontAvailable", "getBoolean", true),
        tracking: g("tracking", "getInteger", 0) / 1000, leading: auto ? null : g("leading", "getUnitDoubleValue", 0) * k,
        caps: has("fontCaps") ? g("fontCaps", "getEnumerationValue") === S("allCaps") : false,
        color: c && c.hasKey(C("Rd  ")) ? [Math.round(c.getDouble(C("Rd  "))), Math.round(c.getDouble(C("Grn "))), Math.round(c.getDouble(C("Bl  ")))] : null});
    }
    return runs;
  }
  // name the letters of each face that were drawn in another one: usually \u20B9, an arrow or a whole script
  function lacking(runs, all, asked, list) {
    for (var i = 0; i < runs.length; i++) for (var j = 0; j < asked.length; j++) {
      var r = runs[i], a = asked[j], from = Math.max(r.from, a.from), to = Math.min(r.to, a.to), k = 0;
      if (from >= to || r.ps === a.ps || /emoji/i.test(r.family)) continue;
      var s = words(all, from, to), start = a.family + " has no ", end = ": drawn in " + r.family + " instead";
      while (k < list.length && !(list[k].start === start && list[k].end === end)) k++;
      if (s && k === list.length) list.push({kind: "font", start: start, end: end, signs: {}, n: 0});
      if (!s || list[k].signs[s] || list[k].n > 5) continue;
      list[k].what = (list[k].n++ ? list[k].what.replace(end, ", ") : start) + s + end; list[k].signs[s] = 1;
    }
  }
  // the same in a PSD the kit didn't draw: a plain system face in the middle of a line set in another one
  function mixed(runs, all, list) {
    var main = null, i, s;
    for (i = 0; i < runs.length; i++) if (!spare(runs[i]) && (!main || runs[i].to - runs[i].from > main.to - main.from)) main = runs[i];
    for (i = 0; main && i < runs.length; i++) if (spare(runs[i]) && (s = words(all, runs[i].from, runs[i].to))) list.push({kind: "font", what: s + " is drawn in " + runs[i].family + ", the line around it in " + main.family});
  }
  function words(all, from, to) { return all.substring(from, to).replace(/\s+/g, " ").replace(/^ | $/g, ""); }
  function spare(r) { return /^(Myriad|Adobe (Devanagari|Thai|Gurmukhi|Arabic|Hebrew)|Nirmala UI|Kozuka Gothic)/.test(r.family) && /^(Regular|R)$/.test(r.style); }
  // how far a smart object's two sides are enlarged beyond its own pixels; null for vector files and what Photoshop won't tell
  function enlarged(l) {
    try {
      var r = new ActionReference(); r.putIdentifier(C("Lyr "), l.id);
      var a = executeActionGet(r), m = a.getObjectValue(S("smartObjectMore")), t = m.getList(S("transform")), z = m.getObjectValue(S("size")), p = [], i;
      if (typeIDToStringID(a.getObjectValue(S("smartObject")).getEnumerationValue(S("placed"))) === "vectorData") return null;
      for (i = 0; i < 8; i++) p.push(t.getDouble(i));
      return [Math.sqrt(Math.pow(p[2] - p[0], 2) + Math.pow(p[3] - p[1], 2)) / z.getDouble(S("width")), Math.sqrt(Math.pow(p[6] - p[0], 2) + Math.pow(p[7] - p[1], 2)) / z.getDouble(S("height"))];
    } catch (e) { return null; }
  }
  /* Words inside a smart object look like a picture from outside, so the checks would never read them. The kit notes those it
     wraps itself (held), finds the rest in its last export by the id of the contents, or opens the object (about 2 s each). */
  function contentsOf(l, d) {
    var r = new ActionReference(), a; r.putIdentifier(C("Lyr "), l.id); if (d) r.putIdentifier(C("Dcmn"), d.id);
    a = executeActionGet(r);
    return {id: a.getObjectValue(S("smartObjectMore")).getString(S("ID")), file: a.getObjectValue(S("smartObject")).getString(S("fileReference"))};
  }
  function lineOf(words, runs) {  // the smallest size in it, a tab, the words
    var size = 1e6, i; for (i = 0; i < runs.length; i++) size = Math.min(size, runs[i].size);
    return size.toFixed(1) + "\t" + words.replace(/[\s\u0003]+/g, " ") + "\n";
  }
  function wordsOf(ids) {
    var all = "", i, a, r, k;
    for (i = 0; i < ids.length; i++) {
      r = new ActionReference(); r.putIdentifier(C("Lyr "), ids[i]); a = executeActionGet(r);
      if (a.hasKey(S("textKey"))) all += lineOf(a.getObjectValue(S("textKey")).getString(S("textKey")), runsOf({id: ids[i]}));
      else if (a.hasKey(S("smartObjectMore"))) {
        all += scaled(held[contentsOf({id: ids[i]}).id] || "", enlarged({id: ids[i]}));
      }
    }
    return all;
  }
  function scaled(lines, k) { return lines.replace(/^[\d.]+/gm, function (n) { return (n * (k ? k[0] : 1)).toFixed(1); }); }
  function lookInside(id) {
    var was = app.activeDocument, n = app.documents.length, all = "", more = [], x, i;
    try {
      pick([id]); executeAction(S("placedLayerEditContents"), new ActionDescriptor(), NO); x = app.activeDocument;
      if (x !== was) walk(x, function (l) {
        if (l.kind === LayerKind.TEXT && l.textItem.contents) all += lineOf(l.textItem.contents, runsOf(l));
        else if (l.kind === LayerKind.SMARTOBJECT && /\.ps[bd]$/i.test(contentsOf(l).file)) more.push([l.id, enlarged(l)]);
      }, 1, []);
      for (i = 0; i < more.length; i++) all += scaled(lookInside(more[i][0]) || "", more[i][1]);
    } catch (e) { all = null; }  // its file is missing
    finally { if (app.documents.length > n) app.activeDocument.close(SaveOptions.DONOTSAVECHANGES); app.activeDocument = was; }
    return all;
  }
  function walk(set, fn, opacity, path) {
    for (var i = set.layers.length - 1; i >= 0; i--) {  // bottom to top
      var l = set.layers[i];
      if (!l.visible) continue;
      fn(l, opacity * l.opacity / 100, path);
      if (l.typename === "LayerSet") walk(l, fn, opacity * l.opacity / 100, path.concat([l.name]));
    }
  }
  function textColour(c) {  // of all selected text layers at once
    var r = new ActionReference(), d = new ActionDescriptor(), st = new ActionDescriptor();
    r.putProperty(C("Prpr"), C("TxtS")); r.putEnumerated(C("TxLr"), C("Ordn"), C("Trgt")); d.putReference(C("null"), r);
    st.putObject(C("Clr "), C("RGBC"), rgbc(c)); d.putObject(C("T   "), C("TxtS"), st); executeAction(C("setd"), d, NO);
  }
  function keep(d, file) { var o = new PhotoshopSaveOptions(); o.embedColorProfile = true; o.layers = true; d.saveAs(file, o, false, Extension.LOWERCASE); }
  function save(d, dir, stem, end) {
    var o = new PNGSaveOptions(), flat = d.duplicate(stem + end, true); o.compression = 1; o.interlaced = false;  // flat: a third of the time a layered document takes
    try { flat.saveAs(new File(dir.fsName + "/" + stem + end + ".png"), o, true, Extension.LOWERCASE); }
    finally { flat.close(SaveOptions.DONOTSAVECHANGES); app.activeDocument = d; }
  }
  /* Save the PSD, then write three pictures and a list of layers for check.py: the ad, the ad without its live text, and the
     text alone. Works on a copy, so the document keeps its state. */
  function out(d, built) {
    var file; try { file = d.fullName; } catch (e) { throw new Error("save the document in the job's designs folder first"); }
    var edited = !built && changed(new File(file.fsName), d), last = exported(new File(file.fsName)), shut = [];
    if (!built) keep(d, file);
    file = new File(file.fsName);
    var stem = decodeURI(file.name).replace(/\.[^.]+$/, ""), dir = new Folder(file.parent.parent.fsName + "/exports/photoshop"), list = [], ids = [], boxes = [], problems = built ? strange.slice(0) : [], i, j;
    if (!dir.parent.exists) dir.parent.create();
    if (!dir.exists) dir.create();
    if (!dir.exists) throw new Error("can't write to " + dir.fsName);
    var tmp = d.duplicate(stem + " (export copy)", false), locked = [], faint = [], glows = [];
    try {
      walk(tmp, function (l, opacity, path) {
        if (l.kind === LayerKind.TEXT && !l.textItem.contents) return;  // draws nothing
        if (l.allLocked && !l.isBackgroundLayer) locked.push(l.id);
        if (/\[glow\]/i.test(l.name) && l.kind !== LayerKind.TEXT) glows.push(l.id);
        var b = box(l), item = {name: l.name, groups: path, opacity: opacity, box: [b.x, b.y, b.w, b.h]};
        if (l.typename === "LayerSet") item.kind = "group";
        else if (l.kind === LayerKind.TEXT) {
          var ti = l.textItem;
          item.kind = "text"; item.id = ids.length; item.text = ti.contents.replace(/[\r\u0003]/g, "\n"); item.runs = runsOf(l);
          try { item.align = String(ti.justification).replace("Justification.", "").toLowerCase(); } catch (e) { item.align = "left"; }
          for (i = 0; i < item.runs.length; i++) if (!item.runs[i].found) problems.push({kind: "font", what: item.runs[i].family + " has no font file in Photoshop, so another face is drawn"});
          if (!built) mixed(item.runs, ti.contents, problems);
          if (ti.kind === TextType.PARAGRAPHTEXT) {  // words that don't fit a text box disappear: give a copy of it room and compare
            var q = l.duplicate(); q.textItem.height = px(q.textItem.height.as("px") * 3 + 200); item.cut = box(q).h > b.h + 2; q.remove();
          }
          if (l.blendMode !== BlendMode.NORMAL || l.opacity < 100) faint.push(l);
          ids.push(l.id); boxes.push([b.x, b.y, b.right, b.bottom, item.runs[0].size]);
        } else if (l.kind === LayerKind.SMARTOBJECT) {
          var c = contentsOf(l, d), seen = held[c.id] !== undefined ? null : new RegExp("\"contents\": \"" + c.id + "\", \"words\": (\"(?:[^\"\\\\]|\\\\.)*\")").exec(last);
          item.kind = "image"; item.scale = enlarged(l); item.contents = c.id;
          item.words = held[c.id] !== undefined ? held[c.id] : (seen ? {raw: seen[1]} : "");
          if (held[c.id] === undefined && !seen && /\.ps[bd]$/i.test(c.file)) shut.push([l.id, item]);
        }
        else item.kind = l.kind === LayerKind.SOLIDFILL || l.kind === LayerKind.GRADIENTFILL ? "shape" : "layer";
        list.push(item);
      }, 1, []);
      for (i = 0; i < shut.length; i++) shut[i][1].words = lookInside(shut[i][0]);
      save(tmp, dir, stem, "");
      if (locked.length) {  // only in the copy: a locked layer can't be hidden or recoloured
        var free = target(new ActionDescriptor(), "Lyr "), none = new ActionDescriptor();
        pick(locked); none.putBoolean(S("protectNone"), true); free.putObject(S("layerLocking"), S("layerLocking"), none); executeAction(S("applyLocking"), free, NO);
      }
      if (ids.length) {
        pick(ids.concat(glows)); executeAction(C("Hd  "), target(new ActionDescriptor(), "Lyr "), NO);  // light that the letters give off goes with them, or they would be measured against their own glow
        save(tmp, dir, stem, "-bare");
        var ground = tmp.artLayers.add(), black = new SolidColor(); black.rgb.red = black.rgb.green = black.rgb.blue = 0;
        tmp.selection.selectAll(); tmp.selection.fill(black); tmp.selection.deselect(); ground.move(tmp, ElementPlacement.PLACEATBEGINNING);
        for (i = 0; i < faint.length; i++) { faint[i].blendMode = BlendMode.NORMAL; faint[i].opacity = 100; }  // multiplied letters would vanish on black
        if (!built || wears) for (i = 0; i < ids.length; i++) { pick([ids[i]]); worn([0, 0]); }  // and so would worn paint; Photoshop won't say which layers have it
        pick(ids); executeAction(C("Shw "), target(new ActionDescriptor(), "Lyr "), NO);
        var mv = target(new ActionDescriptor(), "Lyr "), to = new ActionReference(); to.putEnumerated(C("Lyr "), C("Ordn"), C("Frnt")); mv.putReference(C("T   "), to); executeAction(C("move"), mv, NO);
        try { executeAction(S("disableLayerStyle"), target(new ActionDescriptor(), "Lyr "), NO); } catch (e) {}
        textColour([255, 255, 255]);
        for (i = 0; i < ids.length; i++) {  // neighbours get another colour, so that touching letters can be told apart
          var used = {}, n = 0;
          for (j = 0; j < i; j++) { var a = boxes[i], z = boxes[j], g = Math.min(a[4], z[4]) * .08; if (a[0] - g < z[2] && z[0] - g < a[2] && a[1] - g < z[3] && z[1] - g < a[3]) used[boxes[j][5]] = true; }
          while (used[n]) n++;
          boxes[i][5] = n;
          if (n) { pick([ids[i]]); textColour([255 - 40 * Math.min(n, 6), 255, 255]); }
        }
        save(tmp, dir, stem, "-text");
      }
    } finally { tmp.close(SaveOptions.DONOTSAVECHANGES); app.activeDocument = d; }
    for (i = 0, j = 0; i < list.length; i++) if (list[i].kind === "text") list[i].mark = 255 - 40 * Math.min(boxes[j++][5] || 0, 6);
    note(file, {psd: file.fsName, bytes: file.length, edited: edited, w: d.width.as("px"), h: d.height.as("px"), layers: list, problems: problems});
    return ids.length;
  }

  function quietly(fn) {  // pixels as units and no dialogs while the script runs; the user's own settings come back after it
    var p = app.preferences, old = [p.rulerUnits, p.typeUnits, app.displayDialogs];
    p.rulerUnits = Units.PIXELS; p.typeUnits = TypeUnits.PIXELS; app.displayDialogs = NO;
    try { return fn(); } finally { p.rulerUnits = old[0]; p.typeUnits = old[1]; app.displayDialogs = old[2]; }
  }
  function exported(file) {  // the layer list its last export left, or ""
    var info = new File(file.parent.parent.fsName + "/exports/photoshop/" + decodeURI(file.name).replace(/\.[^.]+$/, ".json")), t = "";
    if (info.exists) { info.encoding = "UTF-8"; info.open("r"); t = info.read(); info.close(); }
    return t;
  }
  function note(file, what) {
    var dir = new Folder(file.parent.parent.fsName + "/exports/photoshop"), info = new File(dir.fsName + "/" + decodeURI(file.name).replace(/\.[^.]+$/, ".json"));
    if (!dir.parent.exists) dir.parent.create();
    if (!dir.exists) dir.create();
    if (!dir.exists) throw new Error("can't write to " + dir.fsName);
    info.encoding = "UTF-8"; info.lineFeed = "Unix"; info.open("w"); info.write(json(what)); info.close();
  }
  // true when someone changed the PSD after the kit built it: by hand, or with other tools
  function changed(file, open) {
    if (open && !open.saved) return true;
    if (!file.exists) return false;
    var t = exported(file), b = /"bytes": (\d+)/.exec(t);
    return !b || +b[1] !== file.length || /"edited": true/.test(t);
  }
  /* Make the document its name describes, draw, save the PSD and export. Building again replaces that one PSD, but not when it
     was changed since: work done by hand would be lost. ad(path, fn, {replace: true}) does it anyway. */
  // Photoshop guesses a script's alphabet from its first 2048 bytes: a first \u20b9 further down would be drawn as three odd letters.
  // A UTF-8 mark at the head settles it. Bytes as characters 0-255; one with an early sign, or in another alphabet, is left as it is.
  function misread(s) {
    if (s.search(/[\u0080-\u00ff]/) < 2000) return false;
    try { decodeURIComponent(escape(s)); return true; } catch (e) { return false; }
  }
  function marked(script) {  // this script and the shared ones it names
    var list = script.parent.getFiles("*.jsx"), n = 0, i, s, all = "";
    function bytes(f) { f.encoding = "BINARY"; f.open("r"); s = f.read(); f.close(); return s; }
    all = bytes(script);
    for (i = 0; i < list.length; i++) if (all.indexOf(decodeURI(list[i].name)) >= 0 || list[i].fsName === script.fsName) {
      if (!misread(bytes(list[i])) || s.length !== list[i].length) continue;  // shorter than the file: Photoshop left out a mark that is there
      list[i].lineFeed = "Unix"; if (!list[i].open("w")) continue;
      list[i].write("\u00ef\u00bb\u00bf" + s); list[i].close(); n++;
    }
    return n;
  }
  function ad(psd, fn, o) {
    if (/\.jsx$/i.test(psd) && marked(new File(psd))) return $.evalFile(new File(psd));  // read once more, now with the right letters
    var f = new File(String(psd).replace(/\.jsx$/i, ".psd")), m = /[-_ ](\d{2,4})x(\d{2,4})(?:x(\d{1,2}))?\.psd$/i.exec(decodeURI(f.name)), t0 = new Date();
    if (!m) throw new Error("name the file by its size: designs/<direction>-1080x1350.psd");
    var w = +m[1], h = +m[2], n = +(m[3] || 1), i, texts, name = decodeURI(f.name).replace(/\.psd$/i, "");
    var from = Folder.current;
    return quietly(function () {
      if (!f.parent.exists) f.parent.create();
      Folder.current = f.parent;  // "../assets/tin.png" counts from the design's folder
      var mine = null;
      for (i = 0; i < app.documents.length; i++) try { if (app.documents[i].fullName.fsName === f.fsName) mine = app.documents[i]; } catch (e) {}  // never saved: no path, not ours
      if (!(o && o.replace) && changed(f, mine)) throw new Error(decodeURI(f.name) + " was changed after it was built, by hand or with other tools, and building again would erase that. Change the open "
        + "document and run smad.again(), build under another name, or pass {replace: true} if those changes may go.");
      if (mine) mine.close(SaveOptions.DONOTSAVECHANGES);
      doc = null; tree = here = []; strange = []; wears = false; now = ""; lamps = {};
      try {
        doc = app.documents.add(px(w * n), px(h), 72, name, NewDocumentMode.RGB, DocumentFill.WHITE, 1, BitsPerChannelType.EIGHT, "sRGB IEC61966-2.1");
        for (i = 1; i < n; i++) doc.guides.add(Direction.VERTICAL, px(w * i));
        $.global.smadDraw = function () { fn(); makeGroups(tree); };
        doc.suspendHistory("Build the ad", "$.global.smadDraw()");
        keep(doc, f);
        note(new File(f.fsName), {bytes: new File(f.fsName).length, built: true});  // if the export below fails, the next build knows that nobody changed the file
        var t1 = new Date(), look = []; texts = out(doc, true);
        for (i = 0; i < strange.length; i++) look.push(strange[i].what);
        return "built " + name + ".psd (" + w * n + "x" + h + ", document id " + doc.id + "): " + idsOf(tree).length + " top-level layers, " + texts + " text layers, drawn in "
          + ((t1 - t0) / 1000).toFixed(1) + " s, exported in " + ((new Date() - t1) / 1000).toFixed(1) + " s. " + (look.length ? "FONT: " + look.join("; ") + ". " : "") + "Next: check.py design <job>";
      } catch (e) {
        if (doc) try { doc.close(SaveOptions.DONOTSAVECHANGES); } catch (x) {}
        throw new Error(String(e.message || e).replace(/^General Photoshop error[^\n]*\n- /, "Photoshop: ") + (e.line || now ? " (" + (e.line ? "line " + e.line + (e.fileName ? " of " + decodeURI(File(e.fileName).name) : "") : "") + (now ? (e.line ? ", " : "") + "last layer begun: " + now : "") + ")" : ""));
      } finally { Folder.current = from; }
    });
  }
  /* After changing a PSD with other tools or by hand: save it and export again. Without a path: the document in front. */
  function again(path) {
    return quietly(function () {
      var d = path ? null : app.activeDocument, f = path && new File(path), i, closed = false;
      for (i = 0; path && i < app.documents.length; i++) try { if (app.documents[i].fullName.fsName === f.fsName) d = app.documents[i]; } catch (e) {}
      if (!d) { d = app.open(f); closed = true; }
      app.activeDocument = d;
      var said = "exported " + d.name + ", " + out(d) + " text layers. Next: check.py design <job>";
      if (closed) d.close(SaveOptions.DONOTSAVECHANGES);  // it wasn't open before
      return said;
    });
  }

  /* ---- pictures, before they go into an ad ---- */
  function generate(words) {  // Generative Fill on the selection. Without words it continues what is around it; words put a new object there
    var d = new ActionDescriptor(), r = new ActionReference(), o = new ActionDescriptor(), all = new ActionDescriptor(), n = [["gi_SEED", -1], ["gi_NUM_STEPS", -1], ["gi_GUIDANCE", 6], ["gi_SIMILARITY", 0], ["gi_CONTENT_PRESERVE", 0]], i;
    r.putEnumerated(S("document"), S("ordinal"), S("targetEnum")); d.putReference(S("null"), r);
    d.putString(S("prompt"), words); d.putString(S("serviceID"), "clio"); d.putEnumerated(S("mode"), S("syntheticFillMode"), S("inpaint"));
    o.putString(S("gi_PROMPT"), words); o.putString(S("gi_MODE"), "ginp"); o.putBoolean(S("gi_CROP"), false); o.putBoolean(S("gi_DILATE"), false); o.putBoolean(S("gi_ENABLE_PROMPT_FILTER"), true);
    for (i = 0; i < n.length; i++) o.putInteger(S(n[i][0]), n[i][1]);
    all.putObject(S("clio"), S("clio"), o); d.putObject(S("serviceOptionsList"), S("target"), all);
    executeAction(S("syntheticFill"), d, NO);
  }
  function contentAware() {
    var d = new ActionDescriptor(); d.putEnumerated(S("using"), S("fillContents"), S("contentAware")); d.putBoolean(S("contentAwareColorAdaptationFill"), true);
    d.putUnitDouble(S("opacity"), S("percentUnit"), 100); d.putEnumerated(S("mode"), S("blendMode"), S("normal")); executeAction(S("fill"), d, NO);
  }
  /* Fills spots [x, y, w, h, words or "", outline if it isn't a box] of a picture and saves a copy as PNG; the original stays as it is.
     grow [w, h, left, top]: a larger canvas with the picture at left, top; the new strips are generated.
     plain: spots without words by Content-Aware Fill, which is instant, free and enough on an even surface. */
  function moved(points, x, y) { for (var i = 0, all = []; points && i < points.length; i++) all.push([points[i][0] + x, points[i][1] + y]); return points && all; }
  function photo(from, to, spots, grow, plain) {
    return quietly(function () {
      var d = app.open(new File(from)), said = [], todo = [], i, t, s, x, y, w = d.width.as("px"), h = d.height.as("px"), lap = 24;
      try {
        if (d.mode !== DocumentMode.RGB) d.changeMode(ChangeMode.RGB);
        if (d.bitsPerChannel !== BitsPerChannelType.EIGHT) d.bitsPerChannel = BitsPerChannelType.EIGHT;
        if (d.activeLayer.isBackgroundLayer) d.activeLayer.isBackgroundLayer = false;
        for (i = 0; i < spots.length; i++) todo.push(spots[i]);
        if (grow) {
          x = grow[2]; y = grow[3];
          d.resizeCanvas(px(grow[0]), px(grow[1]), AnchorPosition.TOPLEFT); d.activeLayer.translate(px(x), px(y));
          for (i = 0; i < todo.length; i++) todo[i] = [todo[i][0] + x, todo[i][1] + y, todo[i][2], todo[i][3], todo[i][4], moved(todo[i][5], x, y)];
          if (y > 0) todo.push([0, 0, grow[0], y + lap, ""]);
          if (y + h < grow[1]) todo.push([0, y + h - lap, grow[0], grow[1] - y - h + lap, ""]);
          if (x > 0) todo.push([0, 0, x + lap, grow[1], ""]);
          if (x + w < grow[0]) todo.push([x + w - lap, 0, grow[0] - x - w + lap, grow[1], ""]);
        }
        for (i = 0; i < todo.length; i++) {
          s = todo[i]; t = new Date(); d.selection.select(s[5] || [[s[0], s[1]], [s[0] + s[2], s[1]], [s[0] + s[2], s[1] + s[3]], [s[0], s[1] + s[3]]]);
          if (plain && i < spots.length && !s[4]) { contentAware(); said.push("content-aware"); }
          else try { generate(s[4]); said.push("generative"); }
          catch (e) {
            if (grow || s[4]) throw new Error("Generative Fill didn't run (" + e.message + "): use it once by hand in Photoshop, signed in to Adobe, then try again");
            contentAware(); said.push("content-aware, because Generative Fill didn't run (" + e.message + ")");
          }
          said[said.length - 1] += " " + ((new Date() - t) / 1000).toFixed(0) + " s";
          if (d.layers.length > 1) d.mergeVisibleLayers();
          d.selection.deselect();
        }
        var f = new File(to); if (!f.parent.exists) f.parent.create();
        d.saveAs(f, new PNGSaveOptions(), true, Extension.LOWERCASE);
      } finally { d.close(SaveOptions.DONOTSAVECHANGES); }
      return said.join("\n");
    });
  }

  /* Cuts the thing in each box [x, y, w, h, file] out of its background with Remove Background, trims it and saves it as PNG with transparency. */
  function cut(from, boxes) {
    return quietly(function () {
      for (var i = 0, said = []; i < boxes.length; i++) {
        var b = boxes[i], t = new Date(), d = app.open(new File(from)), f = new File(b[4]);
        try {
          if (d.mode !== DocumentMode.RGB) d.changeMode(ChangeMode.RGB);
          if (d.bitsPerChannel !== BitsPerChannelType.EIGHT) d.bitsPerChannel = BitsPerChannelType.EIGHT;
          if (d.layers.length > 1) d.flatten();
          d.crop([px(b[0]), px(b[1]), px(b[0] + b[2]), px(b[1] + b[3])]);
          if (d.activeLayer.isBackgroundLayer) d.activeLayer.isBackgroundLayer = false;
          executeAction(S("removeBackground"), undefined, NO);
          var a = new ActionDescriptor(), r = new ActionReference(); r.putEnumerated(C("Chnl"), C("Chnl"), C("Msk ")); a.putReference(C("null"), r); a.putBoolean(C("Aply"), true);
          try { executeAction(C("Dlt "), a, NO); } catch (e) {}  // no mask: it erased the pixels itself
          d.trim(TrimType.TRANSPARENT); if (!f.parent.exists) f.parent.create();
          d.saveAs(f, new PNGSaveOptions(), true, Extension.LOWERCASE);
          said.push(d.width.as("px") + "x" + d.height.as("px") + " in " + ((new Date() - t) / 1000).toFixed(0) + " s");
        } finally { d.close(SaveOptions.DONOTSAVECHANGES); }
      }
      return said.join("\n");
    });
  }

  return {ad: ad, again: again, photo: photo, cut: cut, R: R, O: O, shape: shape, rect: rect, oval: oval, text: text, stack: stack, image: image, group: group, smart: smart, copy: copy, turned: turned, drop: drop, grain: grain, grade: grade, flecks: flecks, snip: snip, behind: behind, put: put, lit: lit, bend: bend, arrow: arrow, icon: icon, mark: mark, facts: facts, callout: callout, tested: {subpaths: subpaths, back: back, tones: tones, marked: marked, lay: lay, lacking: lacking, mixed: mixed, lineOf: lineOf, scaled: scaled, fitted: fitted}};
})();
var ad = smad.ad, R = smad.R, O = smad.O, shape = smad.shape, rect = smad.rect, oval = smad.oval, text = smad.text, stack = smad.stack,
    image = smad.image, group = smad.group, smart = smad.smart, copy = smad.copy, turned = smad.turned, drop = smad.drop, grain = smad.grain, grade = smad.grade, flecks = smad.flecks, snip = smad.snip, behind = smad.behind, put = smad.put, lit = smad.lit, bend = smad.bend, arrow = smad.arrow, icon = smad.icon, mark = smad.mark, facts = smad.facts, callout = smad.callout;
