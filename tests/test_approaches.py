"""Ten ways to make a post, chosen for every direction and remembered between jobs, and the tools that came with them (22 December 2026)."""
import argparse
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

from tests.test_photoshop import HEAD, INK, LOGO, psd
from tests.test_receipts import gate, read
from tests.test_skill import SCRIPTS, SKILL, T, run

sys.path.insert(0, str(SCRIPTS))
IDEAS = ("First thought: a loaf in morning light\n\n"
         "- A grey umbrella stand in a dry desert petrol station. Odd: it is bolted down, waist high. Line: Any day now. Approach: conceptual. "
         "Said differently: umbrella holder rack, gas station forecourt, sand heat drought, waiting for rain that never comes, being ready too early, patience, hope, weather\n"
         "- The hours of the day printed as a till roll that stops at noon. Line: Sold out by noon. Approach: typography-led. "
         "Said differently: receipt paper strip, opening times, shop runs out early, empty shelves, scarcity, come before lunch, bakery bread\n")


def ideas(job, text):
    f = T / job / "concepts" / "concepts.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return run("check.py", "concepts", T / job, "--category", "bakery").stdout


class Approaches(unittest.TestCase):
    """Seven ads in a row were one recipe: a scene from edge to edge with a bold line on it."""
    def test_people_name_them_in_their_own_words(self):
        from concept_check import APPROACHES, NO_PICTURE, approach_of, picture_of
        for said, way in (("Approach: Typography-led.", "typography-led"), ("**Approach:** a magazine page", "editorial"), ("approach: collage of two worlds", "mixed media"),
                          ("Approach: still life", "product photograph"), ("Approach: series", "design system"), ("Approach: bold", "?"), ("The approach road at night", None)):
            self.assertEqual(approach_of(said), way, said)
        page = (SKILL / "references" / "design-approaches.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (.+)$", page, re.M)[:-1], list(APPROACHES))
        self.assertLessEqual(set(NO_PICTURE), set(APPROACHES))
        self.assertEqual(picture_of("Approach: minimal. A dark curtain. Line: It's noon").strip(), "A dark curtain.")

    def test_a_direction_names_one_and_they_differ(self):
        out = ideas("ap-name", IDEAS.replace(" Approach: typography-led", ""))
        self.assertIn("2: no approach named", out)
        self.assertNotIn("BUILD in", out)
        out = ideas("ap-name", IDEAS.replace("typography-led", "conceptual, but bigger"))
        self.assertIn("all 2 directions are conceptual", out)
        self.assertNotIn("BUILD in", out)

    def test_the_next_page_explains_the_approaches_in_use_and_no_others(self):
        out = ideas("ap-page", IDEAS)
        self.assertNotIn("nothing in the picture is odd", out)  # type needs no odd thing in a picture
        self.assertLess(out.index("CONCEPTUAL\n"), out.index("TYPOGRAPHY-LED\n"))
        self.assertNotRegex(out, r"MIXED MEDIA\n|<APPROACHES>|<FINISH>")
        self.assertIn("**Crop.**", out)
        self.assertIn("Keep the approach the ad has", run("check.py", "budget", T / "ap-page2", "--depth", "fast", "--revision").stdout)

    def test_the_next_job_hears_how_the_last_ones_were_made(self):
        job, _ = psd("ap-one", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        (job / "research").mkdir()
        (job / "research" / "brief.md").write_text("Bread sells out by noon", encoding="utf-8")
        run("check.py", "budget", job, "--depth", "fast")
        ideas("ap-one", IDEAS)
        run("check.py", "design", job)
        read(job)
        code, out = gate(job)
        self.assertEqual(code, 0, out)
        self.assertIn('Write "Chosen: 2"', out)
        f = job / "concepts" / "concepts.md"
        f.write_text(IDEAS + "\nChosen: 2\n", encoding="utf-8")
        self.assertNotIn("Chosen", gate(job)[1])
        self.assertEqual(json.loads((T / "home" / "looks.jsonl").read_text(encoding="utf-8").splitlines()[-1])["approach"], "typography-led")
        from concept_check import built, parse_file
        for said, ways in (("Chosen: 1 and 2", ["conceptual", "typography-led"]), ("**Chosen:** direction 2, the till roll", ["typography-led"]), ("Chosen: 9", []), ("Chosen: the first", [])):
            (T / "ap-chosen.md").write_text(IDEAS + "\n" + said, encoding="utf-8")
            self.assertEqual(built(T / "ap-chosen.md", parse_file(T / "ap-chosen.md")), ways, said)
        cards = "### {}\n\nWe see: a grey umbrella stand in a dry desert petrol station\n\nOdd: it is bolted down\n\nLine: Any day now\n\nWhy: rain\n\nApproach: {}\n"
        (T / "ap-cards.md").write_text(cards.format("One", "minimal") + cards.format("Two", "editorial") + "\nChosen: 2", encoding="utf-8")
        self.assertEqual(built(T / "ap-cards.md", parse_file(T / "ap-cards.md")), ["editorial"])  # the last line of a card with gaps
        out = run("check.py", "start", T / "ap-two", "--depth", "fast", "--study", "--category", "bakery", "--like", "The bread is gone when you arrive").stdout
        self.assertIn("Approaches of your last jobs: typography-led. Not used lately: editorial, conceptual,", out)
        self.assertIn("note: typography-led: your last two jobs were made that way too", ideas("ap-two", IDEAS))


class Measures(unittest.TestCase):
    def test_a_crowded_picture_without_a_colour_plan_is_named(self):
        """5 of our 7 ads that looked generated are found this way, and 1 in 6 of the strong ones we studied, so it only warns."""
        crowd = Image.fromarray(np.random.default_rng(4).integers(0, 255, (54, 43, 3), np.uint8)).resize((1080, 1350), Image.Resampling.NEAREST)
        wall = Image.new("RGB", (1080, 1350), "#a9b8a4")
        wall.paste("#b4623c", (200, 700, 420, 1200))
        for name, im, warned in (("crowd", crowd, True), ("wall", wall, False)):
            im.save(T / f"plan-{name}.png")
            out = run("design_validation.py", T / f"plan-{name}.png", "--format", "1080x1350").stdout
            self.assertEqual("no colour plan" in out, warned, out)

    def test_letters_may_vanish_on_purpose_while_the_line_still_reads(self):
        """A hearing clinic's headline loses the consonants its reader can't hear: the check called it unreadable."""
        for name, layer, upto, verdict in (("tagged", "headline | papa [faint]", 480, "INFO faint"), ("untagged", "headline | papa", 480, "ERROR contrast"), ("all", "headline | papa [faint]", 900, "ERROR contrast")):
            job, _ = psd(f"faint-{name}", "tin-1080x1350", (1080, 1350), [(layer, "Papa", 80, 120, 800, 170, INK, 255), LOGO])
            png = job / "exports" / "photoshop" / "tin-1080x1350.png"
            a = np.asarray(Image.open(png)).copy()
            a[120:290, :upto][(a[120:290, :upto] == INK).all(2)] = (240, 182, 12)
            Image.fromarray(a).save(png)
            self.assertIn(verdict, run("check.py", "design", job).stdout, name)

    def test_an_echo_of_a_readable_line_may_vanish(self):
        """A burger ad presses its headline flatter row by row; the last rows, half behind the bun, were called unreadable."""
        for name, first, verdict in (("echo", "Papa", "INFO faint"), ("alone", "Mama", "ERROR contrast")):
            job, _ = psd(f"echo-{name}", "tin-1080x1350", (1080, 1350), [("headline | first", first, 80, 120, 800, 170, INK, 255), ("headline | second [faint]", "Papa", 80, 400, 800, 170, INK, 255), LOGO])
            png = job / "exports" / "photoshop" / "tin-1080x1350.png"
            a = np.asarray(Image.open(png)).copy()
            a[400:570, :900][(a[400:570, :900] == INK).all(2)] = (240, 182, 12)
            Image.fromarray(a).save(png)
            self.assertIn(verdict, run("check.py", "design", job).stdout, name)

    def test_somebody_may_stand_before_a_letter_when_it_is_meant(self):
        """A footballer kicks through OFFICE: 10% of the letters lie behind him. The tag allowed it, the next rule forbade it."""
        for tags, lost, wrong in (({"faint": True, "overlap_ok": True}, .1, False), ({"overlap_ok": True}, .1, True), ({"faint": True, "overlap_ok": True}, .5, True)):
            job, _ = psd(f"stand-{len(tags)}-{int(lost * 10)}", "tin-1080x1350", (1080, 1350), [("headline | papa", "Papa", 80, 120, 800, 170, INK, 255), LOGO])
            run("check.py", "design", job)
            f = next((job / "exports").glob("*.layout.json"))
            d = json.loads(f.read_text(encoding="utf-8"))
            e = next(e for e in d["elements"] if e.get("text") == "Papa")
            e.update(tags)
            e["measured"]["hidden_letters"] = lost
            f.write_text(json.dumps(d), encoding="utf-8")
            png = job / "exports" / "photoshop" / "tin-1080x1350.png"
            out = run("design_validation.py", png, "--format", "1080x1350", "--layout", f).stdout
            self.assertEqual("can't be seen: something covers" in out, wrong, out)


class Kit(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "runs the kit's own code in Node")
    def test_a_curve_that_reached_white_stays_there(self):
        """One more point at 255 and Photoshop's spline swung past the paper's own white: a portrait lay on its page like a lighter box."""
        js = "const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0};\n" + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + """
          console.log(JSON.stringify([[], [[62, 18], [148, 252]], [[20, 3], [128, 140]]].map(smad.tested.tones)));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(got.stdout or got.stderr), [[[0, 0], [255, 255]], [[0, 0], [62, 18], [148, 252]], [[20, 3], [128, 140], [255, 255]]])

    def photo(self, job, picture=None, **more):
        """check.py photo with Photoshop imitated; returns what the kit was asked for and what was printed."""
        import check
        import photoshop_layout
        sent, said = [], []

        def fake(js):
            call, args = re.search(r"smad\.(\w+)\((.*)\)$", js, re.S).groups()
            sent.append((call, json.loads(f"[{args}]")))
            for out in [b[4] for b in sent[-1][1][1]] if call == "cut" else [sent[-1][1][1]]:
                Path(out).parent.mkdir(parents=True, exist_ok=True)
                Image.new("RGBA" if call == "cut" else "RGB", (60, 90), "#b4623c").save(out)
            return "\n".join("60x90 in 1 s" for _ in (sent[-1][1][1] if call == "cut" else "x"))
        with mock.patch.object(photoshop_layout, "in_photoshop", fake), mock.patch("builtins.print", lambda *a, **k: said.append(" ".join(map(str, a)))):
            check.cmd_photo(argparse.Namespace(**{"job": str(job), "picture": picture and str(picture), "make": None, "cut": None, "fill": None, "grow": None, "at": .5, "plain": False, "name": None, **more}))
        return sent, "\n".join(said)

    def test_objects_are_cut_out_under_their_own_names(self):
        job = T / "kit-cut"
        src = T / "market.png"
        Image.new("RGB", (1000, 800), "#777777").save(src)
        sent, said = self.photo(job, src, cut=["10%,25%,30%,50%=tomato", "all=stall"])
        self.assertEqual([b[:4] for b in sent[0][1][1]], [[100, 200, 300, 400], [0, 0, 1000, 800]])
        self.assertIn("cut out stall.png: 60x90", said)
        self.assertTrue((job / "assets" / "tomato-look.png").is_file())
        self.photo(job, src, cut=["all=tomato"])  # the same picture again: replaced
        Image.new("RGB", (9, 9)).save(job / "assets" / "logo.png")
        for bad, why in ((["all=logo"], "another picture"), (["100,200,300,400"], "for example"), (["all=my tomato"], "for example")):
            with self.assertRaisesRegex(ValueError, why):
                self.photo(job, src, cut=bad)
        with self.assertRaisesRegex(ValueError, "stands alone"):
            self.photo(job, src, cut=["all=a"], fill=["corner"])

    def test_a_new_picture_is_asked_for_without_what_should_not_be_there(self):
        """Told "no people, no text", Generative Fill painted bare texture four times out of four; without it, six pictures out of six."""
        sent, said = self.photo(T / "kit-make", make="A clay bottle on a stone shelf, no people, without text. Soft light", grow="1080x1920")
        self.assertEqual([Path(a[1]).name for _, a in sent], ["scene-1.png", "scene-2.png"])
        x, y, w, h, words = sent[0][1][2][0]
        self.assertEqual((x, y, w, h), (0, 0, 1152, 2048))
        self.assertNotRegex(words, "people|text")
        self.assertIn("Soft light", words)
        self.assertIn("left out", said)
        self.assertEqual(list((T / "kit-make" / "assets").glob(".*")), [])
        for more in ({"make": "no people"}, {"make": "A loaf", "name": None}):
            with self.assertRaises(ValueError):  # nothing to show; and scene-1.png is there already
                self.photo(T / "kit-make", **more)
