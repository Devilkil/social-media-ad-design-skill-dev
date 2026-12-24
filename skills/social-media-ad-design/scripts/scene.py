#!/usr/bin/env python3
"""A place for the product to stand in: a lit wall, a floor, shadows that all fall the same way, crumbs of the product itself.

Drawn from numbers in seconds, no generated picture. Save this as <job>/assets/scene-<name>.py and change the values:

  import sys; sys.path.insert(0, "<SKILL>/scripts")
  from scene import Scene
  s = Scene("<job>/assets", 1080, 1350)
  s.wall("wall.png", ["#5e0036", "#e30a7f", "#ff63b4"], light=(480, 430, 600), rough=1, floor=1128, ground=["#7a0347", "#24000f"], gloss=.5)
  b = s.cut("burger.png", 30, 336, 1020)                    # the cut-out as image("…", 30, 336, 1020) shows it
  s.shadow("shadow-wall.png", b, 70, 62, 34, "#4a0029", .6)   # right, down, blur, colour, strength: away from the light
  s.stand("shadow-floor.png", b, lean=.4, colour="#1a000b")   # flat on the floor from the foot of the cut-out
  s.crumbs("crumbs.png", "burger.png", [(34, 596, 34), (1040, 560, 30)], blur=.4)   # x, y, size
  s.light("light.png", "street.png", (560, 40, 1060, 900), without=s.cut("figure.png", 120, 404, 700))   # the light in a photograph, for painted words

light.png holds what sun, leaves and plaster do to paint on that wall, floor or cloth: lay it on each word with the kit's lit("../assets/light.png").

Everything see-through is trimmed and its place noted in places.jsx: put("shadow | on the wall", "../assets/shadow-wall.png", {blend: "multiply"}).
`py scene.py <picture>` measures how much life a ground has: in 24 strong ads its calm part spans about 13 brightness steps, a flat colour 0.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli  # noqa: E402


def rgb(c):
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", c): raise SystemExit(f"not a 6-digit hex colour: {c}")
    c = c.lstrip("#"); return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def soft(m, r):
    """Blur of a mask that stays smooth for large radii."""
    if r < .3: return m
    k = max(1, int(r / 8)); h, w = m.shape; im = Image.fromarray(m.astype("float32")).resize((max(2, w // k), max(2, h // k)), Image.BOX)
    a = np.asarray(im); n = int(3 * r / k) + 1; g = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * (r / k) ** 2)); g /= g.sum(); p = np.pad(a, n, mode="edge")
    for axis in (0, 1): p = np.apply_along_axis(lambda v: np.convolve(v, g, "valid"), axis, p)
    return np.asarray(Image.fromarray(p.astype("float32")).resize((w, h), Image.BICUBIC)).astype(float)


def noise(w, h, cell, seed, octaves=5, fall=.55, stretch=1.0):
    """Cloudy unevenness, spread 1. cell: size of the largest patches in px; stretch > 1 draws them out sideways."""
    r = np.random.default_rng(seed); out = np.zeros((h, w))
    for o in range(octaves):
        c = max(1, cell / 2 ** o); g = r.normal(size=(int(h / c) + 4, int(w / c / stretch) + 4)).astype("float32")
        out += fall ** o * np.asarray(Image.fromarray(g).resize((w + 8, h + 8), Image.BICUBIC))[4:4 + h, 4:4 + w]
    return out / (out.std() + 1e-9)


def ramp(colours, t):
    """Colours from dark to light along t (0 to 1)."""
    c = np.array([rgb(v) for v in colours]); p = np.linspace(0, 1, len(c)); t = np.clip(t, 0, 1)
    return np.stack([np.interp(t, p, c[:, i]) for i in range(3)], -1)


class Scene:
    def __init__(self, folder, w=1080, h=1350, seed=1):
        self.dir, self.w, self.h, self.seed = Path(folder), w, h, seed
        self.y, self.x = np.mgrid[0:h, 0:w].astype(float); self.dir.mkdir(parents=True, exist_ok=True)

    def glow(self, x, y, rx, ry=None):
        return np.exp(-((self.x - x) / rx) ** 2 - ((self.y - y) / (ry or rx)) ** 2)

    def wall(self, name, colours, light=(400, 400, 600), rough=1.0, floor=None, ground=None, gloss=0.0, reach=.7, grain=2.2):
        """A wall lit from one side. colours: shade to light; light: x, y, how far it reaches; floor: y where it meets the floor, in the colours of ground (back to front)."""
        lx, ly, lr = light; w, h = self.w, self.h
        t = .16 + reach * self.glow(lx, ly, lr, lr * .85) + .02 * noise(w, h, w * .24, self.seed)
        a = ramp(colours, t); f = noise(w, h, 9, self.seed + 1, 3, .6); gy, gx = np.gradient(f); d = np.array([lx - w / 2, ly - h / 2]); d = d / (np.hypot(*d) + 1e-9)
        relief = gx * d[0] + gy * d[1]; a *= (1 - .02 * rough * relief / (relief.std() + 1e-9))[..., None]
        if floor is not None:
            c = np.clip((self.y - floor) / max(1, h - floor), 0, 1); b = ramp(ground or [colours[len(colours) // 2], colours[0]], c)
            shine = (gloss * self.glow(lx, floor, lr, (h - floor) * .8) * (1 - c))[..., None]; b = b * (1 - shine) + rgb(colours[-1]) * shine
            b *= (1 + .03 * rough * noise(w, h, w * .12, self.seed + 2, 3, .5, 7) * (1 - .5 * c))[..., None]
            a = np.where((self.y >= floor)[..., None], b, a)
        a += np.random.default_rng(self.seed + 3).normal(size=(h, w, 1)) * grain
        Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(self.dir / name); return a

    def light(self, name, photo, ground, without=None, colour=1.0, relief=1.0):
        """What the light of a photograph does to paint on its wall, floor or cloth: shadows, folds, plaster, without the ground's own colour. White where it is fully lit.
        photo: as image("…", 0, 0, page width) shows it; ground: x0, y0, x1, y1 of a lit piece of that surface; without: the figure in front, from cut();
        colour: 0 keeps only brightness (tiles and planks that differ in colour); relief: how strongly grain and cracks show."""
        im = Image.open(self.dir / photo).convert("RGB"); hh = round(im.height * self.w / im.width)
        if hh < self.h: raise SystemExit(f"{photo}: {hh} px high at the page's width, the page needs {self.h}. Crop or extend the picture first")
        a = np.asarray(im.resize((self.w, hh), Image.LANCZOS).crop((0, 0, self.w, self.h))).astype(float)
        free = np.ones((self.h, self.w)) if without is None else (np.asarray(without.getchannel("A")) < 6).astype(float)
        x0, y0, x1, y1 = (int(v) for v in ground); part, seen = a[y0:y1, x0:x1], free[y0:y1, x0:x1] > 0
        if seen.sum() < 400: raise SystemExit(f"{name}: no free ground in {ground}; give a lit piece of the surface that nothing stands before")
        lit = np.percentile(part[seen], 72, axis=0); r = a / np.maximum(lit, 4)
        if without is not None:   # behind the figure the light goes on as it is beside it
            near = np.maximum(soft(free, 14), 1e-3); fill = np.stack([soft(r[..., i] * free, 14) for i in range(3)], -1) / near[..., None]; r = np.where(free[..., None] > 0, r, np.where(near[..., None] > .002, fill, 1))
        grey = r.mean(-1, keepdims=True); r = grey + (r - grey) * colour; fine = r.mean(-1) - soft(r.mean(-1), 5)
        out = np.clip(np.stack([soft(r[..., i], 3) for i in range(3)], -1) * .97 + fine[..., None] * relief, 0, 1)
        Image.fromarray((out * 255).astype("uint8")).save(self.dir / name); return out

    def cut(self, name, x, y, w):
        """The see-through cut-out as the ad shows it: its visible part begins at x, y and is w wide."""
        im = Image.open(self.dir / name).convert("RGBA"); im = im.crop(im.getchannel("A").point(lambda v: 255 * (v > 1)).getbbox())
        im = im.resize((round(w), max(1, round(im.height * w / im.width))), Image.LANCZOS); page = Image.new("RGBA", (self.w, self.h)); page.paste(im, (round(x), round(y))); return page

    def shadow(self, name, cut, right=30, down=30, blur=24, colour="#000000", strength=.5):
        """The outline of a cut-out thrown on what stands behind it. Far from the wall: a larger way and blur."""
        a = np.asarray(cut.getchannel("A")).astype(float) / 255; p = np.zeros_like(a); r, d = round(right), round(down); H, W = a.shape
        p[max(0, d):H + min(0, d), max(0, r):W + min(0, r)] = a[max(0, -d):H - max(0, d), max(0, -r):W - max(0, r)]
        return self.keep(name, soft(p, blur) * strength, colour)

    def stand(self, name, cut, lean=.3, flat=.1, blur=16, colour="#000000", strength=.7):
        """The shadow at the foot: dark where the thing touches the floor, softer the further it falls. lean > 0 falls to the right; flat: its depth as a share of the height."""
        a = np.asarray(cut.getchannel("A")).astype(float) / 255; rows = np.where(a.max(1) > .5)[0]; top, foot = rows[0], rows[-1]; H, W = a.shape; out = np.zeros_like(a)
        for y in range(foot, max(-1, int(foot - (foot - top) * flat)), -1):   # one row of the floor after another, away from us
            up = (foot - y) / flat; src = int(foot - up); k = round(up * lean)
            if src < 0 or abs(k) >= W: break
            row = np.zeros(W); row[max(0, k):W + min(0, k)] = a[src, max(0, -k):W - max(0, k)]; out[y] = row * (1 - .6 * (foot - y) / ((foot - top) * flat))
        near = np.zeros_like(a); low = np.where(a.max(0) > .5, H - 1 - np.argmax(a[::-1] > .5, 0), -H); lift = (foot - low) / ((foot - top) * flat + 1)   # where each part of its underside meets the floor
        for c in np.where(lift < 1)[0]: near[max(0, low[c] - 4):low[c] + 7, c] = 1 - .8 * lift[c]
        return self.keep(name, np.maximum(soft(out, blur) * strength, np.clip(soft(near, blur * .35) * 1.4, 0, 1) * min(1, strength * 1.2)), colour)

    def crumbs(self, name, source, spots, blur=0.0, box=None):
        """Bits cut out of the thing's own surface, flying or lying: spots = [(x, y, size), …]; box = the part of the picture to take them from."""
        im = np.asarray(Image.open(self.dir / source).convert("RGBA")).astype(float); r = np.random.default_rng(self.seed + 5); x0, y0, x1, y1 = box or (0, 0, im.shape[1], im.shape[0]); page = Image.new("RGBA", (self.w, self.h))
        for x, y, size in spots:
            s = int(max(12, min(size * 1.5, (x1 - x0) / 2, (y1 - y0) / 2)))
            for _ in range(400):
                u, v = int(r.uniform(x0, x1 - s)), int(r.uniform(y0, y1 - s)); p = im[v:v + s, u:u + s].copy()
                if p[..., 3].mean() > 235: break
            else: raise SystemExit(f"{source}: no solid piece of {s} px found; give a box inside the thing")
            a = np.linspace(0, 2 * np.pi, 72, endpoint=False); yy, xx = np.mgrid[0:s, 0:s] - s / 2; rim = sum(r.normal() * np.sin(k * a + r.uniform(0, 6.3)) / k ** .8 for k in range(2, 14)); rim = .38 * s * (1 + .16 * rim / (rim.std() + 1e-9))
            rad = np.hypot(xx, yy * r.uniform(1, 1.6)); p[..., 3] = 255 * np.clip((np.interp(np.arctan2(yy, xx) % (2 * np.pi), a, rim, period=2 * np.pi) - rad) / 1.2 + .5, 0, 1); p[..., :3] *= (1 - .4 * np.clip(yy / (s / 2), -1, 1))[..., None]
            q = Image.fromarray(np.clip(p, 0, 255).astype("uint8")).rotate(r.uniform(0, 360), Image.BICUBIC, expand=True); k = size / max(q.size); q = q.resize((max(2, round(q.width * k)), max(2, round(q.height * k))), Image.LANCZOS)
            one = Image.new("RGBA", page.size); one.paste(q, (round(x - q.width / 2), round(y - q.height / 2))); page = Image.alpha_composite(page, one)
        return self.keep(name, page.filter(ImageFilter.GaussianBlur(blur)) if blur else page)

    def keep(self, name, what, colour="#000000"):
        """Saves a see-through layer cut to its content (a mask in one colour, or a picture) and notes its place on the page."""
        if not isinstance(what, Image.Image): im = Image.new("RGBA", (what.shape[1], what.shape[0]), tuple(int(v) for v in rgb(colour))); im.putalpha(Image.fromarray((np.clip(what, 0, 1) * 255).astype("uint8"))); what = im
        b = what.getchannel("A").point(lambda v: 255 * (v > 1)).getbbox()
        if not b: raise SystemExit(f"{name}: nothing of it lies on the page")
        what.crop(b).save(self.dir / name); f = self.dir / "places.jsx"
        old = dict(re.findall(r'^AT\["(.+?)"\] = (\[.+?\]);$', f.read_text(encoding="utf-8"), re.M)) if f.exists() else {}; old[name] = str([b[0], b[1], b[2] - b[0]])
        f.write_text("var AT = {};\n" + "".join(f'AT["{k}"] = {v};\n' for k, v in sorted(old.items())), encoding="utf-8"); return b


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"): print(__doc__); return 0
    im = Image.open(sys.argv[1]).convert("L"); k = 1080 / im.width; a = np.asarray(im.resize((1080, max(9, round(im.height * k)))).filter(ImageFilter.GaussianBlur(2))).astype(float); H = a.shape[0]
    print("brightness steps (10th to 90th of 100) in nine parts of the picture:")
    for r in range(3): print("  " + "  ".join(f"{int(np.ptp(np.percentile(a[H * r // 3:H * (r + 1) // 3, 360 * c:360 * (c + 1)], (10, 90)))):4d}" for c in range(3)))
    return 0


if __name__ == "__main__":
    cli(main)
