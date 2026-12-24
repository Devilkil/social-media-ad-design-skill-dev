"""Checks for the skill package: structure, data, links, privacy and the main scripts. Run: python -m unittest discover -s tests -v"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "social-media-ad-design"
SCRIPTS = SKILL / "scripts"
TMP = tempfile.TemporaryDirectory()
T = Path(TMP.name)
ENV = {**os.environ, "SMAD_HOME": str(T / "home"), "SMAD_CACHE": str(T / "cache"), "PYTHONIOENCODING": "utf-8",
       "PYTHONDONTWRITEBYTECODE": "1", "SMAD_PHOTOSHOP": "off"}  # off: a test never draws in the Photoshop that happens to be open


def run(script, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", env=ENV, timeout=300)


def jsonl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").split("\n") if x.strip()]


def text_files():
    skip = {".git", "__pycache__", ".venv"}
    return [p for p in ROOT.rglob("*") if p.is_file() and not skip & set(p.parts)
            and p.suffix in {".md", ".py", ".js", ".jsx", ".json", ".jsonl", ".html", ".yml", ".yaml", ".txt"}]


class Package(unittest.TestCase):
    def setUp(self):
        self.md = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_frontmatter(self):
        head = self.md.split("\n---\n")[0]
        self.assertEqual(re.search(r"^name: (.+)$", head, re.M)[1], SKILL.name)
        desc = re.search(r"^description: >-\n  (.+)$", head, re.M)[1]
        self.assertLessEqual(len(desc), 1024)
        self.assertLessEqual(len(re.search(r"^compatibility: (.+)$", head, re.M)[1]), 500)
        self.assertLess(len(self.md.splitlines()), 500)

    def test_versions_match(self):
        v = re.search(r'version: "(.+)"', self.md)[1]
        for f in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json"):
            self.assertEqual(json.loads((ROOT / f).read_text(encoding="utf-8"))["version"], v, f)
        self.assertIn(f"## [{v}]", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_json_files_parse(self):
        for p in text_files():
            if p.suffix == ".json":
                json.loads(p.read_text(encoding="utf-8"))

    def test_links_and_images_exist(self):
        bad = []
        for p in ROOT.rglob("*.md"):
            t = re.sub(r"```.*?```", "", p.read_text(encoding="utf-8"), flags=re.S)
            for u in re.findall(r'\]\(([^)\s]+)\)|src="([^"]+)"', t):
                u = (u[0] or u[1]).split("#")[0]
                if u and not re.match(r"https?:|mailto:", u) and not (p.parent / u).exists():
                    bad.append((p.name, u))
        self.assertEqual(bad, [])

    def test_pointers_in_the_skill_exist(self):
        made_per_job = {"brief.md", "concepts.md", "research-report.md", "shortlist.jsonl", "candidates.jsonl", "job-log.md"}
        bad = []
        for p in [SKILL / "SKILL.md", *SKILL.glob("references/*.md"), *SKILL.glob("knowledge-base/*.md")]:
            for d, f in re.findall(r"`(?:<SKILL>/)?(scripts|references|knowledge-base|templates)/([\w-]+\.\w+)", p.read_text(encoding="utf-8")):
                if f not in made_per_job and not (SKILL / d / f).exists():
                    bad.append((p.name, f"{d}/{f}"))
        self.assertEqual(bad, [])

    def test_no_private_data(self):
        pats = {"email": r"[\w.+-]+@[\w-]+\.(?:com|net|org|in|co|us|eu|uk|de|fr|info|agency)\b", "user folder": r"[A-Z]:[\\/]+Users[\\/]+\w",
                "key": r"gh[pousr]_\w{20}|sk-[A-Za-z0-9]{20}|AKIA[A-Z0-9]{12}"}
        bad = []
        for p in text_files():
            t = p.read_text(encoding="utf-8")
            bad += [(p.name, k, m[0]) for k, r in pats.items() for m in re.finditer(r, t) if "@media" not in m[0]]
        self.assertEqual(bad, [])

    def test_reference_library(self):
        a, b = (jsonl(SKILL / "knowledge-base" / f) for f in ("pinterest-shortlist.jsonl", "research-shortlist.jsonl"))
        for rows in (a, b):
            self.assertEqual(len({r["ref"] for r in rows}), len(rows))
            self.assertTrue(all(r["note"] for r in rows))
        self.assertTrue(all(r["url"].startswith("https://") for r in b))
        self.assertIn(f"{len(a) + len(b):,}", (ROOT / "README.md").read_text(encoding="utf-8"))


class Scripts(unittest.TestCase):
    def test_help(self):
        for p in SCRIPTS.glob("*.py"):
            if p.name not in {"_common.py", "blender_kit.py"}:
                with self.subTest(p.name):
                    r = run(p.name, "--help")
                    self.assertEqual(r.returncode, 0, r.stderr)

    def test_search(self):
        r = run("pin_search.py", "coffee", "--limit", 5)
        self.assertIn("matches", r.stdout, r.stderr)
        self.assertIn("pinterest.com/pin/", r.stdout)

    def test_every_studied_ad_says_where_things_stand(self):
        rows = [r for f in ("pinterest-shortlist.jsonl", "research-shortlist.jsonl") for r in jsonl(SKILL / "knowledge-base" / f)]
        seen = [r for r in rows if r.get("place")]
        self.assertGreaterEqual(len(seen), len(rows) - 3)  # three old entries have lost their picture
        place = re.compile(r"(0|[a-i][LMS](x\*|\*x|[x*])?) (-|[a-i][opwbs][gms]) [a-itn-]")
        look = re.compile(r"[fmgitu][wmcxtk-][hsdbne-][pgrxsw]")
        self.assertEqual([r["ref"] for r in seen if not place.fullmatch(r["place"]) or not look.fullmatch(r["look"])], [])
        self.assertEqual([r["ref"] for r in seen if not 0 <= r.get("bright", 0) <= 1 or not 0 <= r.get("letters", 0) <= 1], [])
        self.assertEqual([r["ref"] for r in rows if r.get("strong") and not r.get("why")], [])
        sys.path.insert(0, str(SCRIPTS))
        import pin_search
        self.assertTrue(all(pin_search.laid_out(r).startswith(("subject ", "no subject")) for r in seen))

    def test_search_by_layout(self):
        sys.path.insert(0, str(SCRIPTS))
        import pin_search
        self.assertEqual([pin_search.spots(x) for x in ("top-left", "bottom", "left", "none", "product")], ["a", "ghi", "adg", "-", "t"])
        r = run("pin_search.py", "--trade", "food", "--headline", "left", "--logo", "bottom-right", "--strong", "--limit", 4)
        found = [x for x in r.stdout.splitlines() if "headline " in x and "logo " in x]
        self.assertEqual(len(found), 4, r.stdout + r.stderr)
        for x in found:
            self.assertRegex(x, r"headline (top|middle|bottom)[ -]left.*logo bottom[ -]right")
        r = run("pin_search.py", "--trade", "auto", "--where")
        self.assertRegex(r.stdout, r"\d+ ads, \d+ of them marked strong", r.stderr)
        self.assertIn("no place on the page", run("pin_search.py", "--logo", "top-bottom").stderr)

    def test_the_start_page_shows_how_strong_ads_of_the_trade_are_laid_out(self):
        sys.path.insert(0, str(SCRIPTS))
        import concept_check
        ads = concept_check.near_ads("dentist", "a child is afraid of the first visit")
        strong = [r for r in ads if r.get("strong")]
        self.assertEqual((len(ads), len(strong), {r["trade"] for r in strong}), (6, 2, {"health"}))
        self.assertFalse([r for r in concept_check.near_ads("pottery class", "an evening without a screen") if r.get("strong")])  # not cars of a class
        self.assertRegex(concept_check.sheet("dentist", "a child is afraid"), r"Why it works: .*Laid out: subject .*headline.*logo")

    def test_your_references_stay_out_of_the_skill(self):
        shipped = SKILL / "knowledge-base" / "reference-index.jsonl"
        before = shipped.read_bytes()
        r = run("kb.py", "add", "--url", "https://example.com/ad", "--brand", "Zebra", "--why", "stripes make the headline")
        self.assertIn("added", r.stdout, r.stderr)
        self.assertIn("skipped", run("kb.py", "add", "--url", "https://example.com/ad").stdout)
        self.assertIn("Zebra", run("kb.py", "search", "stripes headline").stdout)
        self.assertEqual(shipped.read_bytes(), before)
        self.assertTrue((T / "home" / "reference-index.jsonl").exists())

    def test_patterns_work_whether_or_not_the_shell_expands_them(self):
        """PowerShell passes exports/*.png through as text; bash turns it into many arguments. Both must work."""
        d = T / "patterns"
        d.mkdir(exist_ok=True)
        for i, name in enumerate(("kanosa", "mitti", "aadha")):
            shutil.copy(ROOT / "assets" / "examples" / f"{name}.jpg", d / f"r{i}.jpg")
        mine = ROOT / "assets" / "examples" / "seedhi.jpg"
        for refs in ([d / "*.jpg"], sorted(d.glob("*.jpg"))):
            r = run("originality_check.py", mine, "--refs", *refs)
            self.assertIn("compared against 3 references", r.stdout, r.stderr)
        self.assertEqual(run("originality_check.py", d / "r1.jpg", "--refs", *sorted(d.glob("*.jpg"))).returncode, 1)
        from PIL import Image, ImageOps
        ad = Image.open(d / "r1.jpg").convert("RGB")
        ImageOps.fit(ad, (900, 900)).save(T / "square.png")  # a 4:5 ad reused as a square is still a copy
        self.assertIn("REPLICATION", run("originality_check.py", T / "square.png", "--refs", d / "*.jpg").stdout)
        self.assertEqual(run("slop_check.py", d / "*.jpg").stdout.count("score"), 3)

    def test_render_and_validate_every_format(self):
        unfilled = SKILL / "templates" / "ad-canvas.html"
        run("render.py", unfilled, "--format", "1080x1350", "--outdir", T / "raw")
        self.assertIn("placeholder", run("design_validation.py", T / "raw" / "ad-canvas-1080x1350.png").stdout)
        (T / "ad-canvas.html").write_text(unfilled.read_text(encoding="utf-8").replace("Replace me", "Sold out by eleven")
                                          .replace(">Brand<", ">Crumb<"), encoding="utf-8")
        formats = ("1080x1080", "1080x1350", "1080x1920", "1920x1080", "1000x1500", "1200x628")
        r = run("render.py", T / "ad-canvas.html", *(x for f in formats for x in ("--format", f)), "--outdir", T / "out")
        pngs = [T / "out" / f"ad-canvas-{f}.png" for f in formats]
        self.assertEqual([p.name for p in pngs if not p.exists()], [], r.stdout + r.stderr)
        v = run("design_validation.py", *pngs)
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)

    def test_fonts_are_checked_by_what_was_drawn(self):
        f = T / "fonts.html"
        f.write_text("<!doctype html><meta charset=utf-8><style>@font-face{font-family:House;src:local('Arial'),local('Liberation Sans'),local('Helvetica')}</style>"
                     "<body style='margin:0;font-size:90px'><p style='font-family:sans-serif'>Any face → is fine</p><p style='font-family:House'>By another name</p>"
                     "<p style='font-family:\"Nope Sans\",serif'>Not here</p><p style='font-family:\"Nirmala UI\"'>पुणे ₹99</p>"
                     "<p style='font-family:Georgia'>ग्यारह तक</p></body>", encoding="utf-8")
        run("render.py", f, "--outdir", T)
        said = " | ".join(p["what"] for p in json.loads((T / "fonts-1080x1350.layout.json").read_text(encoding="utf-8"))["problems"])
        self.assertIn("Nope Sans (drawn in ", said)
        self.assertNotIn("→", said)
        self.assertNotIn("House", said)
        if sys.platform == "win32":  # the other systems have neither face
            self.assertIn("Georgia has no Devanagari letters: drawn in Nirmala UI", said)
            self.assertNotIn("Nirmala UI (", said)

    def test_small_type_is_judged_by_the_phone_not_the_pixels(self):
        from PIL import Image
        for (w, h), px, bad in (((1920, 1080), 28, True), ((1920, 1080), 43, False), ((1080, 1350), 23, True), ((1080, 1350), 24, False), ((1000, 1500), 22, False)):
            png = T / f"small-{w}-{px}.png"
            Image.effect_noise((w, h), 90).convert("RGB").save(png)
            box = {"x": .2 * w, "y": .3 * h, "w": .5 * w, "h": px}
            png.with_suffix(".layout.json").write_text(json.dumps({"canvas": {"w": w, "h": h}, "problems": [], "elements": [
                {"kind": "text", "id": 0, "role": "logo", "text": "Crumb, Pune", "box": box, "font_size": px, "font_family": "Georgia", "font_weight": "400", "color": "rgba(0, 0, 0, 1)", "words": 2}]}), encoding="utf-8")
            self.assertEqual("type size" in run("design_validation.py", png).stdout, bad, (w, h, px))

    def test_each_design_is_checked_at_the_size_in_its_name(self):
        """A Story saved as x-1080x1920.html used to be drawn, and passed, at 1080x1350."""
        job = T / "sizes"
        (job / "designs").mkdir(parents=True)
        page = (SKILL / "templates" / "ad-canvas.html").read_text(encoding="utf-8").replace("Replace me", "Opens at 7").replace(">Brand<", ">Crumb<")
        for name in ("seven-1080x1350", "seven-1080x1920", "late"):
            (job / "designs" / f"{name}.html").write_text(page, encoding="utf-8")
        out = run("check.py", "design", job, job / "designs" / "*.html").stdout
        for said in ("seven-1080x1350.html@1080x1350", "seven-1080x1920.html@1080x1920", "late.html@1080x1350"):
            self.assertIn(said, out)
        self.assertEqual(sorted(p.name for p in (job / "exports").glob("*.png") if not re.search("-200|-close", p.name)), ["late-1080x1350.png", "seven-1080x1350.png", "seven-1080x1920.png"])
        self.assertIn("look.png (all 3 at once)", out)  # one picture to open, not one per format
        self.assertIn("exports/late-1080x1350-close.png", run("check.py", "design", job, job / "designs" / "late.html").stdout)
        sys.path.insert(0, str(SCRIPTS))
        from _common import sizes_for
        fs = [Path("a-1080x1350.html"), Path("a-1080x1920.html"), Path("b.html")]
        self.assertEqual([sizes_for(f, fs, ["1080x1920"]) for f in fs], [[], ["1080x1920"], ["1080x1920"]])  # the feed file is no Story
        self.assertEqual(sizes_for(fs[0], fs[:1], ["1080x1920"]), ["1080x1920"])  # nothing was built for it: do as asked

    def test_copy_that_gets_an_ad_rejected(self):
        sys.path.insert(0, str(SCRIPTS))
        from claims import rules
        d = json.loads((ROOT / "benchmark" / "data" / "rules-labelled.json").read_text(encoding="utf-8"))
        for brief, line, rule in d["built"] + d["held_out"]:
            with self.subTest(line=line):
                self.assertEqual([r["rule"] for r in rules([line], brief)], [rule] if rule else [])
        self.assertEqual([r["rule"] for r in rules(["Are you", "diabetic?"], "")], ["viewer"])  # one layer per line
        flats = "New launch in Pune: 3 BHK apartments from ₹85 lakh, by Surya Developers."
        job = T / "rules"
        (job / "designs").mkdir(parents=True)
        (job / "research").mkdir()
        (job / "research" / "brief.md").write_text(flats, encoding="utf-8")
        f = job / "designs" / "home-1080x1350.html"
        f.write_text("<body style='margin:0;background:#fff'><h1 data-role='headline' style='margin:120px 80px;font:140px Georgia'>A home in Pune</h1></body>", encoding="utf-8")
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)  # something to look at, not a stop
        self.assertIn("RERA number", r.stdout)
        self.assertIn("rule:", run("check.py", "gate", job).stdout)

    def test_odd_input_gets_a_plain_answer(self):
        from PIL import Image
        d = T / "odd"
        d.mkdir()
        Image.new("RGB", (400, 500), "#c81e1e").save(d / "ad.png")
        Image.new("RGB", (1, 5000), "#c81e1e").save(d / "line.png")
        r = run("check.py", "design", d, d / "ad.png")  # a finished picture used to pass with its text unread
        self.assertEqual((r.returncode, "not ad.png" in r.stderr), (2, True), r.stderr)
        r = run("ps_plan.py", "fidelity", d / "ad.png", d / "line.png")  # used to run for minutes
        self.assertIn("different shapes: 400x500 vs 1x5000", r.stdout + r.stderr)
        for name, text in (("other.json", '{"hello": 1}'), ("half.layout.json", '{"canvas": {"w": 1080, "h": 1350}, "elements": [{"kind": "text", "text": "Hi", "box": null}]}')):
            (d / name).write_text(text, encoding="utf-8")
            for args in (("slop_check.py", d / name), ("layer_spec.py", d / name, "--out", d / "a.json"), ("design_validation.py", d / "ad.png", "--layout", d / name)):
                r = run(*args)  # slop_check called any JSON file clean
                self.assertEqual((r.returncode, "is not a layout map" in r.stderr), (2, True), (args[0], name, r.stdout + r.stderr))
        sys.path.insert(0, str(SCRIPTS))
        from reference_board import parse_nums
        self.assertEqual(parse_nums("1-3, 7,9 - 8"), {1, 2, 3, 7, 8, 9})
        for bad in ("2-", "a", "1-999999999", "1-2-3"):
            with self.assertRaisesRegex(ValueError, "write numbers like"):
                parse_nums(bad)

    def test_stretched_and_blown_up_pictures_are_named(self):
        from PIL import Image
        d = T / "pics"
        d.mkdir()
        for n, size in (("cup.png", (300, 300)), ("wall.jpg", (540, 675)), ("fine.png", (600, 600)), ("tile.png", (40, 40))):
            Image.effect_noise(size, 60).convert("RGB").save(d / n)
        (d / "x.html").write_text("""<style>body{margin:0;width:1080px;height:1350px;position:relative;background:url(tile.png)}img,div,svg{position:absolute}</style>
          <div style="left:0;top:0;width:1080px;height:600px;background:url(wall.jpg) center/cover"></div>
          <img src="cup.png" style="left:100px;top:650px;width:330px;height:300px"><img src="cup.png" style="left:500px;top:650px;width:300px;height:200px;object-fit:cover">
          <img src="cup.png" data-art style="left:820px;top:650px;width:200px;height:300px"><img src="fine.png" style="left:100px;top:1000px;width:300px;padding:10px">
          <img src="fine.png" style="left:500px;top:1000px;width:250px;transform:rotate(12deg)"><img style="left:800px;top:1000px;width:250px;height:90px" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'%3E%3Crect width='10' height='10'/%3E%3C/svg%3E">
          <h1 data-role="headline" style="position:absolute;left:100px;top:1260px;margin:0;font:60px Georgia;color:#fff;background:#111">Tea at five</h1>""", encoding="utf-8")
        out = run("check.py", "design", d, d / "x.html").stdout
        self.assertIn("ERROR image: cup.png is stretched, 10% too wide", out)
        self.assertIn("WARN image: wall.jpg is enlarged to 200% of its own pixels", out)
        self.assertEqual((out.count("is stretched"), out.count("is enlarged")), (1, 1), out)

    def test_one_wide_page_becomes_slides(self):
        page = ("<html><style>body{margin:0}[data-canvas]{position:relative;width:calc(var(--w)*var(--slides));height:var(--h);background:#f4c20d;font:180px Georgia}"
                "h1{position:absolute;top:120px;margin:0;font-size:180px}i{position:absolute;left:300px;top:700px;width:1560px;height:300px;background:#a8571c}</style>"
                "<div data-canvas><i data-role='product' data-bleed></i><h1 data-role='headline' style='left:80px'>5 am</h1>"
                "<h1 data-role='headline' style='left:%dpx'>11 am</h1><p data-role='logo' style='position:absolute;left:1160px;top:1160px;margin:0;font-size:56px'>Crumb</p></div></html>")
        d = T / "wide" / "designs"
        d.mkdir(parents=True)
        (d / "loaf-1080x1350x2.html").write_text(page % 1160, encoding="utf-8")
        r = run("check.py", "design", d.parent, d / "loaf-1080x1350x2.html")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        words = [[e["text"] for e in json.loads((d.parent / "exports" / f"loaf-{k}-1080x1350.layout.json").read_text(encoding="utf-8"))["elements"] if e["kind"] == "text"] for k in (1, 2)]
        self.assertEqual(words, [["5 am"], ["11 am", "Crumb"]])
        self.assertTrue((d.parent / "exports" / "loaf-strip.png").is_file())
        (d / "seam-1080x1350x2.html").write_text(page % 960, encoding="utf-8")  # a headline across the seam
        r = run("check.py", "design", d.parent, d / "seam-1080x1350x2.html")
        self.assertEqual(r.returncode, 1)
        self.assertIn('"11 am" runs off the canvas', r.stdout)

    def test_letters_that_leave_their_line_box_are_seen(self):
        """Hindi vowel signs go above the box the font reports. A font told to report a low box stands in for one here."""
        head = ("<!doctype html><meta charset=utf-8><style>@font-face{font-family:Low;src:local('Arial'),local('Liberation Sans'),local('DejaVu Sans'),local('Helvetica');"
                "ascent-override:40%;descent-override:10%}body{margin:0;background:#fff}p,div{position:absolute;margin:0;left:90px;font:200px/.5 Low}</style><body>")
        pages = {"cut": "<p style='top:-30px'>HOLD</p>", "box": "<div style='top:400px;width:900px;height:100px;overflow:hidden'>HOLD</div>",
                 "touch": "<p style='top:400px'>HOLD</p><p style='top:510px'>HOLD</p>", "fine": "<p style='top:400px'>HOLD</p><p style='top:580px'>HOLD</p>"}
        for name, body in pages.items():
            (T / f"low-{name}.html").write_text(head + body + "</body>", encoding="utf-8")
        run("render.py", *(T / f"low-{n}.html" for n in pages), "--outdir", T / "low")
        said = {n: run("design_validation.py", T / "low" / f"low-{n}-1080x1350.png").stdout for n in pages}
        self.assertIn("runs off the canvas", said["cut"])
        self.assertIn("cut off by its own container", said["box"])
        self.assertIn("touch or overlap", said["touch"])
        self.assertNotIn("ERROR", said["fine"])

    def test_two_type_families_for_each_script(self):
        sys.path.insert(0, str(SCRIPTS))
        from design_validation import families
        def most(*texts):
            return max(len(f) for f in families([{"text": t, "font_family": f} for t, f in texts]).values())
        self.assertEqual(most(("पहले", "Rozha One"), ("मैं", "Modak"), ("120 ठेले", "Mukta")), 3)
        self.assertEqual(most(("Mango", "Anton"), ("Ratnagiri", "Inter"), ("आंबा", "Mukta"), ("रत्नागिरी", "Baloo 2")), 2)
        self.assertEqual(most(("Mango", "Anton"), ("Ratnagiri", "Inter"), ("₹99", "Impact")), 3)

    def test_bad_design_fails(self):
        (T / "bad.html").write_text('<body style="margin:0;background:#fff"><h1 data-role="headline" style="position:absolute;'
                                    'left:80px;top:80px;color:#eee;font:700 90px sans-serif">Unreadable</h1></body>', encoding="utf-8")
        run("render.py", T / "bad.html", "--format", "1080x1350", "--outdir", T / "out")
        self.assertEqual(run("design_validation.py", T / "out" / "bad-1080x1350.png").returncode, 1)

    def test_broken_copy_fails(self):
        sys.path.insert(0, str(SCRIPTS))
        import design_validation as V
        broken = ["Bread from {{time}}", "From undefined, Saturday", "Donâ€™t be late", "Bread \ufffd Saturday", "Hi {name}", "From â‚¹150", "à¤ªà¤¾à¤¨à¥€", "CafÃ©"]
        fine = ["Don’t be late", "5% off", "Café Ünal, São Paulo", "Null Bock? Komm rein", "नमस्ते", "Âge d'or, à bientôt", "Voilà\u00a0! Et «\u00a0ça\u00a0»", "« Voilà\u00a0»", "“AMANHÔ", "MANHÃ…", "CORAÇÃO’S", "From ₹150"]
        for t in broken:
            self.assertTrue(any(p.search(t) for p, _ in V.BROKEN), t)
        for t in fine:
            self.assertFalse(any(p.search(t) for p, _ in V.BROKEN), t)

    def test_copy_is_flagged(self):
        ad = ROOT / "assets" / "examples" / "mitti.jpg"
        r = run("originality_check.py", ad, "--refs", ad)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("REPLICATION", r.stdout)


class Intelligence(unittest.TestCase):
    """The v1.1 checks: concept originality, AI slop, brand memory, campaign consistency, editable layers."""

    def test_worn_concept_is_caught_and_fresh_one_passes(self):
        r = run("concept_check.py", "--category", "coffee", "--json", "A cup of coffee drawn as a battery charging up",
                "A night-shift nurse's mug, chipped, with tally marks of every patient she sat with")
        res = json.loads(r.stdout)["results"]
        self.assertEqual(res[0]["verdict"], "WORN")
        self.assertEqual(res[1]["verdict"], "FRESH")
        self.assertEqual(r.returncode, 1)

    def labelled(self, kind, category=True):
        sys.path.insert(0, str(SCRIPTS))
        import concept_check
        d = json.loads((ROOT / "benchmark" / "data" / "concepts-labelled.json").read_text(encoding="utf-8"))
        return [concept_check.check([s], c if category else None)[0][0]["verdict"] for c, s in d[kind] + d["held_out"].get(kind, [])]

    def test_worn_and_repeated_ideas_keep_being_caught(self):
        """Labelled ideas in benchmark/data."""
        worn = self.labelled("worn")
        self.assertGreaterEqual(worn.count("WORN") / len(worn), .7, worn)
        self.assertNotIn("FRESH", self.labelled("repeat"))

    def test_unusual_ideas_are_left_alone(self):
        fresh, anywhere = self.labelled("fresh"), self.labelled("fresh", category=False)
        self.assertLessEqual(fresh.count("WORN") / len(fresh), .06, fresh)
        self.assertGreaterEqual(fresh.count("FRESH") / len(fresh), .7, fresh)
        self.assertLessEqual(anywhere.count("WORN") / len(anywhere), .06, anywhere)
        from concept_check import check, saturation
        self.assertNotIn("read", [i for _, items, _ in saturation() for i in items])  # an example in brackets, not an idea
        card = [check([s], None)[0][0]["verdict"] for s in ("The office fridge gets a goodbye card taped to its door, signed by the whole team", "A door cut into a giant SIM card")]
        self.assertEqual(card, ["FRESH", "WORN"])  # "SIM card as a door" is not any card on any door
        self.assertNotEqual(check(["The back of an auto with its painted saying, because the person stuck behind it has read it forty times"], "transport")[0][0]["verdict"], "WORN")

    def test_what_the_brief_forbids_is_no_backing(self):
        sys.path.insert(0, str(SCRIPTS))
        from claims import compare
        for brief, ad, stopped in (
                ("Bread shop. Never say 50% off.", "50% off this week", True),
                ("Do not say free. Delivery is free above Rs. 499.", "Free delivery above \u20b9499", True),
                ("Never say cheap, bargain or budget.", "A bargain every day", True),
                ("The ad must not promise a guarantee.", "Results guaranteed", True),
                ("Tone: warm. No mention of price. The course costs \u20b912,000.", "\u20b912,000 for the full course", True),
                ("Discount mat likhna, chai 20 rupaye.", "Discount on chai", True),
                ("We never use preservatives, 100% natural, 20% off this week.", "20% off. 100% natural.", False),
                ("Don't say free without the minimum order of \u20b9499. Free delivery above \u20b9499.", "Free delivery above \u20b9499", False),
                ("Do not include the phone number. Open 24 hours, 4.8 stars on Google.", "4.8 stars on Google", False),
                ("Never show the old logo. Offer: free socks with every pair.", "Free socks with every pair", False)):
            with self.subTest(brief):
                self.assertEqual(bool(compare([ad], brief)["unbacked"]), stopped)

    def test_dates_are_named_by_their_weekday(self):
        import datetime
        sys.path.insert(0, str(SCRIPTS))
        from claims import dates
        now = datetime.date(2026, 12, 22)
        said = lambda *x: " | ".join(dates(list(x), now))
        self.assertIn("is a Sunday to Tuesday", said("Percussion\nfestival, Pune\n14\u201316 Feb 2027"))
        self.assertIn("is a Thursday", said("TABLE 6\n14 FEB 2019"))
        self.assertIn("wrong: that day is a Sunday in 2027", said("Sat, 14 February"))
        self.assertIn("no date", said("30 February 2027"))
        self.assertIn("is a Friday", said("February 12, 2027"))
        self.assertEqual(said("Sunday 14 February", "Friday, 12 Feb 2027", "Till 31 December", "In 15 minutes a day.", "May 2027", "From \u20b9150, three days", "2 marigolds, 3 junctions"), "")

    def test_invented_offers_are_stopped_and_honest_copy_passes(self):
        sys.path.insert(0, str(SCRIPTS))
        from claims import compare
        d = json.loads((ROOT / "benchmark" / "data" / "claims-labelled.json").read_text(encoding="utf-8"))
        wrong = [(b, t) for b, t, invented in d["built"] + d["held_out"] if bool(compare([t], b)["unbacked"]) != bool(invented)]
        self.assertLessEqual(len(wrong), 2, wrong)
        self.assertEqual(compare(["1 litre", "Open 9 to 5"], "One litre of clay, made in Pune.")["numbers"], ["9", "5"])

    def test_real_results_are_kept_only_when_they_are_not_luck(self):
        run("brand_memory.py", "init", "Shop")
        for what, a, b, says in (("price vs question", "412/19800", "268/20100", "A won"), ("red vs blue", "41/1980", "27/2010", "no clear winner"),
                                 ("dog vs cat", "10/50", "0/50", "too few")):
            self.assertIn(says, run("brand_memory.py", "result", "Shop", "--what", what, "--a", a, "--b", b).stdout)
        self.assertEqual(run("brand_memory.py", "result", "Shop", "--what", "x", "--a", "9/5", "--b", "1/2").returncode, 2)
        brief = run("brand_memory.py", "brief", "Shop").stdout
        self.assertIn("price vs question", brief)
        self.assertNotIn("red vs blue", brief)

    def test_banned_words_in_hindi(self):
        run("brand_memory.py", "init", "Tel", "--avoid", "सस्ता,cheap")
        f = T / "tel.layout.json"
        for text, code in (("सबसे सस्ता तेल", 1), ("महंगा तेल", 0), ("Not cheap", 1), ("Cheapest", 0)):
            f.write_text(json.dumps({"canvas": {"w": 1080, "h": 1350}, "elements": [{"kind": "text", "text": text, "role": "logo", "box": dict.fromkeys("xywh", 9)}]}), encoding="utf-8")
            self.assertEqual(run("brand_memory.py", "check", "Tel", f).returncode, code, text)

    def test_stock_copy_is_caught_in_english_and_hindi(self):
        sys.path.insert(0, str(SCRIPTS))
        import slop_check
        d = json.loads((ROOT / "benchmark" / "data" / "copy-labelled.json").read_text(encoding="utf-8"))
        hit = {k: [bool(slop_check.check(text=x)["score"]) for x in d[k]] for k in ("stock", "specific")}
        self.assertGreaterEqual(sum(hit["stock"]) / len(hit["stock"]), .85)
        self.assertEqual([x for x, h in zip(d["specific"], hit["specific"]) if h], [])

    def test_default_cream_field_is_noted(self):
        sys.path.insert(0, str(SCRIPTS))
        import slop_check
        from PIL import Image
        for colour, expected in (("#f2e6d0", True), ("#ffffff", False), ("#1b4434", False), ("#f2c230", False)):
            self.assertEqual(slop_check.field(Image.new("RGB", (400, 500), colour))[0] == "cream", expected, colour)

    def test_other_scripts_are_not_called_fresh(self):
        r = run("concept_check.py", "रात की आखिरी चाय और एक खाली कप", "--category", "tea")
        self.assertIn("UNCHECKED", r.stdout, r.stderr)
        self.assertEqual(r.returncode, 1)

    def test_similar_directions_are_flagged(self):
        r = run("concept_check.py", "--json", "A tired runner's shoes asleep in a bed after the marathon",
                "Running shoes tucked into bed asleep after a marathon", "A receipt listing every excuse not to run")
        res = json.loads(r.stdout)["results"]
        self.assertIn(2, res[0]["too_close_to_directions"])
        self.assertEqual(res[2]["too_close_to_directions"], [])

    def test_slop(self):
        self.assertEqual(run("slop_check.py", "--text", "Elevate your mornings. Where taste meets tradition!").returncode, 1)
        self.assertEqual(run("slop_check.py", "--text", "Yes, it stains. Real kokum does.").returncode, 0)
        html = T / "slop.html"
        html.write_text("<style>body{font-family:Poppins;background:linear-gradient(135deg,#6366f1,#a855f7)}"
                        ".c{backdrop-filter:blur(9px)}</style><h1>Unlock the future</h1>", encoding="utf-8")
        out = json.loads(run("slop_check.py", html, "--json").stdout)[0]
        self.assertEqual(out["verdict"], "GENERIC")
        self.assertEqual(run("slop_check.py", SKILL / "templates" / "ad-canvas.html").returncode, 0)

    def _layout(self, name, head_font, logo_x, text="Big idea", fmt=(1080, 1350)):
        L = {"canvas": {"w": fmt[0], "h": fmt[1]}, "format": f"{fmt[0]}x{fmt[1]}", "images": [], "elements": [
            {"kind": "text", "role": "headline", "text": text, "font_family": head_font, "font_size": 120,
             "color": "rgba(20, 20, 20, 1)", "box": {"x": 80, "y": 80, "w": 700, "h": 140}, "font_weight": "700"},
            {"kind": "text", "role": "logo", "text": "Zebra", "font_family": "Inter", "font_size": 40,
             "color": "rgba(20, 20, 20, 1)", "box": {"x": logo_x, "y": 1200, "w": 160, "h": 50}, "font_weight": "700"}]}
        p = T / f"{name}.layout.json"
        p.write_text(json.dumps(L), encoding="utf-8")
        return p

    def test_campaign_consistency(self):
        a, b = self._layout("a", "Fraunces", 80), self._layout("b", "Fraunces", 80)
        self.assertEqual(run("campaign_check.py", a, b).returncode, 0)
        c = self._layout("c", "Poppins", 840)
        r = run("campaign_check.py", a, b, c)
        self.assertEqual(r.returncode, 1)
        self.assertIn("headline face", r.stdout)

    def test_brand_memory_keeps_the_pictures_a_client_took_and_refused(self):
        from PIL import Image
        run("brand_memory.py", "init", "Eye Co")
        self.assertNotIn("board.jpg", run("brand_memory.py", "brief", "Eye Co").stdout)
        for n, (colour, verdict) in enumerate((("#c02020", "approve"), ("#2020c0", "reject"))):
            f = T / f"scene{n}.png"
            Image.new("RGB", (1200, 1500), colour).save(f)
            self.assertEqual(run("brand_memory.py", "feedback", "Eye Co", f"because {verdict}", "--verdict", verdict, "--picture", f).returncode, 0)
            f.unlink()  # the job's folder may go: the memory has its own copy
        r = run("brand_memory.py", "feedback", "Eye Co", "hm", "--picture", T / "gone.png")
        self.assertEqual(r.returncode, 2, "a picture without a verdict teaches nothing")
        said = run("brand_memory.py", "brief", "Eye Co").stdout
        board = Path(said.split("Look at ")[1].split(": pictures they took")[0])
        im = Image.open(board).convert("RGB")
        up, down = im.getpixel((150, 150)), im.getpixel((150, 590))
        self.assertTrue(up[0] > 150 > up[2] and down[2] > 150 > down[0], f"taken above, refused below: {up} {down}")

    def test_brand_memory_round_trip(self):
        run("brand_memory.py", "init", "Zebra Co", "--colours", "#141414,#ffffff", "--fonts", "Fraunces,Inter", "--avoid", "elevate")
        run("brand_memory.py", "feedback", "Zebra Co", "Too playful", "--verdict", "reject", "--tags", "tone")
        run("brand_memory.py", "feedback", "Zebra Co", "Still too playful", "--verdict", "reject", "--tags", "tone")
        brief = run("brand_memory.py", "brief", "Zebra Co").stdout
        self.assertIn("Too playful", brief)
        self.assertIn("Raised more than once: tone", brief)
        self.assertEqual(run("brand_memory.py", "check", "Zebra Co", self._layout("ok", "Fraunces", 80)).returncode, 0)
        bad = self._layout("bad", "Comic Neue", 80, text="Elevate your stripes")
        r = run("brand_memory.py", "check", "Zebra Co", bad)
        self.assertEqual(r.returncode, 1)
        self.assertIn("banned word", r.stdout)
        self.assertTrue((T / "home" / "brands" / "zebra-co.json").exists())

    def test_brand_names_in_any_script(self):
        for name in ("मिट्टी", "माटी", "Café Ünal"):
            self.assertEqual(run("brand_memory.py", "init", name).returncode, 0, name)
        run("brand_memory.py", "feedback", "मिट्टी", "Too cute", "--verdict", "reject")
        self.assertIn("Too cute", run("brand_memory.py", "brief", "मिट्टी").stdout)
        self.assertNotIn("Too cute", run("brand_memory.py", "brief", "माटी").stdout)

    def test_bad_input_gives_one_line_not_a_traceback(self):
        f = T / "list.json"
        f.write_text("[]", encoding="utf-8")
        for args in (("slop_check.py", f), ("layer_spec.py", f), ("ps_plan.py", "plan", f), ("pinterest_ingest.py", f, "--out", T / "x.jsonl"),
                     ("render.py", SKILL / "templates" / "ad-canvas.html", "--format", "0x0"), ("job_cost.py", "log", T / "neg", "--step", "a", "--tools", -5)):
            r = run(*args)
            self.assertEqual(r.returncode, 2, args)
            self.assertNotIn("Traceback", r.stderr, args)

    def test_empty_searches_and_unknown_categories_say_so(self):
        for args in (("pin_search.py", ""), ("pin_search.py", "--like", " "), ("pin_search.py", "tea", "--limit", 0), ("kb.py", "search", "tea", "--limit", -3)):
            self.assertEqual(run(*args).returncode, 2, args)
        self.assertIn("showing 1", run("pin_search.py", "coffee", "--limit", 1).stdout)
        idea = "A cup of tea drawn as a battery that is charging up"
        self.assertIn("no saturation row", run("concept_check.py", "--category", "zzzz", idea).stdout)
        self.assertNotIn("no saturation row", run("concept_check.py", "--category", "coffee", idea).stdout)
        r = run("metadata_extraction.py", (ROOT / "README.md").as_uri())
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("not a web address", r.stdout)

    def test_layer_spec(self):
        p = self._layout("spec", "Fraunces", 80)
        spec = json.loads(run("layer_spec.py", p).stdout)
        self.assertEqual([l["name"] for l in spec["layers"]], ["headline / Big idea", "logo / Zebra"])
        jsx = run("layer_spec.py", p, "--script", "photoshop").stdout
        self.assertIn("LayerKind.TEXT", jsx)

    def test_search_by_meaning(self):
        r = run("pin_search.py", "--like", "waiting for a late bus in the rain", "--limit", 5)
        self.assertIn("pinterest.com/pin/", r.stdout, r.stderr)


class Execution(unittest.TestCase):
    """v1.2: the Photoshop adapter, the image slop check, cost tracking and the cache."""

    def _layout(self, name, text="Big idea", x=80):
        L = {"canvas": {"w": 1080, "h": 1350}, "format": "1080x1350", "images": [], "elements": [
            {"kind": "text", "role": "headline", "text": text, "font_family": "Fraunces", "font_size": 120, "align": "left",
             "color": "rgba(20, 20, 20, 1)", "box": {"x": x, "y": 80, "w": 700, "h": 140}, "font_weight": "700"},
            {"kind": "text", "role": "logo", "text": "Zebra", "font_family": "Inter", "font_size": 40,
             "color": "rgba(200, 30, 30, 1)", "box": {"x": 80, "y": 1200, "w": 160, "h": 50}, "font_weight": "700"}]}
        p = T / f"{name}.layout.json"
        p.write_text(json.dumps(L), encoding="utf-8")
        return p

    def test_photoshop_plan_uses_only_offered_tools(self):
        p = self._layout("ps")
        plan = json.loads(run("ps_plan.py", "plan", p).stdout)
        tools = [s["tool"] for s in plan["steps"]]
        self.assertIn("photoshop_create_document", tools)
        self.assertEqual(tools.count("photoshop_create_text_layer"), 2)
        self.assertEqual(plan["fonts_needed"], ["Fraunces", "Inter"])
        offered = T / "tools.txt"
        offered.write_text("photoshop_ping\nphotoshop_create_document\nphotoshop_create_text_layer\nphotoshop_rename_layer\n", encoding="utf-8")
        plan = json.loads(run("ps_plan.py", "plan", p, "--tools", offered).stdout)
        self.assertTrue(all(s["tool"] in offered.read_text() for s in plan["steps"]))
        self.assertTrue(any("photoshop_get_preview" in f for f in plan["fallbacks"]))

    def test_photoshop_revision_touches_only_changed_layers(self):
        a, b = self._layout("old"), self._layout("new", text="Smaller idea", x=120)
        r = json.loads(run("ps_plan.py", "revise", a, b).stdout)
        self.assertEqual(r["changed_layers"], 1)
        tools = [c["tool"] for c in r["steps"][0]["calls"]]
        self.assertEqual(tools[0], "photoshop_select_layer_by_name")
        self.assertIn("photoshop_update_text_content", tools)
        self.assertIn("photoshop_move_layer", tools)

    def test_photoshop_verify(self):
        plan = T / "plan.json"
        run_out = run("ps_plan.py", "plan", self._layout("v"), "--out", plan)
        self.assertEqual(run_out.returncode, 0, run_out.stderr)
        layers = T / "layers.json"
        layers.write_text(json.dumps({"layers": [{"name": "headline-1 | Big idea"}, {"name": "logo-1 | Zebra"}]}), encoding="utf-8")
        self.assertEqual(run("ps_plan.py", "verify", plan, layers).returncode, 0)
        layers.write_text(json.dumps({"layers": [{"name": "headline-1 | Big idea"}]}), encoding="utf-8")
        self.assertEqual(run("ps_plan.py", "verify", plan, layers).returncode, 1)

    def test_photoshop_fidelity_and_revision_by_id(self):
        from PIL import Image, ImageDraw
        a = Image.new("RGB", (540, 675), (240, 232, 218)); ImageDraw.Draw(a).rectangle([40, 40, 400, 120], fill=(20, 20, 20))
        a.save(T / "ref.png"); a.save(T / "same.png")
        b = a.copy(); ImageDraw.Draw(b).rectangle([40, 300, 500, 600], fill=(200, 30, 30)); b.save(T / "off.png")
        self.assertEqual(run("ps_plan.py", "fidelity", T / "ref.png", T / "same.png").returncode, 0)
        self.assertEqual(run("ps_plan.py", "fidelity", T / "ref.png", T / "off.png").returncode, 1)
        old, new = self._layout("o2"), self._layout("n2", text="Different words")
        r = json.loads(run("ps_plan.py", "revise", old, new).stdout)
        calls = r["steps"][0]["calls"]
        self.assertEqual(calls[0]["args"]["name"], "headline-1 | Big idea")  # found by id, not by position
        self.assertEqual(calls[-1]["args"]["name"], "headline-1 | Different words")
        self.assertEqual(r["untouched_layers"], 1)

    def test_image_slop(self):
        from PIL import Image, ImageDraw
        g = Image.new("RGB", (540, 675))
        d = ImageDraw.Draw(g)
        for y in range(675):
            k = y / 674
            d.line([(0, y), (540, y)], fill=(int(79 + 157 * k), int(70 - 22 * k), int(229 - 76 * k)))
        g.save(T / "grad.png")
        out = json.loads(run("slop_check.py", T / "grad.png", "--json").stdout)[0]
        self.assertTrue(any("gradient" in f["found"] for f in out["findings"]), out)
        Image.new("RGB", (540, 675), (240, 232, 218)).save(T / "plain.png")
        self.assertEqual(run("slop_check.py", T / "plain.png").returncode, 0)
        # flat colour is no glow, and a few words on the left are not a centred layout
        for name, spots, mirrored in (("left", [(50, 60, 330, 250), (50, 560, 260, 600)], False), ("middle", [(120, 200, 420, 500)], True)):
            flat = Image.new("RGB", (540, 675), (15, 81, 50))
            for box in spots:
                ImageDraw.Draw(flat).rectangle(box, fill=(255, 157, 10))
            flat.save(T / f"flat-{name}.png")
            found = [f["found"] for f in json.loads(run("slop_check.py", T / f"flat-{name}.png", "--json").stdout)[0]["findings"]]
            self.assertEqual([f.split(" (")[0] for f in found], ["mirror-symmetric"] if mirrored else [], name)

    def test_job_cost(self):
        job = T / "job"
        run("job_cost.py", "log", job, "--step", "concepts", "--in", 4000, "--out", 800, "--tools", 3)
        run("job_cost.py", "log", job, "--step", "research", "--tools", 1, "--cached")
        r = run("job_cost.py", "report", job).stdout
        self.assertIn("4000", r)
        self.assertIn("cache hits: 1 of 2", r)

    def test_visual_analysis_cache(self):
        from PIL import Image
        Image.new("RGB", (200, 250), (30, 60, 90)).save(T / "c.png")
        a = json.loads(run("visual_analysis.py", T / "c.png").stdout)
        b = json.loads(run("visual_analysis.py", T / "c.png").stdout)
        self.assertEqual(a, b)
        self.assertTrue(any((T / "cache").rglob("*.json")))


class Capture(unittest.TestCase):
    """Reference research: browser snippet -> local server -> index, on a made-up Pinterest page (no network)."""
    CELL = ('<div data-grid-item="true"><a href="/pin/{pin}/" aria-label="{title}"><img src="https://i.pinimg.com/236x/{a}/{b}/{c}/{h}.jpg" '
            'srcset="https://i.pinimg.com/236x/{a}/{b}/{c}/{h}.jpg 1x, https://i.pinimg.com/736x/{a}/{b}/{c}/{h}.jpg 2x"></a></div>')

    def page(self, n, extra=""):
        cells = "".join(self.CELL.format(pin=1000000000001 + i, title=f"Ad {i} चाय", h=(h := f"{i:032x}"), a=h[:2], b=h[2:4], c=h[4:6]) for i in range(1, n + 1))
        return f"<!doctype html><meta charset=utf-8><body>{extra}{cells}</body>"

    def test_browser_to_library(self):
        import threading
        sys.path.insert(0, str(SCRIPTS))
        import capture_server
        import render as R
        from playwright.sync_api import sync_playwright
        caps = T / "caps"
        caps.mkdir(exist_ok=True)
        capture_server.H.out = caps
        server = capture_server.Server(("127.0.0.1", 0), capture_server.H)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = R.launch_browser(pw)
                ctx = browser.new_context()
                ctx.route("https://**/*", lambda r: r.fulfill(status=200, content_type="text/html", body=self.page(5, "<div>5 Pins</div>")) if "/pinterest.com" in r.request.url or ".pinterest.com" in r.request.url else r.abort())
                tabs = []
                for url, js in (("https://in.pinterest.com/search/pins/?q=%E0%A4%9A%E0%A4%BE%E0%A4%AF", "pinterest_search_capture.js"),
                                ("https://in.pinterest.com/anna/ads/", "pinterest_board_capture.js")):
                    tab = ctx.new_page()
                    tab.goto(url)
                    tab.evaluate(f"window.__PORT = {port}; window.__MAX = 5")
                    tab.evaluate((SCRIPTS / js).read_text(encoding="utf-8") + ";1")
                    tabs.append(tab)
                for tab in tabs:
                    tab.wait_for_url("**/recv*", timeout=25000)
                    tab.wait_for_function("window.__saved", timeout=5000)
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
        found = sorted(f.name for f in caps.glob("*.json"))
        self.assertEqual(len(found), 2, found)
        search = next(f for f in found if f.startswith("pinsearch"))
        run("pinterest_ingest.py", caps / search, "--out", T / "pins.jsonl")
        pins = [json.loads(x) for x in (T / "pins.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual((len(pins), pins[0]["query"], pins[0]["pin_url"]), (5, "चाय", "https://in.pinterest.com/pin/1000000000002/"))
        (caps / search).unlink()
        lib = T / "pinlib"
        r = run("pinterest_library.py", "ingest", "--captures", caps, "--lib", lib)
        self.assertIn("5 captured / 5 on board", r.stdout, r.stderr)

    def test_new_captures_never_lose_notes(self):
        lib = T / "keep"
        def ingest(name, board, pins):
            d = T / name
            d.mkdir(exist_ok=True)
            (d / "c.json").write_text(json.dumps({"board": board, "page": "x", "board_total": len(pins), "rows": [[str(p), f"{p:032x}", "j", f"pin {p}", ""] for p in pins]}), encoding="utf-8")
            run("pinterest_library.py", "ingest", "--captures", d, "--lib", lib)
        def rows():
            return {r["title"]: r for r in map(json.loads, (lib / "index.jsonl").read_text(encoding="utf-8").splitlines())}
        ingest("k1", "anna/ads", [1000000000001, 1000000000002])
        (lib / "tags").mkdir()
        (lib / "tags" / "anna__ads.tsv").write_text("2\tTYPE *\tmy own note\n", encoding="utf-8")
        run("pinterest_library.py", "mark", "--lib", lib)
        ingest("k2", "ben/type", [2000000000001])
        ingest("k3", "anna/ads", [1000000000009, 1000000000001, 1000000000002])  # a new pin on top moves the others down
        run("pinterest_library.py", "mark", "--lib", lib)
        now = rows()
        self.assertEqual(len(now), 4)
        self.assertEqual([k for k, r in now.items() if r.get("note")], ["pin 1000000000002"])

    def test_only_design_sites_may_save(self):
        sys.path.insert(0, str(SCRIPTS))
        from capture_server import ALLOWED_ORIGINS
        for o in ("https://www.pinterest.com", "https://in.pinterest.com", "https://pinterest.co.uk", "https://www.behance.net", "https://www.are.na"):
            self.assertTrue(ALLOWED_ORIGINS.match(o), o)
        for o in ("https://pinterest.com.evil.example", "https://pinterest.evil", "https://evilpinterest.com", "http://www.pinterest.com", "https://behance.net.example", "null"):
            self.assertFalse(ALLOWED_ORIGINS.match(o), o)


class Gate(unittest.TestCase):
    """The delivery gate: one-call checks, receipts tied to the files, budgets, claims, reviews."""
    PAGE = ("<html><body style='margin:0;background:#efe6d6;color:%s;font-family:Georgia'>"
            "<h1 data-role='headline' style='position:absolute;left:80px;top:80px;font-size:120px;margin:0'>%s</h1>"
            "<div data-role='logo' style='position:absolute;left:80px;bottom:80px;font-size:48px'>Crumb</div></body></html>")

    def job(self, name, html="a.html", head="Sold out by noon.", colour="#1b1b1b"):
        job = T / name
        (job / "designs").mkdir(parents=True, exist_ok=True)
        f = job / "designs" / html
        f.write_text(self.PAGE % (colour, head), encoding="utf-8")
        return job, f

    def ready(self, job, *files, depth="fast"):
        """Everything the gate wants, in order."""
        run("check.py", "budget", job, "--depth", depth)
        run("job_cost.py", "log", job, "--step", "all", "--tools", 9)
        run("check.py", "concepts", job, "A loaf sliced into opening hours, the last slice gone", "--category", "bakery")
        r = run("check.py", "design", job, *files)
        run("check.py", "read", job, "bread sells out early", "--understood", "yes", "--by", "subagent")
        return r

    def gate(self, job, *args):
        r = run("check.py", "gate", job, *args)
        return r.returncode, r.stdout + r.stderr

    def test_gate_blocks_until_every_mandatory_check_ran(self):
        job, f = self.job("gatejob")
        code, out = self.gate(job)
        self.assertEqual(code, 1)
        for need in ("concept check", "designs not checked", "budget"):
            self.assertIn(need, out)
        r = self.ready(job, f)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(list((job / "exports").glob("*-200.png")))
        self.assertEqual(self.gate(job)[0], 0, self.gate(job)[1])
        self.assertIn("reused", run("check.py", "design", job, f).stdout)  # unchanged: no second render
        run("job_cost.py", "log", job, "--step", "more", "--tools", 30)
        code, out = self.gate(job)  # spent is spent: a failure here only taught agents to log less
        self.assertEqual(code, 0)
        self.assertIn("note: over budget: tools", out)

    def test_budget_without_usage_is_not_a_pass(self):
        job, f = self.job("nousage")
        self.ready(job, f)
        (job / "cost.jsonl").unlink()
        self.assertEqual(self.gate(job)[0], 1)
        code, out = self.gate(job, "--accept-unmeasured")
        self.assertEqual(code, 0, out)
        self.assertIn("UNMEASURED", out)

    def test_editing_after_the_check_reopens_the_gate(self):
        job, f = self.job("edited")
        self.ready(job, f)
        f.write_text(self.PAGE % ("#1b1b1b", "Gone by noon."), encoding="utf-8")
        code, out = self.gate(job)
        self.assertEqual(code, 1)
        self.assertIn("changed after its check", out)

    def test_redesign_needs_a_reviewer_who_saw_it(self):
        job, f = self.job("rereview")
        self.ready(job, f, depth="professional")
        run("check.py", "review", job, "--by", "cd=8,ad=8,audience=9")
        self.assertEqual(self.gate(job)[0], 0, self.gate(job)[1])
        self.job("rereview", head="We bake once. Then we go home.", colour="#7a1f10")
        run("check.py", "design", job, f)
        run("check.py", "read", job, "they bake one batch a day", "--understood", "yes", "--by", "subagent")
        code, out = self.gate(job)
        self.assertEqual(code, 1)
        self.assertIn("no reviewer has seen", out)
        run("check.py", "review", job, "--by", "ad=8")  # only the area that changed
        self.assertEqual(self.gate(job)[0], 0, self.gate(job)[1])

    def test_ads_that_start_to_look_alike_are_noted(self):
        looks = T / "home" / "looks.jsonl"
        keep = looks.read_text(encoding="utf-8") if looks.exists() else ""
        looks.parent.mkdir(parents=True, exist_ok=True)
        try:
            looks.write_text("".join(json.dumps({"job": j, "field": "cream", "hex": "#f2e6d0", "font": "Anton"}) + "\n" for j in ("one", "two")), encoding="utf-8")
            job, f = self.job("samey")
            out = self.ready(job, f).stdout
            self.assertIn("cream background again, like one, two", out)
            self.assertNotIn("typeface again", out)
            self.assertEqual(self.gate(job)[0], 0)
            self.gate(job)
            rows = [json.loads(x) for x in looks.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([x["job"] for x in rows], ["one", "two", "samey"])
            place = rows[-1]["places"]["logo"]  # two other jobs with the logo in the same spot: say so; one is no habit yet
            for others, said in (("one",), False), (("one", "two"), True):
                looks.write_text("".join(json.dumps({"job": j, "field": "red", "places": {"logo": place, "cta": []}}) + "\n" for j in others), encoding="utf-8")
                self.assertEqual("the logo sits where it sat in one, two" in run("check.py", "design", job, f, "--force").stdout, said)
        finally:
            looks.write_text(keep, encoding="utf-8")

    def test_new_look_needs_a_new_reader(self):
        job, f = self.job("restyled")
        self.ready(job, f)
        f.write_text((self.PAGE % ("#1b1b1b", "Different.")).replace("top:80px", "top:700px"), encoding="utf-8")
        run("check.py", "design", job, f)
        code, out = self.gate(job)
        self.assertEqual(code, 1)
        self.assertIn("looks different since", out)

    def test_linked_css_counts_as_the_design(self):
        job, f = self.job("css")
        css = job / "designs" / "s.css"
        css.write_text("h1{color:#1b1b1b}", encoding="utf-8")
        f.write_text("<link rel=stylesheet href=s.css>" + self.PAGE % ("#1b1b1b", "Sold out by noon."), encoding="utf-8")
        self.ready(job, f)
        css.write_text("h1{color:#e9e0d0!important}", encoding="utf-8")
        self.assertIn("changed after its check", self.gate(job)[1])
        self.assertEqual(run("check.py", "design", job, f).returncode, 1)

    def test_a_failed_design_is_not_forgotten(self):
        job, good = self.job("two")
        bad = self.job("two", "bad.html", colour="#e9e0d0")[1]
        self.assertEqual(run("check.py", "design", job, bad).returncode, 1)
        self.ready(job, good)
        self.assertIn("bad.html@1080x1350 failed", self.gate(job)[1])
        bad.unlink()  # dropped on purpose
        code, out = self.gate(job)
        self.assertEqual(code, 0, out)
        self.assertIn("left over from a dropped design, don't deliver: exports/bad-1080x1350.png", out)
        self.job("two", "late.html")
        self.assertIn("never checked: late.html", self.gate(job)[1])

    def test_invented_offers_are_stopped(self):
        job, f = self.job("claims", head="20% off, free rolls")
        self.ready(job, f)
        code, out = self.gate(job)
        self.assertEqual(code, 1)
        self.assertIn("20%", out)
        self.assertIn("free", out)
        (job / "research").mkdir()
        (job / "research" / "brief.md").write_text("Offer: 20% off and free rolls on Saturday", encoding="utf-8")
        self.assertEqual(run("check.py", "design", job, f).returncode, 0)
        self.assertEqual(self.gate(job)[0], 0, self.gate(job)[1])

    def test_professional_work_needs_its_reviewers(self):
        job, f = self.job("pro")
        self.ready(job, f, depth="professional")
        self.assertIn("needs a review by", self.gate(job)[1])
        r = run("check.py", "read", job, "a clear reading of it", "--understood", "yes", "--by", "self", "--design", "nope")
        self.assertEqual((r.returncode, "not a checked design: nope. Checked: " in r.stderr), (2, True), r.stderr)
        self.assertEqual(run("check.py", "read", job, "a clear reading of it", "--understood", "yes", "--by", "self", "--design", f.stem).returncode, 0)
        self.assertEqual(run("check.py", "review", job, "--by", "cd=11").returncode, 2)
        run("check.py", "review", job, "--by", "cd=8,ad=6,audience=9")
        self.assertIn("reviewed below 7", self.gate(job)[1])
        run("check.py", "review", job, "--by", "ad=8")
        self.assertEqual(self.gate(job)[0], 0, self.gate(job)[1])

    def test_empty_input_is_refused(self):
        job, f = self.job("empty")
        f.write_text("", encoding="utf-8")
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 1)
        self.assertIn("blank", r.stdout)
        self.assertEqual(run("check.py", "concepts", job, "").returncode, 2)
        self.assertEqual(run("check.py", "read", job, "", "--understood", "yes", "--by", "self").returncode, 2)

    def test_embed_flag_never_breaks_word_matching(self):
        r = run("concept_check.py", "a loaf sliced into opening hours", "--category", "bakery", "--embed")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_unmeasured_is_not_zero(self):
        job = T / "um"
        run("job_cost.py", "log", job, "--step", "x", "--tools", 2)
        out = run("job_cost.py", "report", job).stdout
        self.assertIn("n/a", out)
        self.assertIn("UNMEASURED", out)


if __name__ == "__main__":
    unittest.main()
