"""Icons, hand marks, facts, calm layouts, headline sketches, and the example ads shown before the layout (1.11.0)."""
import json
import re
import shutil
import subprocess
import sys
import unittest

from PIL import Image, ImageDraw

from tests.test_skill import SCRIPTS, SKILL, T, run

sys.path.insert(0, str(SCRIPTS))
ICONS = json.loads((SCRIPTS / "icons.json").read_text(encoding="utf-8"))


class Icons(unittest.TestCase):
    def test_a_fact_finds_its_icon_and_a_feeling_finds_none(self):
        out = run("icons.py", "12 hours of battery, free delivery, 3 bedrooms, next train in 6 min, pure joy").stdout.splitlines()
        for line, want in zip(out, ("battery", "truck|package", "bed", "train", "no icon says this"), strict=True):
            self.assertRegex(line, want)

    def test_a_brief_gives_its_hard_facts_only(self):
        f = T / "facts.md"
        f.write_text("Instagram feed post 1080x1350 for Hof Lind. Audience: families, aged 30 to 45.\n- 4.8 kg with the bag\n- battery lasts 12 h\n- 0.5 l tank\n- Call +49 30 1234567\n- Made with love\n", encoding="utf-8")
        said = run("icons.py", "--brief", f).stdout
        self.assertEqual([x.split(":")[0] for x in said.splitlines()], ["4.8 kg", "battery lasts 12 h", "0.5 l tank"], said)

    def test_svg_and_names(self):
        svg = run("icons.py", "--svg", "bed-double,circle", "--size", 48, "--pen", 1.4, "--color", "#123").stdout
        self.assertIn('data-icon="bed-double"', svg)
        self.assertIn('stroke-width="1.4"', svg)
        self.assertIn('data-mark="circle"', svg)
        r = run("icons.py", "--svg", "unicorn")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no drawing called unicorn", r.stderr)

    def test_every_drawing_is_an_outline_the_kit_can_read(self):
        for kind in ("icons", "marks"):
            for name, d in ICONS[kind].items():
                for path in d["d"] if isinstance(d["d"], list) else [d["d"]]:
                    self.assertEqual(set(re.findall(r"[a-zA-Z]", path)) - set("MLHVCQZmlhvcqz"), set(), name)
        self.assertGreater(len(ICONS["icons"]), 200)
        self.assertIn("ISC", (SCRIPTS / "icons-LICENSE.txt").read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("node"), "runs the kit's own code in Node")
    def test_open_lines_stay_open_and_shut_ones_shut(self):
        """In one layer Photoshop closed every open line with a straight one: a bed got a roof."""
        js = "const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0};\n" + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + """
          const [open, shut, ring] = smad.tested.subpaths("x", "M0 0L10 0L10 10 M0 0L4 0L4 4Z M5 5C6 5 6 6 5 5", {scale: 2, at: [1, 1]});
          const way = smad.tested.back(open);
          console.log(JSON.stringify([!!open.shut, !!shut.shut, !!ring.shut || ring.length, way.map(p => p.a)]));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(got.stdout or json.dumps(got.stderr)), [False, True, 2, [[1, 1], [21, 1], [21, 21], [21, 1]]])


class Calm(unittest.TestCase):
    def places(self, *texts):
        from design_validation import text_places
        return len(text_places([{"text": t, "role": role, "font_size": size, "box": dict(zip("xywh", box))} for t, role, size, box in texts], 1080))

    def test_scattered_text_is_counted_and_one_block_is_not(self):
        head = ("Dry in ten minutes", "headline", 120, (80, 90, 800, 260))
        block = [("Hof 4", "body", 40, (80, 1050, 200, 40)), ("€ 129", "price", 60, (80, 1105, 200, 60)), ("Order now", "cta", 34, (80, 1190, 220, 40))]
        self.assertEqual(self.places(head, *block), 2)
        self.assertEqual(self.places(head, *block, ("Crumb", "logo", 40, (800, 1250, 160, 40)), ("Offer ends 4 May", "legal", 22, (80, 1300, 300, 24))), 2)
        self.assertEqual(self.places(head, *block, ("new", "body", 30, (900, 600, 60, 30)), ("4.8 kg", "body", 30, (150, 640, 90, 30))), 4)

    def test_the_button_belongs_to_the_block_it_stands_in(self):
        block = [("Open house", "body", 32, (62, 1160, 177, 32)), ("Sunday 14 March, 11 to 3", "body", 54, (62, 1198, 555, 52)), ("Long Table House", "logo", 38, (152, 1268, 303, 36)), ("For people over 60", "body", 25, (499, 1277, 519, 25))]
        self.assertEqual(self.places(("Come and see", "headline", 112, (62, 58, 924, 196)), *block, ("Get the address", "cta", 29, (772, 1192, 212, 23))), 2)

    def test_a_row_of_facts_is_one_place_however_wide(self):
        self.assertEqual(self.places(*[(t, "body", 48, (x, 990, 90, 40)) for t, x in (("12 h", 100), ("30 m", 540), ("4 kg", 960))]), 1)


class Demanded(unittest.TestCase):
    """An ad without the button its brief asked for passed every check."""
    BRIEF = ("# Losse, a phone\nThe battery lasts 40 hours, ten minutes give five more. 1,249 euros.\n"
             "Must be on it: our name, the 40 hours, the ten minutes, the size or the 9 colours, the price, a button.\n\n## To confirm\n- the 7 days\n")

    def test_what_is_missing_is_named_and_other_words_are_accepted(self):
        from claims import demanded, missing
        self.assertEqual(len(demanded(self.BRIEF)), 6)
        self.assertEqual(missing(["Runs forty hours", "10 min for 5 more", "€1,249"], True, self.BRIEF), [])
        self.assertEqual(missing(["It lasts"], False, self.BRIEF), ["the 40 hours", "the ten minutes", "the price", "a button"])
        self.assertEqual(missing(["It lasts"], False, "Mandatory:\n- logo\n- a button (goes in the caption)\n- from 3 pm"), ["from 3 pm"])
        self.assertEqual(missing(["15:00"], False, "Must have: 3 pm"), [])
        self.assertEqual(missing(["It lasts"], False, "Tone: calm. It must feel honest."), [])


    def test_the_check_and_the_gate_stop_an_ad_without_its_button(self):
        from tests.test_photoshop import HEAD, LOGO, psd
        job, f = psd("elements-missing", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        (job / "research").mkdir(exist_ok=True)
        (job / "research" / "brief.md").write_text("Crumb bakery. Sold out by noon.\nMust be on it: our name, a button.\n", encoding="utf-8")
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("MISSING, and the brief says it must be on it: a button", r.stdout)
        self.assertIn("lacks what the brief says must be on it: a button", run("check.py", "gate", job, "--tools", 9).stdout)
        (job / "research" / "brief.md").write_text("Crumb bakery. Sold out by noon.\nMust be on it: our name, a button (it runs as a story sticker).\n", encoding="utf-8")
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class Pages(unittest.TestCase):
    def test_a_second_job_gets_only_what_is_different(self):
        """Three jobs in a row printed 36 KB, most of it the same page three times."""
        import check as C
        home, C.USER_DIR = C.USER_DIR, T / "elements-home"
        try:
            shutil.rmtree(C.USER_DIR, ignore_errors=True)
            first = C.once(["storytelling"], T / "elements-one")
            again = C.once(["storytelling"], T / "elements-one")
            other = C.once(["editorial"], T / "elements-two")
        finally:
            C.USER_DIR = home
        self.assertEqual(first, again)
        self.assertLess(len(other), len(first) / 3)
        self.assertIn("EDITORIAL", other)
        self.assertIn("elements-two/concepts/layout-and-build.md", other)
        self.assertIn("WORDS ON A THING", (T / "elements-two" / "concepts" / "layout-and-build.md").read_text(encoding="utf-8"))

    def test_the_tie_is_a_field_of_its_own(self):
        import concept_check as K
        idea = "Five men on a bench. Line: They last. Said differently: a passenger dozes on the way to work. Tie: the days written over their heads. Why: E1."
        self.assertIn("days written", K.picture_of(idea))
        self.assertNotIn("Tie", K.picture_of(idea))
        self.assertNotIn("days", K.retold_of(idea))


class Small(unittest.TestCase):
    def test_a_dark_room_is_a_scene_and_a_bottle_on_black_is_not(self):
        from product_check import is_scene
        room, pack = Image.new("RGB", (600, 750), (16, 10, 7)), Image.new("RGB", (600, 750), (12, 12, 12))
        for x in range(0, 600, 40):  # rows of seats, darker than 24 of 255 apart
            ImageDraw.Draw(room).rectangle([x, 0, x + 18, 750], fill=(34, 14, 10))
        ImageDraw.Draw(pack).rectangle([220, 150, 380, 640], fill=(190, 120, 40))
        for im, name, scene in ((room, "elements-room.png", True), (pack, "elements-pack.png", False)):
            im.save(T / name)
            self.assertEqual(is_scene(T / name), scene, name)

    def test_handwriting_is_a_pen_and_no_wedding_card(self):
        import find_fonts as F
        for name, fits in {"Segoe Print": True, "Ink Free": True, "Caveat Brush": True, "Bradley Hand ITC": True, "Edwardian Script ITC": False, "Handel Gothic": False, "Open Sans": False}.items():
            self.assertEqual(bool(F.HAND.search(name) and not F.WEDDING.search(name)), fits, name)

    def test_a_sheet_shows_the_words_in_faces_that_differ(self):
        import find_fonts as F
        fams = {k: v for k, v in list(F.find("Runs on")[0].items())[:60]}
        if len(fams) < 5:
            self.skipTest("hardly any typeface here")
        gone = {**fams, "Gone": [{"family": "Gone", "style": "Bold", "weight": 700, "postscript": "Gone-Bold", "file": T / "gone.ttf", "axes": {}}]}
        first = F.sheet(gone, "Runs on", T / "faces.png", each=4)
        self.assertEqual(len(first), 4)
        self.assertNotIn("Gone-Bold", first)  # a file that can't be drawn is left out, the sheet still comes
        self.assertEqual(Image.open(T / "faces.png").width, 1840)
        self.assertFalse(set(first) & set(F.sheet(fams, "Runs on", T / "faces.png", 2, 4)))
        with self.assertRaises(ValueError):
            F.sheet(fams, "Runs on", T / "faces.png", 99)

    def test_facts_come_once_and_also_in_words(self):
        import icons
        got = dict(icons.of_brief("The first visit takes 45 minutes and costs €40. The estimate is free.\nMust be on it: 45 minutes, €40, three weeks, cut level E, the free estimate, a button. One Instagram feed post, 1080×1350."))
        self.assertEqual(list(got), ["45 minutes", "€40", "free estimate", "three weeks", "cut level E"])
        self.assertEqual((got["45 minutes"][0], got["€40"][0]), ("clock", "tag"))

    def test_a_symmetrical_photograph_under_ranged_letters_is_no_fault(self):
        import slop_check as S
        im = Image.new("RGB", (1080, 1350), (120, 130, 140))
        d = ImageDraw.Draw(im)
        for i in range(9):
            d.ellipse([540 - 60 * i, 300 + 90 * i, 540 + 60 * i, 380 + 90 * i], outline=(20 * i, 60, 90), width=9)
        im.save(T / "elements-sym.png")
        for x, noted in ((290, True), (64, False)):
            (T / "elements-sym.layout.json").write_text(json.dumps({"canvas": {"w": 1080, "h": 1350}, "elements": [
                {"kind": "text", "text": "Rent the flat", "font_family": "Anton", "font_size": 90, "box": {"x": x, "y": 80, "w": 500, "h": 90}}]}), encoding="utf-8")
            found = [f["found"] for f in S.check(T / "elements-sym.png")["findings"]]
            self.assertEqual(any(f.startswith("mirror-symmetric") for f in found), noted, found)


class Sketch(unittest.TestCase):
    def test_lines_are_tried_on_the_picture_and_leave_the_subject_alone(self):
        job = T / "sketchjob"
        (job / "concepts").mkdir(parents=True)
        im = Image.new("RGB", (900, 1125), (214, 206, 190))
        d = ImageDraw.Draw(im)
        for i in range(0, 380, 6):  # the subject: busy, bottom right
            d.line([(480, 700 + i), (880, 720 + i)], fill=(40 + i % 90, 30, 20), width=3)
        im.save(job / "pot.png")
        r = run("check.py", "sketch", job, "It dries in ten minutes", "Rain at noon, dry by ten past", "--picture", "pot.png", "--small", "Hof 4|€ 129|Order now")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((job / "concepts" / "sketch.jpg").is_file())
        self.assertIn("1", r.stdout)
        self.assertIn("no picture", run("check.py", "sketch", job, "A line", "--picture", "gone.png").stderr)

    def test_a_font_the_browser_cannot_read_is_left_out_and_named(self):
        """One damaged file took the whole sheet down: "NetworkError: A network error occurred"."""
        import sketch
        bad = T / "bad.ttf"
        bad.write_bytes(b"no font at all")
        real = sketch.installed
        good = real("It dries", None)[:2]
        if not good:
            self.skipTest("no typeface here")
        sketch.installed = lambda *a: [{**good[0], "file": bad, "postscript": "Bad-Bold"}, *good]
        try:
            out, said = sketch.draw(T, ["It dries"], [], None, "1080x1350", "", "#0e3b2c", (.5, .5), T / "sketch-bad.jpg")
        finally:
            sketch.installed = real
        self.assertTrue(out.is_file())
        self.assertIn("Bad-Bold", said[0])
        self.assertTrue(any(good[0]["postscript"] in x for x in said[1:]))


class Examples(unittest.TestCase):
    def test_a_trade_is_found_by_everyday_names(self):
        import pin_search
        for said, trade in {"tax accountant": "finance", "smartphone": "tech", "flat to rent": "property", "food": "food", "motorcycle": "auto", "Saris, ethnic wear": "fashion", "bike-taxi app": "auto", "flats": "property", "dog food": "pets"}.items():
            self.assertEqual(pin_search.trade_of(said), trade, said)

    def test_three_strong_ads_with_the_headline_somewhere_else_each_time(self):
        import pin_search
        for category in ("smartphone", "apartments", "bakery", "motorcycle dealer", "something nobody sells"):
            got = pin_search.examples(category, facts=True)
            self.assertEqual(len(got), 3, category)
            self.assertTrue(all(r["strong"] for r in got))
            self.assertEqual(len({r["place"].split()[1][0] for r in got}), 3)
            self.assertTrue(set(got[0]["with"]) & {"icons", "numbers", "table"}, category)

    def test_search_by_graphic_element(self):
        out = run("pin_search.py", "--with", "route", "--strong", "--limit", 5).stdout
        self.assertGreaterEqual(len(re.findall(r"with [a-z, ]*(?:route|way)", out)), 3, out)
        self.assertNotEqual(run("pin_search.py", "--with", "glitter").returncode, 0)

    def test_the_layout_page_knows_the_job(self):
        """How to generate a picture was printed for jobs that had their photographs; the facts of the brief weren't printed at all."""
        from check import picture_and_build
        job = T / "pagejob"
        r = run("check.py", "start", job, "--depth", "fast", "--study", "--category", "smartphone", "--like", "the battery dies on the way home")
        self.assertEqual(r.returncode, 0, r.stderr)
        (job / "research" / "brief.md").write_text("- battery lasts 12 h\n- 48 MP camera\n- from € 499\n", encoding="utf-8")
        page = picture_and_build(["conceptual"], job)
        for part in ("LOOK FIRST at three strong ads", "battery lasts 12 h (battery", "--refs"):
            self.assertIn(part, page)
        self.assertEqual(re.findall(r"<[A-Z]+>|\[(?:generate|photoshop|html|end)\]", page), [])
        self.assertIn("Generate with whatever is connected", page)
        (job / "assets").mkdir(exist_ok=True)
        Image.new("RGB", (9, 9)).save(job / "assets" / "phone.jpg")
        self.assertNotIn("Generate with whatever is connected", picture_and_build(["conceptual"], job))

    def test_every_element_in_the_guide_can_be_searched(self):
        import pin_search
        rows = [json.loads(x) for x in (SKILL / "knowledge-base" / "research-shortlist.jsonl").read_text(encoding="utf-8").splitlines()]
        used = {w for r in rows for w in r.get("with", ())}
        self.assertEqual(used - set(pin_search.WITH), set())
        self.assertGreater(sum(bool(r.get("with")) for r in rows), 250)


if __name__ == "__main__":
    unittest.main()
