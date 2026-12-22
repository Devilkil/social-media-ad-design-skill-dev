"""Defects found in the review of 22 December 2026, one test each: every one failed before its fix."""
import json
import sys
import unittest

from tests.test_skill import SCRIPTS, T, jsonl, run

sys.path.insert(0, str(SCRIPTS))
PAGE = ("<!doctype html><meta charset=utf-8><style>%s</style><body style='margin:0;background:#1d5c8f;color:#fff;font-family:Georgia'>"
        "<h1 data-role=headline style='position:absolute;left:80px;top:90px;font-size:140px;margin:0'>Baked at 5</h1>"
        "<div style='position:absolute;left:80px;top:600px;font-size:40px;width:900px'>%s</div></body>")


def unbacked(brief, *lines):
    from claims import compare
    return compare(list(lines), brief)["unbacked"]


class Claims(unittest.TestCase):
    def test_prices_in_lakh_written_as_l(self):
        """Indian property ads write ₹85 lakh as ₹85 L. It was read as 85 litres in the brief and not at all in the ad."""
        self.assertEqual(unbacked("2 BHK from ₹85 L", "₹85 L onwards"), [])
        self.assertEqual(unbacked("2 BHK from ₹85L", "₹85 lakh onwards"), [])
        self.assertEqual(unbacked("2 BHK flats", "₹85L onwards"), ["₹85L"])
        self.assertEqual(unbacked("2 BHK from ₹85 L", "From ₹58L"), ["₹58L"])
        self.assertEqual(unbacked("A price of our own", "₹499only"), ["₹499"])
        self.assertEqual(unbacked("5 L of oil", "₹5 only"), ["₹5"])  # litres still don't back a price

    def test_a_price_or_offer_in_pieces_is_still_one(self):
        """A small ₹ beside a large 499 is two pieces of text, and "Buy one / get one" two lines. Neither was seen."""
        self.assertEqual(unbacked("Bread", "Fresh today", "₹", "499"), ["₹499"])
        self.assertEqual(unbacked("Bread", "Rs.", "499", "only"), ["Rs.499"])
        self.assertEqual(unbacked("Bread", "Flat", "50", "%"), ["50%"])
        self.assertEqual(unbacked("Bread", "BUY ONE", "GET ONE"), ["BUY ONE GET ONE"])
        self.assertEqual(unbacked("Bread", "Limited", "seats"), ["Limited seats"])
        self.assertEqual(unbacked("Bread at ₹499, 50% off, buy one get one", "₹", "499", "50", "%", "off", "Buy one", "get one"), [])
        self.assertEqual(unbacked("Open since 1985, bread ₹499", "Since 1985", "₹", "499", "Open till 11"), [])
        self.assertEqual(unbacked("Bread", "Open till 11", "Fresh at 5", "We bake once"), [])

    def test_what_the_client_forbids_does_not_back_a_claim(self):
        for brief, ad in (("No free delivery. Bread sells out.", "Free delivery"), ("Don't mention any discount or guarantee", "Money-back guarantee"),
                          ("Never say organic", "Organic flour"), ("Avoid words like award-winning, bestseller", "Our bestseller"), ("We are not certified yet", "Certified bakers"),
                          ("Discount nahi dena hai", "Big discount"), ("मुफ़्त डिलीवरी नहीं है", "मुफ़्त डिलीवरी")):
            with self.subTest(brief):
                self.assertEqual(len(unbacked(brief, ad)), 1)
        for brief, ad in (("Delivery at no charge", "Free delivery"), ("No minimum order, free delivery", "Free delivery"), ("Don't use photos. Free delivery over 300.", "Free delivery"),
                          ("Don't shout.\nFree delivery", "Free delivery"), ("Not only organic but vegan", "Organic. Vegan."), ("There is no catch: free delivery", "Free delivery"),
                          ("No. 1 bakery in Pune", "Pune's No. 1 bakery"), ("No animal products", "Vegan bread"), ("Don't forget to mention free delivery", "Free delivery"), ("Offer: free delivery, no discount", "Free delivery")):
            with self.subTest(brief):
                self.assertEqual(unbacked(brief, ad), [])


class Rendered(unittest.TestCase):
    def layout(self, name, css="", body=""):
        job = T / f"review-{name}"
        (job / "designs").mkdir(parents=True, exist_ok=True)
        (job / "designs" / f"{name}-1080x1350.html").write_text(PAGE % (css, body), encoding="utf-8")
        out = run("check.py", "design", job).stdout
        return out, json.loads((job / "exports" / f"{name}-1080x1350.layout.json").read_text(encoding="utf-8"))

    def test_long_small_print_is_read_to_its_end(self):
        """Text was cut at 200 characters: an offer after that passed the gate, and the layered file lost the words."""
        words = "The ovens on the corner go on well before five and the last tray leaves before noon, every day of the week. " * 3 + "Now 50% off."
        out, L = self.layout("long", body=words)
        self.assertIn("CLAIM not in the brief: 50%", out)
        self.assertTrue(any(e.get("text", "").endswith("Now 50% off.") for e in L["elements"]))

    def test_words_drawn_by_css_and_buttons_are_read(self):
        out, L = self.layout("css", ".tag::after{content:'50% OFF'} .q::before{content:'\\201C'} .no::after{content:'Half price';display:none}",
                             "<p class=tag>Bread</p><p class=q>Fresh</p><p class=no>Warm</p><input type=button value='Cashback today'>")
        self.assertRegex(out, "CLAIM not in the brief: (50%, Cashback|Cashback, 50%)")
        self.assertEqual({e["text"] for e in L["elements"] if e.get("inside")}, {"50% OFF", "Cashback today"})


class Concepts(unittest.TestCase):
    def test_ideas_listed_under_headings_are_judged_one_by_one(self):
        """Two headings made each section one idea: a worn idea in the list was read as part of a long fresh one."""
        from concept_check import parse_file
        f = T / "review-concepts.md"
        ideas = ["A cup in line like a shift roster", "**Asleep**: a kettle on a doorstep", "A bus ticket folded into a cup", "A newspaper used as a telescope", "A coffee cup drawn as a battery charging up", "A lid with a bite mark"]
        f.write_text("# Concepts\n\n## Directions\n\n" + "".join(f"- {x}\n" for x in ideas) + "\n## Pick\n\nThe roster, a stranger gets it fastest.\n", encoding="utf-8")
        self.assertEqual(parse_file(f)[:6], ideas)
        r = run("concept_check.py", "--file", f, "--category", "coffee")
        self.assertRegex(r.stdout, r"WORN  A coffee cup drawn as a battery")
        cards = "## D1 Roster\n\n- Idea: a cup in line\n- **What it means:** the night is long\n- Risk: none\n\n## D2 Kettle\n\nA kettle asleep on a doorstep.\n"
        f.write_text(cards, encoding="utf-8")
        self.assertEqual([x.split()[0] for x in parse_file(f)], ["D1", "D2"])  # one card, one idea

    def test_a_file_name_is_read_not_judged_as_an_idea(self):
        """Without --file the path itself was the idea, and nothing studied looks like a path: FRESH."""
        f = T / "review" / "concepts" / "concepts.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("- A coffee cup drawn as a battery charging up\n", encoding="utf-8")
        self.assertRegex(run("concept_check.py", f, "--category", "coffee").stdout, r"WORN  A coffee cup drawn as a battery")
        gone = run("concept_check.py", f.with_name("concept-cards.md"))
        self.assertEqual(gone.returncode, 2, gone.stdout)
        self.assertIn("concept-cards.md", gone.stderr)


class Brand(unittest.TestCase):
    def check(self, name, *elements, **memory):
        f = T / f"{name}.layout.json"
        f.write_text(json.dumps({"canvas": {"w": 1080, "h": 1350}, "elements": [{"kind": "text", "box": {"x": 80, "y": 80, "w": 400, "h": 90}, **e} for e in elements]}), encoding="utf-8")
        run("brand_memory.py", "init", name, *(x for k, v in memory.items() for x in (f"--{k}", v)))
        return run("brand_memory.py", "check", name, f)

    def test_words_inside_a_smart_object_have_no_font_to_check(self):
        r = self.check("review-inside", {"text": "Rusk", "inside": "product | tin", "font_size": 40}, {"text": "Baked", "font_family": "Anton", "font_size": 90}, fonts="Anton", avoid="rusk")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn('banned word "rusk"', r.stdout)
        self.assertNotIn("isn't a brand font", r.stdout)

    def test_hindi_typed_with_ready_made_letters_is_the_same_word(self):
        """Some keyboards type ज़ as one character, others as two. Both look the same and must be found."""
        import slop_check
        one, two = "\u095bिंदगी", "ज\u093cिंदगी"
        for n, (banned, said) in enumerate(((one, two), (two, one))):
            self.assertEqual(self.check(f"review-form{n}", {"text": f"{said} आसान", "font_family": "Mukta", "font_size": 90}, avoid=banned).returncode, 1)
        line = "ज\u093cिंदगी का नया स्वाद"
        self.assertEqual([len(slop_check.copy_findings(x)) for x in (line, line.replace("ज\u093c", "\u095b"))], [1, 1])


class Copy(unittest.TestCase):
    def test_french_and_quotes_are_not_garbled(self):
        from design_validation import BROKEN
        said = lambda t: [what for rx, what in BROKEN if rx.search(t)]  # noqa: E731
        for good in ("Voilà…", "“Voilà”", "À la carte à\u00a0Paris", "Déjà\u00a0vu", "DÉJÀ VU", "voilà « le pain »", "São Paulo", "ÂGE", "SÃO"):
            self.assertEqual(said(good), [], good)
        for bad in ("CafÃ© at five", "Itâ€™s warm", "à¤°à¥‹à¤Ÿà¥€", "Â£5 a loaf", "Â\u00a05", "caf\ufffd"):
            self.assertEqual(len(said(bad)), 1, bad)

    def test_clothes_sizes_are_not_placeholders(self):
        from design_validation import PLACEHOLDER
        for good in ("Sizes S to XXL", "XXXL too", "Super Bowl XXX"):
            self.assertIsNone(PLACEHOLDER.search(good), good)
        for bad in ("Save XX%", "XX% off", "₹XX", "Only XXX left", "₹XXX", "TBC"):
            self.assertIsNotNone(PLACEHOLDER.search(bad), bad)


class Tools(unittest.TestCase):
    def test_marks_belong_to_the_picture_not_the_page(self):
        """Pins captured signed out can share one shop's link: a rebuilt board gave the first picture the last one's mark."""
        from PIL import Image
        rows = []
        for n, c in enumerate(("#a03020", "#20a050", "#2050a0")):
            f = T / f"review-pin{n}.png"
            Image.new("RGB", (120, 150), c).save(f)
            rows.append({"url": "https://shop.example/", "image": str(f), "title": str(n)})
        src, out, kept = T / "review-pins.jsonl", T / "review-board", T / "review-kept.jsonl"
        src.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        run("reference_board.py", src, "--out", out)
        run("reference_board.py", "--mark", out, "--inspected", "1", "--shortlist", "2")
        run("reference_board.py", src, "--out", out)
        self.assertEqual([r.get("status") for r in jsonl(out / "index.jsonl")], ["inspected", "shortlisted", None])
        kept.write_text(json.dumps({"url": "https://shop.example/", "image": "https://shop.example/other.jpg", "status": "shortlisted"}) + "\n", encoding="utf-8")
        run("reference_board.py", "--mark", out, "--shortlist", "2", "--out-jsonl", kept)
        self.assertEqual(len(jsonl(kept)), 2)  # another board's picture from the same page stays

    def test_a_capture_stays_in_its_folder(self):
        import threading
        import urllib.request

        import capture_server as C
        out = T / "review-captures"
        out.mkdir()
        C.H.out, server = out, C.Server(("127.0.0.1", 0), C.H)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for name in (".", ".."):
                url = f"http://127.0.0.1:{server.server_address[1]}/save?name={name}"
                urllib.request.urlopen(urllib.request.Request(url, data=b"[]", method="POST"), timeout=5).read()
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["capture-2.json", "capture.json"])
        self.assertFalse((T / "review-captures-2").exists())

    def test_a_picture_that_never_arrives_is_named(self):
        import socket

        import render as R
        from playwright.sync_api import sync_playwright
        with socket.socket() as s, sync_playwright() as p:
            s.bind(("127.0.0.1", 0))
            s.listen(5)  # answers the call and then says nothing
            f = T / "wait-1080x1350.html"
            f.write_text(PAGE % ("", f"<img src='http://127.0.0.1:{s.getsockname()[1]}/loaf.png'>"), encoding="utf-8")
            browser, R.PATIENCE = R.launch_browser(p), 1500
            try:
                with self.assertRaisesRegex(ValueError, r"loaf\.png"):
                    R.render(f, "1080x1350", T, 1, False, browser)
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
