#!/usr/bin/env python3
"""Which typefaces on this computer can set this ad: families that have every letter you need, with the names Photoshop uses.

Most display faces lack ₹ and nearly all lack Devanagari; Photoshop and browsers then draw those letters in another face
without saying so. Ask before choosing, not after building.

Examples:
  py find_fonts.py "₹349"                       # families with these letters, the ones with most weights first
  py find_fonts.py "₹349 कल" --weight 800       # only families that have a weight of 800 or more
  py find_fonts.py "$95 Check-up" --hand        # handwriting, for what somebody would have written there
  py find_fonts.py "Runs on nothing" --sheet job/concepts/faces.png [--page 2]   # the words in 48 faces, as different as they come
  py find_fonts.py --family archivo             # every style of one family, with its PostScript name
"""
from __future__ import annotations

import argparse
import os
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, positive  # noqa: E402


def files() -> list[Path]:
    """Font files that programs on this computer can use, Adobe Fonts included."""
    home, env, found = Path.home(), os.environ.get, []
    if os.name == "nt":  # a file that lies in the font folder without being registered can't be used
        import winreg
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts") as key:
                    found += [Path(env("WINDIR", "C:/Windows")) / "Fonts" / winreg.EnumValue(key, i)[1] for i in range(winreg.QueryInfoKey(key)[1])]
            except OSError:
                continue
    adobe = "Adobe/CoreSync/plugins/livetype"  # no endings, hidden folders
    for d in (Path(env("APPDATA") or home) / adobe, home / "Library/Application Support" / adobe, Path("/System/Library/Fonts"), Path("/Library/Fonts"),
              home / "Library/Fonts", Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), home / ".fonts", home / ".local/share/fonts"):
        if d.is_dir():
            found += [p for p in d.rglob("*") if p.is_file()]
    return sorted({p for p in found if p.suffix.lower() in (".ttf", ".otf", ".ttc", ".otc") or (adobe[-8:] in p.as_posix() and p.is_file())})


def covers(cmap: bytes, letters: str) -> bool:
    """Whether a font's letter table has all of these letters."""
    left = {ord(c) for c in letters}
    for i in range(struct.unpack_from(">H", cmap, 2)[0]):
        platform, encoding, o = struct.unpack_from(">HHI", cmap, 4 + 8 * i)
        kind = struct.unpack_from(">H", cmap, o)[0]
        if platform == 1 or (platform, encoding) == (3, 0):  # old Mac and symbol tables count in other codes
            continue
        if kind == 4:
            n = struct.unpack_from(">H", cmap, o + 6)[0] // 2
            ends, starts = struct.unpack_from(f">{n}H", cmap, o + 14), struct.unpack_from(f">{n}H", cmap, o + 16 + 2 * n)
            left -= {c for c in left if any(a <= c <= b for a, b in zip(starts, ends))}
        elif kind == 12:
            for g in range(struct.unpack_from(">I", cmap, o + 12)[0]):
                a, b = struct.unpack_from(">II", cmap, o + 16 + 12 * g)
                left -= {c for c in left if a <= c <= b}
    return not left


def faces(path: Path, letters: str) -> list[dict]:
    """Every style in one font file: family, style, PostScript name, weight. Variable fonts give one per named instance."""
    out = []
    with path.open("rb") as f:
        head = f.read(12)
        starts = [0]
        if head[:4] == b"ttcf":
            n = struct.unpack(">I", head[8:12])[0]
            starts = struct.unpack(f">{n}I", f.read(4 * n))
        for at in starts:
            f.seek(at + 4)
            n = struct.unpack(">H", f.read(2))[0]
            f.seek(at + 12)
            rows = [struct.unpack(">4sIII", f.read(16)) for _ in range(n)]
            where = {t: (o, size) for t, _, o, size in rows}

            def table(t):
                if t not in where:
                    return b""
                f.seek(where[t][0])
                return f.read(where[t][1])
            cmap, name, os2, fvar = (table(t) for t in (b"cmap", b"name", b"OS/2", b"fvar"))
            if not cmap or not name or not covers(cmap, letters):
                continue
            names, (count, base) = {}, struct.unpack_from(">HH", name, 2)
            for i in range(count):
                p, enc, lang, key, size, o = struct.unpack_from(">6H", name, 6 + 12 * i)
                if p in (0, 3) and (lang in (0, 0x409) or key not in names):
                    names[key] = name[base + o:base + o + size].decode("utf-16-be", "replace")
                elif p == 1:
                    names.setdefault(key, name[base + o:base + o + size].decode("mac-roman", "replace"))
            family = names.get(16) or names.get(1) or path.stem
            weight = struct.unpack_from(">H", os2, 4)[0] if len(os2) >= 6 else 400
            if fvar:
                axes_at, _, axes, axis_size, count, size = struct.unpack_from(">HHHHHH", fvar, 4)
                tags = [fvar[axes_at + a * axis_size:][:4] for a in range(axes)]
                for i in range(count):
                    o = axes_at + axes * axis_size + i * size
                    style = names.get(struct.unpack_from(">H", fvar, o)[0], "")
                    spot = dict(zip(tags, (v / 65536 for v in struct.unpack_from(f">{axes}i", fvar, o + 4))))
                    own = names.get(struct.unpack_from(">H", fvar, o + 4 + 4 * axes)[0]) if size >= 4 * axes + 6 else None
                    out.append({"family": family, "style": style, "weight": round(spot.get(b"wght", weight)),
                                "postscript": own or f"{(names.get(25) or family).replace(' ', '')}-{style.replace(' ', '')}", "file": path, "axes": {t.decode("latin-1"): v for t, v in spot.items()}})
            else:
                out.append({"family": family, "style": names.get(17) or names.get(2) or "Regular", "weight": weight,
                            "postscript": names.get(6) or path.stem, "file": path, "axes": {}})
    return out


def find(letters: str) -> tuple[dict[str, list[dict]], int]:
    """({family: styles that have all the letters}, font files read)."""
    letters, families, all_files = "".join(c for c in dict.fromkeys(letters) if not c.isspace()), {}, files()
    for path in all_files:
        try:
            for x in faces(path, letters):
                styles = families.setdefault(x["family"], [])
                if x["postscript"] not in {s["postscript"] for s in styles}:
                    styles.append(x)
        except (OSError, struct.error, ValueError):  # a damaged or missing font file is no reason to stop
            continue
    return families, len(all_files)


TRIAL = re.compile(r"(?<![a-z])(trial|demo|test|personal use|unlicensed)(?![a-z])", re.I)  # not licensed for an ad, and often without half the signs


HAND = re.compile(r"\bhand(?:writ|\b)|script|brush|marker|\bpen\b|pencil|chalk|signature|scrawl|scribble|crayon|segoe print|ink free|caveat|kalam|shadows into|indie flower|reenie|rock salt|homemade apple|gochi|covered by your"
                  r"|patrick hand|architects daughter|just me again|nothing you could|sue ellen|dekko|mansalva|gaegu|handlee|marck|bad script|la belle aurore", re.I)
WEDDING = re.compile(r"edwardian|kunstler|palace|french script|vladimir|matura|script mt|brush script|snell|apple chancery|zapfino|great vibes|allura|parisienne|pinyon", re.I)  # invitations, not notes


def shapes(path: Path, axes: dict, words: str, size: int):
    """(the words drawn in black, what tells this face from others: how wide, how dark, how thick and thin, how it leans)"""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(path), size)
    if axes:
        f.set_variation_by_axes(list(axes.values()))
    x, y, r, b = f.getbbox(words)
    if r - x < size / 2 or b - y < size / 6:
        raise OSError("draws nothing")
    im = Image.new("L", (r - x + 4, b - y + 4), 0)
    ImageDraw.Draw(im).text((2 - x, 2 - y), words, font=f, fill=255)
    a = np.asarray(im) > 127

    def runs(m):  # length of every stroke crossed
        d = np.diff(np.pad(m, ((0, 0), (1, 1))).astype(np.int8), axis=1)
        n = np.nonzero(d == -1)[1] - np.nonzero(d == 1)[1]
        return n if len(n) else np.array([1])
    across, down = runs(a), runs(a.T)
    lean = [np.abs(np.diff(sum(np.roll(a[i], round((i - len(a) / 2) * s)).astype(int) for i in range(len(a))))).sum() for s in (-.2, 0, .2)]
    return im, [np.log(im.width / im.height), a.mean() * 4, np.log(np.median(across) / im.height * 8), np.log(np.percentile(across, 75) / np.percentile(down, 25)) * .7,
                np.log(len(down) / len(across)), (lean[2] - lean[0]) / max(lean) * 2]


def sheet(families: dict, words: str, out: Path, page: int = 1, each: int = 48) -> list[str]:
    """Draws the words in faces that differ as much as possible; page 2 has the next ones. Upright near 800, and the heaviest italic."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    pool = []
    for k, v in families.items():
        leaning = [s for s in v if re.search("ital|obliq", s["style"], re.I)]
        for some in ([s for s in v if s not in leaning], leaning):
            if some:
                s = min(some, key=lambda s: (abs(s["weight"] - 800), len(s["style"])))
                try:
                    pool.append((s, *shapes(s["file"], s["axes"], words, 60)))
                except (OSError, ValueError, TypeError):
                    continue
    if not pool:
        raise ValueError("no face could be drawn")
    m = np.array([p[2] for p in pool])
    m = (m - m.mean(0)) / (m.std(0) + 1e-6)
    order, far = [], np.linalg.norm(m, axis=1) * -1 + 99  # begin in the middle, then always the one that is farthest from all chosen
    while len(order) < min(len(pool), page * each):
        i = int(far.argmax())
        order.append(i)
        far = np.minimum(far, np.linalg.norm(m - m[i], axis=1))
        far[i] = -1
    chosen = sorted(order[(page - 1) * each:], key=lambda i: (m[i][0], m[i][1]))
    if not chosen:
        raise ValueError(f"no page {page}: {len(pool)} faces in all")
    W, H = 460, 124
    im = Image.new("RGB", (4 * W, -(-len(chosen) // 4) * H), "#f4f2ee")
    d, small = ImageDraw.Draw(im), ImageFont.load_default(15)
    for n, i in enumerate(chosen):
        s, x, y = pool[i][0], n % 4 * W + 14, n // 4 * H + 8
        ink = pool[i][1]
        k = min((W - 28) / ink.width, (H - 40) / ink.height)
        ink = shapes(s["file"], s["axes"], words, max(8, int(60 * k)))[0] if k > 1 else ink.resize((max(1, int(ink.width * k)), max(1, int(ink.height * k))), Image.Resampling.LANCZOS)
        ink.thumbnail((W - 28, H - 36))
        d.text((x, y), s["postscript"][:52], font=small, fill="#8a5a3c")
        im.paste("#14110f", (x, y + 24), ink)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return [pool[i][0]["postscript"] for i in chosen]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("letters", nargs="?", default="", help="the ad's words, or just the unusual ones: \"₹349\"")
    ap.add_argument("--family", help="list every style of families with this in their name")
    ap.add_argument("--weight", type=positive, default=1, help="only families with a style at least this heavy (700 bold, 900 black)")
    ap.add_argument("--hand", action="store_true", help="only faces that look like a pen, a marker or a brush in somebody's hand")
    ap.add_argument("--sheet", type=Path, metavar="PNG", help="draw the words in 48 of these faces, as different from each other as possible")
    ap.add_argument("--page", type=positive, default=1, help="with --sheet: 2 for the next 48")
    ap.add_argument("--limit", type=positive, default=12, help="how many families to list with their weights; the others by name only")
    a = ap.parse_args()
    if not a.letters and not a.family:
        ap.error("say which letters the ad needs (\"₹349\"), or name a --family")
    families, read = find(a.letters)
    if a.family:
        hits = {k: v for k, v in families.items() if a.family.lower() in k.lower()}
        for k in sorted(hits):
            for s in sorted(hits[k], key=lambda s: (s["weight"], s["style"])):
                print(f"{s['postscript']:<44} {k} {s['style']} ({s['weight']})")
        if not hits:
            sys.exit(f"no installed style of \"{a.family}\" has all of: {a.letters}" if a.letters else f"no family called \"{a.family}\" is installed")
        return
    good, trial = {}, 0
    if a.hand:
        families = {k: v for k, v in families.items() if HAND.search(k) and not WEDDING.search(k)}
    for k, v in families.items():  # Mont is a trial version that says so only in its styles: "Heavy DEMO"
        real = [s for s in v if not TRIAL.search(f"{k} {s['style']}")]
        trial += not real
        if real and max(s["weight"] for s in real) >= a.weight and not k.startswith("."):
            good[k] = real
    if a.sheet:
        names = sheet(good, a.letters, a.sheet, a.page)
        print(f"{len(names)} faces on {a.sheet.as_posix()}, from {len(good)} families that have every letter. Look at it: the name above each is the one to write. "
              "Choose one that sounds like this brand and wasn't in your last ad, and check its licence. Next: --page 2")
        return
    print(f"{len(good)} families have all of \"{a.letters}\" ({read} font files read{f', {trial} trial versions left out' if trial else ''}). Weights, then the PostScript names of the lightest and heaviest:")
    ranked = sorted(good.items(), key=lambda kv: (-len({s["weight"] for s in kv[1]}), kv[0].lower()))
    for k, v in ranked[:a.limit]:
        v = sorted(v, key=lambda s: (s["weight"], "italic" in s["style"].lower() or "oblique" in s["style"].lower()))
        top = [s for s in v if s["weight"] == v[-1]["weight"]][0]
        w = sorted({s["weight"] for s in v})
        span, names = f"{w[0]}-{w[-1]}" if len(w) > 1 else str(w[0]), " … ".join(dict.fromkeys((v[0]["postscript"], top["postscript"])))
        print(f"  {k}: {span} ({len(w)}), {names}")
    if len(good) > a.limit:
        rest = [k for k, _ in ranked[a.limit:]]
        more = f", and {len(rest) - 120} more (ask with --weight, or with rarer letters)" if len(rest) > 120 else ""
        print("Also: " + ", ".join(sorted(rest[:120], key=str.lower)) + f"{more}. Every PostScript name of one: --family <name>")


if __name__ == "__main__":
    cli(main)
