#!/usr/bin/env python3
"""Editable-file spec: turn a rendered design into named layers for Figma or Photoshop.

  py layer_spec.py exports/x.layout.json --out designs/x.layers.json
  py layer_spec.py exports/x.layout.json --script photoshop --out designs/x.jsx

The spec lists, from back to front, every image and text layer with its role-based name, position, size, font,
weight, colour, tracking and leading, in pixels of the export. Agents with a Figma or Photoshop connection build
the file from it, so the editable version matches the approved render. --script photoshop writes an
ExtendScript (.jsx) that creates the document, the text layers (live text) and placeholders for images; place
the real images into the placeholders afterwards. Fonts must be installed for the text to match.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, export_stem  # noqa: E402


def rgb_hex(s):
    m = re.findall(r"[\d.]+", s or "")
    return "#%02x%02x%02x" % tuple(int(float(x)) for x in m[:3]) if len(m) >= 3 else "#000000"


def spec(L):
    W, H = L["canvas"]["w"], L["canvas"]["h"]
    layers, names = [], {}
    def name(base):
        names[base] = names.get(base, 0) + 1
        return base if names[base] == 1 else f"{base} {names[base]}"
    for im in L.get("images", []):
        layers.append({"type": "image", "name": name("image / " + Path(im["src"]).stem), "src": im["src"], **im["box"]})
    for e in L.get("elements", []):
        if e.get("kind") != "text" or not e.get("text"):
            continue
        role = e.get("role") or ("lettering" if e.get("art") else "text")
        layers.append({"type": "text", "name": name(f"{role} / {e['text'][:24]}"), "text": e["text"], **e["box"],
                       "font": e.get("font_family"), "weight": e.get("font_weight"), "size": e.get("font_size"),
                       "colour": rgb_hex(e.get("color")), "opacity": e.get("opacity", 1), "tracking": e.get("tracking", 0),
                       "leading": e.get("line_height"), "align": e.get("align")})
    return {"frame": {"name": export_stem(Path(L.get("source", "design")).stem, L.get("format", f"{W}x{H}")), "w": W, "h": H},
            "layers": layers, "notes": ["Text stays live text; don't outline it.", "Name layers as given so reviews and edits can find them.",
                                        "Positions are the text box, top left; check the first baseline by eye."]}


def jsx(S):
    f = S["frame"]
    out = [f'var d = app.documents.add({f["w"]}, {f["h"]}, 72, {json.dumps(f["name"])}, NewDocumentMode.RGB);']
    for l in S["layers"]:
        if l["type"] == "image":
            out.append(f'var g = d.artLayers.add(); g.name = {json.dumps(l["name"] + " (place image here)")};'
                       f' d.selection.select([[{l["x"]},{l["y"]}],[{l["x"]+l["w"]},{l["y"]}],[{l["x"]+l["w"]},{l["y"]+l["h"]}],[{l["x"]},{l["y"]+l["h"]}]]);'
                       ' var c = new SolidColor(); c.rgb.hexValue = "cccccc"; d.selection.fill(c); d.selection.deselect();')
        else:
            out.append(f'var t = d.artLayers.add(); t.kind = LayerKind.TEXT; t.name = {json.dumps(l["name"])};'
                       f' var ti = t.textItem; ti.contents = {json.dumps(l["text"])}; ti.size = new UnitValue({l["size"] or 24}, "px");'
                       f' try {{ ti.font = app.fonts.getByName({json.dumps(l["font"] or "")}).postScriptName; }} catch (e) {{}}'
                       f' var c = new SolidColor(); c.rgb.hexValue = "{l["colour"][1:]}"; ti.color = c;'
                       f' ti.tracking = {round((l.get("tracking") or 0) * 1000)};'
                       f' ti.position = [new UnitValue({l["x"]}, "px"), new UnitValue({round(l["y"] + (l["size"] or 24) * .8)}, "px")];')
    return "#target photoshop\napp.preferences.rulerUnits = Units.PIXELS;\n" + "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("layout")
    ap.add_argument("--out")
    ap.add_argument("--script", choices=["photoshop"])
    a = ap.parse_args()
    S = spec(json.loads(Path(a.layout).read_text(encoding="utf-8")))
    txt = jsx(S) if a.script else json.dumps(S, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(txt, encoding="utf-8")
        print(f"wrote {a.out}: {len(S['layers'])} layers")
    else:
        print(txt)


if __name__ == "__main__":
    cli(main)
