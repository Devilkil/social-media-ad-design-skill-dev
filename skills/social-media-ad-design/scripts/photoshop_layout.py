#!/usr/bin/env python3
"""Turn what photoshop_kit.jsx exported from a PSD into final PNGs and the same layout map render.py makes from HTML,
so every check works on an ad that was built in Photoshop. check.py design calls this for .psd files.

  py photoshop_layout.py <job>/designs/tin-1080x1350.psd [--out <job>/exports]

photoshop_kit.jsx leaves three pictures and a list of layers in <job>/exports/photoshop/: the ad, the ad without its live
text, and the text alone. Contrast is measured at the letters themselves, on Photoshop's own pixels.
"""
from __future__ import annotations

import argparse
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SIZE_IN_NAME, cli, export_stem, parse_format, read_json, sizes_for, slide_of, write_whole  # noqa: E402
from visual_analysis import read_letters  # noqa: E402

ROLES = {"headline", "body", "sub", "cta", "logo", "product", "legal", "price", "offer", "eyebrow", "caption"}
TAG = re.compile(r"\[(bleed|overlap|art)\]", re.I)
WEIGHTS = [("extralight", 200), ("ultralight", 200), ("semilight", 300), ("extrabold", 800), ("ultrabold", 800), ("semibold", 600), ("demibold", 600),
           ("demi", 600), ("hairline", 100), ("thin", 100), ("light", 300), ("medium", 500), ("heavy", 800), ("black", 900), ("bold", 700)]
KIT = Path(__file__).resolve().parent / "photoshop_kit.jsx"


def how(psd: Path) -> str:
    return (f"with {psd.name} open and in front, run in photoshop_execute_script: "
            f"$.evalFile(File(\"{KIT.as_posix()}\")); return smad.again();")


def flaw(d, pics: dict) -> str:
    """What is missing or damaged in an export, or ''. A full disk or a stopped script can leave half of one."""
    num = lambda v: isinstance(v, (int, float)) and v == v  # noqa: E731
    if not num(d["w"]) or not num(d["h"]) or not isinstance(d["layers"], list) or not isinstance(d["problems"], list):
        return "the layer list"
    for l in d["layers"]:
        ok = isinstance(l, dict) and isinstance(l.get("box"), list) and len(l["box"]) == 4 and all(map(num, l["box"]))
        if ok and l.get("kind") == "text":
            ok = isinstance(l.get("text"), str) and bool(l.get("runs")) and all(num(r.get("size")) and r["size"] > 0 for r in l["runs"])
        if not ok:
            return f"layer {l.get('name') if isinstance(l, dict) else l}"
    need = ["real"] + (["bare", "text"] if any(l["kind"] == "text" for l in d["layers"]) else [])
    return next((f"the picture '{k}'" for k in need if k not in pics or pics[k].shape[:2] != (round(d["h"]), round(d["w"]))), "")


@lru_cache(maxsize=1)
def load(psd: Path) -> tuple[dict, dict]:
    """The layer list and the three pictures, or an error that says how to export them again."""
    from PIL import Image
    folder = psd.parent.parent / "exports" / "photoshop"
    info = folder / f"{psd.stem}.json"
    if not info.is_file():
        raise ValueError(f"{psd.name} has no export for the checks yet: {how(psd)}")
    try:
        d = read_json(info)
    except ValueError:
        d = None
    if not isinstance(d, dict) or not {"w", "h", "layers", "problems", "bytes"} <= d.keys():
        raise ValueError(f"the export of {psd.name} is damaged (the layer list): {how(psd)}")
    st = psd.stat()
    if d["bytes"] != st.st_size or info.stat().st_mtime < st.st_mtime - 2:
        raise ValueError(f"{psd.name} was saved again after its last export: {how(psd)}")
    pics = {}
    for k, end in (("real", ""), ("bare", "-bare"), ("text", "-text")):
        f = folder / f"{psd.stem}{end}.png"
        try:
            with Image.open(f) as im:
                pics[k] = np.asarray(im.convert("RGB"))
        except OSError:  # missing or unreadable: flaw() says so if it is needed
            pass
    if isinstance(d["layers"], list):
        d["layers"] = [l for l in d["layers"] if not (isinstance(l, dict) and l.get("kind") == "text" and l.get("text") == "")]  # an empty text layer draws nothing
    if flaw(d, pics):
        raise ValueError(f"the export of {psd.name} is damaged or incomplete ({flaw(d, pics)}): {how(psd)}")
    return d, pics


def sizes(psd: Path) -> list[str]:
    """The size in the file's name (a slide each for tin-1080x1350x4.psd), or the document's own."""
    return sizes_for(psd, [psd], []) if SIZE_IN_NAME.search(psd.stem) else ["{w:.0f}x{h:.0f}".format(**load(psd.resolve())[0])]


def role_of(name: str, groups: list[str]) -> str:
    """'headline-1 | sold out' is a headline; a text layer in a group called 'logo' belongs to the logo."""
    for n in [name, *reversed(groups)]:
        m = re.match(r"\s*([a-z]+)", n.lower())
        if m and m[1] in ROLES:
            return m[1]
    return ""


def weight_of(style: str) -> int:
    s = re.sub(r"[^a-z]", "", style.lower())
    return next((w for k, w in WEIGHTS if k in s), 400)


def cover_of(text: np.ndarray, mark: int) -> np.ndarray:
    """How much of each pixel the letters of one layer fill. Neighbouring layers were written in different colours."""
    g = text[..., 1].astype(np.int32)  # 255 x 255 doesn't fit 16 bits
    return np.where(np.abs(text[..., 0] - g * mark // 255) <= 14, g, 0)


def hidden(real, bare, cover, size: float) -> float:
    """Share of the letter-sized patches where the letters should be and nothing changes in the ad."""
    core = cover > 215
    same = core & (np.abs(real.astype(np.int16) - bare.astype(np.int16)).max(axis=2) < 6)
    w, h, n, gone = max(6, round(size * .5)), max(8, round(size)), 0, 0
    for y in range(0, core.shape[0], h):
        for x in range(0, core.shape[1], w):
            c = int(core[y:y + h, x:x + w].sum())
            if c >= .06 * w * h:
                n += 1
                gone += same[y:y + h, x:x + w].sum() > .75 * c
    return round(gone / n, 3) if n else 0.0


def page(psd: Path, fmt: str, out: Path) -> Path:
    """One slide (or the whole ad): its PNG and its layout map."""
    from PIL import Image
    d, pics = load(psd)
    size, slide, slides = slide_of(fmt)
    w, h = parse_format(size)
    k = d["h"] / h
    if abs(d["w"] - w * slides * k) > 1:
        raise ValueError(f"{psd.name} is {d['w']:.0f}x{d['h']:.0f}, but its name says {slides if slides > 1 else 'one'} of {size}")
    x0, W, H = round((slide - 1) * w * k), round(w * k), round(h * k)
    view = {n: a[:, x0:x0 + W] for n, a in pics.items()}
    elements, images, pictures, texts, problems = [], [], [], [], list(d["problems"])

    def local(b):
        return {"x": round(b[0] / k - (slide - 1) * w, 1), "y": round(b[1] / k, 1), "w": round(b[2] / k, 1), "h": round(b[3] / k, 1)}
    for i, l in enumerate(d["layers"]):
        b, groups = local(l["box"]), l.get("groups", [])
        lost = l["kind"] == "text" and slide == 1 and (l["box"][0] >= d["w"] or l["box"][0] + l["box"][2] <= 0)  # beside the whole picture: say so once
        if not lost and (b["x"] >= w or b["x"] + b["w"] <= 0) or not b["w"] or not b["h"]:
            continue  # on another slide
        tags = {t.lower() for t in TAG.findall(" ".join([l["name"], *groups]))}
        role = role_of(l["name"], groups)
        if l["kind"] == "text":
            big = max(l["runs"], key=lambda r: r["size"], default={"size": 0, "family": "", "style": "", "tracking": 0, "leading": None, "caps": False, "color": None})
            c, px = big["color"] or [0, 0, 0], big["size"] / k
            say = " ".join((l["text"].upper() if big["caps"] else l["text"]).split())
            line = (big["leading"] or big["size"] * 1.2) / k
            e = {"kind": "text", "id": i, "parent": None, "role": role, "text": say[:200], "box": b, "font_size": round(px, 2), "font_family": big["family"],
                 "stack": big["family"], "font_weight": str(weight_of(big["style"])), "color": f"rgba({c[0]}, {c[1]}, {c[2]}, 1)", "opacity": l["opacity"], "blur": 0,
                 "align": l.get("align", "left"), "bleed": "bleed" in tags, "svg": False, "tracking": big["tracking"], "line_height": round(line, 2),
                 "lines": max(l["text"].strip().count("\n") + 1, round(b["h"] / line)), "overlap_ok": "overlap" in tags, "art": "art" in tags, "clipped": bool(l.get("cut")),
                 "reach": [b["y"], b["y"] + b["h"]], "under_box": 0, "words": len(say.split())}
            ys = slice(max(0, int(b["y"] * k) - 2), min(H, int((b["y"] + b["h"]) * k) + 3))
            xs = slice(max(0, int(b["x"] * k) - 2), min(W, int((b["x"] + b["w"]) * k) + 3))
            inside = xs.stop > xs.start and ys.stop > ys.start
            cover = cover_of(view["text"][ys, xs], l.get("mark", 255))
            got = read_letters(view["real"][ys, xs], view["bare"][ys, xs], cover, big["size"]) if inside else None
            if got:
                ix, iy, iw, ih = got.pop("ink")
                e["measured"] = {"visible": True, "ink": {"x": round((xs.start + ix) / k, 1), "y": round((ys.start + iy) / k, 1), "w": round(iw / k, 1), "h": round(ih / k, 1)},
                                 "hidden_letters": hidden(view["real"][ys, xs], view["bare"][ys, xs], cover, big["size"]), **got}
            else:
                e["measured"] = {"visible": False}
            elements.append(e)
            if inside:
                texts.append((e, l.get("mark", 255), big["size"], xs, ys))
            for r in l["runs"]:  # smaller words inside the same layer are checked for size on their own
                if r["size"] < big["size"] * .97 and l["text"][r["from"]:r["to"]].strip():
                    elements.append({**e, "id": f"{i}.{r['from']}", "parent": i, "text": " ".join(l["text"][r["from"]:r["to"]].split()), "font_size": round(r["size"] / k, 2), "words": 0})
        elif l["kind"] == "image":
            images.append({"src": l["name"], "box": b})
            if isinstance(l.get("scale"), list):
                pictures.append({"name": f'"{l["name"]}"', "scale": [round(v / k, 3) for v in l["scale"]], "art": "art" in tags})
            if l.get("words", "") is None:
                problems.append({"kind": "smart object", "what": f'"{l["name"]}" can\'t be opened (its file is missing?), so words inside it were not read'})
            for n, line in enumerate((l.get("words") or "").splitlines()):  # what it says is copy too, but its letters can't be measured here
                size_in, _, say = line.partition("\t")
                if say.strip() and not any(e.get("inside") and e["text"] == say.strip() for e in elements):
                    elements.append({"kind": "text", "id": f"{i}.in{n}", "parent": None, "role": role, "text": say.strip()[:200], "box": b, "art": "art" in tags, "inside": l["name"],
                                     "font_size": round(float(size_in) * max(l.get("scale") or [1]) / k, 2), "words": 0})
        if role and not any(role_of(g, []) == role for g in groups):  # the group stands for its parts
            elements.append({"kind": "role", "role": role, "box": b, "bleed": "bleed" in tags})
    hits = []
    for i, (a, ma, sa, xa, ya) in enumerate(texts):  # letters touching letters
        for z, mz, sz, xz, yz in texts[i + 1:]:
            r = max(1, round(min(sa, sz) * .06))
            xs, ys = slice(max(0, max(xa.start, xz.start) - r), min(xa.stop, xz.stop) + r), slice(max(0, max(ya.start, yz.start) - r), min(ya.stop, yz.stop) + r)
            if ma == mz or xs.stop <= xs.start or ys.stop <= ys.start:
                continue
            grown = cover_of(view["text"][ys, xs], ma) > 128
            m = grown.copy()
            for n in range(1, r + 1):
                grown[n:] |= m[:-n]; grown[:-n] |= m[n:]; grown[:, n:] |= m[:, :-n]; grown[:, :-n] |= m[:, n:]
            if int((grown & (cover_of(view["text"][ys, xs], mz) > 128)).sum()) > 4:
                hits.append({"a": a["text"][:40], "b": z["text"][:40], "ok": a["overlap_ok"] or z["overlap_ok"]})
    out.mkdir(parents=True, exist_ok=True)
    png = out / f"{export_stem(psd.stem, fmt)}.png"
    Image.fromarray(view["real"]).save(png)
    import json
    write_whole(png.with_suffix(".layout.json"), json.dumps({
        "app": "photoshop", "canvas": {"w": w, "h": h}, "elements": elements, "images": images, "pictures": pictures, "overlaps": hits,
        "problems": [p for n, p in enumerate(problems) if p not in problems[:n]], "format": size, **({"slide": [slide, slides]} if slides > 1 else {}),
        "source": str(psd), "scale": k, "deps": []}, ensure_ascii=False, indent=1))
    return png


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("psd", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if not a.psd.is_file():
        raise FileNotFoundError(2, "missing", str(a.psd))
    for fmt in sizes(a.psd):
        print(page(a.psd.resolve(), fmt, a.out or a.psd.resolve().parent.parent / "exports"))


if __name__ == "__main__":
    cli(main)
