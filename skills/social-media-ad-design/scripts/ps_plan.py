#!/usr/bin/env python3
"""Photoshop adapter: turn an approved render into a native Photoshop build, check it, and revise only what changed.

Works with the photoshop-mcp server (github.com/alisaitteke/photoshop-mcp, MIT, by Ali Sait Teke). This script makes
no Photoshop calls itself: it writes the exact tool calls for the agent to make, so the plan costs no model tokens to
work out and the same design always gives the same build.

  py ps_plan.py plan exports/x.layout.json [--tools tools.txt] [--fonts fonts.txt] [--font-map "Young Serif=Georgia"]
                     [--out designs/x.ps-plan.json] [--psd designs/x.psd]
  py ps_plan.py revise exports/old.layout.json exports/new.layout.json      only the layers that changed
  py ps_plan.py verify exports/x.ps-plan.json layers.json                     the layer list Photoshop reports vs the plan
  py ps_plan.py fidelity exports/x.png designs/x-photoshop.png                 pixels of Photoshop's export vs the render

--tools: a file listing the tool names the connected server offers (one per line, or the JSON of a tool listing).
Steps whose tool is missing are kept out of the plan and listed as fallbacks, so nothing unsupported is claimed.
--fonts: the font names Photoshop lists (photoshop_list_fonts output saved to a file). Fonts not in it are reported
before any layer is made: a missing font makes Photoshop fall back silently and drop the colour and text box (tested
in Photoshop 2027). Install them with photoshop_install_font, or map them with --font-map and tell the user.
Render with render.py --art first: the plan then places the drawings and shapes as one artwork layer under live text,
so the PSD matches the render. Without it only the background colour, images and text are rebuilt.
Run the calls in order; each step's "after" tells you what to check. Pixel sizes: documents are 72 dpi, so point
sizes equal pixel sizes.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, read_json, read_layout  # noqa: E402
from layer_spec import spec  # noqa: E402

ALIGN = {"left": "LEFT", "start": "LEFT", "center": "CENTER", "centre": "CENTER", "right": "RIGHT", "end": "RIGHT"}


def rgb(hexs):
    h = hexs.lstrip("#")
    return {"red": int(h[0:2], 16), "green": int(h[2:4], 16), "blue": int(h[4:6], 16)}


def background(layout_path: Path):
    png = layout_path.with_name(layout_path.name.replace(".layout.json", ".png"))
    try:
        from PIL import Image
        im = Image.open(png).convert("RGB")
        w, h = im.size
        px = [im.getpixel(p) for p in ((3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4))]
        return max(set(px), key=px.count)
    except Exception:
        return None


def with_ids(layers):
    """Stable layer ids: role + count ("headline-1"). Revisions find layers by id, so changing a headline's text
    doesn't lose track of its layer."""
    n = {}
    for l in layers:
        role = l["name"].split(" / ")[0].replace(" ", "-")
        n[role] = n.get(role, 0) + 1
        l["id"] = f"{role}-{n[role]}"
        label = l["text"][:24] if l["type"] == "text" else Path(l["src"]).stem
        l["name"] = f"{l['id']} | {label}"
    return layers


def merge_runs(layers):
    """A styled phrase inside a line (an <em>, a coloured word) becomes a range of its parent's text layer,
    not a second overlapping layer."""
    texts = [l for l in layers if l["type"] == "text"]
    drop = set()
    for c in texts:
        for p_ in texts:
            if p_ is c or id(p_) in drop:
                continue
            inside = (p_["x"] - 2 <= c["x"] and p_["y"] - 2 <= c["y"] and c["x"] + c["w"] <= p_["x"] + p_["w"] + 2
                      and c["y"] + c["h"] <= p_["y"] + p_["h"] + 2)
            at = p_["text"].find(c["text"]) if inside and len(c["text"]) < len(p_["text"]) else -1
            if at >= 0:
                r = {"from": at, "to": at + len(c["text"])}
                if c["colour"] != p_["colour"]:
                    r.update(rgb(c["colour"]))
                if c.get("font") != p_.get("font") or c.get("weight") != p_.get("weight"):
                    r["fontName"] = ps_font(c["font"] or "Arial", c.get("weight"))
                if c.get("size") != p_.get("size"):
                    r["fontSize"] = c["size"]
                if len(r) > 2:
                    p_.setdefault("ranges", []).append(r)
                drop.add(id(c))
                break
    return [l for l in layers if id(l) not in drop]


def natural_size(p: Path):
    try:
        from PIL import Image
        with Image.open(p) as im:
            return im.size
    except Exception:
        return None


WEIGHT = {100: "Thin", 200: "ExtraLight", 300: "Light", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}


def ps_font(family, weight):
    """Family + CSS weight -> the PostScript name Photoshop expects (Inter 800 -> Inter-ExtraBold)."""
    try:
        w = WEIGHT.get(int(round(int(weight) / 100) * 100)) if weight else None
    except (TypeError, ValueError):
        w = None
    return f"{family.replace(' ', '')}-{w}" if w else family


def text_args(l):
    a = {"text": l["text"], "x": l["x"], "y": round(l["y"] + (l["size"] or 24) * .8), "fontSize": l["size"] or 24,
         "fontName": ps_font(l["font"] or "Arial", l.get("weight")), "tracking": round((l.get("tracking") or 0) * 1000), **rgb(l["colour"])}
    if "\n" in l["text"] or l["h"] > (l["size"] or 24) * 1.6:  # more than one line: a paragraph box keeps the rag
        a.update(kind="paragraph", box_width=l["w"] + 8, box_height=l["h"] + 8)  # y stays the first baseline (measured in Photoshop 2027)
    if l.get("leading"):
        try:
            a["leading"] = round(float(re.sub(r"[^\d.]", "", str(l["leading"]))))
        except ValueError:
            pass
    if l.get("align") in ALIGN:
        a["alignment"] = ALIGN[l["align"]]
        if a.get("kind") != "paragraph":  # point text hangs from its anchor: right edge for RIGHT, middle for CENTER
            a["x"] = l["x"] + l["w"] if a["alignment"] == "RIGHT" else l["x"] + l["w"] // 2 if a["alignment"] == "CENTER" else l["x"]
    return a


def steps_for(layout_path: Path, psd: str | None):
    L = read_layout(layout_path)
    S = spec(L)
    S["layers"] = merge_runs(S["layers"])
    with_ids(S["layers"])
    src_dir = (layout_path.parent.parent / Path(L.get("source", "")).parent) if L.get("source") else layout_path.parent
    st = [{"tool": "photoshop_ping", "args": {}, "why": "connection"},
          {"tool": "photoshop_list_fonts", "args": {}, "why": "fonts",
           "after": "every font in 'fonts_needed' must be listed; install missing ones with photoshop_install_font or stop and say which"},
          {"tool": "photoshop_create_document", "args": {"width": S["frame"]["w"], "height": S["frame"]["h"], "resolution": 72, "colorMode": "RGB"},
           "after": "use the returned document.id as document_id on every later call; never touch the user's other open documents"}]
    art = layout_path.with_name(layout_path.name.replace(".layout.json", "-art.png"))
    bg = None if art.exists() else background(layout_path)
    if art.exists():  # drawings, shapes and backgrounds as one smart object; the text above stays live
        st += [{"tool": "photoshop_place_image", "args": {"filePath": str(art.resolve()), "x": 0, "y": 0}},
               {"tool": "photoshop_rename_layer", "args": {"name": "artwork | everything but live text"}},
               {"tool": "photoshop_set_layer_locked", "args": {"locked": True}, "optional": True}]
    if bg:
        st += [{"tool": "photoshop_create_layer", "args": {"name": "background / field"}},
               {"tool": "photoshop_fill_layer", "args": {"red": bg[0], "green": bg[1], "blue": bg[2]}},
               {"tool": "photoshop_set_layer_locked", "args": {"locked": True}, "optional": True}]
    for l in S["layers"]:
        if l["type"] == "image":
            p = (src_dir / l["src"]).resolve()
            st.append({"tool": "photoshop_place_image", "args": {"filePath": str(p), "x": l["x"], "y": l["y"]},
                       "after": f"bounds must be {l['w']}x{l['h']} at ({l['x']}, {l['y']})", "exists": p.exists()})
            nat = natural_size(p)
            if nat and abs(nat[0] - l["w"]) > 1:  # placed images keep their own size; scale from the top-left to the box
                st.append({"tool": "photoshop_scale_layer", "args": {"scalePercent": round(l["w"] / nat[0] * 100, 3), "centerAnchor": False}})
            st += [{"tool": "photoshop_rename_layer", "args": {"name": l["name"]}},
                   {"tool": "photoshop_convert_to_smart_object", "args": {"layer_name": l["name"]}, "optional": True}]
        else:
            st += [{"tool": "photoshop_create_text_layer", "args": text_args(l)},
                   {"tool": "photoshop_rename_layer", "args": {"name": l["name"]}}]
            if l.get("ranges"):
                st.append({"tool": "photoshop_set_text_ranges", "args": {"ranges": l["ranges"]}})
            if l.get("opacity", 1) < 1:
                st.append({"tool": "photoshop_set_layer_opacity", "args": {"opacity": round(l["opacity"] * 100)}})
    st.append({"tool": "photoshop_get_preview", "args": {"max_dimension_px": 1080},
               "after": "compare with the HTML render side by side; fix any layer more than a few pixels off or in the wrong font"})
    if psd:
        st.append({"tool": "photoshop_save_document", "args": {"path": psd, "format": "PSD"}})
        st.append({"tool": "photoshop_export_as", "args": {"path": psd.rsplit(".", 1)[0] + ".png", "format": "PNG"}})
    fonts = sorted({l["font"] for l in S["layers"] if l["type"] == "text" and l["font"]})
    return S, st, fonts


def available(path):
    if not path:
        return None
    t = Path(path).read_text(encoding="utf-8")
    return set(re.findall(r"photoshop_[a-z_]+", t))


def cmd_plan(a):
    S, st, fonts = steps_for(Path(a.layout), a.psd)
    fallback = []
    fmap = dict(x.split("=", 1) for x in (a.font_map or "").split(";") if "=" in x)
    for s in st:
        fn = s["args"].get("fontName") if s["tool"] == "photoshop_create_text_layer" else None
        if fn:
            fam, _, w = fn.partition("-")
            src = next((k for k in fmap if k.replace(" ", "") == fam or k == fn), None)
            if src:
                s["args"]["fontName"] = fmap[src].replace(" ", "") + ("-" + w if w else "") if w else fmap[src]
    if fmap:
        fallback.append("font substitution changes widths and line breaks: run ps_plan.py fidelity on the export and fix the boxes it names")
    fonts = sorted({fmap.get(f, f) for f in fonts})
    if a.fonts:
        listed = Path(a.fonts).read_text(encoding="utf-8").lower()
        missing = [f for f in fonts if f.lower() not in listed and f.replace(" ", "").lower() not in listed]
        if missing:
            sys.exit("STOP: Photoshop doesn't have " + ", ".join(missing) + ". Install with photoshop_install_font, "
                     "or rerun with --font-map \"Name=Installed font\" and tell the user about the substitution.")
    have = available(a.tools)
    plan = []
    for s in st:
        if have is not None and s["tool"] not in have:
            fallback.append(f"{s['tool']} not offered by the connected server: "
                + ("skip it" if s.get("optional") else "use photoshop_execute_script, or finish this step by hand and say so"))
            continue
        plan.append(s)
    missing_imgs = [s["args"]["filePath"] for s in plan if s.get("exists") is False]
    out = {"frame": S["frame"], "fonts_needed": fonts, "calls": len(plan), "steps": plan, "fallbacks": fallback,
           "missing_images": missing_imgs, "layers": [l["name"] for l in S["layers"]],
           "credit": "Photoshop execution through photoshop-mcp by Ali Sait Teke (MIT)"}
    txt = json.dumps(out, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(txt, encoding="utf-8")
        print(f"wrote {a.out}: {len(plan)} calls, {len(S['layers'])} layers, fonts {', '.join(fonts) or 'none'}"
              + (f"; {len(fallback)} fallbacks" if fallback else "") + (f"; MISSING images {missing_imgs}" if missing_imgs else ""))
    else:
        print(txt)


def cmd_revise(a):
    """Change only what differs, found by stable id: text, font, size, colour, tracking, leading, alignment, box,
    opacity, position, image size and image source. Everything else in the PSD stays as it is."""
    def load(f):
        return {l["id"]: l for l in with_ids(merge_runs(spec(read_layout(f))["layers"]))}
    old, new = load(a.old), load(a.new)
    steps = []
    for i, l in new.items():
        o = old.get(i)
        if o is None:
            steps.append({"layer": l["name"], "do": "add", "note": "build this layer with the steps ps_plan.py plan gives for it"})
            continue
        ch = []
        if l["type"] == "text":
            if l["text"] != o["text"]:
                ch.append({"tool": "photoshop_update_text_content", "args": {"text": l["text"]}})
                if l.get("ranges"):  # measured in Photoshop 2027: new text loses its coloured/bold ranges
                    ch.append({"tool": "photoshop_set_text_ranges", "args": {"ranges": l["ranges"]}})
            na, oa = text_args(l), text_args(o)
            style = {k: na[k] for k in ("fontName", "fontSize", "tracking", "leading", "alignment", "box_width", "box_height", "red", "green", "blue")
                     if k in na and na.get(k) != oa.get(k)}
            if style:
                ch.append({"tool": "photoshop_set_text_style", "args": style})
            if l.get("opacity", 1) != o.get("opacity", 1):
                ch.append({"tool": "photoshop_set_layer_opacity", "args": {"opacity": round(l.get("opacity", 1) * 100)}})
        else:
            if l["src"] != o["src"]:
                ch.append({"tool": "photoshop_replace_smart_object_contents", "args": {"filePath": l["src"]},
                           "note": "keeps the transform and smart filters"})
            if abs(l["w"] - o["w"]) > 1:
                ch.append({"tool": "photoshop_scale_layer", "args": {"scalePercent": round(l["w"] / o["w"] * 100, 3), "centerAnchor": False}})
        if (l["x"], l["y"]) != (o["x"], o["y"]):
            ch.append({"tool": "photoshop_move_layer", "args": {"deltaX": l["x"] - o["x"], "deltaY": l["y"] - o["y"]}})
        if ch:
            if l["name"] != o["name"]:
                ch.append({"tool": "photoshop_rename_layer", "args": {"name": l["name"]}})
            steps.append({"layer": o["name"], "do": "change",
                          "calls": [{"tool": "photoshop_select_layer_by_name", "args": {"name": o["name"]}}] + ch})
    for i, o in old.items():
        if i not in new:
            steps.append({"layer": o["name"], "do": "hide", "calls": [
                {"tool": "photoshop_select_layer_by_name", "args": {"name": o["name"]}},
                {"tool": "photoshop_set_layer_visibility", "args": {"visible": False}}],
                "note": "hidden, not deleted: revisions stay non-destructive"})
    if steps:
        steps.append({"do": "check", "calls": [{"tool": "photoshop_get_preview", "args": {"max_dimension_px": 540}},
                      {"tool": "photoshop_export_as", "args": {"path": "<x>-photoshop.png", "format": "PNG"}}],
                      "note": "then ps_plan.py fidelity <new render>.png <x>-photoshop.png: reflowed text can run into the layer below"})
    print(json.dumps({"changed_layers": sum(s["do"] == "change" for s in steps), "added": sum(s["do"] == "add" for s in steps),
                      "untouched_layers": sum(1 for i in new if i in old) - sum(s["do"] == "change" for s in steps),
                      "calls": sum(len(s.get("calls", [])) for s in steps), "steps": steps}, ensure_ascii=False, indent=1))


def cmd_fidelity(a):
    """Compare Photoshop's export with the approved render, pixel by pixel, in a 6×6 grid."""
    import numpy as np
    from PIL import Image
    ims = [Image.open(f).convert("RGB") for f in (a.reference, a.result)]
    (w, h), (W, H) = (im.size for im in ims)
    if abs(w * H - W * h) > .005 * w * H:
        sys.exit(f"FAIL  different shapes: {w}x{h} vs {W}x{H}")
    ims = [np.asarray(im.resize((540, max(6, round(540 * h / w))))).astype(float) / 255 for im in ims]
    d = np.abs(ims[0] - ims[1]).mean(2)
    H, W = d.shape
    cells = [(d[r * H // 6:(r + 1) * H // 6, c * W // 6:(c + 1) * W // 6].mean(), r, c) for r in range(6) for c in range(6)]
    worst = sorted(cells, reverse=True)[:3]
    ok = d.mean() <= a.max_mean and worst[0][0] <= a.max_cell
    print(f"{'PASS' if ok else 'FAIL'}  mean difference {d.mean():.3f} (max {a.max_mean}), worst area {worst[0][0]:.3f} (max {a.max_cell})")
    for v, r, c in worst:
        if v > a.max_cell / 2:
            print(f"   differs at rows {r * 100 // 6}–{(r + 1) * 100 // 6}% , columns {c * 100 // 6}–{(c + 1) * 100 // 6}%: {v:.3f}")
    sys.exit(0 if ok else 1)


def cmd_verify(a):
    plan = read_json(a.plan)
    if not isinstance(plan, dict) or not isinstance(plan.get("layers"), list):
        sys.exit(f"error: {a.plan} is not a plan; ps_plan.py plan writes <name>.ps-plan.json")
    got = read_json(a.layers)
    names = set(re.findall(r'"name"\s*:\s*"([^"]+)"', json.dumps(got, ensure_ascii=False)))
    ids = {n.split(" | ")[0] for n in names}
    missing = [n for n in plan["layers"] if n not in names and n.split(" | ")[0] not in ids]
    print(("PASS" if not missing else "FAIL") + f"  {len(plan['layers']) - len(missing)}/{len(plan['layers'])} planned layers found")
    for n in missing:
        print(f"   missing: {n}")
    sys.exit(1 if missing else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("plan"); p.add_argument("layout"); p.add_argument("--tools"); p.add_argument("--fonts"); p.add_argument("--font-map"); p.add_argument("--out"); p.add_argument("--psd")
    r = s.add_parser("revise"); r.add_argument("old"); r.add_argument("new")
    v = s.add_parser("verify"); v.add_argument("plan"); v.add_argument("layers")
    f = s.add_parser("fidelity"); f.add_argument("reference"); f.add_argument("result")
    f.add_argument("--max-mean", type=float, default=.04); f.add_argument("--max-cell", type=float, default=.15)
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    cli(main)
