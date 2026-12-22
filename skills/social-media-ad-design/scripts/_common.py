"""Shared helpers for the social-media-ad-design scripts.

Standard library + Pillow + numpy. Network access uses urllib with a polite
User-Agent, a timeout, simple per-host rate limiting and robots.txt checks.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
KB_DIR = SKILL_DIR / "knowledge-base"
# The user's own references, job log and feeds live outside the skill, so updating or reinstalling it never erases them.
USER_DIR = Path(os.environ.get("SMAD_HOME", Path.home() / ".social-media-ad-design"))
CACHE_DIR = Path(os.environ.get("SMAD_CACHE", Path.home() / ".cache" / "social-media-ad-design"))

USER_AGENT = "Mozilla/5.0 (compatible; creative-research-script/1.0; +reference research for design)"
_last_hit: dict[str, float] = {}
_robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
MIN_DELAY = float(os.environ.get("SMAD_MIN_DELAY", "1.0"))  # seconds between hits to one host

# Windows consoles default to cp1252; make output UTF-8 so titles don't crash prints.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def eprint(*a):
    print(*a, file=sys.stderr)


def cli(main):
    """Run a script's main(): user mistakes become one clear line and exit code 2, not a Python traceback.
    Set SMAD_DEBUG=1 to see the full traceback."""
    if os.environ.get("SMAD_DEBUG"):
        return main()
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except FileNotFoundError as e:
        sys.exit(_fail(f"file not found: {e.filename or e}"))
    except (ValueError, OSError) as e:  # includes PIL's UnidentifiedImageError and bad JSON
        sys.exit(_fail(str(e).splitlines()[0] if str(e) else e.__class__.__name__))
    except (KeyError, TypeError, AttributeError, IndexError, ZeroDivisionError) as e:
        sys.exit(_fail(f"the input isn't in the expected form ({e.__class__.__name__}: {str(e)[:120]}). "
                       "If the input is right, this is a bug: run again with SMAD_DEBUG=1 and report the traceback"))


def _fail(msg) -> int:
    eprint(f"error: {msg}")
    return 2


def expand(specs) -> list[str]:
    """Paths, globs and URLs -> list of paths. A missing file or a pattern that matches nothing is an error."""
    import glob
    out = []
    for s in specs:
        if re.match(r"^https?://", s):
            out.append(s)
        elif any(c in s for c in "*?[") and not Path(s).exists():
            got = sorted(glob.glob(s))
            if not got:
                raise FileNotFoundError(2, "nothing matches", s)
            out += got
        elif not Path(s).exists():
            raise FileNotFoundError(2, "missing", s)
        else:
            out.append(s)
    return out


def positive(s) -> int:
    """argparse type for --limit and the like."""
    n = int(s)
    if n < 1:
        raise ValueError
    return n


def is_thumb(path) -> bool:
    """The small copies render.py --thumb and check.py write next to a render."""
    return str(path).endswith(("-thumb.png", "-200.png", "-strip.png"))


def robots_allowed(url: str) -> bool:
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=10) as r:
                rp.parse(r.read().decode("utf-8", "replace").splitlines())
            _robots[base] = rp
        except Exception:
            _robots[base] = None  # no robots / unreachable -> allowed
    rp = _robots[base]
    return True if rp is None else rp.can_fetch(USER_AGENT, url)


def fetch(url: str, *, timeout: int = 20, check_robots: bool = True, accept: str = "*/*",
          max_bytes: int = 15_000_000, headers: dict | None = None) -> tuple[bytes, str]:
    """GET a URL politely. Returns (body, content_type). Raises on failure."""
    if not re.match(r"https?://", url, re.I):  # lists of links come from web pages: never let one read a local file
        raise ValueError(f"not a web address: {url[:80]}")
    if check_robots and not robots_allowed(url):
        raise PermissionError(f"robots.txt disallows {url}")
    host = urllib.parse.urlparse(url).netloc
    wait = MIN_DELAY - (time.time() - _last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    h = {"User-Agent": USER_AGENT, "Accept": accept}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(max_bytes)
            ctype = r.headers.get("Content-Type", "")
    finally:
        _last_hit[host] = time.time()
    return body, ctype


def fetch_json(url: str, **kw):
    body, _ = fetch(url, accept="application/json", **kw)
    return json.loads(body.decode("utf-8", "replace"))


TRACKING = re.compile(r"^(utm_|fbclid|gclid|mc_|igshid|igsh$|ref$|ref_src)")
SHARE = {"twitter.com": {"s", "t"}, "x.com": {"s", "t"}, "youtube.com": {"si"}, "youtu.be": {"si"}, "open.spotify.com": {"si"}}


def normalize_url(url: str) -> str:
    """Canonical form for de-duplication: https, no www, no tracking params, no fragment, no trailing slash."""
    if not url:
        return ""
    p = urllib.parse.urlparse(url.strip())
    netloc = p.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    share = SHARE.get(netloc, set()) if netloc not in ("x.com", "twitter.com") or "/status/" in p.path else set()
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if not TRACKING.match(k) and k not in share]
    path = re.sub(r"/+$", "", p.path) or "/"
    return urllib.parse.urlunparse(("https", netloc, path, "", urllib.parse.urlencode(sorted(q)), ""))


def read_jsonl(path, must_exist: bool = False) -> list[dict]:
    path = Path(path)
    if not path.exists():
        if must_exist:
            raise FileNotFoundError(2, "missing", str(path))
        return []
    out = []
    # split on newlines only: splitlines() also breaks on U+2028 and similar characters inside pin titles
    for line in path.read_text(encoding="utf-8").split("\n"):
        line = line.strip()
        if line:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                row = None
            if isinstance(row, dict):
                out.append(row)
            else:
                eprint(f"skip bad line in {path}")
    return out


def read_json(path):
    """A JSON file, or one line that says which file is wrong."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except ValueError as e:
        raise ValueError(f"{path} is not readable JSON: {e}") from None


def read_layout(path) -> dict:
    """The layout map render.py writes next to each PNG."""
    L = read_json(path)
    nums = lambda d, keys: isinstance(d, dict) and all(isinstance(d.get(k), (int, float)) for k in keys)  # noqa: E731
    if not (isinstance(L, dict) and isinstance(L.get("elements"), list) and nums(L.get("canvas"), "wh")
            and all(nums(e, ()) and nums(e.get("box"), "xywh") and "kind" in e for e in L["elements"])):
        raise ValueError(f"{path} is not a layout map from render.py, or only part of one (render again)")
    return L


def scripts_in(text: str) -> set[str]:
    """Writing systems in a text: {'Latin', 'Devanagari'}. Empty for prices and signs."""
    import unicodedata
    return {unicodedata.name(ch, "?").split()[0].title() for ch in text or "" if ch.isalpha()}


def read_words(path) -> str:
    """A text somebody saved in any editor. Another encoding is named, not guessed: a wrong guess turns ₹ into other letters."""
    raw = Path(path).read_bytes()
    try:
        return raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError:
        raise ValueError(f"{path} isn't saved as UTF-8: open it and save it again with that encoding") from None


def write_whole(path, data) -> None:
    """Write a file in one step, so a crash or a full disk leaves the old version and never half a file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.tmp")
    try:
        tmp.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def write_jsonl(path, rows, append: bool = False):
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    if not append:
        return write_whole(path, text)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(text)


def load_image(src: str):
    """Open a local path or an http(s) URL as an RGB PIL image (URL images are cached, not kept in the project)."""
    from PIL import Image
    if re.match(r"^https?://", src):
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cpath = CACHE_DIR / (hashlib.sha1(src.encode()).hexdigest() + ".img")
        if not cpath.exists():
            body, _ = fetch(src, check_robots=False, accept="image/*")
            try:
                write_whole(cpath, body)
            except PermissionError:  # Windows: another run is reading the copy it just saved
                if not cpath.exists():
                    raise
        im = Image.open(cpath)
    else:
        im = Image.open(src)
    if getattr(im, "is_animated", False):
        im.seek(0)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg
    return im.convert("RGB")


def prefetch(srcs, workers: int = 8) -> None:
    """Download remote images into the cache side by side; failures surface later, in load_image."""
    from concurrent.futures import ThreadPoolExecutor

    def one(u):
        try:
            load_image(u)
        except Exception:
            pass
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, {u for u in srcs if str(u).startswith("http")}))


def dhash(im, size: int = 8) -> str:
    """64-bit difference hash as 16 hex chars (robust to resize/recompress)."""
    g = im.convert("L").resize((size + 1, size))
    px = list(g.getdata())
    bits = 0
    for row in range(size):
        for col in range(size):
            left = px[row * (size + 1) + col]
            right = px[row * (size + 1) + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return f"{bits:0{size*size//4}x}"


def phash(im) -> str:
    """64-bit DCT perceptual hash (needs numpy)."""
    import numpy as np
    g = np.asarray(im.convert("L").resize((32, 32)), dtype=np.float64)
    n = 32
    k = np.arange(n)
    dct_m = np.cos(np.pi * (2 * k[None, :] + 1) * k[:, None] / (2 * n))
    d = dct_m @ g @ dct_m.T
    low = d[:8, :8].flatten()
    med = np.median(low[1:])
    bits = 0
    for v in low:
        bits = (bits << 1) | (1 if v > med else 0)
    return f"{bits:016x}"


def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def parse_format(fmt: str) -> tuple[int, int]:
    m = re.match(r"^\s*(\d+)\s*[x×X]\s*(\d+)\s*$", fmt or "")
    if not m:
        raise ValueError(f"format must look like 1080x1350, got {fmt!r}")
    w, h = int(m.group(1)), int(m.group(2))
    if not (64 <= w <= 8192 and 64 <= h <= 8192):
        raise ValueError(f"format {w}x{h} is out of range: each side must be 64 to 8192 px")
    return w, h


SIZE_IN_NAME = re.compile(r"[-_ ](\d{2,4}x\d{2,4})(?:x(\d{1,2}))?$")


def slide_of(fmt: str) -> tuple[str, int, int]:
    """'1080x1350#2/4' is the second of four carousel slides: ('1080x1350', 2, 4)."""
    size, _, part = fmt.partition("#")
    k, _, n = part.partition("/")
    return size, int(k or 1), int(n or 1)


def sizes_for(f: Path, files: list[Path], asked: list[str]) -> list[str]:
    """The sizes to render one design at: the one in its name ('launch-1080x1920'; 'launch-1080x1350x4' is one wide
    design cut into four slides), else what was asked for, else the feed. A size asked for is left out when another
    file in the same call was built for it (launch-1080x1350 beside launch-1080x1920)."""
    m = SIZE_IN_NAME.search(f.stem)
    if not m:
        return asked or ["1080x1350"]
    own, n = m[1], int(m[2] or 1)
    if n > 1:
        return [f"{own}#{k}/{n}" for k in range(1, n + 1)]
    others = {g.stem for g in files if g.parent == f.parent}
    return [s for s in asked if s == own or f.stem[:-len(own)] + s not in others] if asked else [own]


def export_stem(stem: str, fmt: str) -> str:
    size, k, n = slide_of(fmt)
    m = SIZE_IN_NAME.search(stem)
    if n > 1:
        return f"{stem[:m.start()]}-{k}-{size}"
    return stem if m and m[1] == size and not m[2] else f"{stem}-{size}"


def cached(kind: str, key_bytes: bytes, compute):
    """Return a JSON result stored under the content hash, computing it once. Same input, no repeat work."""
    import hashlib
    import json
    h = hashlib.sha256(kind.encode() + b"\0" + key_bytes).hexdigest()[:32]
    f = CACHE_DIR / "results" / kind / f"{h}.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8")), True
        except ValueError:
            pass
    r = compute()
    try:
        write_whole(f, json.dumps(r, ensure_ascii=False))
    except PermissionError:  # another run saved the same result a moment ago
        pass
    return r, False
