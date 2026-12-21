#!/usr/bin/env python3
"""Run every test in its own process, several at a time. Same tests as `python -m unittest discover -s tests`, 3-5x faster.
  python tests/run.py            all
  python tests/run.py Gate       only tests whose name matches"""
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
tests = []
for f in sorted((ROOT / "tests").glob("test_*.py")):
    cls = ""
    for line in f.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"class (\w+)\(unittest", line):
            cls = m[1]
        elif m := re.match(r"    def (test_\w+)", line):
            tests.append(f"{f.stem}.{cls}.{m[1]}")
if len(sys.argv) > 1:
    tests = [t for t in tests if re.search(sys.argv[1], t)]


def go(t):
    r = subprocess.run([sys.executable, "-m", "unittest", f"tests.{t}"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return t, r.returncode, r.stderr


start, bad = time.time(), 0
with ThreadPoolExecutor(min(8, max(4, (os.cpu_count() or 2) // 2))) as ex:  # half the cores: the browser needs some too
    for t, code, err in ex.map(go, tests):
        print(("ok    " if code == 0 else "FAIL  ") + t, flush=True)
        if code:
            bad += 1
            print(err)
print(f"{len(tests) - bad} of {len(tests)} passed in {time.time() - start:.0f}s")
sys.exit(1 if bad or not tests else 0)
