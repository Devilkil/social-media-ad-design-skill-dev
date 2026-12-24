"""The tools around the main checks: campaign sets, captures, duplicates."""
import json
import struct
import sys
import unittest

from tests.test_skill import SCRIPTS, T, run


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

    def test_separate_posts_that_share_a_template_are_named(self):
        """The ads of 24 December 2026: every idea was different, and logo and button sat in the same corner of nearly all of them."""
        def ad(name, face, start, logo, cta, boxed=True):
            box = lambda b: dict(zip("xywh", b))  # noqa: E731
            f = T / f"{name}.layout.json"
            els = [{"kind": "text", "id": 0, "role": "headline", "text": "Baked once", "font_family": face, "font_size": 200, "color": "#000", "box": box((*start, 600, 220))},
                   {"kind": "role", "role": "logo", "box": box(logo)}, {"kind": "text", "id": 1, "role": "cta", "text": "Come early", "font_family": face, "font_size": 30, "color": "#000", "box": box(cta)},
                   {"kind": "role", "role": "cta", "box": box(cta)}]  # Photoshop lists the text layer's own box too; that is no button
            if boxed:
                els.append({"kind": "role", "role": "cta", "box": box((cta[0] - 20, cta[1] - 20, cta[2] + 40, cta[3] + 40))})
            f.write_text(json.dumps({"canvas": {"w": 1080, "h": 1350}, "elements": els}), encoding="utf-8")
            return f
        r = run("campaign_check.py", "--varied", *(ad(f"same{n}", "Anton", (44, 44), (44, 1240 + n, 150 + n * 40, 60), (800, 1250, 200, 30)) for n in range(3)))
        self.assertEqual(r.returncode, 0, r.stderr)
        for fault in ("logo sits in the same place in 3 of 3", "call to action sits in the same place", "one line in a box", "starts at the same point", "typeface is the same", "left margin"):
            self.assertIn(fault, r.stdout)
        r = run("campaign_check.py", "--varied", ad("own1", "Anton", (44, 44), (460, 640, 160, 60), (800, 1250, 200, 30)), ad("own2", "Bodoni", (200, 700), (980, 60, 60, 500), (90, 100, 260, 60), False),
                ad("own3", "Futura", (150, 1000), (160, 60, 120, 60), (500, 420, 200, 90), False))
        self.assertIn("VARIED", r.stdout)
        r = run("campaign_check.py", "--varied", *(ad(f"bare{n}", f"Face {n}", (44 + 90 * n, 44 + 200 * n), (300 * n, 900, 60, 60), (100 + 200 * n, 500 + 250 * n, 200, 30), False) for n in range(3)))
        self.assertNotIn("one line in a box", r.stdout)


def tiny_font(path, family, letters, instances=()):
    """The smallest file a font reader accepts: letters, names, weight, and named instances for a variable font."""
    def names(pairs):
        text = b"".join(s.encode("utf-16-be") for _, s in pairs)
        rows, at = b"", 0
        for key, s in pairs:
            rows += struct.pack(">6H", 3, 1, 0x409, key, 2 * len(s), at)
            at += 2 * len(s)
        return struct.pack(">3H", 0, len(pairs), 6 + 12 * len(pairs)) + rows + text
    codes = [ord(c) for c in letters] + [0xFFFF]
    n = len(codes)
    old = struct.pack(">7H", 4, 16 + 8 * n, 0, 2 * n, 0, 0, 0) + struct.pack(f">{n}H", *codes) + b"\0\0" + struct.pack(f">{n}H", *codes) + bytes(4 * n)
    tables = {b"cmap": struct.pack(">HHHHI", 0, 1, 3, 1, 12) + old, b"OS/2": struct.pack(">3H", 4, 500, 700),
              b"name": names([(1, family), (2, "Bold"), (6, family.replace(" ", "") + "-Bold"), *((256 + i, s) for i, (s, _) in enumerate(instances))])}
    if instances:
        tables[b"fvar"] = (struct.pack(">8H", 1, 0, 16, 2, 1, 20, len(instances), 8) + b"wght" + struct.pack(">3iHH", 100 << 16, 400 << 16, 900 << 16, 0, 256)
                           + b"".join(struct.pack(">HHi", 256 + i, 0, w << 16) for i, (_, w) in enumerate(instances)))
    head, body, at = struct.pack(">IHHHH", 0x10000, len(tables), 0, 0, 0), b"", 12 + 16 * len(tables)
    for tag, data in tables.items():
        head += struct.pack(">4sIII", tag, 0, at + len(body), len(data))
        body += data
    path.write_bytes(head + body)
    return path


class Fonts(unittest.TestCase):
    def test_only_typefaces_with_every_letter_are_listed(self):
        sys.path.insert(0, str(SCRIPTS))
        import find_fonts
        f = tiny_font(T / "price.ttf", "Price Sans", "₹0123456789")
        self.assertEqual([(x["family"], x["weight"], x["postscript"]) for x in find_fonts.faces(f, "₹349")], [("Price Sans", 700, "PriceSans-Bold")])
        self.assertEqual(find_fonts.faces(f, "₹349 क"), [])
        v = tiny_font(T / "vary.ttf", "Vary", "₹", [("Thin", 100), ("Extra Bold", 800)])
        self.assertEqual([(x["postscript"], x["weight"]) for x in find_fonts.faces(v, "₹")], [("Vary-Thin", 100), ("Vary-ExtraBold", 800)])
        (T / "broken.ttf").write_bytes(f.read_bytes()[:60])
        real, find_fonts.files = find_fonts.files, lambda: [T / "broken.ttf", T / "gone.ttf", f, v]
        try:
            self.assertEqual(sorted(find_fonts.find("₹")[0]), ["Price Sans", "Vary"])  # a damaged file doesn't stop the rest
            self.assertTrue(all(find_fonts.TRIAL.search(n) for n in ("Transforma Sans_Trial", "Aeonik TRIAL", "Test Söhne", "Foo Personal Use", "Mont Heavy DEMO")))
            self.assertFalse(any(find_fonts.TRIAL.search(n) for n in ("Industrial Gothic", "Demos", "Attestation", "Democratica")))
        finally:
            find_fonts.files = real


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


class Start(unittest.TestCase):
    def test_one_page_before_any_idea(self):
        job = T / "startjob"
        r = run("check.py", "start", job, "--depth", "fast", "--study", "--category", "term insurance", "--like", "new parents put off the paperwork")
        self.assertEqual(r.returncode, 0, r.stderr)
        for part in ("'tools': 30", "Worn in Finance, insurance", "Ads that already exist", "If the ad runs in India, insurance", "First thought:"):
            self.assertIn(part, r.stdout)
        self.assertNotIn("Photoshop is", r.stdout)  # switched off in the tests
        self.assertTrue((job / "designs").is_dir())
        ideas = job / "concepts" / "concepts.md"
        ideas.write_text("First thought: a child's pencil height marks on a door frame rise while the parents put it off\n\n"
                         "- A tear-off calendar hangs beside a child's pencil height marks that rise while the parents put it off\n"
                         "- One grey umbrella stand is bolted to the floor of a dry desert petrol station\n", encoding="utf-8")
        out = run("check.py", "concepts", job).stdout  # file and category come from the job
        self.assertIn("your first thought", out.splitlines()[0])
        self.assertNotIn("your first thought", out.splitlines()[1])
        self.assertIn("before the start page could be read", out)

    def test_one_ad_starts_free_and_its_gate_asks_for_no_idea_check(self):
        """Up to 1.12 the page listed what to avoid before the first idea. Ads made without it won three blind tests."""
        job = T / "freejob"
        (job / "research").mkdir(parents=True)
        (job / "research" / "brief.md").write_text("Nine flats, one kitchen, Melbourne. Open house 14 March, from $480 a week.", encoding="utf-8")
        r = run("check.py", "start", job, "--depth", "fast", "--category", "real estate")
        self.assertEqual(r.returncode, 0, r.stderr)
        for part in ("WITHOUT ANY SKILL", "WON", "LOST", "BUILD in HTML", "check.py design", "doesn't run in India"):
            self.assertIn(part, r.stdout)
        for part in ("Worn in", "Ads that already exist", "First thought", "APPROACH", "RERA", "[study]", "[end]", "<EXAMPLES>"):
            self.assertNotIn(part, r.stdout)
        self.assertNotIn("concept check not run", run("check.py", "gate", job, "--tools", "3").stdout)
        (job / "concepts" / "concepts.md").write_text("- A loaf of bread as a clock on a white wall, the opening hours are its cuts. Line: Gone by noon. Approach: conceptual\n", encoding="utf-8")
        self.assertNotIn("BUILD in HTML", run("check.py", "concepts", job).stdout)  # that page has been printed
        run("check.py", "start", job, "--depth", "professional", "--category", "real estate")
        (job / "checks.json").write_text((job / "checks.json").read_text(encoding="utf-8").replace('"concepts"', '"gone"'), encoding="utf-8")
        self.assertIn("concept check not run", run("check.py", "gate", job, "--tools", "3").stdout)

    def test_only_a_brief_from_elsewhere_drops_the_indian_rules(self):
        sys.path.insert(0, str(SCRIPTS))
        from concept_check import abroad, home
        for said, away in {"Flats in Thane from \u20b985 lakh": False, "Sunscreen, no place named": False, "Open house in Melbourne, $480 a week": True, "\u20ac29 a battery, Amsterdam": True, "A Goa beach shack, $12 a night": False, "Wine bar in Porto": True}.items():
            self.assertEqual(abroad(said), away, said)
        self.assertTrue(home("Flats in Thane from \u20b985 lakh"))
        self.assertFalse(home("Watch repair, no price"))  # then the page says "If the ad runs in India"
        self.assertTrue(abroad("Lund & Datter, watch repair, Bergen"))

    def test_first_thoughts_are_not_directions(self):
        sys.path.insert(0, str(SCRIPTS))
        from concept_check import first_thoughts, parse_file
        f = T / "first.md"
        for text in ("First thought: a bed from above\n- two votes on two pillows\n", "- **First thought 1:** a bed from above\n- two votes on two pillows\n",
                     "## First thoughts\n- a bed from above\n\n## Directions\n- two votes on two pillows\n"):
            f.write_text(text, encoding="utf-8")
            self.assertEqual((first_thoughts(f)[0], parse_file(f)), (["a bed from above"], ["two votes on two pillows"]), text)

    def test_everyday_names_find_their_trade(self):
        sys.path.insert(0, str(SCRIPTS))
        from concept_check import plain, rows_for, saturation
        for said, row in {"bank": "Finance, insurance", "sofa": "Furniture", "saree": "Saris, ethnic wear", "dog food": "Pet food", "flats in Thane": "Real estate",
                          "wedding photographer": "Wedding planning, photography", "bike-taxi app": "Public transport, metro, commuting"}.items():
            self.assertEqual(plain(rows_for(said, saturation())[0][0]), row, said)

    def test_the_last_count_of_calls_replaces_the_one_before(self):
        job = T / "calls"
        run("check.py", "budget", job, "--depth", "fast")
        run("check.py", "gate", job, "--tools", "9")
        run("check.py", "gate", job, "--tools", "12")
        self.assertEqual(sum(json.loads(x)["tools"] for x in (job / "cost.jsonl").read_text(encoding="utf-8").splitlines()), 12)


if __name__ == "__main__":
    unittest.main()
