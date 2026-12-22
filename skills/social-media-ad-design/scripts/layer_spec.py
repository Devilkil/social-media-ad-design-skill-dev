#!/usr/bin/env python3
"""Editable-file spec: turn a rendered design into named layers for Figma or Photoshop.

  py layer_spec.py exports/x.layout.json --out designs/x.layers.json
  py layer_spec.py exports/x.layout.json --script photoshop --out designs/x.jsx
  py layer_spec.py exports/x-1080x1350.layout.json exports/x-1080x1920.layout.json --script figma --campaign "Surahi" --out designs/surahi.figma.js

The spec lists, from back to front, every image and text layer with its role-based name, position, size, font,
weight, colour, tracking and leading, in pixels of the export. Agents with a Figma or Photoshop connection build
the file from it, so the editable version matches the approved render. --script photoshop writes an
ExtendScript (.jsx) that creates the document, the text layers (live text) and placeholders for images; place
the real images into the placeholders afterwards. Fonts must be installed for the text to match. --script figma reads the
HTML once more in the browser and writes one script for Figma's use_figma tool that builds every format of the campaign:
live text, colour variables, text styles, the sign-off as a component. Pictures follow with upload_assets.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, expand, export_stem, read_layout  # noqa: E402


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


def figma(layouts, campaign: str) -> tuple[str, list[str]]:
    """One script for use_figma: the campaign's formats as data, then figma_kit.js. Also says what can't be taken over."""
    from urllib.parse import urlsplit
    from urllib.request import url2pathname

    from playwright.sync_api import sync_playwright
    from render import launch_browser, ratio_name
    here, out, said = Path(__file__).resolve().parent, [], []
    with sync_playwright() as p:
        b = launch_browser(p)
        for f in layouts:
            L = read_layout(f)
            if L.get("app") == "photoshop":
                raise ValueError(f"{f} is a Photoshop design: Figma is built from an HTML ad")
            html, job = Path(L.get("source", "")), Path(f).resolve().parent.parent
            html = next((x for x in (html, job / html, job / "designs" / html.name) if x.is_file()), None)
            if not html:
                raise FileNotFoundError(2, f"the HTML behind {f} is gone; render it again", L.get("source", ""))
            w, h, frame = L["canvas"]["w"], L["canvas"]["h"], spec(L)["frame"]
            pg = b.new_page(viewport={"width": w, "height": h})
            size = f"d.dataset.format='{w}x{h}';d.dataset.ratio='{ratio_name(w, h)}';d.style.setProperty('--w','{w}px');d.style.setProperty('--h','{h}px')"
            pg.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>{{const d=document.documentElement;{size}}});")
            pg.goto(html.resolve().as_uri(), wait_until="load")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(200)
            got, seen = pg.evaluate((here / "figma_read.js").read_text(encoding="utf-8").split("\n", 2)[2]), {}
            for l in got["layers"]:
                n = seen[l["name"]] = seen.get(l["name"], 0) + 1
                l["name"] += f" {n}" if n > 1 else ""
                if l.get("src", "").startswith("file:"):
                    l["src"] = Path(url2pathname(urlsplit(l["src"]).path)).as_posix()
                for k in [k for k, v in l.items() if v is None or k in ("italic", "radius") and not v or k == "opacity" and v == 1]:
                    del l[k]
            said += [f"{w}x{h}: {x['layer']}: {x['why']}" + (f" ({n} times)" if n > 1 else "") for x, n in
                     ((x, got["left"].count(x)) for i, x in enumerate(got["left"]) if x not in got["left"][:i])]
            out.append({"campaign": campaign, "format": f"{w}x{h}", "direction": re.sub(r"-\d+x\d+$", "", frame["name"]), "left": got["left"],
                        "frame": {**frame, "background": got["background"]}, "layers": got["layers"]})
            pg.close()
        b.close()
    kit = "\n".join(x for x in (here / "figma_kit.js").read_text(encoding="utf-8").splitlines() if x.strip() and not x.strip().startswith("//"))
    return f"const SPEC = {json.dumps(out, ensure_ascii=False, separators=(',', ':'))};\n{kit}\n", said


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("layout", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--script", choices=["photoshop", "figma"])
    ap.add_argument("--campaign", help="names the page, the section, the variables and the styles in Figma")
    a = ap.parse_args()
    if a.script == "figma":
        if not a.campaign or not a.out:
            raise ValueError("Figma needs --campaign \"name\" and --out designs/<name>.figma.js")
        code, said = figma(expand(a.layout), a.campaign)
        Path(a.out).write_text(code, encoding="utf-8")
        print(f"wrote {a.out}: {len(code):,} characters" + (": too long for one use_figma call (50,000); give fewer formats at a time" if len(code) > 50_000 else ", one use_figma call"))
        for x in said:
            print(f"   can't be taken over, make it in Figma or place it as a picture: {x}")
        return
    if len(a.layout) > 1:
        raise ValueError("one layout at a time, except for --script figma")
    S = spec(read_layout(a.layout[0]))
    txt = jsx(S) if a.script else json.dumps(S, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(txt, encoding="utf-8")
        print(f"wrote {a.out}: {len(S['layers'])} layers")
    else:
        print(txt)


if __name__ == "__main__":
    cli(main)
