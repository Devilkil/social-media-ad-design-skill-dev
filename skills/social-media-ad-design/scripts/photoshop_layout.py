#!/usr/bin/env python3
"""Turn what photoshop_kit.jsx exported from a PSD into final PNGs and the same layout map render.py makes from HTML,
so every check works on an ad that was built in Photoshop. check.py design calls this for .psd files.

  py photoshop_layout.py <job>/designs/tin-1080x1350.psd [--out <job>/exports]

photoshop_kit.jsx leaves three pictures and a list of layers in <job>/exports/photoshop/: the ad, the ad without its live
text, and the text alone. Contrast is measured at the letters themselves, on Photoshop's own pixels.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import SIZE_IN_NAME, cli, export_stem, parse_format, read_json, sizes_for, slide_of, write_whole  # noqa: E402
from visual_analysis import read_letters  # noqa: E402

ROLES = {"headline", "body", "sub", "cta", "logo", "product", "legal", "price", "offer", "eyebrow", "caption", "icon"}
TAG = re.compile(r"\[(bleed|overlap|faint|art|outline|glow)\]", re.I)
WEIGHTS = [("extralight", 200), ("ultralight", 200), ("semilight", 300), ("extrabold", 800), ("ultrabold", 800), ("semibold", 600), ("demibold", 600),
           ("demi", 600), ("hairline", 100), ("thin", 100), ("light", 300), ("medium", 500), ("heavy", 800), ("black", 900), ("bold", 700)]
KIT = Path(__file__).resolve().parent / "photoshop_kit.jsx"


# One script in the Photoshop that is already open. Neither command starts Photoshop. While it works for another chat it turns
# calls away without running them (RPC_E_SERVERCALL_RETRYLATER, RPC_E_CALL_REJECTED), so asking again is safe.
WINDOWS = ("$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
           "try { $ps=[Runtime.InteropServices.Marshal]::GetActiveObject('Photoshop.Application') } catch { exit 3 }; "
           "$until=(Get-Date).AddSeconds([int]$env:SMAD_WAIT); while ($true) { "
           "try { [System.__ComObject].InvokeMember('DoJavaScript',[Reflection.BindingFlags]::InvokeMethod,$null,$ps,@($env:SMAD_JS)); break } "
           "catch { $e=$_.Exception; while ($e.InnerException) { $e=$e.InnerException }; "
           "if (-2147417846,-2147418111 -contains $e.HResult) { if ((Get-Date) -lt $until) { Start-Sleep -Milliseconds 500; continue }; exit 5 }; $e.Message; exit 4 } }")
MAC = """on run argv
if application id "com.adobe.Photoshop" is not running then error "closed" number 3
with timeout of 900 seconds
tell application id "com.adobe.Photoshop" to return do javascript (item 1 of argv)
end timeout
end run"""


def in_photoshop(js: str, seconds: int = 900, wait: int = 240) -> str:
    """Run ExtendScript in the open Photoshop and return its result; wait: seconds to queue behind another chat's work.
    SMAD_PHOTOSHOP=off keeps every script out of it."""
    by_hand = f"or run this with photoshop_execute_script: return {js}"
    if os.environ.get("SMAD_PHOTOSHOP") == "off" or sys.platform not in ("win32", "darwin"):
        raise ValueError(f"Photoshop can't be reached from here: run this on the computer it is open on, {by_hand}")
    cmd = ["powershell", "-NoProfile", "-NonInteractive", "-Command", WINDOWS] if sys.platform == "win32" else ["osascript", "-e", MAC, js]
    # an hourglass nobody sees looks like a hang: after half a minute say what is going on
    done = threading.Event()

    def waiting(since=time.monotonic()):
        while not done.wait(30):
            print(f"still waiting for Photoshop ({time.monotonic() - since:.0f} s): it is drawing, busy with another chat's work, or a dialog is open in its window", file=sys.stderr, flush=True)
    threading.Thread(target=waiting, daemon=True).start()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=seconds, env={**os.environ, "SMAD_JS": js, "SMAD_WAIT": str(wait)})
    except subprocess.TimeoutExpired:
        raise ValueError(f"Photoshop hasn't answered for {seconds} seconds: look at its window, a dialog may be open") from None
    except OSError:
        raise ValueError(f"Photoshop can't be reached from here, {by_hand}") from None
    finally:
        done.set()
    said = (r.stdout or r.stderr).strip()
    if r.returncode == 3 or "(3)" in r.stderr:
        raise ValueError(f"Photoshop isn't open: open it and run this again, {by_hand}")
    if sys.platform == "win32" and r.returncode == 5:
        raise ValueError(f"Photoshop was busy for {wait} seconds: another chat is using it, or a dialog is open in its window. Look, then run this again")
    if r.returncode:
        raise ValueError("Photoshop: " + (" ".join(re.sub(r"^General Photoshop error[^\n]*\n- ", "", said).split())
                         or "it stopped without a word, often because the computer is short of memory. Close what you can and run this again"))
    return said


def like(name: str) -> str:
    """The installed typefaces whose PostScript names come closest: Rockwell-CondensedBold for RockwellCondensed-Bold."""
    from difflib import get_close_matches
    from find_fonts import find
    bare = lambda n: re.sub(r"[^a-z0-9]", "", n.lower())  # noqa: E731
    names = {bare(s["postscript"]): s["postscript"] for styles in find("a")[0].values() for s in styles}
    return ", ".join(names[n] for n in get_close_matches(bare(name), names, 4, .7))


def own_kit(script: Path) -> None:
    """A design names the kit by its full path. After an update or a move of the skill that path is gone: write today's in."""
    for f in script.parent.glob("*.jsx"):
        words = f.read_bytes()
        for old in set(re.findall(rb'File\("([^"]*/photoshop_kit\.jsx)"\)', words)):
            if not Path(old.decode("utf-8", "replace")).is_file():
                was = f.stat()
                f.write_bytes(words := words.replace(old, KIT.as_posix().encode("utf-8")))
                os.utime(f, ns=(was.st_atime_ns, was.st_mtime_ns))  # nothing in the design changed


def build(script: Path) -> str:
    """Draw the PSD a .jsx describes."""
    own_kit(script)
    try:
        return in_photoshop(f"$.evalFile(File({json.dumps(script.resolve().as_posix())}))").split(" Next: ")[0] or f"ran {script.name}"
    except ValueError as e:
        m = re.search(r"font not installed: (.+?)(?= \(|$)", str(e))
        near = like(m[1]) if m else ""
        raise ValueError(f"{e}. Closest: {near}" if near else str(e)) from None


def export_again(psd: Path) -> str:
    """After changes by hand: save the PSD and export it for the checks."""
    return in_photoshop(f"$.evalFile(File({json.dumps(KIT.as_posix())})); smad.again({json.dumps(psd.resolve().as_posix())})").split(" Next: ")[0]


# The generator's star, from its middle, every 5 degrees from a tip (0) to the waist between two tips (45), in parts of the picture's short side.
# Measured on seven pictures with a plain ground, 1817x2272 to 2720x1530: they agree to .0003.
STAR = (.0332, .0280, .0243, .0221, .0202, .0194, .0187, .0182, .0176, .0175)


def shown(words: str) -> tuple[str, str]:
    """(the prompt without the parts that say what should NOT be there, those parts). Told what to leave out, Generative Fill paints bare texture."""
    left = []

    def cut(m):
        left.append(m.group(0).strip(" ,.;"))
        return ""
    kept = re.sub(r"(?:(?<=[.,;])|^)\s*(?:and\s+)?(?:no|not|never|nothing|without|avoid)\b[^.,;]*", cut, words, flags=re.I)
    return re.sub(r"\s*([.,;])(?:\s*[.,;])+", r"\1", kept).strip(" ,;"), "; ".join(left)


def spot(text: str, w: int, h: int) -> list:
    """'1430,1880,160,160' or '79%,83%,9%,7%', with ': words' at the end to put something new there. 'corner' is the star Flow and Gemini
    put in every picture, a sixth of the short side in from the right and from the bottom: its own outline, so that a shoe under it survives."""
    if text.strip().lower() == "corner":
        short = min(w, h)
        x, y, rim = w - short / 6, h - short / 6, max(2, short * .002)
        far = [STAR[min(n % 18, 18 - n % 18)] * short + rim for n in range(72)]
        star = [[round(x + r * math.cos(math.radians(5 * n))), round(y + r * math.sin(math.radians(5 * n)))] for n, r in enumerate(far)]
        r = far[0]
        return [round(x - r), round(y - r), round(2 * r), round(2 * r), "", star]
    where, _, words = text.partition(":")
    parts = [p.strip() for p in where.split(",")]
    try:
        v = [float(p[:-1]) / 100 * full if p.endswith("%") else float(p) for p, full in zip(parts, (w, h, w, h))]
    except ValueError:
        v = []
    if len(parts) != 4 or len(v) != 4:
        raise ValueError(f"a spot is x,y,width,height in the picture's pixels or per cent, for example 79%,83%,9%,7%; got '{text}'")
    x0, y0, x1, y1 = max(0, v[0]), max(0, v[1]), min(w, v[0] + v[2]), min(h, v[1] + v[3])
    if x1 - x0 < 4 or y1 - y0 < 4:
        raise ValueError(f"'{text}' lies outside the picture, which is {w} by {h}")
    return [round(x0), round(y0), round(x1 - x0), round(y1 - y0), shown(words)[0]]


def photo(src: Path, out: Path, fills: list[str], shape: str | None = None, at: float = .5, plain: bool = False) -> tuple[str, Path]:
    """Clean a photograph in Photoshop: fill spots (a generator's logo, a stray object, broken lettering) and grow it to another shape.
    Returns what was done and a picture that shows every spot before and after."""
    from PIL import Image, ImageOps
    if not src.is_file():
        raise ValueError(f"picture not found: {src}")
    if out.resolve() == src.resolve():
        raise ValueError("the clean picture needs another name than the original: --name")
    before = ImageOps.exif_transpose(Image.open(src)).convert("RGB")  # a phone photo, upright as Photoshop opens it
    w, h = before.size
    spots, grow = [spot(f, w, h) for f in fills], None
    if shape:
        if not 0 <= at <= 1:
            raise ValueError(f"--at is between 0 (top or left) and 1 (bottom or right), not {at:g}: outside that the picture would be cut")
        a, b = parse_format(shape)
        W, H = (w, round(w * b / a)) if w * b >= h * a else (round(h * a / b), h)
        grow = [W, H, round((W - w) * at), round((H - h) * at)] if (W, H) != (w, h) else None
    if not spots and not grow:
        raise ValueError("nothing to do: name a spot with --fill x,y,width,height (or --fill corner), or another shape with --grow 1080x1920")
    args = ", ".join(json.dumps(v) for v in (src.resolve().as_posix(), out.resolve().as_posix(), spots, grow, plain))
    said = in_photoshop(f"$.evalFile(File({json.dumps(KIT.as_posix())})); smad.photo({args})").splitlines()
    after = Image.open(out).convert("RGB")
    dx, dy = (grow[2], grow[3]) if grow else (0, 0)
    tiles, notes = [], []
    for s, how_ in zip(spots, said):
        pad = max(s[2], s[3])
        box = [max(0, s[0] - pad), max(0, s[1] - pad), min(w, s[0] + s[2] + pad), min(h, s[1] + s[3] + pad)]
        k = 440 / max(box[2] - box[0], box[3] - box[1])
        size = (max(1, round((box[2] - box[0]) * k)), max(1, round((box[3] - box[1]) * k)))
        tiles += [before.crop(box).resize(size), after.crop([box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy]).resize(size)]
        notes.append(f"filled {s[0]},{s[1]} {s[2]}x{s[3]}: {how_}" + ("" if (np.asarray(before.crop(box)) != np.asarray(after.crop([box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy]))).any() else " (NOTHING CHANGED)"))
    edges = []
    if grow:  # the whole picture, and larger what is new in it with a strip of the old
        W, H, gx, gy = grow
        o = min(W, H) // 12
        new = [b for b in ((0, 0, W, gy + o), (0, gy + h - o, W, H)) if gy and b[3] - b[1] > o] + [b for b in ((0, 0, gx + o, H), (gx + w - o, 0, W, H)) if gx and b[2] - b[0] > o]
        new = new or [(0, h - o, W, H) if H > h else (w - o, 0, W, H)]
        edges = [after, *(after.crop(b) for b in new)]
        for e, most in zip(edges, [(440, 780), *[(760, 385) if H > h else (375, 780)] * 2]):
            e.thumbnail(most)
        notes.append(f"grown from {w}x{h} to {W}x{H}: {', '.join(said[len(spots):])}")
    small = after.copy()  # as a phone shows it in a grid
    small.thumbnail((200, 360))
    wide = 1210 if grow else 900
    look = Image.new("RGB", (wide + 210, max(small.height, sum(t.height + 10 for t in tiles[::2]) + (780 if grow else 0))), "white")
    look.paste(small, (wide + 10, 0))
    y = 0
    for n in range(0, len(tiles), 2):
        look.paste(tiles[n], (0, y))
        look.paste(tiles[n + 1], (460, y))
        y += tiles[n].height + 10
    x = 0
    for n, e in enumerate(edges):
        look.paste(e, (x, y))
        x, y = (450, y) if n == 0 else (x, y + e.height + 10) if e.width > e.height else (x + e.width + 10, y)
    seen = out.with_name(f"{out.stem}-look.png")
    look.save(seen)
    return "\n".join(notes), seen


def cut_out(src: Path, cuts: list[str], folder: Path) -> tuple[str, Path]:
    """Objects from a photograph, each on a clear ground: "x,y,width,height=name" or "all=name", with Photoshop's Remove Background."""
    from PIL import Image, ImageOps
    if not src.is_file():
        raise ValueError(f"picture not found: {src}")
    w, h = ImageOps.exif_transpose(Image.open(src)).size
    boxes = []
    for c in cuts:
        place, _, name = c.rpartition("=")
        if not place or not re.fullmatch(r"[\w-]+", name):
            raise ValueError(f"a cut is x,y,width,height=name, for example 120,300,600,900=tomato, or all=tomato; got '{c}'")
        if (out := folder / f"{name}.png").resolve() == src.resolve():
            raise ValueError("the cut-out needs another name than its picture")
        boxes.append([*([0, 0, w, h] if place == "all" else spot(place, w, h)[:4]), out.resolve().as_posix()])
    folder.mkdir(parents=True, exist_ok=True)
    said = in_photoshop(f"$.evalFile(File({json.dumps(KIT.as_posix())})); smad.cut({json.dumps(src.resolve().as_posix())}, {json.dumps(boxes)})").splitlines()
    tiles = []
    for b in boxes:
        im = Image.open(b[4]).convert("RGBA")
        im.thumbnail((400, 560))
        for ground in ("#f2efe8", "#20242c"):
            tiles.append(Image.new("RGB", (im.width + 40, im.height + 40), ground))
            tiles[-1].paste(im, (20, 20), im)
    look = Image.new("RGB", (max(a.width + b.width for a, b in zip(tiles[::2], tiles[1::2])), sum(t.height + 10 for t in tiles[::2])), "white")
    y = 0
    for a, b in zip(tiles[::2], tiles[1::2]):
        look.paste(a, (0, y))
        look.paste(b, (a.width, y))
        y += a.height + 10
    seen = folder / f"{Path(boxes[0][4]).stem}-look.png"
    look.save(seen)
    return "\n".join(f"cut out {Path(b[4]).name}: {s}" for b, s in zip(boxes, said)), seen


def make(prompt: str, outs: list[Path], shape: str = "1080x1350") -> tuple[str, Path]:
    """New pictures from words alone, with Generative Fill on an empty canvas: for when no picture generator is connected or it is down."""
    from PIL import Image
    prompt, left = shown(prompt)
    if not prompt:
        raise ValueError("say what the photograph shows")
    a, b = parse_format(shape)
    k = 2048 / max(a, b)  # the longest side Generative Fill draws in one go
    w, h = round(a * k), round(b * k)
    outs[0].parent.mkdir(parents=True, exist_ok=True)
    empty, tiles, said = outs[0].with_name(f".{outs[0].stem}-empty.png"), [], [f"left out, because it only understands what IS there: {left}"] if left else []
    try:
        Image.new("RGB", (w, h), (128, 128, 128)).save(empty)
        for out in outs:
            args = ", ".join(json.dumps(v) for v in (empty.resolve().as_posix(), out.resolve().as_posix(), [[0, 0, w, h, prompt]], None, False))
            said.append(f"made {out.name}, {w}x{h}: " + in_photoshop(f"$.evalFile(File({json.dumps(KIT.as_posix())})); smad.photo({args})").strip())
            tiles += [(Image.open(out).convert("RGB"), 900), (Image.open(out).convert("RGB"), round(200 * h / w))]
    finally:
        empty.unlink(missing_ok=True)
    tiles = [t.resize((max(1, round(t.width * high / t.height)), high)) for t, high in tiles]  # large, and as small as a phone shows it
    look = Image.new("RGB", (sum(t.width + 10 for t in tiles), max(t.height for t in tiles)), "white")
    x = 0
    for t in tiles:
        look.paste(t, (x, 0))
        x += t.width + 10
    seen = outs[0].with_name(f"{outs[0].stem}-look.png")
    look.save(seen)
    return "\n".join(said), seen


def how(psd: Path) -> str:
    return (f"run check.py design on it with Photoshop open, or, with {psd.name} in front, run in photoshop_execute_script: "
            f"$.evalFile(File(\"{KIT.as_posix()}\")); return smad.again();")


def behind(psd: Path) -> bool:
    """No export for the checks yet, or the PSD was saved since."""
    info = psd.resolve().parent.parent / "exports" / "photoshop" / f"{psd.stem}.json"
    try:
        d = read_json(info)
        return info.stat().st_mtime < psd.stat().st_mtime - 2 or d["bytes"] != psd.stat().st_size or "layers" not in d  # no layers: built, but its export failed
    except (OSError, ValueError, KeyError, TypeError):
        return True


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
    gone = next((f"the picture '{k}'" for k in need if k not in pics or pics[k].shape[:2] != (round(d["h"]), round(d["w"]))), "")
    if not gone and "text" in need and (pics["text"].max(axis=2) < 8).mean() < .3:  # letters on black: 78% black or more in 39 healthy ones
        return "the picture 'text' is only noise: Photoshop was short of memory"
    return gone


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


def broken(psd: Path) -> bool:
    """Is a fresh export useless? With the memory full Photoshop has written noise; a second export was enough."""
    try:
        load(psd.resolve())
    except ValueError:
        return True
    return False


def sizes(psd: Path) -> list[str]:
    """The size in the file's name (a slide each for tin-1080x1350x4.psd), or the document's own."""
    return sizes_for(psd, [psd], []) if SIZE_IN_NAME.search(psd.stem) else ["{w:.0f}x{h:.0f}".format(**load(psd.resolve())[0])]


def part(text: str, a: int, b: int) -> str:
    """Photoshop counts an emoji as two letters, Python as one."""
    return text.encode("utf-16-le")[2 * a:2 * b].decode("utf-16-le", "ignore")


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


def cut_at(real, bare, cover, size: float):
    """Where a box painted over the line takes the foot (or the head) off a letter: above a straight edge its ink shows, below it none does."""
    core = cover > 215
    gone = core & (np.abs(real.astype(np.int16) - bare.astype(np.int16)).max(axis=2) < 6)
    w, ry = max(4, round(size * .22)), np.flatnonzero(core.any(1))
    for line in np.split(ry, np.flatnonzero(np.diff(ry) > 1) + 1) if len(ry) else ():
        for x in range(0, core.shape[1], w):
            ink, off = core[line[0]:line[-1] + 1, x:x + w], gone[line[0]:line[-1] + 1, x:x + w]
            y0, y1 = np.flatnonzero((ink & ~off).any(1)), np.flatnonzero(off.any(1))
            if len(y0) and len(y1) and .05 * size * size * .22 < off.sum() < .6 * ink.sum() and (y1[0] >= y0[-1] - 1 or y1[-1] <= y0[0] + 1):
                return x + w // 2, int(line[0] + y1[len(y1) // 2])
    return None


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

    def here(b):
        return b["x"] < w and b["x"] + b["w"] > 0 and b["w"] and b["h"]
    for i, l in enumerate(d["layers"]):
        b, groups = local(l["box"]), l.get("groups", [])
        if l["kind"] == "group" and slides > 1:  # a group can reach across slides: only its parts on this one count
            parts = [p for p in (local(p["box"]) for p in d["layers"] if p["kind"] != "group" and l["name"] in p.get("groups", [])) if here(p)]
            if not parts:
                continue
            x, y = min(p["x"] for p in parts), min(p["y"] for p in parts)
            b = {"x": x, "y": y, "w": round(max(p["x"] + p["w"] for p in parts) - x, 1), "h": round(max(p["y"] + p["h"] for p in parts) - y, 1)}
        lost = l["kind"] == "text" and slide == 1 and (l["box"][0] >= d["w"] or l["box"][0] + l["box"][2] <= 0)  # beside the whole picture: say so once
        if not lost and not here(b) or not b["w"] or not b["h"]:
            continue  # on another slide
        tags = {t.lower() for t in TAG.findall(" ".join([l["name"], *groups]))}
        role = role_of(l["name"], groups)
        if l["kind"] == "text":
            big = max(l["runs"], key=lambda r: r["size"], default={"size": 0, "family": "", "style": "", "tracking": 0, "leading": None, "caps": False, "color": None})
            c, px = big["color"] or [0, 0, 0], big["size"] / k
            say = " ".join((l["text"].upper() if big["caps"] else l["text"]).split())
            line = (big["leading"] or big["size"] * 1.2) / k
            e = {"kind": "text", "id": i, "parent": None, "role": role, "text": say, "box": b, "font_size": round(px, 2), "font_family": big["family"],
                 "stack": big["family"], "font_weight": str(weight_of(big["style"])), "color": f"rgba({c[0]}, {c[1]}, {c[2]}, 1)", "opacity": l["opacity"], "blur": 0,
                 "align": l.get("align", "left"), "bleed": "bleed" in tags, "svg": False, "tracking": big["tracking"], "line_height": round(line, 2),
                 "lines": max(l["text"].strip().count("\n") + 1, round(b["h"] / line) if line > .7 * px else 1 + round(max(0, b["h"] - 1.25 * px) / line)), "overlap_ok": "overlap" in tags, "faint": "faint" in tags, "art": "art" in tags, "clipped": bool(l.get("cut")),
                 "reach": [b["y"], b["y"] + b["h"]], "under_box": 0, "words": len(say.split())}
            ys = slice(max(0, int(b["y"] * k) - 2), min(H, int((b["y"] + b["h"]) * k) + 3))
            xs = slice(max(0, int(b["x"] * k) - 2), min(W, int((b["x"] + b["w"]) * k) + 3))
            inside = xs.stop > xs.start and ys.stop > ys.start
            cover = cover_of(view["text"][ys, xs], l.get("mark", 255))
            if inside and "outline" in tags:  # drawn as a line round nothing: the line is what one reads
                cover = np.where(np.abs(view["real"][ys, xs].astype(np.int16) - view["bare"][ys, xs].astype(np.int16)).max(axis=2) > 40, 255, 0).astype(np.uint8)
            got = read_letters(view["real"][ys, xs], view["bare"][ys, xs], cover, big["size"]) if inside else None
            if got:
                ix, iy, iw, ih = got.pop("ink")
                got["lost_at"] = [round((xs.start + got["lost_at"][0]) / k), round((ys.start + got["lost_at"][1]) / k)]
                e["measured"] = {"visible": True, "ink": {"x": round((xs.start + ix) / k, 1), "y": round((ys.start + iy) / k, 1), "w": round(iw / k, 1), "h": round(ih / k, 1)},
                                 "hidden_letters": hidden(view["real"][ys, xs], view["bare"][ys, xs], cover, big["size"]), **got}
                if at := cut_at(view["real"][ys, xs], view["bare"][ys, xs], cover, big["size"]):
                    e["cut_at"] = [round((xs.start + at[0]) / k), round((ys.start + at[1]) / k)]
            else:
                e["measured"] = {"visible": False}
            elements.append(e)
            if inside:
                texts.append((e, l.get("mark", 255), big["size"], xs, ys))
            for r in l["runs"]:  # smaller words inside the same layer are checked for size on their own
                if r["size"] < big["size"] * .97 and part(l["text"], r["from"], r["to"]).strip():
                    elements.append({**e, "id": f"{i}.{r['from']}", "parent": i, "text": " ".join(part(l["text"], r["from"], r["to"]).split()), "font_size": round(r["size"] / k, 2), "words": 0})
        elif l["kind"] == "image":
            images.append({"src": l["name"], "box": b})
            if isinstance(l.get("scale"), list):
                pictures.append({"name": f'"{l["name"]}"', "scale": [round(v / k, 3) for v in l["scale"]], "art": "art" in tags})
            if l.get("words", "") is None:
                problems.append({"kind": "smart object", "what": f'"{l["name"]}" can\'t be opened (its file is missing?), so words inside it were not read'})
            for n, line in enumerate((l.get("words") or "").splitlines()):  # what it says is copy too, but its letters can't be measured here
                size_in, _, say = line.partition("\t")
                if say.strip() and not any(e.get("inside") and e["text"] == say.strip() for e in elements):
                    elements.append({"kind": "text", "id": f"{i}.in{n}", "parent": None, "role": role, "text": say.strip(), "box": b, "art": "art" in tags, "inside": l["name"],
                                     "font_size": round(float(size_in) * max(l.get("scale") or [1]) / k, 2), "words": 0})
        if role and not any(role_of(g, []) == role for g in groups):  # the group stands for its parts
            elements.append({"kind": "role", "role": role, "box": b, "bleed": "bleed" in tags})
    hits = []
    for i, (a, ma, sa, xa, ya) in enumerate(texts):  # letters touching letters
        for z, mz, sz, xz, yz in texts[i + 1:]:
            r = max(1, round(min(sa, sz, (ya.stop - ya.start) / .7, (yz.stop - yz.start) / .7) * .06))  # by their height on the page: letters may be pressed flat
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
