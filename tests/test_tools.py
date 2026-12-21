"""The tools around the main checks: campaign sets, captures, duplicates."""
import json
import unittest

from tests.test_skill import T, run


def piece(name, headline, face, logo=True, **canvas):
    w, h = canvas.get("w", 1080), canvas.get("h", 1350)
    colour = "rgba(255, 255, 255, 1)"
    els = [{"kind": "text", "id": 0, "role": "headline", "text": headline, "font_family": face, "font_size": 120, "color": colour, "box": {"x": 80, "y": 200, "w": 700, "h": 140}}]
    if logo:
        els.append({"kind": "text", "id": 1, "role": "logo", "text": "Crumb", "font_family": face, "font_size": 40, "color": colour, "box": {"x": 80, "y": h - 110, "w": 180, "h": 50}})
    f = T / f"{name}.layout.json"
    f.write_text(json.dumps({"canvas": {"w": w, "h": h}, "format": f"{w}x{h}", "elements": els}), encoding="utf-8")
    return f


class Campaign(unittest.TestCase):
    def test_carousel_needs_its_logo_once(self):
        slides = [piece("s1", "Bread has a bedtime", "Anton"), piece("s2", "It is eleven", "Anton", logo=False), piece("s3", "Come before that", "Anton", logo=False)]
        self.assertEqual(run("campaign_check.py", *slides).returncode, 1)  # separate ads: each needs it
        self.assertEqual(run("campaign_check.py", *slides, "--carousel").returncode, 0)
        self.assertEqual(run("campaign_check.py", *slides[1:], "--carousel").returncode, 1)

    def test_a_hindi_version_has_its_own_headline_face(self):
        en, en2, hi = piece("en", "Bread has a bedtime", "Anton"), piece("en2", "Baked once", "Anton"), piece("hi", "रोटी ग्यारह बजे सो जाती है", "Modak")
        self.assertEqual(run("campaign_check.py", en, en2, hi).returncode, 0)
        r = run("campaign_check.py", en, en2, hi, piece("hi2", "एक बार सिकी", "Mukta"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("Mukta differs from Modak", r.stdout)


class Boards(unittest.TestCase):
    def test_marks_survive_a_second_pass_and_a_rebuild(self):
        from PIL import Image
        d = T / "boards"
        d.mkdir()
        rows = []
        for i in range(5):
            Image.new("RGB", (120, 150), (40 * i, 90, 200)).save(d / f"{i}.png")
            rows.append({"url": f"https://example.com/{i}", "image": str(d / f"{i}.png"), "status": "discovered"})
        (d / "c.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        def picked(f):
            return [r["url"][-1] for r in map(json.loads, f.read_text(encoding="utf-8").splitlines()) if r["status"] == "shortlisted"]
        board, short = d / "b", d / "short.jsonl"
        run("reference_board.py", d / "c.jsonl", "--out", board)
        for pick in ("1,2", "2,4"):
            run("reference_board.py", "--mark", board, "--shortlist", pick, "--out-jsonl", short)
        self.assertEqual((picked(board / "index.jsonl"), picked(short)), (["0", "1", "3"], ["0", "1", "3"]))
        run("reference_board.py", d / "c.jsonl", "--out", board)
        self.assertEqual(picked(board / "index.jsonl"), ["0", "1", "3"])
        run("reference_board.py", "--mark", board, "--drop", "1", "--out-jsonl", short)
        self.assertEqual(picked(short), ["1", "3"])
        self.assertEqual(run("reference_board.py", "--mark", board, "--shortlist", "9").returncode, 2)
        self.assertEqual(run("reference_board.py", "--mark", d / "typo", "--shortlist", "1").returncode, 2)
        self.assertFalse((d / "typo").exists())

    def test_a_search_that_finds_nothing_keeps_the_old_file(self):
        old = T / "found.jsonl"
        empty = T / "nothing.json"
        empty.write_text('{"kind": "behance-grid", "page": "https://www.behance.net/search", "items": []}', encoding="utf-8")
        for call in (("reference_discovery.py", "meta", "--q", "shoes", "--out", old), ("pinterest_ingest.py", empty, "--out", old), ("behance_ingest.py", empty, "--out", old)):
            old.write_text('{"url": "https://example.com/1"}\n', encoding="utf-8")
            self.assertNotEqual(run(*call).returncode, 0, call)  # no Meta token here, so that search can't work
            self.assertIn("example.com/1", old.read_text(encoding="utf-8"), call)
        self.assertEqual(run("metadata_extraction.py", "--in", T / "missing.jsonl").returncode, 2)


class Input(unittest.TestCase):
    def test_a_bad_file_is_named(self):
        good = piece("good", "Baked once", "Anton")
        for name, body, said in (("text", "x", "not readable JSON"), ("list", "[]", "not a layout map"), ("other", "{}", "not a layout map")):
            bad = T / f"bad-{name}.layout.json"
            bad.write_text(body, encoding="utf-8")
            r = run("campaign_check.py", good, bad)
            self.assertEqual(r.returncode, 2)
            self.assertIn(bad.name, r.stderr)
            self.assertIn(said, r.stderr)

    def test_other_files_are_not_behance_captures(self):
        f = T / "shopping.json"
        f.write_text('{"kind": "list"}', encoding="utf-8")
        r = run("behance_ingest.py", f, "--out", T / "b.jsonl")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not a capture", r.stderr)


if __name__ == "__main__":
    unittest.main()
