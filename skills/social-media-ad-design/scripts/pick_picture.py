#!/usr/bin/env python3
"""Several pictures for one ad on one sheet, so the choice is made once, side by side, before anything is built.

  py pick_picture.py a.png b.png [c.png d.png] [--out sheet.jpg]
  py pick_picture.py --from <folder the generator saves in> --new 2      waits until two new pictures lie there (four minutes at most)

Each picture is shown whole, as small as on a phone, and twice at full size: its busiest place (hands, joins, lettering: where
generated pictures break) and its calmest one (a wall that is mottled, banded or noisy). Under it, what can be measured: how much
of it is calm and where words could go, colour pushed too far, softness, burnt light. What it means is for the eye:
QUESTIONS are printed with it. One look replaces six or more.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, expand  # noqa: E402
from close_look import font  # noqa: E402

KINDS = {".png", ".jpg", ".jpeg", ".webp"}
QUESTIONS = """For each picture, before you choose: say in one sentence with a verb what happens in it. Would it still happen without the product?
Does the small one say the brief's point? Does the product contradict its own promise (oil where the claim is crunch, cream still wet on the hand)?
Could it have been taken: a shadow under everything that stands, the right size for a hand, what bears the weight, whose hands these are?
Which prop could go? Then for the better one, as its critic: what exactly is wrong and where; why it weakens this ad; the one sentence that puts it right
("The same photograph. One thing is different: ..."), saying what is there afterwards. Nothing a stranger would notice: leave it alone.
Then a mark from 1 to 10. Below 7 it is a draft: change what one sees, not the wording (new pictures for the weakest took 15 of 16 votes). After three rounds stop, and tell the client what you couldn't reach."""


def room(calm: np.ndarray) -> tuple[float, str]:
    """The largest calm rectangle, a rough patch in twenty allowed: its share of the picture and where it is."""
    h, w = calm.shape
    s = np.pad(~calm, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    best = (0, 0, 0, 0, 0)
    for y0 in range(h):
        for y1 in range(y0 + 2, h + 1):
            r = s[y1] - s[y0]
            rough = r[None, :] - r[:, None]  # [x0, x1]
            wide = np.arange(w + 1)[None, :] - np.arange(w + 1)[:, None]
            size = np.where((wide > 2) & (rough <= .05 * wide * (y1 - y0)), wide * (y1 - y0), 0)
            if size.max() > best[0]:
                x0, x1 = np.unravel_index(int(size.argmax()), size.shape)
                best = (int(size.max()), y0, y1, x0, x1)
    n, y0, y1, x0, x1 = best
    return n / (h * w), f"{x0 / w:.0%} to {x1 / w:.0%} across, {y0 / h:.0%} to {y1 / h:.0%} down"


def study(f: Path) -> dict:
    im = Image.open(f).convert("RGB")
    k = max(1, im.width // 1080)
    a = im.reduce(k) if k > 1 else im
    W = 540
    a = a.resize((W, round(a.height * W / a.width)), Image.LANCZOS)
    g = a.convert("L")
    fine, wide = (np.asarray(g.filter(ImageFilter.GaussianBlur(r)), np.float32) for r in (1.5, 14))
    n = 27
    h, w = fine.shape[0] // n, W // n
    cells = lambda x: x[:h * n, :w * n].reshape(h, n, w, n).transpose(0, 2, 1, 3).reshape(h, w, -1)  # noqa: E731
    rough = cells(fine - wide).std(2) / np.maximum(cells(wide).mean(2), 25) * 100  # contrast inside each patch, grain left out
    calm = rough < 4
    hsv = np.asarray(a.convert("HSV"), np.float32) / 255
    L = np.asarray(g, np.float32)
    share, place = room(calm)
    full = np.asarray(im.convert("L"), np.float32)
    edge = float(np.percentile(np.hypot(*np.gradient(full)), 99.7))
    said = [f"{calm.mean():.0%} calm; " + (f"room for words {place}" if share >= .12 else "no room for words")]
    if calm.mean() < .45:
        said.append("restless: more than half is texture or things")
    if (neon := float(((hsv[..., 1] > .8) & (hsv[..., 2] > .55)).mean())) > .02:
        said.append(f"{neon:.0%} is colour at full strength: looks painted")
    if edge < 12:
        said.append("nothing in it is sharp")
    if (burnt := float((L > 252).mean())) > .02 and float((L > 235).mean()) < .5:
        said.append(f"{burnt:.0%} burnt out")
    size = 300

    def spot(score):  # the patch of the full picture round the strongest place
        y, x = np.unravel_index(int(np.argmax(score)), score.shape)
        s = im.width / W * n
        cx, cy = min(max((x + .5) * s, size / 2), im.width - size / 2), min(max((y + .5) * s, size / 2), im.height - size / 2)
        return im.crop((int(cx - size / 2), int(cy - size / 2), int(cx + size / 2), int(cy + size / 2)))

    p = np.pad(np.minimum(rough, 40), 1, mode="edge")
    near = sum(p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    return {"file": f, "im": im, "said": said, "busy": spot(near), "calm": spot(-near)}


def sheet(files: list[Path], out: Path) -> Path:
    S = [study(f) for f in files]
    H, pad = (720 if len(S) < 4 else 600), 16
    wide = [round(s["im"].width * H / s["im"].height) for s in S]
    col = [max(w, 320) + pad + 200 for w in wide]
    W = sum(col) + pad * (len(S) + 1)
    out_im = Image.new("RGB", (W, H + 130), (128, 128, 128))
    d, x = ImageDraw.Draw(out_im), pad
    for i, (s, w, c) in enumerate(zip(S, wide, col), 1):
        out_im.paste(s["im"].resize((w, H), Image.LANCZOS), (x, pad))
        rx, y = x + w + pad, pad
        small = s["im"].resize((120, round(120 * s["im"].height / s["im"].width)), Image.LANCZOS)
        out_im.paste(small, (rx, y))
        y += small.height + 12
        for name in ("busy", "calm"):
            out_im.paste(s[name].crop((50, 40, 250, 260)), (rx, y))  # at full size
            y += 232
        d.text((x, H + pad + 8), f"{i}  {s['file'].name}  {s['im'].width}x{s['im'].height}", font=font(22), fill="white")
        line, yy = "", H + pad + 40
        for word in ("; ".join(s["said"])).split():
            if d.textlength(f"{line} {word}", font=font(19)) > c:
                d.text((x, yy), line, font=font(19), fill="white")
                line, yy = "", yy + 23
            line = f"{line} {word}".strip()
        d.text((x, yy), line, font=font(19), fill="white")
        x += c + pad
    out.parent.mkdir(parents=True, exist_ok=True)
    out_im.save(out, quality=88)
    return out


def arrivals(folder: Path, n: int, seen: float = 0, wait: float = 240) -> list[Path]:
    """The pictures nobody has looked at yet, as soon as there are n and none is still being written. A fast generator is done
    before anybody waits for it, so those of the last five minutes count too: this once waited four minutes for pictures that were there."""
    since, end = max(seen, time.time() - 300), time.time() + wait
    while True:
        new = sorted((f for f in folder.rglob("*") if f.suffix.lower() in KINDS and f.stat().st_mtime > since), key=lambda f: f.stat().st_mtime)
        if len(new) >= n and time.time() - new[-1].stat().st_mtime > 1.5:
            return new
        if time.time() > end:
            if new:
                return new
            old = max((f for f in folder.rglob("*") if f.suffix.lower() in KINDS), key=lambda f: f.stat().st_mtime, default=None)
            raise ValueError(f"no new picture in {folder.as_posix()} after {wait:.0f} s: look at the generator, or name the pictures"
                             + (f" (the newest there is {old.name}, {time.strftime('%d %b %H:%M', time.localtime(old.stat().st_mtime))})" if old else ""))
        time.sleep(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pictures", nargs="*")
    ap.add_argument("--from", dest="folder", type=Path)
    ap.add_argument("--new", type=int, default=2)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    files = [Path(p) for p in expand(a.pictures)] if a.pictures else arrivals(a.folder, a.new) if a.folder else []
    if not files:
        raise ValueError("name the pictures, or --from <folder>")
    print(f"Look at {sheet(files[-4:], a.out or files[0].with_name('pick.jpg')).as_posix()}\n{QUESTIONS}")


if __name__ == "__main__":
    cli(main)
