"""What check.py remembers about a job, and which files it looks at. Each test failed before its fix (review of 22 December 2026)."""
import argparse
import json
import os
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

from PIL import Image

from tests.test_photoshop import HEAD, INK, LOGO, psd
from tests.test_skill import SCRIPTS, T, run

sys.path.insert(0, str(SCRIPTS))

PAGE = ("<!doctype html><meta charset=utf-8><body style='margin:0;background:#1d5c8f;color:#fff;font-family:Georgia'>"
        "<h1 data-role=headline style='position:absolute;left:80px;top:300px;font-size:150px;margin:0;width:800px'>Baked at %s</h1></body>")


def read(job, *more):
    return run("check.py", "read", job, "bread sells out early", "--understood", "yes", "--by", "subagent", *more)


def ready(job, depth="fast"):
    (job / "research").mkdir(parents=True, exist_ok=True)
    (job / "research" / "brief.md").write_text("Bread sells out", encoding="utf-8")
    run("check.py", "budget", job, "--depth", depth)
    run("check.py", "concepts", job, "A loaf sliced into opening hours, the last slice gone", "--category", "bakery")
    run("check.py", "design", job)
    read(job)


def gate(job):
    r = run("check.py", "gate", job, "--tools", 5)
    return r.returncode, r.stdout + r.stderr


def info(job, stem, change):
    p = job / "exports" / "photoshop" / f"{stem}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    change(d)
    p.write_text(json.dumps(d), encoding="utf-8")


def texts(job, stem):
    return [e["text"] for e in json.loads((job / "exports" / f"{stem}.layout.json").read_text(encoding="utf-8"))["elements"] if e["kind"] == "text"]


class Receipts(unittest.TestCase):
    def test_a_blocker_stays_until_its_reviewer_looks_again(self):
        """Any later review wiped it, so a second reviewer's good score opened the gate."""
        job, _ = psd("rv-block", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        ready(job, "professional")
        run("check.py", "review", job, "--by", "cd=8,ad=8,audience=8", "--blocker", "claim needs proof")
        run("check.py", "review", job, "--by", "copy=8")
        code, out = gate(job)
        self.assertEqual(code, 1, out)
        self.assertIn("claim needs proof", out)
        run("check.py", "review", job, "--by", "cd=8,ad=8,audience=8")
        self.assertEqual(gate(job)[0], 0)

    def test_more_calls_do_not_cancel_the_reviews(self):
        job, _ = psd("rv-depth", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        ready(job, "professional")
        run("check.py", "budget", job, "--tools", 60)
        code, out = gate(job)
        self.assertEqual(code, 1, out)
        self.assertIn("needs a review", out)

    def test_a_revision_needs_no_new_idea_and_the_gate_says_so(self):
        """In a new folder a revision could never pass: there is no idea to check."""
        job, _ = psd("rv-revision", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        (job / "research").mkdir()
        (job / "research" / "brief.md").write_text("Bread sells out", encoding="utf-8")
        run("check.py", "budget", job, "--depth", "fast", "--revision")
        run("check.py", "design", job)
        read(job)
        code, out = gate(job)
        self.assertEqual(code, 0, out)
        self.assertIn("idea wasn't checked", out)
        run("check.py", "budget", job, "--depth", "fast")
        self.assertIn("concept check not run", gate(job)[1])

    def test_a_lock_left_by_a_stopped_run_is_cleared(self):
        import check
        job = T / "rv-lock"
        job.mkdir()
        (job / "checks.lock").write_bytes(b"")
        os.utime(job / "checks.lock", (time.time() - 60,) * 2)
        began = time.time()
        check.save(job, "budget", {"depth": "fast"})
        self.assertLess(time.time() - began, 2)
        self.assertEqual(check.receipts(job)["budget"]["depth"], "fast")
        self.assertFalse((job / "checks.lock").exists())

    def test_reads_written_side_by_side_all_count(self):
        names = [f"{x}-1080x1350" for x in "abcd"]
        for n in names:
            job, _ = psd("rv-side", n, (1080, 1350), [HEAD, LOGO])
        run("check.py", "design", job)
        with ThreadPoolExecutor(4) as pool:
            codes = [r.returncode for r in pool.map(lambda n: read(job, "--design", f"{n}.psd"), names)]
        self.assertEqual(codes, [0] * 4)
        self.assertEqual(len(json.loads((job / "checks.json").read_text(encoding="utf-8"))["read"]["designs"]), 4)


class Files(unittest.TestCase):
    def test_a_picture_set_to_load_late_is_not_waited_for_without_end(self):
        """loading="lazy" off the canvas never starts by itself: the renderer hung on such a page."""
        d = T / "rv-lazy"
        d.mkdir()
        Image.new("RGB", (60, 60), "#aa3333").save(d / "a.png")
        (d / "x.html").write_text('<body style="margin:0;height:1350px;overflow:hidden"><h1 data-role="headline">Waiting</h1><img src="a.png" loading="lazy" '
                                  'style="position:absolute;top:9000px" onload="document.querySelector(\'h1\').textContent = \'Loaded\'">', encoding="utf-8")
        run("render.py", d / "x.html", "--format", "1080x1350", "--out", d)
        self.assertIn('"Loaded"', (d / "x-1080x1350.layout.json").read_text(encoding="utf-8"))

    def test_every_page_is_checked_whatever_its_ending(self):
        job, _ = psd("rv-htm", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        ready(job)
        for n in ("b-1080x1350.htm", "D-1080x1350.HTML"):
            (job / "designs" / n).write_text(PAGE % "five", encoding="utf-8")
        code, out = gate(job)
        self.assertEqual(code, 1, out)
        self.assertIn("b-1080x1350.htm", out)
        self.assertIn("D-1080x1350.HTML", out)

    def test_a_document_that_changed_size_leaves_its_old_size_behind(self):
        job, f = psd("rv-size", "poster", (1200, 1500), [HEAD, LOGO])
        ready(job)
        psd("rv-size", "poster", (1080, 1350), [HEAD, LOGO])
        f.write_bytes(f.read_bytes() + b"0")
        info(job, "poster", lambda d: d.update(bytes=f.stat().st_size))
        run("check.py", "design", job)
        read(job)
        self.assertNotIn("changed after its check", gate(job)[1])

    def test_a_page_checked_in_two_sizes_is_checked_again_in_both(self):
        job = T / "rv-two"
        (job / "designs").mkdir(parents=True)
        f = job / "designs" / "poster.html"
        f.write_text(PAGE % "five", encoding="utf-8")
        run("check.py", "design", job, "--format", "1080x1350", "--format", "1080x1080")
        f.write_text(PAGE % "six", encoding="utf-8")
        ready(job)
        code, out = gate(job)
        self.assertEqual(code, 0, out)

    def test_a_page_named_for_one_size_and_checked_in_two(self):
        job = T / "rv-named"
        (job / "designs").mkdir(parents=True)
        f = job / "designs" / "poster-1080x1350.html"
        f.write_text(PAGE % "five", encoding="utf-8")
        run("check.py", "design", job, "--format", "1080x1080")
        out = run("check.py", "design", job).stdout
        self.assertIn("poster-1080x1350.html@1080x1350", out)
        self.assertIn("poster-1080x1350.html@1080x1080", out)

    def test_what_no_check_looked_at_is_named(self):
        """A film, a PDF and a page in a subfolder went out with a PASS that never mentioned them."""
        job, _ = psd("rv-other", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        ready(job)
        (job / "designs" / "old").mkdir()
        (job / "designs" / "old" / "first.html").write_text(PAGE % "five", encoding="utf-8")
        (job / "exports" / "final.pdf").write_bytes(b"%PDF")
        code, out = gate(job)
        self.assertEqual(code, 0, out)
        self.assertIn("no check has looked at designs/old/first.html, exports/final.pdf", out)

    def test_a_brief_from_another_editor(self):
        job = T / "rv-brief"
        (job / "research").mkdir(parents=True)
        f = job / "research" / "brief.md"
        import check
        for raw in ("Bread ₹85\r\n".encode("utf-16"), "\ufeffBread ₹85\n".encode("utf-8")):
            f.write_bytes(raw)
            self.assertEqual(check.brief_of(job), "Bread ₹85\n")
        f.write_bytes("Café".encode("cp1252"))
        with self.assertRaisesRegex(ValueError, "brief.md isn't saved as UTF-8"):
            check.brief_of(job)

    def test_a_file_name_is_read_not_judged_as_an_idea(self):
        job = T / "rv-path"
        (job / "concepts").mkdir(parents=True)
        f = job / "concepts" / "concepts.md"
        f.write_text("- A coffee cup drawn as a battery charging up\n", encoding="utf-8")
        self.assertRegex(run("check.py", "concepts", job, f, "--category", "coffee").stdout, r"WORN +A coffee cup")


class NextPage(unittest.TestCase):
    """A fresh agent read seven pages of references/ one by one; now the check that ends a step brings what the next one needs."""
    def test_the_page_for_picture_and_build_comes_once_and_only_when_the_idea_stands(self):
        job = T / "rv-page"
        worn = run("check.py", "concepts", job, "A coffee cup drawn as a battery charging up", "--category", "coffee").stdout
        self.assertIn("Replace WORN", worn)
        self.assertNotIn("BUILD in", worn)
        idea = "A grey umbrella stand is bolted to the floor of a dry desert petrol station"
        fresh = run("check.py", "concepts", job, idea, "--category", "coffee").stdout
        self.assertIn("BUILD in HTML", fresh)  # Photoshop is switched off in the tests
        self.assertNotRegex(fresh, r"Replace WORN|FAMILIAR:|<SKILL>|\[html\]|\[end\]|jsx")
        self.assertNotIn("BUILD in", run("check.py", "concepts", job, idea, "--category", "coffee").stdout)
        self.assertIn("BUILD in", run("check.py", "budget", T / "rv-page2", "--depth", "fast", "--revision").stdout)

    def test_an_idea_without_anything_odd_in_the_picture_is_sent_back(self):
        """A fresh agent's idea was a daughter calling while her father reads on: a good line over a stock photo."""
        import concept_check
        job, f = T / "rv-odd", T / "rv-odd" / "concepts" / "concepts.md"
        f.parent.mkdir(parents=True)
        f.write_text("First thought: a sofa in a bright room\n\n- A grey umbrella stand in a dry desert petrol station. Line: Any day now. Approach: minimal\n"
                     "- A lift with a ladder in it.\n  Odd: the ladder goes through the roof\n  Line: Ninth floor\n  Approach: conceptual\n"
                     "  Said differently: elevator shaft steps rungs, climbing out through the ceiling, going higher than allowed, escape, effort, tall building floors, ambition\n\nChosen: the first\n", encoding="utf-8")
        said = run("check.py", "concepts", job, "--category", "coffee").stdout
        self.assertIn("1: nothing in the picture is odd", said)
        self.assertNotIn("BUILD in", said)
        f.write_text(f.read_text(encoding="utf-8").replace("Line: Any", "**Odd:** it is bolted down, waist high. Said differently: umbrella holder rack, gas station forecourt, sand heat drought, waiting for rain that never comes, being ready too early, patience, hope, weather. Line: Any"), encoding="utf-8")
        said = run("check.py", "concepts", job, "--category", "coffee").stdout
        self.assertNotIn("nothing in the picture", said)
        self.assertIn("Every direction is a photograph with a line on it", said)
        self.assertNotIn("BUILD in", said)
        f.write_text(f.read_text(encoding="utf-8").replace("  Line: Ninth floor\n", "  Line: Ninth floor\n  Form: the lift's own column of buttons\n"), encoding="utf-8")
        said = run("check.py", "concepts", job, "--category", "coffee").stdout
        self.assertNotIn("Every direction is", said)
        self.assertIn("BUILD in", said)
        for words, form in {"Odd: none. Form: a train indicator. Approach: x": "a train indicator", "Form: a photograph with a line on it": "", "Form: full-bleed photo. Line: x": "",
                            "**Form:** list of wishes, one per month\n": "list of wishes, one per month", "Form: the usual": "", "Form: a photo booth strip": "", "Why: reform: no": None, "Line: x": None}.items():
            self.assertEqual(concept_check.form_of(words), form, words)
        self.assertTrue(concept_check.parse_file(f)[1].startswith("A lift with a ladder in it. Odd: the ladder goes through the roof Line: Ninth floor Form: the lift's own column of buttons Approach: conceptual Said"))
        self.assertNotRegex(concept_check.picture_of(concept_check.parse_file(f)[1]), "Odd|Ninth|elevator")

    def test_the_page_names_photoshop_when_it_is_open(self):
        import check
        with mock.patch.object(check, "photoshop_here", lambda: "open"):
            page = check.picture_and_build(["minimal"])
        self.assertIn("**Kit:** `grade(", page)
        with mock.patch.object(check, "photoshop_here", lambda: None):
            self.assertNotIn("Kit:", check.picture_and_build(["minimal"]))
        self.assertIn(f'File("{(SCRIPTS / "photoshop_kit.jsx").as_posix()}")', page)
        self.assertNotIn("BUILD in HTML", page)

    def test_a_layer_is_marked_in_its_name_not_with_an_attribute(self):
        job, _ = psd("rv-marks", "tin-1080x1350", (1080, 1350), [HEAD, ("body | x", "Sold out by noon", 4, 700, 500, 60, INK, 255)])
        out = run("check.py", "design", job).stdout
        self.assertIn("[bleed] in the layer's name", out)
        self.assertIn('no layer called "logo | ..."', out)
        self.assertNotIn("data-", out)


class Reader(unittest.TestCase):
    def test_an_emoji_counts_as_two_letters_in_photoshop(self):
        job, _ = psd("rv-emoji", "tin-1080x1350", (1080, 1350), [("headline | x", "🎉🎉 Sold out by noon", 80, 120, 800, 170, INK, 255), LOGO])

        def small_end(d):
            r = d["layers"][1]["runs"][0]
            d["layers"][1]["runs"] = [{**r, "to": 14}, {**r, "from": 14, "to": 21, "size": 12}]
        info(job, "tin-1080x1350", small_end)
        run("check.py", "design", job)
        self.assertIn("by noon", texts(job, "tin-1080x1350"))

    def test_long_copy_is_read_to_its_end(self):
        """An offer after 200 characters passed the claims check."""
        copy = "Bread and buns and rusks and cakes from the same oven, " * 4 + "50% off this week"
        job, _ = psd("rv-long", "tin-1080x1350", (1080, 1350), [HEAD, ("body | x", copy, 80, 700, 800, 300, INK, 255), LOGO])
        ready(job)
        self.assertIn(copy, texts(job, "tin-1080x1350"))
        self.assertRegex(run("check.py", "design", job, "--force").stdout, r"CLAIM .*50%")


class Drawing(unittest.TestCase):
    """Photoshop scripts and pictures. Photoshop itself is never called."""
    def test_a_script_for_several_ads_is_redrawn_when_another_ad_is_newer(self):
        import check
        d = T / "rv-late" / "designs"
        d.mkdir(parents=True)
        for n, t in (("both.jsx", 250), ("a.psd", 200), ("b.psd", 200), ("cup.jsx", 290), ("cup.psd", 300)):
            (d / n).write_text("x", encoding="utf-8")
            os.utime(d / n, (t, t))
        self.assertEqual([f.name for f in check.undrawn(d.parent)], ["both.jsx"])

    def test_the_gate_says_when_a_script_changed_after_the_check(self):
        job, f = psd("rv-note", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        ready(job)
        script = f.with_suffix(".jsx")
        script.write_text("// a new headline", encoding="utf-8")
        os.utime(script, (f.stat().st_mtime + 600,) * 2)
        self.assertIn("changed since it was last drawn: tin-1080x1350.jsx", gate(job)[1])

    def photo(self, job, src, **more):
        """check.py photo with Photoshop imitated: the picture comes back as it went in, and what was sent is returned."""
        import check
        import photoshop_layout
        from PIL import ImageOps
        sent = []

        def fake(js):
            sent.append(json.loads("[" + js.split("smad.photo(")[1].rsplit(")", 1)[0] + "]"))
            Path(sent[0][1]).parent.mkdir(parents=True, exist_ok=True)
            ImageOps.exif_transpose(Image.open(sent[0][0])).convert("RGB").save(sent[0][1])
            return "generative 1 s"
        with mock.patch.object(photoshop_layout, "in_photoshop", fake), mock.patch("builtins.print"):
            check.cmd_photo(argparse.Namespace(**{"job": str(job), "picture": str(src), "make": None, "cut": None, "fill": ["corner"], "grow": None, "at": .5, "plain": False, "name": None, **more}))
        return sent[0]

    def test_a_phone_photo_is_measured_upright(self):
        """Photoshop opens it upright; the script read 1250x1000, so a spot landed somewhere else."""
        src = T / "rv-phone.jpg"
        tag = Image.Exif()
        tag[0x0112] = 6
        Image.new("RGB", (1250, 1000), (90, 60, 40)).save(src, exif=tag)
        x, y, w, h = self.photo(T / "rv-phone", src)[2][0][:4]
        self.assertLessEqual(x + w, 1000)
        self.assertGreater(y + h, 1000)

    def test_a_clean_photo_never_replaces_another_picture(self):
        job = T / "rv-cup"
        (job / "assets").mkdir(parents=True)
        for n, c in (("cup.jpg", "red"), ("cup.png", "blue")):
            Image.new("RGB", (800, 1000), c).save(job / "assets" / n)
        with self.assertRaisesRegex(ValueError, "another picture"):
            self.photo(job, job / "assets" / "cup.jpg")
        self.photo(job, job / "assets" / "cup.jpg", name="cup-clean")
        self.photo(job, job / "assets" / "cup.jpg", name="cup-clean")

    def test_the_gate_reminds_of_pictures_made_by_ai(self):
        job, f = psd("rv-ai", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        Image.new("RGB", (800, 1000), "red").save(T / "rv-scene.png")
        self.photo(job, T / "rv-scene.png")
        self.photo(job, job / "assets" / "rv-scene.png", fill=None, grow="1080x1920", name="tall")
        self.photo(job, T / "rv-scene.png", name="unused")
        f.with_suffix(".jsx").write_text('image("a", "../assets/rv-scene.png"); image("b", "../assets/tall.png")', encoding="utf-8")
        os.utime(f.with_suffix(".jsx"), (1, 1))
        ready(job)
        self.assertIn("made by AI: rv-scene.png, tall.png.", gate(job)[1])

    def test_a_busy_photoshop_is_waited_for_and_named(self):
        import photoshop_layout
        said = argparse.Namespace(returncode=5, stdout="", stderr="")
        with mock.patch.object(photoshop_layout.sys, "platform", "win32"), mock.patch.dict(os.environ, {"SMAD_PHOTOSHOP": "on"}), \
                mock.patch.object(photoshop_layout.subprocess, "run", return_value=said) as call:
            with self.assertRaisesRegex(ValueError, "busy for 240 seconds"):
                photoshop_layout.in_photoshop("1")
        self.assertEqual(call.call_args.kwargs["env"]["SMAD_WAIT"], "240")

    def test_a_grown_picture_is_shown_with_its_new_parts(self):
        import photoshop_layout
        src, out = T / "rv-short.png", T / "rv-tall.png"
        Image.new("RGB", (1000, 1250), (90, 60, 40)).save(src)

        def fake(js):
            Image.new("RGB", (1000, 1778), (20, 90, 160)).save(out)
            return "generative 1 s"
        for at, parts in ((0, 1), (.5, 2), (1, 1)):
            with mock.patch.object(photoshop_layout, "in_photoshop", fake):
                look = Image.open(photoshop_layout.photo(src, out, [], "1080x1920", at)[1])
            self.assertEqual(look.size, (1420, 780))  # the thumbnail is at the right
            column = [look.getpixel((800, y)) == (20, 90, 160) for y in range(780)]
            self.assertEqual(sum(a and not b for a, b in zip(column, column[1:])), parts, at)

    def test_growing_never_pushes_the_picture_off_the_canvas(self):
        import photoshop_layout
        src = T / "rv-grow.png"
        Image.new("RGB", (1000, 1250), (90, 60, 40)).save(src)
        for at in (2, -1, 75):
            with self.assertRaisesRegex(ValueError, "between 0"):
                photoshop_layout.photo(src, T / "rv-grown.png", [], "1080x1920", at)


if __name__ == "__main__":
    unittest.main()
