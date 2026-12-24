"""What version 1.5 looks at: the product, the joins and letters close up, new pictures, ideas in other words, what clients said before."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from tests.test_photoshop import HEAD, LOGO, psd
from tests.test_receipts import PAGE, gate, ready
from tests.test_skill import ROOT, SCRIPTS, SKILL, T, run

sys.path.insert(0, str(SCRIPTS))
RETOLD = json.loads((ROOT / "benchmark" / "data" / "retold-ideas.json").read_text(encoding="utf-8"))


def carton(mark="M"):
    """A pack without lettering from this computer's fonts, so it looks the same everywhere."""
    im = Image.new("RGBA", (420, 600), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 30, 420, 600], fill="#1f5c4a")
    d.polygon([(0, 30), (50, 0), (370, 0), (420, 30)], fill="#17463a")
    zig = {"M": [(40, 190), (40, 80), (95, 150), (150, 80), (150, 190)], "N": [(40, 190), (40, 80), (150, 190), (150, 80)]}[mark]
    d.line(zig, fill="#f3e7c9", width=22, joint="curve")
    for i, w in enumerate((150, 120, 170, 90)):
        d.rectangle([190, 85 + 28 * i, 190 + w, 99 + 28 * i], fill="#f3e7c9")
    d.ellipse([110, 250, 310, 450], fill="#d9973b")
    d.ellipse([150, 290, 270, 410], fill="#b8742a")
    d.rectangle([40, 500, 230, 516], fill="#f3e7c9")
    d.rectangle([320, 500, 385, 565], fill="#c0392b")
    return im


def ad_with(pack, wide=1.0, at=(300, 420), height=640, shade=False, cover=False, turn=0):
    ground = Image.new("RGB", (1080, 1350), "#cdb79c")
    ImageDraw.Draw(ground).polygon([(0, 900), (1080, 760), (1080, 1350), (0, 1350)], fill="#a98f72")
    ground = ground.filter(ImageFilter.GaussianBlur(3))
    p = pack.resize((round(pack.width * height / pack.height * wide), height), Image.LANCZOS).rotate(turn, Image.BICUBIC, expand=True)
    if shade:
        r, g, b, a = p.split()
        dark = Image.linear_gradient("L").rotate(90, expand=True).resize(p.size).point(lambda v: 160 + v * 95 // 255)
        from PIL import ImageChops
        p = Image.merge("RGBA", [ImageChops.multiply(c, dark) for c in (r, g, b)] + [a])
    ground.paste(p, at, p)
    if cover:
        ImageDraw.Draw(ground).ellipse([at[0] + 130, at[1] + 330, at[0] + 340, at[1] + 480], fill="#3f7a34")
    return ground, (*at, *p.size)


class Product(unittest.TestCase):
    """An ad may move, light and turn the client's product. It may not redraw it."""
    def verdict(self, name, picture):
        import product_check
        d = T / "product"
        d.mkdir(exist_ok=True)
        pack = d / "pack.png"
        if not pack.exists():
            carton().save(d / f"{name}.pack.png")
            (d / f"{name}.pack.png").replace(pack)
        ad, at = picture
        ad.save(d / f"{name}.png")
        return product_check.compare(pack, d / f"{name}.png", at)

    def test_light_size_and_a_small_turn_are_allowed(self):
        for name, how in (("right", {}), ("small", {"height": 330}), ("shade", {"shade": True}), ("turned", {"turn": 5})):
            with self.subTest(name):
                r = self.verdict(name, ad_with(carton(), **how))
                self.assertEqual((r["verdict"], r["problems"]), ("SAME", []))

    def test_what_changes_the_product_is_named(self):
        for name, how, says in (("squashed", {"wide": 1.09}, "too wide"), ("tall", {"wide": .92}, "too tall"), ("covered", {"cover": True}, "missing or covered|has something on it|looks different")):
            with self.subTest(name):
                r = self.verdict(name, ad_with(carton(), **how))
                self.assertEqual(r["verdict"], "DIFFERENT")
                self.assertRegex(" ".join(r["problems"]), says)
        r = self.verdict("mirrored", ad_with(carton().transpose(Image.FLIP_LEFT_RIGHT)))
        self.assertRegex(" ".join(r["problems"]), "mirrored")
        self.assertEqual(self.verdict("letter", ad_with(carton("N")))["verdict"], "DIFFERENT")  # one changed letter
        blue = Image.merge("RGBA", [carton().split()[i] for i in (0, 2, 1, 3)])
        self.assertRegex(" ".join(self.verdict("colour", ad_with(blue))["problems"]), "colour: #")

    def test_an_ad_without_the_product_is_not_proven(self):
        self.assertEqual(self.verdict("empty", (Image.new("RGB", (1080, 1350), "#cdb79c"), None))["verdict"], "NOT PROVEN")

    def test_the_gate_waits_until_somebody_compared_it(self):
        job = T / "lk-gate"
        for d in ("designs", "assets/client"):
            (job / d).mkdir(parents=True)
        carton().save(job / "assets" / "client" / "pack.png")
        carton().resize((460, 600), Image.LANCZOS).save(job / "assets" / "box.png")  # somebody "made it fit"
        page = PAGE % "six"
        (job / "designs" / "box-1080x1350.html").write_text(page.replace("</body>", "<img data-role=product src=../assets/box.png style='position:absolute;left:300px;top:640px'></body>"), encoding="utf-8")
        ready(job)
        code, out = gate(job)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"the product isn't the same as the client's pack\.png: stretched: 10% too wide")
        self.assertNotEqual(run("check.py", "product", job, "--ok", "yes").returncode, 0)  # say what was compared
        self.assertIn("recorded for designs/box", run("check.py", "product", job, "--ok", "the new pack is wider, client's mail of 3 May").stdout)
        code, out = gate(job)
        self.assertEqual(code, 0, out)
        self.assertIn("compared by eye, not proven", out)

    def test_a_client_picture_nobody_compared_is_mentioned(self):
        job, _ = psd("lk-unmarked", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        (job / "assets" / "client").mkdir(parents=True)
        carton().save(job / "assets" / "client" / "pack.png")
        ready(job)
        self.assertRegex(gate(job)[1], "note: .*pack.png, but nothing in designs/tin.* is marked as the product")

    def test_a_clients_photograph_of_people_is_no_pack(self):
        """7 of 20 benchmark makers put the client's scenes into assets/client/ and the whole check stopped until they took them out again."""
        import numpy as np
        job = T / "lk-scene"
        for d in ("designs", "assets/client"):
            (job / d).mkdir(parents=True)
        noise = np.random.default_rng(3).integers(0, 255, (90, 72, 3)).astype("uint8")
        Image.fromarray(noise).resize((1080, 1350), Image.BICUBIC).save(job / "assets" / "client" / "friends.jpg")
        page = PAGE % "six"
        f = job / "designs" / "box-1080x1350.html"
        f.write_text(page, encoding="utf-8")
        ready(job)
        out = run("check.py", "design", job, "--force").stdout
        self.assertNotRegex(out, "error:|friends.jpg|wasn't compared")  # no product in the ad: nothing to say
        self.assertEqual(gate(job)[0], 0)
        carton().save(job / "assets" / "box.png")
        img = "<img data-role=product src=../assets/box.png style='position:absolute;left:300px;top:640px'></body>"
        f.write_text(page.replace("</body>", img), encoding="utf-8")
        ready(job)
        self.assertIn("the product wasn't compared: friends.jpg in assets/client/ shows a scene", run("check.py", "design", job, "--force").stdout)
        code, out = gate(job)
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"note: the product in designs/box.* wasn't compared")
        carton().save(job / "assets" / "client" / "pack.png")  # with a real pack beside it the comparison is made
        self.assertIn('"SAME"', json.dumps(json.loads((job / "checks.json").read_text(encoding="utf-8")) if run("check.py", "design", job, "--force").returncode == 0 else {}))


class Pictures(unittest.TestCase):
    def test_every_ad_gets_a_sheet_with_its_joins_and_letters(self):
        job, _ = psd("lk-close", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        out = run("check.py", "design", job).stdout
        sheet = job / "exports" / "tin-1080x1350-close.png"
        self.assertTrue(sheet.is_file(), out)
        self.assertIn("-close.png", out)
        self.assertGreater(Image.open(sheet).width, 1080)
        ready(job)
        self.assertEqual(gate(job)[0], 0)  # the sheet is no design of its own

    def test_new_pictures_are_compared_before_one_is_taken(self):
        job, came = T / "lk-pick", T / "lk-came"
        came.mkdir()
        noise = Image.effect_noise((900, 1200), 90).convert("RGB")
        noise.save(came / "old.png")
        os.utime(came / "old.png", (time.time() - 900,) * 2)
        quiet = Image.new("RGB", (900, 1200), "#b9a58c")
        ImageDraw.Draw(quiet).ellipse([350, 800, 550, 1000], fill="#7a2f22")

        def deliver():
            time.sleep(1.5)
            noise.save(came / "a.png")
            quiet.save(came / "b.png")
        t = threading.Thread(target=deliver)
        t.start()
        out = run("check.py", "pick", job, "--from", came, "--new", 2).stdout
        t.join()
        self.assertTrue((job / "assets" / "pick.jpg").is_file(), out)
        import pick_picture
        rough, calm = (" ".join(pick_picture.study(came / f)["said"]) for f in ("a.png", "b.png"))
        self.assertIn("restless", rough)
        self.assertRegex(calm, r"room for words 0% to 100% across")
        self.assertIn("Next: check.py photo", out)
        # the next one is there before anybody waits: it is found at once, and the first two aren't shown again
        quiet.save(came / "c.png")
        t0 = time.time()
        out = run("check.py", "pick", job, "--from", came, "--new", 1).stdout
        self.assertLess(time.time() - t0, 60, out)
        with Image.open(job / "assets" / "pick.jpg") as im:
            one = im.width
        out = run("check.py", "pick", job, came / "a.png", came / "b.png").stdout
        with Image.open(job / "assets" / "pick.jpg") as im:
            self.assertLess(one, im.width, out)
        with self.assertRaisesRegex(ValueError, r"the newest there is c\.png"):
            pick_picture.arrivals(came, 1, seen=time.time(), wait=0)

    def test_a_picture_prompt_is_checked_before_it_costs_anything(self):
        """Every picture is ordered on one form: gaps, contradictions and repeats are named, and what became of it is remembered."""
        d = T / "lk-prompts"
        shutil.rmtree(d, ignore_errors=True)
        out = run("picture_prompt.py", "new", d / "coat.sql", "--about", "raincoat").stdout
        self.assertRegex(out, r"(?m)^- (kept|rejected|refined): \w")  # the skill's own experiments come with the empty form
        self.assertIn("still the form's own hint: VISUAL_STYLE, CONCEPT", run("picture_prompt.py", "check", d / "coat.sql").stdout)
        full = """CREATE IMAGE AS SELECT
    'Reportage for a Bergen outerwear repair shop, by somebody who waited an hour for the gust' AS visual_style,
    'Wind fills a coat cut from old sailcloth, and the cyclist inside it is pulled along the quay, laughing: the cloth still works as a sail.' AS concept,
    'One woman of about fifty on a black city bike, wet grey hair, both hands on the bars. The coat, cream canvas with one red patch on the sleeve, stands out behind her; it's the largest thing in the frame.' AS subject,
    'She enters from the left, the rear wheel is cut off by the edge. The coat is found first, the harbour second. The upper right quarter is plain cloud for the words.' AS composition,
    'A stone quay in Bergen: near, a wet iron bollard; in the middle, the bike; far off, wooden houses across the harbour water. Nobody else is there.' AS environment,
    'The gust has just come: the canvas is taut as a drum along its seams, the front wheel lifts a finger's width, drops fly off the hem.' AS action,
    'Overcast noon from above, no shadow but a dark strip under the bike; the wet stone returns a little light to her chin.' AS lighting,
    '%s, everything sharp from the bars to the houses' AS camera,
    'Creased canvas with old stitch holes, rust on the chain guard, wet stone, wool with drops on it.' AS texture,
    'Cream canvas against wet black stone and grey sky; the red patch is the only accent, shadows neutral, saturation natural.' AS color_grading,
    'It must pass for a newspaper's best picture of the year; cloth and hands must be faithful.' AS output_quality,
    '4:5 vertical composition, 2K' AS aspect_ratio,
    'No text, no logos, %s' AS negative_prompt;
"""
        old = "CREATE IMAGE\nCONCEPT:\n    Wind fills a coat cut from old sailcloth and pulls the cyclist along the quay.\n" + "".join(f"{k}: a thing one can see\n" for k in (
            "SUBJECT", "ART_DIRECTION", "COMPOSITION", "CAMERA", "LIGHTING", "COLOUR_PALETTE", "TEXTURE", "BACKGROUND", "REFERENCE_INTERPRETATION", "RESTRICTIONS")) + "OUTPUT: Aspect ratio 4:5, 2K resolution;\n"
        (d / "older.sql").write_text(old, encoding="utf-8")
        self.assertRegex(run("picture_prompt.py", "check", d / "older.sql").stdout, r"OK +older\.sql: .*aspect_ratio 4:5, resolution 2k")  # forms filled in before 1.8
        f = d / "bergen.sql"
        f.write_text(full % ("35 mm lens at knee height", "no other people"), encoding="utf-8")
        out = run("picture_prompt.py", "check", f).stdout
        self.assertRegex(out, r"OK +bergen\.sql: .*from below, wide lens, overcast.*aspect_ratio 4:5, resolution 2k")
        self.assertNotIn("think", out)
        run("picture_prompt.py", "log", f, "--verdict", "kept", "--lesson", "the gust did the work of ten props")
        self.assertIn("gust did the work of ten props [one case; bergen]", run("picture_prompt.py", "learned", "bergen").stdout)
        self.assertNotEqual(run("picture_prompt.py", "log", f, "--verdict", "kept", "--lesson", "always wind", "--holds", "general").returncode, 0)  # not without a comparison
        g = d / "again.sql"
        g.write_text(full % ("35 mm lens at knee height", "no other people"), encoding="utf-8")
        self.assertIn("like your 'bergen'", run("picture_prompt.py", "check", g).stdout)
        g.write_text(full % ("shallow depth of field, eye level, seen from above", "no people"), encoding="utf-8")
        out = run("picture_prompt.py", "check", g).stdout
        self.assertIn("eye level and another height", out)
        self.assertIn("shallow and deep focus", out)
        self.assertIn("NEGATIVE_PROMPT forbids people", out)
        still = re.sub(r"(?s)    'One woman.*?' AS subject", "    'A man's jacket, folded by hand, on one pan of a scale; four lemons on the other.' AS subject", full)
        g.write_text(still % ("50 mm lens", "no people"), encoding="utf-8")
        self.assertNotIn("forbids people", run("picture_prompt.py", "check", g).stdout)

    def test_a_hurried_maker_is_led_back(self):
        """In a blind test one gave the trade as "see brief" and kept five lines of the page; three of twelve used the renderer and never saw a check."""
        job = T / "lk-hurry"
        for words in ("see brief", "As in the client's brief", "TBD", "n/a", " "):
            r = run("check.py", "start", job, "--depth", "fast", "--category", words)
            self.assertIn("names no trade", r.stdout + r.stderr, words)
        self.assertFalse(job.exists())
        for words in ("ad agency", "in-ear headphones", "\u0938\u093e\u092c\u0941\u0928"):
            r = run("check.py", "start", job, "--depth", "fast", "--category", words)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        page = '<!doctype html><body style="margin:0;width:1080px;height:1350px;background:#0b3d26"></body>'
        (job / "designs" / "a-1080x1350.html").write_text(page, encoding="utf-8")
        (T / "lk-alone.html").write_text(page, encoding="utf-8")
        self.assertIn(f"Next: check.py design {job.resolve().as_posix()}", run("render.py", job / "designs" / "a-1080x1350.html", "--outdir", job / "exports").stdout)
        self.assertIn("starts with check.py start", run("render.py", T / "lk-alone.html", "--outdir", T / "lk-out").stdout)

    def test_a_wall_of_small_numbers_costs_seconds_and_is_named_once(self):
        """A blind-test ad with 120 chalked numbers: one or two at a time took 160 photographs and 84 seconds per check, seven times over; 120 lines
        about their size hid two real faults; and a headline fitted with textLength was called 17% hidden, although every letter showed."""
        import design_validation as V
        import render as R
        from playwright.sync_api import sync_playwright
        numbers = "".join(f'<text x="{90 + 62 * (n % 15)}" y="{420 + 30 * (n // 15)}">{n + 1}</text>' for n in range(120))
        f = T / "lk-wall-1080x1350.html"
        f.write_text('<!doctype html><body style="margin:0;background:#2b2320"><svg width="1080" height="1350" style="position:absolute;left:0;top:0" font-family="Arial" fill="#f7efe0">'
                     '<text data-role="headline" x="80" y="200" font-size="96" textLength="560" lengthAdjust="spacingAndGlyphs">1 down. 119 to go.</text>'
                     f'<g font-size="23" style="font-family:Georgia;line-height:2">{numbers}</g>'
                     '<text data-role="logo" x="80" y="1250" font-size="54">Raat</text></svg></body>', encoding="utf-8")
        taken, real = [0], R.measure_text

        def counted(page, shoot, layout, scale):
            def one():
                taken[0] += 1
                return shoot()
            real(page, one, layout, scale)
        R.measure_text = counted
        try:
            with sync_playwright() as pw:
                browser = R.launch_browser(pw)
                png = R.render(f, "1080x1350", T, 1.0, False, browser)
                browser.close()
        finally:
            R.measure_text = real
        self.assertLess(taken[0], 37)
        found = V.validate(png, "1080x1350", "feed", None)["issues"]
        self.assertFalse([i for i in found if i["check"] == "hidden text"], found)
        small = [i["msg"] for i in found if i["check"] == "type size"]
        self.assertEqual(len(small), 1, small)
        self.assertRegex(small[0], r'"1" is 23px.* The same for 119 more: "2", "3".*data-art')

    def test_letters_of_neighbours_photographed_together_stay_apart(self):
        """Blocks that share a photograph: each keeps its own contrast, and only the two lines that really touch are named."""
        rows = [(80, "#ffffff", "First line"), (180, "#8a8a8a", "Second one"), (232, "#ffffff", "touches"), (700, "#ffffff", "Far away"), (790, "#5d5d5d", "Too dark")]
        page = "".join(f'<p style="position:absolute;left:80px;top:{y}px;margin:0;font:70px/1.5 Arial;color:{c}">{t}</p>' for y, c, t in rows)
        (T / "lk-near-1080x1350.html").write_text(f'<!doctype html><body style="margin:0;width:1080px;height:1350px;background:#333">{page}</body>', encoding="utf-8")
        run("render.py", T / "lk-near-1080x1350.html", "--outdir", T / "lk-near")
        lay = json.loads((T / "lk-near" / "lk-near-1080x1350.layout.json").read_text(encoding="utf-8"))
        at = {e["text"]: e["measured"]["contrast"] for e in lay["elements"] if e["kind"] == "text"}
        self.assertGreater(min(at["First line"], at["touches"], at["Far away"]), 11, at)
        self.assertLess(max(at["Second one"], at["Too dark"]), 4, at)
        self.assertEqual([(o["a"], o["b"]) for o in lay["overlaps"]], [("Second one", "touches")])

    def test_the_tail_of_a_letter_under_the_next_line_is_an_error(self):
        """The winner of a blind test had the g of August cut by the highlight of the line below it; two of four judges saw it, no check did."""
        import design_validation as V
        def said(css, *lines):
            f = T / "lk-tail-1080x1350.html"
            f.write_text(f'<!doctype html><body style="margin:0;width:1080px;height:1350px;background:#cecfcf;font:bold 84px Arial;color:#1f4634"><style>mark{{background:#eef09a;color:inherit}}{css}</style>'
                         f'<h1 data-role="headline" style="position:absolute;left:64px;top:161px;margin:0;font:inherit;line-height:.98">{"".join(lines)}</h1></body>', encoding="utf-8")
            run("render.py", f, "--outdir", T / "lk-tail")
            return [i["msg"] for i in V.validate(T / "lk-tail" / "lk-tail-1080x1350.png", "1080x1350", "feed", None)["issues"] if i["check"] == "hidden text"]
        spans = "span{display:block}"
        self.assertRegex(" ".join(said(spans, "<span>Frohen August.</span>", "<span><mark>Frohen September.</mark></span>")), 'tail of "g" in "Frohen August')
        self.assertRegex(" ".join(said("", "Frohen August.<br>", "<mark>Frohen September.</mark>")), 'tail of "g"')  # one block of text, the highlight inside it
        self.assertEqual(said(spans + "span+span{margin-top:30px}", "<span>Frohen August.</span>", "<span><mark>Frohen September.</mark></span>"), [])
        self.assertEqual(said(spans, "<span>Frohen Mai.</span>", "<span><mark>Frohen Juni.</mark></span>"), [])  # nothing hangs down
        self.assertEqual(said("", "<mark>Frohen August.</mark><br>", "Frohen September."), [])  # the highlight is painted first

    def test_small_print_on_grey_stone_is_named_although_its_ratio_passes(self):
        """Judges called 5.9:1 faint three times: dark letters on paving. The same ratio on one calm colour reads well and stays free."""
        import numpy as np
        import design_validation as V
        rng = np.random.default_rng(1)
        coarse = Image.fromarray(np.clip(rng.normal(146, 26, (68, 54)), 0, 255).astype("uint8")).resize((1080, 1350), Image.BICUBIC)
        coarse.save(T / "lk-stone.png")
        line = '<p style="position:absolute;left:64px;top:{}px;margin:0;font:30px Arial;color:{}">{}</p>'
        f = T / "lk-print-1080x1350.html"
        f.write_text('<!doctype html><body style="margin:0;width:1080px;height:1350px;background:url(lk-stone.png)"><div style="position:absolute;left:0;top:0;width:1080px;height:600px;background:#d8683c"></div>'
                     + line.format(300, "#22100a", "Bring us the dead one.") + line.format(1200, "#1a1412", "Candid wedding photography.")
                     + "</body>", encoding="utf-8")
        run("render.py", f, "--outdir", T / "lk-print")
        found = [i for i in V.validate(T / "lk-print" / "lk-print-1080x1350.png", "1080x1350", "feed", None)["issues"] if i["check"] in ("small print", "contrast")]
        self.assertEqual(len(found), 1, found)
        self.assertRegex(found[0]["msg"], r'"Candid wedding photography\.".* may still drown')

    def test_what_the_ad_sells_is_not_its_smallest_line(self):
        """Four of four blind judges: the offer, the actual job, is the smallest line."""
        import check as C
        for brief, sells in {"performance ad with an offer": True, "brand awareness, no offer": False, "Oat milk, lactose-free, dairy free": False, "first month free": True, "50% off on Sunday": True,
                             "a launch without any discount": False, "cover from \u20b9490/month": False, "Buy 1, get 1": True, "free of sugar": False}.items():
            self.assertEqual(bool(C.offer_in(brief)), sells, brief)
        job = T / "lk-offer"
        (job / "exports").mkdir(parents=True, exist_ok=True)
        def said(brief, **sizes):
            words = {"head": "No lactose in your coffee.", "sub": "Froths like dairy.", "deal": "Your first carton: \u20b999.", "legal": "Until 31 January."}
            els = [{"kind": "text", "text": words[k], "font_size": v, "role": "legal" if k == "legal" else ""} for k, v in sizes.items()]
            (job / "exports" / "a.layout.json").write_text(json.dumps({"elements": els}), encoding="utf-8")
            return C.buried_offers(job, {"a": {"src": "designs/a.html", "png": "exports/a.png"}}, brief)
        self.assertIn("the smallest line", said("an offer: first carton", head=76, sub=44, deal=32)[0])
        self.assertEqual(said("an offer: first carton", head=76, sub=44, deal=60), [])
        self.assertEqual(said("an offer: first carton", head=76, deal=40, legal=24), [])
        self.assertEqual(said("brand awareness, no offer", head=76, sub=44, deal=32), [])

    def test_small_prices_and_loose_letters_are_named(self):
        """Five of ten posts had their price under 32 px; no reviewer saw letters set too far apart in a blind test."""
        def said(name, text, size, tracking=0.0):
            png = T / f"lk-{name}.png"
            Image.effect_noise((1080, 1350), 40).convert("RGB").save(png)
            png.with_suffix(".layout.json").write_text(json.dumps({"canvas": {"w": 1080, "h": 1350}, "problems": [], "elements": [
                {"kind": "text", "id": 0, "role": "headline", "text": text, "box": {"x": 100, "y": 400, "w": 800, "h": size * 1.2}, "font_size": size, "tracking": tracking,
                 "font_family": "Georgia", "font_weight": "400", "color": "rgba(0, 0, 0, 1)", "words": 2}]}), encoding="utf-8")
            return run("design_validation.py", png).stdout
        self.assertIn("price", said("price", "Pots from ₹340", 27))
        self.assertNotRegex(said("price-ok", "Pots from ₹340", 34), r"WARN[^\n]*price")
        self.assertIn("letter spacing", said("loose", "slow bread", 140, .03))
        self.assertNotIn("letter spacing", said("caps", "SLOW BREAD", 140, .03))
        self.assertNotIn("letter spacing", said("tight", "slow bread", 140, -.02))


class Reviewers(unittest.TestCase):
    def test_a_professional_ad_is_judged_by_the_craft_it_depends_on(self):
        job, _ = psd("lk-review", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        ready(job, "professional")
        run("check.py", "review", job, "--by", "cd=8,audience=8")
        code, out = gate(job)
        self.assertEqual(code, 1)
        self.assertRegex(out, r"needs a review by: .+ or .+")
        run("check.py", "review", job, "--by", "photo=8")
        self.assertEqual(gate(job)[0], 0, gate(job)[1])

    def test_the_guide_and_the_program_name_the_same_reviewers(self):
        import check
        page = (SKILL / "references" / "creative-review.md").read_text(encoding="utf-8")
        for key in check.REVIEWERS:
            self.assertIn(f"`{key}`", page)
        self.assertLessEqual({k for need in check.NEEDS["advanced"] for k in need.split("|")}, set(check.REVIEWERS))


class OtherWords(unittest.TestCase):
    """An ad that has the idea already is written up in other words, about another thing, or in another language."""
    @classmethod
    def setUpClass(cls):
        import concept_check
        from semantic import Finder
        cls.rows = [r for f in ("pinterest-shortlist.jsonl", "research-shortlist.jsonl") for r in map(json.loads, filter(str.strip, (SKILL / "knowledge-base" / f).read_text(encoding="utf-8").splitlines()))]
        cls.finder, cls.check = Finder(cls.rows), concept_check
        cls.found = [(r, [x for _, x in cls.finder.best(f"{r['idea']} {r['said']}", 8)]) for r in RETOLD["ideas"]]

    def test_the_line_said_differently_brings_the_ad_back(self):
        hit = [r["ref"] in [x["url"] for x in best] for r, best in self.found]
        self.assertGreaterEqual(sum(hit) / len(hit), .85)  # 3% before version 1.5; measured 93%
        foreign = [h for h, (r, _) in zip(hit, self.found) if r["lang"] != "en"]
        self.assertGreaterEqual(sum(foreign) / len(foreign), .8)

    def test_every_note_has_its_search_words(self):
        self.assertGreater(sum(len(r.get("also", "").split()) >= 6 for r in self.rows) / len(self.rows), .99)

    def test_search_by_meaning_takes_a_whole_idea(self):
        said = RETOLD["ideas"][1]
        out = run("pin_search.py", "--like", said["said"], "--limit", 8).stdout
        self.assertIn(re.search(r"\d{9,}", said["ref"])[0], out)

    def test_ideas_without_the_line_wait(self):
        f = T / "lk-untold" / "concepts" / "concepts.md"
        f.parent.mkdir(parents=True)
        f.write_text("First thought: a loaf in morning light\n\n- A grey umbrella stand bolted to a dry desert petrol station. Odd: it is bolted. Approach: conceptual\n"
                     "- Opening hours as a till roll that stops at noon. Odd: none, type only. Approach: typography-led\n", encoding="utf-8")
        out = run("check.py", "concepts", T / "lk-untold", "--category", "bakery").stdout
        self.assertIn('1, 2: no "Said differently:" line', out)
        self.assertNotIn("BUILD in", out)


class Guides(unittest.TestCase):
    def test_a_question_gets_the_passage_not_the_library(self):
        for q, want in (("which part of a story must stay empty", "35%"), ("brutalist poster for a techno night", "neo-brutalist"), ("what must an insurance ad show in India", "IRDAI|registered name"),
                        ("contact shadow under a pasted product", "shadow"), ("how do I recompose a feed post into a story", "9:16|1080x1920|Stor")):
            out = run("guide.py", q).stdout
            self.assertRegex(out, want, q)
            self.assertLess(len(out.split()), 600, q)

    def test_the_guides_stay_short(self):
        """More text is not a better designer: 1.5 replaced guides instead of adding to them."""
        files = [*(SKILL / "references").glob("*.md"), *(SKILL / "templates").glob("*.md"), SKILL / "SKILL.md"]
        self.assertLessEqual(sum(len(f.read_text(encoding="utf-8").split()) for f in files), 27240)

    def test_the_picture_recipe_that_lost_stays_out(self):
        """Run 7 of the benchmark: one smooth wall, one light, three quiet colours came behind prompts written without any guide."""
        for f in [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md"), *(SKILL / "templates").glob("*.md"), *(SKILL / "scripts").glob("*.py")]:
            self.assertNotRegex(f.read_text(encoding="utf-8"), r"(?i)one smooth wall|three quiet colou?rs only|plain wall in (one|a) chosen", f.name)
        for f in ("references/photo-direction.md", "scripts/pick_picture.py"):  # nor any other fixed look: the brief decides
            self.assertNotRegex((SKILL / f).read_text(encoding="utf-8"), r"(?i)\b(always|never|must) (be )?(one light|a single (light|source)|centred|minimal|symmetr)", f)
        self.assertIn("references/photo-direction.md", (SKILL / "templates/picture-and-build.md").read_text(encoding="utf-8"))
        self.assertIn("large source behind", run("guide.py", "which light makes oil and glass glow").stdout)


class Memory(unittest.TestCase):
    def test_a_general_rule_needs_several_clients_and_a_test(self):
        """One client's taste on one day must not become the law for everybody."""
        bm = lambda *a: run("brand_memory.py", *a)  # noqa: E731
        bm("init", "Lk Alpha", "--position", "plants that survive you", "--free", "ground colour, crop")
        self.assertIn("Stands for: plants that survive you", bm("brief", "Lk Alpha").stdout)
        self.assertIn("May change: ground colour, crop", bm("brief", "Lk Alpha").stdout)
        bm("init", "Lk Beta")
        bm("feedback", "Lk Alpha", "Logo too small, nobody knows who it is from", "--verdict", "reject", "--campaign", "a", "--tags", "lk-sender")
        self.assertIn("They said this before", bm("feedback", "Lk Alpha", "make the brand name bigger", "--verdict", "reject", "--campaign", "b", "--tags", "lk-sender").stdout)
        rule = "Lk: set the sender at 36 px or more"
        r = bm("promote", rule, "--because", "lk-sender", "--tested", "blind pairs")
        self.assertIn("2 jobs of 1 clients", r.stdout + r.stderr)
        bm("feedback", "Lk Beta", "the clinic's name is too small", "--verdict", "reject", "--campaign", "c", "--tags", "lk-sender")
        self.assertIn("3 jobs, 2 clients", bm("lessons").stdout)
        r = bm("promote", rule, "--because", "lk-sender")
        self.assertIn("test it first", r.stdout + r.stderr)
        self.assertEqual(bm("promote", rule, "--because", "lk-sender", "--tested", "blind pairs on 6 briefs: 5 of 6").returncode, 0)
        kept = (T / "home" / "lessons.json").read_text(encoding="utf-8")
        self.assertNotRegex(kept, "Alpha|Beta|clinic")  # the next client may read it
        self.assertIn(rule, run("check.py", "start", T / "lk-start", "--category", "bakery", "--depth", "fast").stdout)
        bm("promote", rule, "--retire", "a new test said otherwise")
        self.assertNotIn(rule, run("check.py", "start", T / "lk-start", "--category", "bakery", "--depth", "fast").stdout)
        trade = "Lk: name the baker"
        self.assertEqual(bm("promote", trade, "--because", "lk-sender", "--tested", "blind pairs", "--trade", "bakery").returncode, 0)
        for category, there in (("bakery", True), ("motorcycles", False)):  # one trade's habit is not everybody's
            self.assertEqual(trade in run("check.py", "start", T / "lk-start", "--category", category, "--depth", "fast").stdout, there)
        bm("promote", trade, "--retire", "test over")

    def test_a_bad_week_is_not_a_worn_ad(self):
        run("brand_memory.py", "init", "Lk Weeks")
        for weeks, says in (("412/19800 371/20100 254/19500 198/20400", "wearing out, 53% down"), ("412/19800 431/20100 404/19500", "no trend"), ("4/900 3/900 2/900", "too few responses")):
            self.assertIn(says, run("brand_memory.py", "trend", "Lk Weeks", "--what", "feed", "--weeks", weeks).stdout)
        self.assertNotEqual(run("brand_memory.py", "trend", "Lk Weeks", "--what", "feed", "--weeks", "4/900 3/900").returncode, 0)


class Figma(unittest.TestCase):
    PAGE = ("<!doctype html><meta charset=utf-8><style>body{margin:0;background:#f3ead8;color:#23160f;font-family:Georgia}.canvas{position:relative;width:var(--w);height:var(--h)}"
            ".canvas>*{position:absolute;margin:0}</style><div class=canvas data-canvas><h1 data-role=headline style='left:80px;top:80px;font-size:150px;line-height:160px'>Bread<br>at six</h1>"
            "<svg viewBox='0 0 100 100' style='left:80px;top:500px;width:300px;height:300px'><circle cx=50 cy=50 r=40 style='fill:#b9401c'/></svg>"
            "<div class=note style='left:600px;top:560px;width:300px;height:200px;background:#fff;border-bottom:4px solid #b9401c;transform:rotate(-6deg);box-shadow:0 6px 20px rgba(0,0,0,.3)'></div>"
            "<div class=glow style='left:0;top:900px;width:1080px;height:80px;background:linear-gradient(#fff,#000)'></div>"
            "<div data-group=sign-off style='left:80px;bottom:80px'><p data-role=logo style='margin:0;font-size:44px;line-height:56px'>Crumb</p><p style='margin:0;font-size:34px;line-height:44px'>14 Mill Lane</p></div></div>")

    def test_an_html_ad_becomes_one_script_for_every_format(self):
        job = T / "lk-figma"
        (job / "designs").mkdir(parents=True)
        (job / "designs" / "loaf.html").write_text(self.PAGE, encoding="utf-8")
        run("render.py", job / "designs" / "loaf.html", "--format", "1080x1350", "--format", "1080x1920", "--outdir", job / "exports")
        out = job / "designs" / "loaf.figma.js"
        r = run("layer_spec.py", *sorted((job / "exports").glob("*.layout.json")), "--script", "figma", "--campaign", "Loaf", "--out", out)
        self.assertRegex(r.stdout, r"can't be taken over.*glow: gradient", r.stdout + r.stderr)  # said, not dropped
        code = out.read_text(encoding="utf-8")
        self.assertLess(len(code), 50_000)
        spec = json.loads(re.match(r"const SPEC = (.*?);\n", code, re.S)[1])
        self.assertEqual([s["format"] for s in spec], ["1080x1350", "1080x1920"])
        layers = {x["name"]: x for x in spec[0]["layers"]}
        self.assertEqual(layers["headline / Bread at six"]["text"], "Bread\nat six")
        self.assertEqual((layers["shape / note"]["w"], layers["shape / note"]["turn"][0][0]), (300, -.10472))  # measured upright, turned again in Figma
        self.assertIn('fill="rgb(185, 64, 28)"', layers["drawing / svg"]["svg"])  # the page's CSS travels along
        if not shutil.which("node"):
            self.skipTest("no node here to run the script")
        r = subprocess.run(["node", str(ROOT / "tests" / "figma_stand_in.js"), str(out)], capture_output=True, text=True, encoding="utf-8")
        d = json.loads(r.stdout or "{}")
        self.assertTrue(d, r.stderr)
        self.assertEqual((d["again"], d["replaced"]), (False, True))
        self.assertEqual(len({str(c) for c in d["counts"]}), 1)  # neither a second run nor a rebuild leaves doubles
        self.assertEqual([x for x in d["first"]["differences"] if x["what"] != "box"], [])
        self.assertEqual(d["variables"][:2], ["field", "ink"])
        self.assertEqual([x["wanted"] for x in d["first"]["replacedFonts"]][:1], ["Georgia 400"])  # a missing font is reported
        self.assertTrue(any("gradient" in x["why"] for x in d["first"]["skipped"]))


if __name__ == "__main__":
    unittest.main()


class Comparison(unittest.TestCase):
    """benchmark/compare.py: several makers, a new order on every sheet, people and AI judges kept apart."""

    def test_the_right_maker_wins_whatever_the_order_and_people_are_counted_apart(self):
        tool, run = ROOT / "benchmark" / "compare.py", T / "comparison"
        go = lambda *a: subprocess.run([sys.executable, str(tool), *map(str, a)], capture_output=True, text=True, encoding="utf-8")
        for b in ("001", "002"):
            (run / b).mkdir(parents=True)
            for m, c in (("new", "#0a0"), ("old", "#a00"), ("none", "#00a")):
                Image.new("RGB", (108, 135), c).save(run / b / f"{m}.png")
            (run / b / "new.json").write_text('{"tokens": 1000, "calls": 10, "seconds": 60}', encoding="utf-8")
        self.assertIn("2 briefs, 3 sheets", go("make", run, "--sheets", 3).stdout)
        key = json.loads((run / "key.json").read_text(encoding="utf-8"))
        self.assertEqual(len({tuple(o) for o in key["001"].values()}), 3)
        for b in key:
            (run / b / "votes").mkdir()
            for s, order in key[b].items():  # AI judges put new first; the one person puts it last
                ai, person = ["new", "old", "none"], ["none", "old", "new"]
                for kind, taste in (("ai", ai), ("person", person)):
                    v = {"judge": f"{kind}{s}", "kind": kind, "sheet": int(s), "order": [order.index(m) + 1 for m in taste]}
                    (run / b / "votes" / f"{kind}{s}.json").write_text(json.dumps(v), encoding="utf-8")
        (run / "001" / "votes" / "half.json").write_text('{"judge": "x", "kind": "ai", "sheet": 1, "order": [1, 2]}', encoding="utf-8")
        out = go("score", run).stdout
        ai, person = out.split("People:")
        self.assertIn("| new | 1.00 | 6 | 0 |", ai)
        self.assertIn("| new | 3.00 | 0 | 6 |", person)
        self.assertIn("new 2 : 0 old", ai)
        self.assertIn("left out, not a full ranking", out)
        self.assertIn("| new | 2 | 1,000 | 10 | 1.0 |", out)

    def test_five_makers_stand_in_two_rows_and_each_is_whole(self):
        run, colours = T / "comparison5", {"a": (250, 0, 0), "b": (0, 250, 0), "c": (0, 0, 250), "d": (250, 250, 0), "e": (0, 250, 250)}
        (run / "001").mkdir(parents=True)
        for m, c in colours.items():
            Image.new("RGB", (800, 1000), c).save(run / "001" / f"{m}.png")
        subprocess.run([sys.executable, str(ROOT / "benchmark" / "compare.py"), "make", str(run), "--sheets", "1"], check=True, capture_output=True)
        order = json.loads((run / "key.json").read_text(encoding="utf-8"))["001"]["1"]
        sheet = Image.open(run / "001" / "sheet-1.jpg").convert("RGB")
        self.assertEqual(sheet.size, (3 * 840 + 40, 2 * 1110))
        for i, m in enumerate(order):
            x, y = 40 + i % 3 * 840, 80 + i // 3 * 1110
            for spot in ((x + 5, y + 5), (x + 794, y + 994)):
                self.assertLess(max(abs(a - b) for a, b in zip(sheet.getpixel(spot), colours[m])), 12)


class LostLetter(unittest.TestCase):
    def test_one_letter_on_the_light_is_named_however_long_the_line_is(self):
        """The last letter of "stitched to your window" ran into the strip of light: 1.6% of the ink, so the check said nothing."""
        line = "Blackout curtains, stitched to your window"
        for name, light, lost in (("slit", "left:758px;width:60px", True), ("clear", "left:900px;width:60px", False)):
            job = T / f"lost-{name}"
            job.mkdir(parents=True)
            (job / "a-1080x1350.html").write_text(f"""<!doctype html><meta charset="utf-8"><body style="margin:0;width:1080px;height:1350px;background:#15110f">
<div style="position:absolute;top:0;height:1350px;background:#fff6e4;{light}"></div>
<p id="p" data-role="body" style="position:absolute;left:220px;top:1200px;margin:0;white-space:nowrap;font:34px Arial;color:#f6e8cf">{line}</p>
<script>const p=document.getElementById('p');p.style.letterSpacing=(560-p.getBoundingClientRect().width)/{len(line)}+'px'</script></body>""", encoding="utf-8")
            run("render.py", job / "a-1080x1350.html", "--format", "1080x1350", "--outdir", job)
            said = run("design_validation.py", job / "a-1080x1350.png", "--format", "1080x1350").stdout
            self.assertEqual("can't be read: the ground there" in said, lost, said)
