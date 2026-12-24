#!/usr/bin/env python3
"""Is the product in the ad still the client's product?

  py product_check.py pack.png exports/x-1080x1350.png [--at x,y,w,h] [--out sheet.png]

pack.png is the client's own photograph of the product: a cut-out with transparency, or on a plain ground.
The product is looked up in the ad (inside --at, if given), laid exactly over the original, and compared:
proportions, mirror image, colour, and every part of it: a changed letter, a missing cap, something covering it.
Light, size and small turns are allowed; they belong to the ad.

It can only compare the same view. A product that was generated anew, or shot from another side, ends as NOT PROVEN:
then look at the sheet it writes and compare by eye. Nothing here says that a picture is good.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli  # noqa: E402

SAME, STRETCH, HUE, PART = .55, .03, 9.0, .45  # least likeness as a whole, most stretch, most colour shift (Lab a, b), least likeness of a part


def lab(rgb: np.ndarray) -> np.ndarray:
    c = np.clip(rgb, 0, 255) / 255
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92) @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])
    f = c / np.array([.9505, 1, 1.089])
    f = np.where(f > .008856, np.cbrt(f), 7.787 * f + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def dimmed(L: np.ndarray, to: np.ndarray) -> np.ndarray:
    """How much of its colour a thing keeps in Lab when less light falls on it: a red in the shade is a darker, duller red, not another one."""
    return (to + 16) / (L + 16)


def grey(a: np.ndarray) -> np.ndarray:
    return a[..., :3] @ np.array([.299, .587, .114])


def ground_of(im: Image.Image):
    """The colour of the plain ground a product stands on, or None: a person, a street, a table."""
    a = np.asarray(im.convert("RGB"), float)
    rim = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    ground = np.median(rim, 0)
    near = 24 if ground.max() > 45 else 10  # a dark cinema passed as a product on black
    return None if np.mean(np.abs(rim - ground).max(1) > near) > .25 else ground


def is_scene(f: Path) -> bool:
    """Neither a cut-out nor a product on a plain ground, so there is nothing a pack could be compared with."""
    with Image.open(f) as im:
        cut = (im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info) and im.convert("RGBA").getchannel("A").getextrema()[0] < 200
        return not cut and ground_of(im) is None


def product_of(f: Path) -> Image.Image:
    """The product alone, as RGBA, cropped to its outline."""
    im = Image.open(f)
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        im = im.convert("RGBA")
        if im.getchannel("A").getextrema()[0] < 200:
            box = im.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox()
            if not box:
                raise ValueError(f"{f.name} is empty: every pixel is transparent")
            return im.crop(box)
    im = im.convert("RGB")
    a, ground = np.asarray(im, float), ground_of(im)
    if ground is None:
        raise ValueError(f"{f.name}: the product doesn't stand on a plain ground. Cut it out first (check.py photo <job> <picture> --cut), or give the client's cut-out")
    mask = (np.abs(a - ground).max(2) > 26).astype(np.uint8) * 255
    mask = fill(np.asarray(Image.fromarray(mask).resize((max(1, im.width // 2), max(1, im.height // 2)))) > 100)
    mask = Image.fromarray(mask.astype(np.uint8) * 255).resize(im.size, Image.BILINEAR).point(lambda v: 255 * (v > 127))
    if not mask.getbbox():
        raise ValueError(f"{f.name}: no product found on its ground")
    im.putalpha(mask)
    return im.crop(mask.getbbox())


def fill(m: np.ndarray) -> np.ndarray:
    """Closes holes: a white label on a white ground belongs to the product. Whatever the outside can't reach is inside."""
    out = np.pad(~m, 1, constant_values=True)
    seen = np.zeros_like(out)
    seen[0, :] = seen[-1, :] = seen[:, 0] = seen[:, -1] = True
    while True:
        n = seen.copy()
        for ax in (0, 1):  # run along whole rows and columns, forwards and back
            for flip in (False, True):
                s, o = (np.flip(n, ax), np.flip(out, ax)) if flip else (n, out)
                idx = np.arange(s.shape[ax]).reshape((-1, 1) if ax == 0 else (1, -1))
                last_seen = np.maximum.accumulate(np.where(s & o, idx, -1), ax)
                last_wall = np.maximum.accumulate(np.where(~o, idx, -1), ax)
                s = s | (o & (last_seen > last_wall))
                n = np.flip(s, ax) if flip else s
        if (n == seen).all():
            return ~seen[1:-1, 1:-1]
        seen = n


def sample(img: np.ndarray, M: np.ndarray, shape) -> np.ndarray:
    """img seen through the 2x3 matrix M: template pixel (x, y) -> picture. Outside is NaN."""
    h, w = shape
    y, x = np.mgrid[0:h, 0:w].astype(float)
    X, Y = M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2]
    H, W = img.shape[:2]
    ok = (X >= 0) & (Y >= 0) & (X <= W - 1.001) & (Y <= H - 1.001)
    x0, y0 = np.clip(X, 0, W - 2).astype(int), np.clip(Y, 0, H - 2).astype(int)
    fx, fy = np.clip(X - x0, 0, 1), np.clip(Y - y0, 0, 1)
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    v = (img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx) * (1 - fy) + (img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx) * fy
    v[~ok] = np.nan
    return v


def likeness(t: np.ndarray, d: np.ndarray, m: np.ndarray) -> float:
    k = m & ~np.isnan(d)
    if k.sum() < .3 * m.sum() or k.sum() < 12:
        return 0.0
    a, b = t[k] - t[k].mean(), d[k] - d[k].mean()
    n = math.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / n) if n > 1e-6 else 0.0


def turn(t: Image.Image, deg: float, w: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    r = t.resize((max(3, w), max(3, h)), Image.LANCZOS).rotate(deg, Image.BICUBIC, expand=True)
    a = np.asarray(r, float)
    return grey(a), a[..., 3] > 128


def search(t: Image.Image, img: np.ndarray, tries):
    """Best places of the product in a small grey picture, by correlation: [(likeness, x, y, width, turn)] for each (width, turn) tried."""
    H, W = img.shape
    size = (2 * H, 2 * W)
    F, F2, found = np.fft.rfft2(img, size), np.fft.rfft2(img * img, size), [(-1.0, 0, 0, tries[0][0], 0)]
    ratio = t.height / t.width
    for w, deg in tries:
        g, m = turn(t, deg, round(w), round(w * ratio))
        h_, w_ = g.shape
        n = m.sum()
        if h_ >= H * 1.25 or w_ >= W * 1.25 or n < 20:
            continue
        g = np.where(m, g - g[m].mean(), 0)
        e = (g * g).sum()
        if e < n * 9:  # one flat tone: nothing to hold on to
            continue
        G, M = np.fft.rfft2(g, size).conj(), np.fft.rfft2(m.astype(float), size).conj()
        num, s1, s2 = (np.fft.irfft2(A, size)[:H, :W] for A in (F * G, F * M, F2 * M))
        c = num / np.sqrt(np.maximum(s2 - s1 * s1 / n, n * 4) * e)
        y, x = np.unravel_index(np.argmax(c), c.shape)
        found.append((float(c[y, x]), int(x), int(y), w, deg))
    return sorted(found, reverse=True)


def apart(found, n: int) -> list:
    """The best n places that are really different: another spot, size or turn."""
    out = []
    for f in found:
        if len(out) < n and not any(abs(f[1] - o[1]) + abs(f[2] - o[2]) < .15 * o[3] and abs(f[3] / o[3] - 1) < .1 and abs(f[4] - o[4]) < 5 for o in out):
            out.append(f)
    return out


def settle(t: np.ndarray, m: np.ndarray, img: np.ndarray, M: np.ndarray, free: bool, steps: int = 30) -> np.ndarray:
    """Lay the original exactly over the ad, whatever the light: size, turn and place first, a stretch and a slant only when `free`."""
    h, w = t.shape
    y, x = np.mgrid[0:h, 0:w].astype(float)
    x, y = x - w / 2, y - h / 2
    C = np.array([[1, 0, w / 2], [0, 1, h / 2], [0, 0, 1.]])
    best = (likeness(t, sample(img, M, t.shape), m), M)
    for _ in range(steps):
        d = sample(img, M, t.shape)
        k = m & ~np.isnan(d)
        if k.sum() < .3 * m.sum():
            break
        sd, st = d[k].std() + 1e-6, t[k].std() + 1e-6
        e = np.where(k, (t - t[k].mean()) / st - (d - d[k].mean()) / sd, 0)
        d = np.where(np.isnan(d), d[k].mean(), d) / sd
        gy, gx = np.gradient(d)
        J = np.stack([gx * x, gx * y, gx, gy * x, gy * y, gy] if free else [gx * x + gy * y, gy * x - gx * y, gx, gy], -1)[k]
        J = J - J.mean(0)
        A = J.T @ J
        p = np.linalg.solve(A + np.diag(np.diag(A)) * 1e-3 + 1e-6 * np.eye(len(A)), J.T @ e[k])
        if not free:
            p = np.array([p[0], -p[1], p[2], p[1], p[0], p[3]])
        D = np.array([[1 + p[0], p[1], p[2]], [p[3], 1 + p[4], p[5]], [0, 0, 1]])
        M = (np.vstack([M, [0, 0, 1]]) @ C @ D @ np.linalg.inv(C))[:2]
        s = likeness(t, sample(img, M, t.shape), m)
        if s > best[0]:
            best = (s, M)
        if np.abs(p[[0, 1, 3, 4]]).max() * w < .02 and np.abs(p[[2, 5]]).max() < .02:
            break
    return best[1]


def register(prod: Image.Image, ad: np.ndarray, at=None):
    """The matrix that takes a template pixel to the ad, the template (RGBA array), and whether it had to be mirrored."""
    H, W = ad.shape[:2]
    if at:
        x, y, w, h = at
        pad = .12
        X0, Y0 = max(0, int(x - pad * w)), max(0, int(y - pad * h))
        X1, Y1 = min(W, int(x + w * (1 + pad))), min(H, int(y + h * (1 + pad)))
        guess = [w * f for f in (.8, .9, 1, 1.1, 1.22)] + [h * prod.width / prod.height * f for f in (.9, 1, 1.1)]
    else:
        X0, Y0, X1, Y1 = 0, 0, W, H
        guess = list(np.geomspace(.1 * W, 1.1 * W, 18))
    if min(X1 - X0, Y1 - Y0) < 24:
        raise ValueError("--at is too small, or lies outside the ad")
    whole = Image.fromarray(ad.astype(np.uint8))
    part = whole.crop((X0, Y0, X1, Y1))
    k = min(1.0, (112 if at else 150) / max(part.size))
    small = grey(np.asarray(part.resize((max(8, round(part.width * k)), max(8, round(part.height * k))), Image.LANCZOS), float))
    tiny = prod.copy()
    tiny.thumbnail((224, 224), Image.LANCZOS)
    scaled = {}

    def ad_at(blur):
        if blur not in scaled:
            scaled[blur] = grey(np.asarray(whole.resize((max(8, round(W / blur)), max(8, round(H / blur))), Image.LANCZOS), float))
        return scaled[blur]

    def lay(start, p, tw, th, levels, free):
        """From a rough place to an exact one, from blurred to sharp."""
        M = start
        for level in levels:
            if min(tw, th) / level < 12:
                continue
            t_ = np.asarray(p.resize((max(12, round(tw / level)), max(12, round(th / level))), Image.LANCZOS), float)
            grid = np.diag([tw / t_.shape[1], th / t_.shape[0], 1.])
            img = ad_at(round(max(1.0, np.linalg.norm(M[:, 0]) * level), 1))
            b = np.array([[img.shape[1] / W], [img.shape[0] / H]])
            N = settle(grey(t_), t_[..., 3] > 128, img, b * (np.vstack([M, [0, 0, 1]]) @ grid)[:2], free)
            M, score = (1 / b * N) @ np.linalg.inv(grid), likeness(grey(t_), sample(img, N, t_.shape[:2]), t_[..., 3] > 128)
        return M, score

    best = None
    for flip in (False, True):
        p, q = (i.transpose(Image.FLIP_LEFT_RIGHT) if flip else i for i in (prod, tiny))
        first = apart(search(q, small, [(g * k, d) for g in guess for d in (0, -13, 13)]), 3 if at else 5)
        near = search(q, small, [(w * f, deg + d) for _, _, _, w, deg in first for d in (-6, 0, 6) for f in (.96, 1.04)])
        for _, x, y, w, deg in apart(near + first[:1], 3 if at else 5):
            side = min(p.width, w / k, 460 if p.width >= p.height else 460 * p.width / p.height)
            tw, th = max(12, round(side)), max(12, round(side * p.height / p.width))
            s, a = w / k / tw, math.radians(deg)
            R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) * s
            rh, rw = turn(q, deg, round(w), round(w * p.height / p.width))[0].shape
            centre = np.array([X0 + (x + rw / 2) / k, Y0 + (y + rh / 2) / k])
            levels = [v for v in (6, 3) if min(tw, th) / v >= 12] or [1.5]
            M, score = lay(np.column_stack([R, centre - R @ np.array([tw / 2, th / 2])]), p, tw, th, levels, False)
            if best is None or score - .04 * flip > best[0]:
                best = (score - .04 * flip, M, p, tw, th, flip)
    _, M, p, tw, th, flip = best
    M, _ = lay(M, p, tw, th, (3, 1.5, 1), True)
    return M, np.asarray(p.resize((tw, th), Image.LANCZOS), float), flip


def around(a: np.ndarray, r: int) -> np.ndarray:
    """The sum of a over a square of 2r+1 pixels around every pixel."""
    c = np.pad(a, ((r + 1, r), (r + 1, r))).cumsum(0).cumsum(1)
    n = 2 * r + 1
    return c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]


def redrawn(g: np.ndarray, dg: np.ndarray, m: np.ndarray) -> np.ndarray:
    """Pixels that no light explains: the ad's product minus the original under the light of its surroundings, and only
    where it differs over three pixels each way. An edge that lies half a pixel off is thinner than that."""
    r = max(6, round(max(m.shape) / 26))
    w = m.astype(float)
    n = around(w, r) + 1e-6
    t, d = np.where(m, g, 0), np.where(m, dg, 0)
    mt, md = around(t, r) / n, around(d, r) / n
    vt, vd = np.maximum(around(t * t, r) / n - mt * mt, 0), np.maximum(around(d * d, r) / n - md * md, 0)
    gain = np.clip((around(t * d, r) / n - mt * md + 4) / (vt + 4), .3, 2.2)
    rest = np.where(m, np.abs(d - md - gain * (t - mt)), 0)
    over = (rest > np.maximum(26, .75 * np.sqrt(vd))).astype(np.uint8) * 255
    return np.asarray(Image.fromarray(over).filter(ImageFilter.MinFilter(3))) > 0


def parts(tpl: np.ndarray, d: np.ndarray, m: np.ndarray):
    """The product cut into cells: which of them don't look like the original once the light is taken out.
    [(row, column, why)], cell size, cells judged."""
    h, w = m.shape
    c = max(10, round(max(h, w) / 15))
    seen = m & ~np.isnan(d[..., 0])
    core = seen & (np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5))) > 0)  # the outline mixes with what stands behind it
    d = np.nan_to_num(d)
    g, dg, Lt, Ld = grey(tpl), grey(d), lab(tpl[..., :3]), lab(d)
    gain = (dg[seen].std() + 1e-6) / (g[seen].std() + 1e-6)
    new = redrawn(g, dg, core)
    odd, cells = {}, []
    for y in range(0, h - c // 2, c):
        for x in range(0, w - c // 2, c):
            s = (slice(y, min(h, y + c)), slice(x, min(w, x + c)))
            if m[s].mean() < .4:
                continue
            if seen[s].sum() < .5 * m[s].sum():
                odd[y, x] = "outside"
                continue
            k = core[s]
            if k.sum() < .25 * k.size:
                continue
            detail, sd = g[s][k].std() * gain, dg[s][k].std()
            cells.append((y, x, detail, sd, *Lt[s][k].mean(0), *Ld[s][k].mean(0)))
            if detail < 5:  # plain in the original: is something on it now?
                if sd > 3.2 * detail + 11:
                    odd[y, x] = "new"
                continue
            best = 0.0
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    ys, xs = slice(max(0, s[0].start + dy), min(h, s[0].stop + dy)), slice(max(0, s[1].start + dx), min(w, s[1].stop + dx))
                    if dg[ys, xs].shape == k.shape:
                        best = max(best, likeness(g[s], dg[ys, xs], k))
            if best < PART:
                odd[y, x] = "gone" if sd < .35 * detail else "changed"
            elif new[s].sum() >= 5:
                odd[y, x] = "changed"
    if len(cells) >= 12:  # a part may have become another colour or tone: compare with what the light did to the rest
        C = np.array(cells)
        y, x, tone = C[:, 0] / h, C[:, 1] / w, C[:, 4] / 100
        X = np.stack([tone, tone * x, tone * y, x, y, np.ones(len(C))], 1)
        keep = np.ones(len(C), bool)
        for _ in range(8):
            p = np.linalg.lstsq(X[keep], C[keep, 7], rcond=None)[0]
            off = np.abs(C[:, 7] - X @ p)
            now = off <= max(5, 2.5 * np.median(off))
            if (now == keep).all() or now.sum() < 8:
                break
            keep = now
        tint = C[:, 8:10] - C[:, 5:7] * dimmed(C[:, 4], C[:, 7])[:, None]
        tint = np.hypot(*(tint - np.median(tint, 0)).T)
        for (y, x, *_), o, q in zip(cells, off, tint):
            if (o > max(15, 4 * np.median(off)) or q > max(14, 4 * np.median(tint))) and (y, x) not in odd:
                odd[y, x] = "gone"
    return [(y, x, why) for (y, x), why in odd.items()], c, len(cells) + sum(v == "outside" for v in odd.values())


def compare(pack: Path, design: Path, at=None) -> dict:
    prod, ad = product_of(pack), np.asarray(Image.open(design).convert("RGB"), float)
    if min(prod.size) < 24:
        raise ValueError(f"{pack.name}: the product is only {prod.width}x{prod.height} px, too small to compare")
    M, tpl, flip = register(prod, ad, at)
    side = float(np.clip(max(np.linalg.norm(M[:, 0]) * tpl.shape[1], np.linalg.norm(M[:, 1]) * tpl.shape[0]), 200, min(900, max(prod.size))))
    big = prod.transpose(Image.FLIP_LEFT_RIGHT) if flip else prod
    big = big.resize((max(12, round(prod.width * side / max(prod.size))), max(12, round(prod.height * side / max(prod.size)))), Image.LANCZOS)
    M, tpl = M @ np.diag([tpl.shape[1] / big.width, tpl.shape[0] / big.height, 1.]), np.asarray(big, float)  # from here on one pixel is one pixel of the ad
    m = tpl[..., 3] > 128
    d = sample(ad, M, m.shape)
    like = likeness(grey(tpl), np.where(np.isnan(d[..., 0]), np.nan, grey(np.nan_to_num(d))), m)
    out = {"likeness": round(like, 2), "box": [round(v) for v in box_of(M, m.shape)], "problems": [], "notes": [], "at": at, "matrix": M, "tpl": tpl, "flip": flip, "ad": ad, "odd": []}
    A = M[:, :2]
    sx, sy = np.linalg.norm(A[:, 0]), np.linalg.norm(A[:, 1])
    slant = abs(math.degrees(math.asin(float(np.clip(A[:, 0] @ A[:, 1] / (sx * sy), -1, 1)))))
    wide = (sx / tpl.shape[1] * prod.width) / (sy / tpl.shape[0] * prod.height)
    lost = max(wide, 1 / wide) > 1.6 or slant > 15  # nobody stretches a pack this far: another thing was matched
    if lost or like < (SAME if at else SAME + .2):  # looked for in the whole picture: a weak match may be another thing
        out["verdict"] = "NOT PROVEN"
        out["notes"].append("the ad doesn't show this photograph of the product, or shows it from another side"
                            + ("" if at else ", or it wasn't found: say where it stands with --at x,y,width,height") + ". Compare both by eye, part by part, on the sheet")
        return out
    out["wide"], out["turn"] = round(wide - 1, 3), round(math.degrees(math.atan2(A[1, 0], A[0, 0])), 1)
    if flip:
        out["problems"].append("mirrored: left and right are swapped, so its lettering reads backwards")
    if max(wide, 1 / wide) - 1 > STRETCH:
        out["problems"].append(f"stretched: {max(wide, 1 / wide) - 1:.0%} too {'wide' if wide > 1 else 'tall'} for its height" if wide > 1 else f"stretched: {1 / wide - 1:.0%} too tall for its width")
    if slant > 3:
        out["problems"].append(f"slanted by {slant:.0f}°")
    k = m & ~np.isnan(d[..., 0])
    a, b = lab(tpl[..., :3][k]), lab(d[k])
    # colour where it matters: the product's own colours, each on its own, so a small red logo counts beside a white box
    hue = np.degrees(np.arctan2(a[:, 2], a[:, 1])) // 45
    kind = np.where(np.hypot(a[:, 1], a[:, 2]) < 12, -9, hue)
    worst = (0.0, "", "")
    for v in np.unique(kind):
        s = kind == v
        if s.mean() < .03:
            continue
        far = float(np.hypot(*np.median(b[s, 1:] - a[s, 1:] * dimmed(a[s, 0], b[s, 0])[:, None], 0)))
        if far > worst[0]:
            worst = (far, hexof(np.median(tpl[..., :3][k][s], 0)), hexof(np.median(d[k][s], 0)))
    out["colour"] = round(worst[0], 1)
    if worst[0] > HUE:
        out["problems"].append(f"colour: {worst[1]} has become {worst[2]}")
    odd, c, judged = parts(tpl, d, m)
    out["odd"], out["cell"], out["parts"] = odd, c, judged
    for why, text in (("changed", "looks different"), ("gone", "is missing or covered"), ("new", "has something on it that the original doesn't"), ("outside", "lies outside the ad")):
        spots = [o for o in odd if o[2] == why]
        if spots and (len(spots) > 1 or why != "new"):
            y, x = np.mean([[s[0], s[1]] for s in spots], 0) + c / 2
            px, py = M @ np.array([x, y, 1])
            line = f"{len(spots)} of {judged} parts: around {px:.0f}, {py:.0f} the product {text}"
            faint = why == "outside" or len(spots) == 1 and max(m.shape) < 400  # in a small product one odd part is as often the scaling
            out["notes" if faint else "problems"].append(line)
    out["verdict"] = "DIFFERENT" if out["problems"] else "SAME"
    return out


def best_of(packs: list[Path], design: Path, at) -> tuple[Path, dict]:
    """The client's picture that fits this spot best, and the comparison with it. First where the layout says the product stands;
    if that isn't it (the layer is a whole scene), anywhere inside."""
    best = None
    for where in (at, None):
        for f in packs:
            r = compare(f, design, where)
            if best is None or (r["verdict"] == "SAME", r["likeness"]) > (best[1]["verdict"] == "SAME", best[1]["likeness"]):
                best = f, r
        if best[1]["verdict"] != "NOT PROVEN":
            break
    return best


def hexof(c) -> str:
    return "#%02x%02x%02x" % tuple(int(np.clip(v, 0, 255)) for v in c)


def box_of(M, shape):
    h, w = shape
    p = M @ np.array([[0, w, w, 0], [0, 0, h, h], [1, 1, 1, 1]])
    return p[0].min(), p[1].min(), p[0].max() - p[0].min(), p[1].max() - p[1].min()


def sheet(r: dict, out: Path) -> Path:
    """Left the client's product, right the same part of the ad laid over it; the parts that differ are framed."""
    tpl, m = r["tpl"], r["tpl"][..., 3] > 128
    h, w = m.shape
    left = np.where(m[..., None], tpl[..., :3], 236)
    if r["verdict"] == "NOT PROVEN":
        H, W = r["ad"].shape[:2]
        x, y, bw, bh = r["at"] or (0, 0, W, H)  # no place that can be trusted: show where the layout says it stands, or everything
        right = Image.fromarray(r["ad"].astype(np.uint8)).crop((max(0, round(x)), max(0, round(y)), min(W, round(x + bw)), min(H, round(y + bh))))
    else:
        d = sample(r["ad"], r["matrix"], m.shape)
        right = Image.fromarray(np.nan_to_num(d, nan=236).astype(np.uint8))
    k = 760 / h
    a = Image.fromarray(left.astype(np.uint8)).resize((round(w * k), 760), Image.LANCZOS)
    b = right.resize((max(1, round(right.width * 760 / right.height)), 760), Image.LANCZOS)
    pen = ImageDraw.Draw(b)
    c = r.get("cell", 0)
    for y, x, why in r["odd"]:
        pen.rectangle([x * k, y * k, (x + c) * k, (y + c) * k], outline="#ff2d00", width=3)
    im = Image.new("RGB", (a.width + b.width + 72, 808), "#8a8a8a")
    im.paste(a, (24, 24))
    im.paste(b, (a.width + 48, 24))
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack")
    ap.add_argument("design")
    ap.add_argument("--at", help="where the product stands in the ad: x,y,width,height")
    ap.add_argument("--out")
    a = ap.parse_args()
    at = [float(v) for v in a.at.split(",")] if a.at else None
    if at and len(at) != 4:
        raise ValueError("--at needs four numbers: x,y,width,height")
    r = compare(Path(a.pack), Path(a.design), at)
    print(f"{r['verdict']}  likeness {r['likeness']}" + (f", {r['wide']:+.1%} wide, turned {r['turn']}°, colour shift {r['colour']}, {r['parts']} parts" if "wide" in r else ""))
    for p in r["problems"]:
        print("  -", p)
    for n in r["notes"]:
        print("  note:", n)
    if a.out:
        print("sheet:", sheet(r, Path(a.out)).as_posix())
    return 0 if r["verdict"] == "SAME" else 1


if __name__ == "__main__":
    cli(main)
