"""Ads built in Photoshop: the reader that turns its exports into what the checks need, and the rules ExtendScript sets.
Photoshop itself isn't needed: the exports are drawn here, with answers known beforehand."""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tests.test_skill import SCRIPTS, T, run

FIELD, INK = (255, 194, 14), (11, 61, 38)  # 7.59:1


def psd(job, name, size, texts, field=FIELD, covered=(), scale=1, **info):
    """A PSD's worth of files. texts: (layer name, words, x, y, w, h, colour, mark); the letters are upright bars."""
    d, out = T / job / "designs", T / job / "exports" / "photoshop"
    d.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.psd").write_bytes(b"8BPS" + b"0" * 500)
    W, H = (v * scale for v in size)
    real, bare, mask = Image.new("RGB", (W, H), field), Image.new("RGB", (W, H), field), Image.new("RGB", (W, H))
    # the picture behind the text; the validator calls one flat colour blank
    for im in (real, bare):
        ImageDraw.Draw(im).rectangle([0, H * .75, W, H * .8], fill=(20, 60, 120))
    layers = [{"name": "background | field", "groups": [], "opacity": 1, "box": [0, 0, W, H], "kind": "shape"}]
    for n, (layer, words, x, y, w, h, colour, mark) in enumerate(texts):
        x, y, w, h = (v * scale for v in (x, y, w, h))
        bar = max(4, h // 5)
        for bx in range(x, x + w - bar + 1, bar * 2):
            box = [bx, y, bx + bar - 1, y + h - 1]
            if layer not in covered:
                ImageDraw.Draw(real).rectangle(box, fill=colour)
            ImageDraw.Draw(mask).rectangle(box, fill=(mark, 255, 255))
        run_ = {"from": 0, "to": len(words), "size": h * 1.4, "family": "Anton", "style": "Regular", "found": True, "tracking": 0, "leading": None, "caps": False, "color": list(colour)}
        layers.append({"name": layer, "groups": [], "opacity": 1, "box": [x, y, w, h], "kind": "text", "id": n, "text": words, "runs": [run_], "align": "left", "mark": mark})
    for im, end in ((real, ""), (bare, "-bare"), (mask, "-text")):
        im.save(out / f"{name}{end}.png")
    (out / f"{name}.json").write_text(json.dumps({"psd": name, "bytes": 504, "w": W, "h": H, "layers": layers, "problems": [], **info}), encoding="utf-8")
    return T / job, d / f"{name}.psd"


HEAD = ("headline | sold out", "Sold out by noon", 80, 120, 800, 170, INK, 255)
LOGO = ("logo | crumb", "Crumb", 80, 900, 200, 60, INK, 255)


class Photoshop(unittest.TestCase):
    def layout(self, job, stem):
        return json.loads((job / "exports" / f"{stem}.layout.json").read_text(encoding="utf-8"))

    def test_a_psd_is_checked_without_html(self):
        job, f = psd("ps1", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        L = self.layout(job, "tin-1080x1350")
        head = next(e for e in L["elements"] if e["kind"] == "text")
        self.assertAlmostEqual(head["measured"]["contrast"], 7.59, delta=.05)  # the colours' own ratio
        self.assertEqual((head["role"], head["measured"]["ink"]["y"], head["measured"]["hidden_letters"]), ("headline", 120, 0))
        self.assertIn("logo", {e["role"] for e in L["elements"] if e["kind"] == "role"})
        self.assertIn("reused", run("check.py", "design", job, f).stdout)

    def test_flaws_in_a_psd_are_found(self):
        pale = ("body | small", "Baked once", 80, 400, 500, 60, (240, 214, 120), 255)
        near = ("body | near", "at five", 80, 460, 500, 60, INK, 215)
        job, f = psd("ps2", "bad-1080x1350", (1080, 1350), [HEAD, pale, near, LOGO], covered=("logo | crumb",))
        out = run("check.py", "design", job, f).stdout
        for flaw in ('contrast: "Baked once"', '"Baked once" and "at five" touch', 'letters in "Crumb" can\'t be seen'):
            self.assertIn(flaw, out)

    def test_outlined_letters_are_read_by_their_line(self):
        """Letters drawn as a line round nothing were reported as hidden: inside them the ground shows, as it should."""
        ours = ("headline | ours [outline]", "Ours works", 80, 120, 800, 170, INK, 255)
        for drawn, words in ((True, None), (False, "can't be seen")):
            job, f = psd(f"ps-line-{drawn}", "line-1080x1350", (1080, 1350), [ours, LOGO], covered=(ours[0],))
            if drawn:
                p = job / "exports" / "photoshop" / "line-1080x1350.png"
                im = Image.open(p).convert("RGB")
                for x in range(80, 847, 68):
                    ImageDraw.Draw(im).rectangle([x, 120, x + 33, 289], outline=INK, width=4)
                im.save(p)
            out = run("check.py", "design", job, f).stdout
            (self.assertIn if words else self.assertNotIn)("can't be seen", out)
            self.assertEqual("PASS" in out, drawn, out)

    def test_an_export_of_noise_is_not_blamed_on_the_design(self):
        """With the memory full Photoshop wrote coloured noise instead of the letters, and the check found six faults in a good ad."""
        job, f = psd("ps-noise", "late-1080x1350", (1080, 1350), [HEAD, LOGO])
        letters = job / "exports" / "photoshop" / "late-1080x1350-text.png"
        healthy = letters.read_bytes()
        Image.effect_noise((1080, 1350), 90).convert("RGB").save(letters)
        r = run("check.py", "design", job, f)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("short of memory", r.stdout + r.stderr)
        self.assertNotIn("contrast", r.stdout + r.stderr)
        # one drawn in this very run is exported again without a word from anybody
        import argparse
        from unittest import mock
        sys.path.insert(0, str(SCRIPTS))
        import check
        import photoshop_layout
        script = f.with_suffix(".jsx")
        script.write_text("//", encoding="utf-8")
        again = []

        info = letters.with_name("late-1080x1350.json")

        def drawn(js):
            f.write_bytes(f.read_bytes())
            info.write_bytes(info.read_bytes())  # Photoshop saves, then exports
            return "drawn"

        def export(p):
            again.append(p.name)
            letters.write_bytes(healthy)
            info.write_bytes(info.read_bytes())
            return "exported again"
        with mock.patch.dict(os.environ, {"SMAD_PHOTOSHOP": "on"}), mock.patch.object(photoshop_layout, "build", drawn), mock.patch.object(photoshop_layout, "export_again", export), mock.patch("builtins.print"), self.assertRaises(SystemExit) as end:
            check.cmd_design(argparse.Namespace(job=str(job), designs=[str(script)], outdir=None, format=None, force=False))
        self.assertEqual(end.exception.code, 0)
        self.assertEqual(again, [f.name])
        self.assertTrue(self.layout(job, "late-1080x1350")["elements"])

    def test_a_script_changed_and_not_drawn_is_named(self):
        """With one file named, the others passed as "unchanged" although their scripts had been rewritten."""
        job, a = psd("ps-late", "one-1080x1350", (1080, 1350), [HEAD, LOGO])
        _, b = psd("ps-late", "two-1080x1350", (1080, 1350), [HEAD, LOGO])
        b.with_suffix(".jsx").write_text("//", encoding="utf-8")
        os.utime(b, (1, 1))
        self.assertIn("not drawn again: two-1080x1350.", run("check.py", "design", job, a).stdout)
        os.utime(b)
        self.assertNotIn("not drawn", run("check.py", "design", job, a).stdout)

    def test_one_wide_psd_becomes_slides(self):
        on2 = ("logo | crumb", "Crumb", 1160, 900, 200, 60, INK, 255)
        job, f = psd("ps3", "roll-1080x1350x2", (2160, 1350), [HEAD, ("headline | two", "Come early", 1160, 120, 800, 170, INK, 255), on2])
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        one, two = self.layout(job, "roll-1-1080x1350"), self.layout(job, "roll-2-1080x1350")
        self.assertEqual([[e["text"] for e in L["elements"] if e["kind"] == "text"] for L in (one, two)], [["Sold out by noon"], ["Come early", "Crumb"]])
        self.assertEqual(two["elements"][0]["box"]["x"], 80)
        self.assertNotIn("logo:", r.stdout)  # the set carries it once
        self.assertTrue((job / "exports" / "roll-strip.png").is_file())

    def test_a_group_across_slides_counts_where_its_parts_are(self):
        marks = [("mark a", "udo", 1000, 600, 60, 30, INK, 255), ("mark b", "udo", 1180, 600, 60, 30, INK, 255), HEAD]
        job, f = psd("ps3g", "jam-1080x1350x3", (3240, 1350), marks)
        info = job / "exports" / "photoshop" / "jam-1080x1350x3.json"
        d = json.loads(info.read_text(encoding="utf-8"))
        d["layers"][1]["groups"] = d["layers"][2]["groups"] = ["logo | on the helmets"]
        d["layers"].append({"name": "logo | on the helmets", "groups": [], "opacity": 1, "box": [1000, 600, 240, 30], "kind": "group"})
        info.write_text(json.dumps(d), encoding="utf-8")
        said = run("check.py", "design", job, f).stdout
        logos = [[e["box"] for e in self.layout(job, f"jam-{n}-1080x1350")["elements"] if e["role"] == "logo" and e["kind"] == "role"] for n in (1, 2, 3)]
        self.assertEqual([[b["x"], b["w"]] for b in logos[0] + logos[1]], [[1000, 60], [100, 60]])
        self.assertEqual(logos[2], [])  # it used to be one box right across every slide
        self.assertEqual(said.count("WARN profile grid"), 1, said)  # the logo once, not its words and its group
        self.assertNotIn("profile grid", said.split("#2/3")[1])  # the grid shows the first slide only

    def test_double_size_and_nameless_documents(self):
        job, f = psd("ps4", "tin-1080x1350", (1080, 1350), [HEAD, LOGO], scale=2)
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.layout(job, "tin-1080x1350")["elements"][0]["box"]["x"], 80)
        job, f = psd("ps5", "poster", (1200, 1500), [HEAD, LOGO])
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("poster.psd@1200x1500", r.stdout)

    def test_an_old_export_is_refused_with_the_line_to_run(self):
        job, f = psd("ps6", "tin-1080x1350", (1080, 1350), [HEAD, LOGO], bytes=9)
        r = run("check.py", "design", job, f)
        self.assertEqual(r.returncode, 2)
        self.assertIn("smad.again()", r.stderr)
        (job / "exports" / "photoshop" / "tin-1080x1350.json").unlink()
        self.assertIn("no export", run("check.py", "design", job, f).stderr)

    def test_a_damaged_export_says_what_to_run(self):
        """A stopped script or a full disk leaves half an export behind."""
        sys.path.insert(0, str(SCRIPTS))
        import photoshop_layout as P

        def edit(info, **k):
            d = json.loads(info.read_text(encoding="utf-8"))
            for l in d["layers"]:
                l.update({x: v for x, v in k.items() if l["kind"] == "text"})
            info.write_text(json.dumps(d), encoding="utf-8")
        cases = {"list": lambda i: i.write_text("[]"), "empty": lambda i: i.write_text(""), "bare": lambda i: i.with_name("tin-1080x1350-bare.png").unlink(),
                 "png": lambda i: i.with_name("tin-1080x1350.png").write_bytes(b"half"), "runs": lambda i: edit(i, runs=[]), "box": lambda i: edit(i, box=None)}
        for n, (what, harm) in enumerate(cases.items()):
            with self.subTest(what):
                job, f = psd(f"dmg{n}", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
                harm(job / "exports" / "photoshop" / "tin-1080x1350.json")
                with self.assertRaisesRegex(ValueError, r"damaged.*smad\.again"):
                    P.load(f)

    def test_text_beside_the_picture_is_an_error(self):
        lost = ("body | hours", "Come at five", 80, 400, 500, 60, INK, 255)
        job, f = psd("ps8", "tin-1080x1350x2", (2160, 1350), [HEAD, LOGO, lost, ("headline | two", "Come early", 1160, 120, 800, 170, INK, 255)])
        info = job / "exports" / "photoshop" / "tin-1080x1350x2.json"
        d = json.loads(info.read_text(encoding="utf-8"))
        next(l for l in d["layers"] if l["name"] == lost[0])["box"] = [2400, 400, 500, 60]
        info.write_text(json.dumps(d), encoding="utf-8")
        out = run("check.py", "design", job, f)
        self.assertEqual((out.returncode, out.stdout.count('"Come at five" can\'t be seen')), (1, 1), out.stdout + out.stderr)

    @unittest.skipUnless(shutil.which("node"), "runs the kit's own code in Node")
    def test_fitting_words_to_a_width_keeps_the_line_spacing(self):
        """fit: 439 with leading: 52 gave a leading of 20: the whole layer was scaled, and three lines stood on top of each other."""
        js = "const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0};\n" + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + """
          const own = {size: 50, leading: 40, color: "#f00"}, o = {font: "Gill", fit: 439, leading: 52};
          console.log(JSON.stringify([smad.tested.fitted(["Kites\\n", ["get tape", own], ["!", {color: "#0f0"}]], o, 100, .5), own.size, o.fit]));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(got.stdout or got.stderr), [[["Kites\n", ["get tape", {"size": 25, "leading": 40, "color": "#f00"}], ["!", {"color": "#0f0"}]],
                                                                 {"font": "Gill", "fit": None, "leading": 52, "size": 50}], 50, 439])

    def test_a_design_finds_the_kit_after_the_skill_has_moved(self):
        """It stopped with "File or folder does not exist": every older design after an update."""
        from unittest import mock
        sys.path.insert(0, str(SCRIPTS))
        import photoshop_layout
        d = T / "moved" / "designs"
        d.mkdir(parents=True)
        gone, here = "F:/skills/1.4.0/scripts/photoshop_kit.jsx", (SCRIPTS / "photoshop_kit.jsx").as_posix()
        line = '\ufeff$.evalFile(File("{}"));\r\ntext("body", "\u20b9150", 1, 2);'
        for name, kit in (("old.jsx", gone), ("new.jsx", here)):
            (d / name).write_bytes(line.format(kit).encode("utf-8"))
            os.utime(d / name, (1000, 1000))
        with mock.patch.object(photoshop_layout, "in_photoshop", lambda js: "built"):
            photoshop_layout.build(d / "old.jsx")
        for name in ("old.jsx", "new.jsx"):
            self.assertEqual(((d / name).read_bytes(), (d / name).stat().st_mtime), (line.format(here).encode("utf-8"), 1000))

    def test_lines_printed_over_each_other_are_an_error(self):
        """The damaged ad had passed."""
        for n, (words, leading, high, wrong) in enumerate((("Kites get tape\nGood clothes get Rafu\nfrom 150", 20, 80, True), ("Kites get tape\nGood clothes get Rafu", 34, 74, False), ("One line only", 12, 34, False))):
            job, f = psd(f"ps-lines{n}", "kite-1080x1350", (1080, 1350), [HEAD, ("body | tape", words, 80, 500, 600, high, INK, 200), LOGO])
            info = job / "exports" / "photoshop" / "kite-1080x1350.json"
            d = json.loads(info.read_text(encoding="utf-8"))
            next(l for l in d["layers"] if l["name"] == "body | tape")["runs"][0].update(size=38, leading=leading)
            info.write_text(json.dumps(d), encoding="utf-8")
            self.assertEqual("printed over each other" in run("check.py", "design", job, f).stdout, wrong, words)
        d["layers"][[l["name"] for l in d["layers"]].index("body | tape")].update(text="23:00\nClock in", runs=[{**d["layers"][1]["runs"][0], "from": 0, "to": 6, "size": 62, "leading": 38}, {**d["layers"][1]["runs"][0], "from": 6, "to": 14, "size": 30, "leading": 38}])
        info.write_text(json.dumps(d), encoding="utf-8")
        self.assertNotIn("printed over each other", run("check.py", "design", job, f, "--force").stdout)  # a big hour over a small line

    @unittest.skipUnless(shutil.which("node"), "runs the kit's own code in Node")
    def test_letters_borrowed_from_another_face_are_named(self):
        """Photoshop draws a sign the face doesn't have in Myriad Pro Regular, and says nothing."""
        js = "const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0};\n" + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + """
          const r = (from, to, ps, family, style = "Regular") => ({from, to, ps, family, style}), gill = {ps: "Gill-Bold", family: "Gill"}, plain = r(0, 1, "MyriadPro-Regular", "Myriad Pro");
          const asked = (text, runs, faces) => { const l = []; smad.tested.lacking(runs, text, faces, l); return l.map(x => x.what); };
          const found = (text, runs) => { const l = []; smad.tested.mixed(runs, text, l); return l.map(x => x.what); };
          console.log(JSON.stringify([
            asked("\u20b9490 \u2192", [plain, r(1, 5, "Gill-Bold", "Gill"), r(5, 6, "MyriadPro-Regular", "Myriad Pro")], [{from: 0, to: 6, ...gill}]),
            asked("From \u20b99", [r(0, 5, "Mona-Bold", "Mona"), r(5, 6, "MyriadPro-Regular", "Myriad Pro"), r(6, 7, "Gill-Bold", "Gill")], [{from: 0, to: 5, ps: "Mona-Bold", family: "Mona"}, {from: 5, to: 7, ...gill}]),
            asked("a b", [r(0, 1, "Gill-Bold", "Gill"), r(1, 2, "MyriadPro-Regular", "Myriad Pro"), r(2, 3, "Gill-Bold", "Gill")], [{from: 0, to: 3, ...gill}]),
            asked("Hi", [r(0, 2, "Meiryo", "Meiryo")], [{from: 0, to: 2, ps: "Meiryo", family: "\u30e1\u30a4\u30ea\u30aa"}]),
            found("\u20b9490", [plain, r(1, 4, "Gill-Bold", "Gill")]),
            found("Only", [r(0, 4, "MyriadPro-Regular", "Myriad Pro")]),
          ]));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(got.stdout or got.stderr), [
            ["Gill has no ₹, →: drawn in Myriad Pro instead"], ["Gill has no ₹: drawn in Myriad Pro instead"], [], [], ["₹ is drawn in Myriad Pro, the line around it in Gill"], []])
        job, f = psd("ps8", "price-1080x1350", (1080, 1350), [HEAD, LOGO], problems=[{"kind": "font", "what": w} for w in ("Gill has no ₹: drawn in Myriad Pro instead", "₹ is drawn in Myriad Pro, the line around it in Gill")])
        out = run("check.py", "design", job, f).stdout
        self.assertIn("WARN font: Gill has no ₹: drawn", out)
        self.assertIn("WARN font: ₹ is drawn in", out)

    @unittest.skipUnless(shutil.which("node"), "runs the kit's own code in Node")
    def test_a_rupee_sign_far_down_a_script_stays_one(self):
        """Photoshop guesses a script's alphabet from its first 2048 bytes; measured on 22 December 2026 in version 28.0.1."""
        d, long = T / "letters", "/* " + "what the posts share. " * 110 + "*/"
        d.mkdir(parents=True)
        for name, words in (("tin-1080x1350.jsx", 'evalFile("shared.jsx", "early.jsx", "german.jsx")'), ("shared.jsx", long + ' "From \u20b9150";\r\n'),
                            ("early.jsx", '"\u20b9150"; ' + long + ' "\u20b9200";'), ("other.jsx", long + ' "From \u20b9150";')):
            (d / name).write_bytes(words.encode("utf-8"))
        (d / "german.jsx").write_bytes((long + ' "K\u00e4se";').encode("cp1252"))
        was = {f.name: f.read_bytes() for f in d.iterdir()}
        js = "const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0}, fs = require('fs'), path = require('path');\n" + """
          class File {  // as Photoshop's: it leaves a mark at the head out of what it reads
            constructor(p) { this.fsName = p; this.name = encodeURI(path.basename(p)); }
            get parent() { return {getFiles: () => fs.readdirSync(path.dirname(this.fsName)).map(n => new File(path.join(path.dirname(this.fsName), n)))}; }
            get length() { return fs.statSync(this.fsName).size; }
            open(how) { this.how = how; return true; } close() {}
            read() { const b = fs.readFileSync(this.fsName); return (b[0] === 0xEF ? b.subarray(3) : b).toString("latin1"); }
            write(s) { fs.writeFileSync(this.fsName, Buffer.from(s, "latin1")); }
          }
        """ + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + f"""
          const script = new File({json.dumps((d / "tin-1080x1350.jsx").as_posix())});
          console.log(JSON.stringify([smad.tested.marked(script), smad.tested.marked(script)]));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(got.stdout or got.stderr), [1, 0])  # marked once, then left alone: a second time would go on for ever
        now = {f.name: f.read_bytes() for f in d.iterdir()}
        self.assertEqual(now.pop("shared.jsx"), b"\xef\xbb\xbf" + was.pop("shared.jsx"))
        self.assertEqual(now, was)  # read right already, in another alphabet, or not used by this ad

    @unittest.skipUnless(shutil.which("node"), "runs the kit's own code in Node")
    def test_words_land_on_the_four_corners_of_a_surface(self):
        """Photoshop's warp is imitated: each line of the frame grows or shrinks evenly about the middle, as measured in Photoshop 2027."""
        js = """
          const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0}, px = v => ({as: () => v});
          class Bag { constructor() { this.v = {}; } } const keep = function (k, ...a) { this.v[k] = a[a.length - 1]; };
          for (const n of ["Boolean", "Integer", "Double", "UnitDouble", "String", "Enumerated", "Object", "List", "Reference", "Class", "Path"]) Bag.prototype["put" + n] = keep;
          const ActionDescriptor = Bag, ActionReference = Bag, ActionList = Bag;
          let warp, moved;
          const executeAction = (what, d) => { if (what === "setd") warp = [d.v["T   "].v.warp.v.warpPerspective / 100, d.v["T   "].v.warp.v.warpPerspectiveOther / 100]; else moved = d.v; };
          const [x0, y0, x1, y1] = [275, 457, 1688, 599], xc = 981.5, yc = 551, high = 128.6, wide = 716;  // the ink and the frame it is warped in
          const at = ([x, y]) => [xc + (x - xc) * (1 + warp[1] * (y - yc) / high), yc + (y - yc) * (1 + warp[0] * (x - xc) / wide)];
          const ink = () => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(at);
          const square = {boundsNoEffects: [100, 100, 260, 300].map(px)};  // one letter: the frame hardly changes it
          const layer = {get boundsNoEffects() { const p = ink(), X = p.map(q => q[0]), Y = p.map(q => q[1]); return [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)].map(px); }};
          """ + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + """
          const off = quad => {
            warp = [0, 0]; smad.tested.lay(layer, quad);
            const {Wdth: w, Hght: h, Angl: a, Pstn: c, Ofst: o, Skew: s} = moved, r = a * Math.PI / 180, lean = Math.tan(s.v.Hrzn * Math.PI / 180);
            return Math.max(...ink().map(([x, y], i) => {
              const X = (x - c.v.Hrzn) * w / 100, Y = (y - c.v.Vrtc) * h / 100, K = X + lean * Y;
              return Math.hypot(c.v.Hrzn + o.v.Hrzn + K * Math.cos(r) - Y * Math.sin(r) - quad[i][0], c.v.Vrtc + o.v.Vrtc + K * Math.sin(r) + Y * Math.cos(r) - quad[i][1]);
            }));
          };
          const finite = q => { moved = null; smad.tested.lay(square, q); return [moved.Wdth, moved.Hght, moved.Ofst.v.Hrzn, moved.Ofst.v.Vrtc].every(isFinite); };
          const one = finite([[400, 300], [500, 310], [500, 440], [400, 430]]) && finite([[400, 300], [500, 310], [500, 446], [400, 430]]) ? 0 : 99;
          console.log(JSON.stringify({one, road: off([[551, 884], [826, 889], [979, 1025], [537, 1022]]), far: off([[450, 500], [650, 500], [900, 900], [200, 900]]), right: off([[400, 300], [900, 200], [900, 700], [400, 560]]),
            left: off([[200, 180], [800, 300], [800, 560], [200, 640]]), turned: off([[300, 400], [700, 300], [730, 420], [330, 520]]), van: off([[250, 300], [850, 420], [820, 640], [240, 560]])}));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        off = json.loads(got.stdout or json.dumps({"error": got.stderr}))
        self.assertEqual({k: v for k, v in off.items() if not isinstance(v, (int, float)) or v > (10 if k == "van" else 3)}, {}, off)  # a van tilted both ways is only met roughly

    def test_stretched_and_blown_up_smart_objects_are_named(self):
        job, f = psd("ps9", "cup-1080x1350", (1080, 1350), [HEAD, LOGO], scale=2)
        info = job / "exports" / "photoshop" / "cup-1080x1350.json"
        d = json.loads(info.read_text(encoding="utf-8"))
        for name, scale in (("product | cup", [3.6, 3.6]), ("product | lid", [1.2, 1.0]), ("texture | paper [art]", [1.0, 2.0]), ("product | spoon", [2.1, 2.1]), ("photo | from Illustrator", None)):
            d["layers"].insert(1, {"name": name, "groups": [], "opacity": 1, "box": [200, 1000, 800, 600], "kind": "image", "scale": scale})
        info.write_text(json.dumps(d), encoding="utf-8")
        out = run("check.py", "design", job, f).stdout
        self.assertIn('WARN image: "product | cup" is enlarged to 180% of its own pixels', out)  # the file is drawn at double size
        self.assertIn('ERROR image: "product | lid" is stretched, 20% too wide', out)
        self.assertEqual((out.count("is stretched"), out.count("is enlarged")), (1, 1), out)

    def test_words_inside_smart_objects_are_read(self):
        """From outside they are a picture, so an invented offer in there used to pass."""
        job, f = psd("ps10", "tin-1080x1350", (1080, 1350), [HEAD, LOGO], scale=2)
        info = job / "exports" / "photoshop" / "tin-1080x1350.json"
        d = json.loads(info.read_text(encoding="utf-8"))
        for name, words in (("body | offer", "80.0\t50% off all bread today\n36.0\tends on on Friday\n"), ("product | tin [art]", "20.0\tNet 750 g\n"), ("photo | shelf", None), ("shadow | tin", "")):
            d["layers"].insert(1, {"name": name, "groups": [], "opacity": 1, "box": [200, 1000, 800, 600], "kind": "image", "scale": [1, 1], "contents": name, "words": words})
        info.write_text(json.dumps(d), encoding="utf-8")
        out = run("check.py", "design", job, f).stdout
        self.assertIn('WARN smart object: "50% off all bread today", "ends on on Friday" inside body | offer: read as copy, but contrast', out)
        self.assertIn('ERROR type size: "ends on on Friday" is 18px', out)
        self.assertIn('WARN typo: "ends on on Friday"', out)
        self.assertIn('WARN smart object: "photo | shelf" can\'t be opened', out)
        self.assertIn("CLAIM not in the brief: 50%", out)
        self.assertNotIn("750", out)
        js = "const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0};\n" + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + """
          const {lineOf, scaled} = smad.tested, two = lineOf("Sold\\rout  by 11", [{size: 40}, {size: 25.04}]) + lineOf("9 am", [{size: 10}]);
          console.log(JSON.stringify([two, scaled(two, [2, 2]), scaled(two, null)]));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(json.loads(got.stdout or got.stderr), ["25.0\tSold out by 11\n10.0\t9 am\n", "50.0\tSold out by 11\n20.0\t9 am\n", "25.0\tSold out by 11\n10.0\t9 am\n"])

    def test_the_gate_watches_psds(self):
        job, f = psd("ps7", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        self.assertIn("designs not checked", run("check.py", "gate", job).stdout)
        run("check.py", "design", job, f)
        psd("ps7", "other-1080x1350", (1080, 1350), [HEAD, LOGO])
        self.assertIn("never checked: other-1080x1350.psd", run("check.py", "gate", job).stdout)
        with Image.open(job / "exports" / "tin-1080x1350.png") as im:
            im.convert("RGB").resize((540, 675)).save(job / "exports" / "for-the-client.jpg", quality=70)
            other = im.convert("RGB")
        other.paste((255, 255, 255), (100, 160, 180, 240))
        other.save(job / "exports" / "final.png")
        self.assertIn("no checked design looks like exports/final.png:", run("check.py", "gate", job).stdout)  # and not the copy
        f.write_bytes(f.read_bytes() + b"1")
        self.assertIn("changed after its check", run("check.py", "gate", job).stdout)

    def test_the_kit_keeps_to_what_extendscript_reads_right(self):
        src = (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8")
        code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        code = re.sub(r'"(?:\\.|[^"\\\n])*"|/(?![/*\s])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/[gim]*(?=[.,;)\]])', '""', code)
        code = re.sub(r"//[^\n]*", "", code)
        self.assertIsNone(re.search(r"=>|`|\b(let|const|class)\s|\bJSON\.|\.(trim(?!\(TrimType)|forEach|map|filter|includes|padStart)\(|,\s*[\]}]", code))
        # it reads a || b && c and a ? b : c ? d : e the wrong way round, so each needs parentheses
        stack, bad, line = [set()], [], 1
        for tok in re.findall(r"\n|&&|\|\||[?;,(){}\[\]]", code):
            line += tok == "\n"
            if tok in "([{":
                stack.append(set())
            elif tok in ")]}":
                stack.pop()
                if tok == "}":
                    stack[-1].clear()
            elif tok in ";,":
                stack[-1].clear()
            elif tok != "\n":
                if (tok == "?" and "?" in stack[-1]) or (tok != "?" and stack[-1] & {"&&", "||"} - {tok}):
                    bad.append(line)
                stack[-1].add(tok)
        self.assertEqual(bad, [], "mixed || and &&, or ? inside ?, without parentheses near these lines (comments removed)")


class Pictures(unittest.TestCase):
    """check.py photo and the direct line to Photoshop, with Photoshop itself played by a function."""
    def test_a_letter_cut_by_a_box_over_it_is_found(self):
        """The highlight of one line painted over the tail of the g above it: 2% of the ink, so no share of it says so."""
        import numpy as np
        from PIL import Image, ImageDraw, ImageFont
        from photoshop_layout import cut_at
        face = next((ImageFont.truetype(f, 84) for f in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if self.has_font(f)), None)
        if not face:
            self.skipTest("no font to draw with")
        def found(words, box, ink="#1f4634", ground="#cecfcf"):
            cover = Image.new("L", (760, 130), 0)
            ImageDraw.Draw(cover).text((10, 90), words, font=face, fill=255, anchor="ls")
            bare = Image.new("RGB", cover.size, ground)
            real = bare.copy()
            real.paste(Image.new("RGB", cover.size, ink), mask=cover)
            for im in (bare, real):
                ImageDraw.Draw(im).rectangle(box, fill="#eef09a")
            return cut_at(np.asarray(real), np.asarray(bare), np.asarray(cover).astype(np.int16), 84)
        x, y = found("Frohen August.", (0, 96, 760, 130))
        self.assertTrue(400 < x < 620 and y > 92, (x, y))
        self.assertIsNone(found("Frohen August.", (0, 118, 760, 130)))  # below every tail
        self.assertIsNone(found("Frohen Mai.", (0, 96, 760, 130)))  # nothing hangs down

    @staticmethod
    def has_font(f):
        from PIL import ImageFont
        try:
            return bool(ImageFont.truetype(f, 20))
        except OSError:
            return False

    def setUp(self):
        sys.path.insert(0, str(SCRIPTS))
        import photoshop_layout
        self.P = photoshop_layout

    def picture(self, name, size=(1000, 1250)):
        im = Image.new("RGB", size, (90, 60, 40))
        ImageDraw.Draw(im).ellipse([size[0] * .8, size[1] * .8, size[0] * .86, size[1] * .85], fill=(200, 200, 200))  # the thing to take out
        (T / name).parent.mkdir(parents=True, exist_ok=True)
        im.save(T / name)
        return T / name

    def played(self, change=True):
        """Does what the kit's photo() does, and keeps the call for the test to read."""
        def run_(js, seconds=0):
            src, out, spots, grow, plain = json.loads("[" + js.split("smad.photo(")[1][:-1] + "]")
            self.call = (src, out, spots, grow, plain)
            im = Image.open(src).convert("RGB")
            if grow:
                big = Image.new("RGB", grow[:2], (1, 2, 3))
                big.paste(im, tuple(grow[2:]))
                im = big
            if change:
                for x, y, w, h, *_ in spots:
                    im.paste((90, 60, 41), (x + (grow or [0] * 4)[2], y + (grow or [0] * 4)[3], x + (grow or [0] * 4)[2] + w, y + (grow or [0] * 4)[3] + h))
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            im.save(out)
            return "\n".join(["generative 9 s"] * (len(spots) + (2 if grow else 0)))
        self.P.in_photoshop = run_

    def test_a_spot_in_pixels_per_cent_or_with_words(self):
        spot = self.P.spot
        self.assertEqual(spot("100,200,30,40", 1000, 1250), [100, 200, 30, 40, ""])
        self.assertEqual(spot("80%, 80%, 6%, 5%", 1000, 1250), [800, 1000, 60, 62, ""])
        self.assertEqual(spot("-10,1200,60,100: a steel tiffin box", 1000, 1250), [0, 1200, 50, 50, "a steel tiffin box"])  # cut to the picture
        for w, h, x, y in ((1817, 2272, 1514, 1969), (1530, 2720, 1275, 2465), (4096, 1024, 3925, 853)):  # where Flow drew its star, by eye
            left, top, wide, high, words, star = spot("corner", w, h)
            self.assertEqual((words, left < x < left + wide, top < y < top + high, wide < .1 * min(w, h)), ("", True, True, True))
            self.assertTrue(all(left - 1 <= a <= left + wide + 1 and top - 1 <= b <= top + high + 1 for a, b in star))
            area = abs(sum(a * d - c * b for (a, b), (c, d) in zip(star, star[1:] + star[:1]))) / 2
            self.assertLess(area, .45 * wide * high)  # the star and a thin rim: a box took the groom's shoes with it
        for wrong in ("100,200,30", "a,b,c,d", "2000,0,50,50", "10,10,0,0", ""):
            with self.assertRaises(ValueError):
                spot(wrong, 1000, 1250)

    def test_a_spot_is_filled_and_shown_before_and_after(self):
        src, out = self.picture("ph/a.png"), T / "ph/assets/a-clean.png"
        self.played()
        said, seen = self.P.photo(src, out, ["80%,80%,6%,5%"])
        self.assertEqual(self.call[2:], ([[800, 1000, 60, 62, ""]], None, False))  # no words: continue what is around it
        self.P.photo(src, out, ["80%,80%,6%,5%"], plain=True)
        self.assertTrue(self.call[4])
        self.assertIn("filled 800,1000 60x62: generative 9 s", said)
        self.assertNotIn("NOTHING", said)
        self.assertEqual(Image.open(seen).width, 1110)  # before, after and the whole picture as a thumbnail
        self.played(change=False)
        self.assertIn("NOTHING CHANGED", self.P.photo(src, out, ["80%,80%,6%,5%"])[0])

    def test_growing_keeps_every_pixel_of_the_picture(self):
        src, out = self.picture("ph/b.png"), T / "ph/assets/b-tall.png"
        self.played()
        self.P.photo(src, out, [], "1080x1920", .75)
        self.assertEqual(self.call[3], [1000, 1778, 0, 396])
        self.assertEqual(list(Image.open(out).crop((0, 396, 1000, 1646)).getdata())[:5000], list(Image.open(src).convert("RGB").getdata())[:5000])
        self.P.photo(src, out, [], "1200x628", 0)
        self.assertEqual(self.call[3], [2389, 1250, 0, 0])
        for args in (([], None), ([], "1080x1350")):  # nothing asked, or it already has that shape
            with self.assertRaisesRegex(ValueError, "nothing to do"):
                self.P.photo(src, out, *args)
        with self.assertRaisesRegex(ValueError, "another name"):
            self.P.photo(src, src, ["1,1,50,50"])

    def test_a_script_newer_than_its_psd_is_drawn_first(self):
        import check
        d = T / "drawn/designs"
        d.mkdir(parents=True)
        for n, t in (("cup-1080x1350.jsx", 100), ("cup-1080x1350.psd", 200), ("old-1080x1350.jsx", 300), ("old-1080x1350.psd", 200), ("both.jsx", 150)):
            (d / n).write_text("ad($.fileName, function () {});", encoding="utf-8")
            os.utime(d / n, (t, t))
        self.assertEqual([f.name for f in check.undrawn(T / "drawn")], ["old-1080x1350.jsx"])  # both.jsx draws several, and nothing is older than it
        os.utime(d / "both.jsx", (900, 900))
        self.assertEqual([f.name for f in check.undrawn(T / "drawn")], ["both.jsx", "old-1080x1350.jsx"])

    def test_a_new_picture_or_shared_script_redraws_the_ads_that_use_it(self):
        import check
        d, a = T / "drawn2/designs", T / "drawn2/assets"
        d.mkdir(parents=True)
        a.mkdir()
        for n in ("one-1080x1350", "two-1080x1920"):
            (d / f"{n}.jsx").write_text(f'$.evalFile("words.jsx"); ad($.fileName, function () {{ image("photo", "{n[:3]}.png"); }});', encoding="utf-8")
            (d / f"{n}.psd").write_bytes(b"8BPS")
        for f in (d / "words.jsx", a / "one.png", a / "two.png", a / "spare.png"):
            f.write_text("function headline() {}", encoding="utf-8")
        due = lambda: [f.name for f in check.undrawn(T / "drawn2")]  # noqa: E731
        for f in [*d.iterdir(), *a.iterdir()]:
            os.utime(f, (200, 200) if f.suffix == ".psd" else (100, 100))
        self.assertEqual(due(), [])
        for touched, want in ((a / "spare.png", []), (a / "two.png", ["two-1080x1920.jsx"]), (d / "words.jsx", ["one-1080x1350.jsx", "two-1080x1920.jsx"])):
            os.utime(touched, (900, 900))
            self.assertEqual(due(), want)  # and words.jsx, which draws nothing itself, is never run on its own

    def test_a_script_edited_while_it_is_drawn_is_drawn_again(self):
        import argparse
        import contextlib
        import io
        import time
        from unittest import mock
        import check
        import photoshop_layout
        job = T / "drawn3"
        (job / "designs").mkdir(parents=True)
        f = job / "designs/one-1080x1350.jsx"

        def draw(edit):
            def build(script):
                time.sleep(.05)
                if edit:
                    script.write_text("ad($.fileName); // the headline moved meanwhile", encoding="utf-8")
                    time.sleep(.05)
                script.with_suffix(".psd").write_bytes(b"8BPS")
                return "drawn"
            f.write_text("ad($.fileName);", encoding="utf-8")
            time.sleep(.05)
            with mock.patch.object(photoshop_layout, "build", build), mock.patch.object(check, "drawn", lambda job: []), contextlib.redirect_stdout(io.StringIO()):
                self.assertRaises(ValueError, check.cmd_design, argparse.Namespace(job=str(job), outdir=None, format=None, designs=[]))  # nothing to check yet
            return [p.name for p in check.undrawn(job)]
        self.assertEqual(draw(edit=False), [])
        self.assertEqual(draw(edit=True), [f.name])  # its PSD was saved after the change, but shows the ad as it was before

    def test_a_build_whose_export_failed_is_exported_again(self):
        job, f = psd("ph3", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        self.assertFalse(self.P.behind(f))
        (job / "exports/photoshop/tin-1080x1350.json").write_text('{"bytes": 504, "built": true}', encoding="utf-8")  # what the kit leaves before it exports
        self.assertTrue(self.P.behind(f))

    def test_a_wrong_font_name_gets_the_nearest_installed_ones(self):
        import find_fonts
        real, find_fonts.find = find_fonts.find, lambda letters: ({"Rockwell": [{"postscript": "Rockwell-CondensedBold"}, {"postscript": "Rockwell"}], "Inter": [{"postscript": "Inter-Black"}]}, 3)

        def refuse(js, seconds=0):
            raise ValueError("Photoshop: font not installed: RockwellCondensed-Bold (line 7 of sign.jsx, last layer begun: headline)")
        self.P.in_photoshop = refuse
        try:
            with self.assertRaisesRegex(ValueError, r"last layer begun: headline\)\. Closest: Rockwell-CondensedBold"):
                self.P.build(T / "sign.jsx")
        finally:
            find_fonts.find = real

    def test_without_photoshop_it_says_what_to_do(self):
        d = T / "nops/designs"
        d.mkdir(parents=True)
        (d / "cup-1080x1350.jsx").write_text("x", encoding="utf-8")
        for args in (("design", T / "nops"), ("photo", T / "nops", self.picture("ph/c.png"), "--fill", "10,10,50,50")):
            r = run("check.py", *args)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("run this with photoshop_execute_script: return $.evalFile", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def test_a_psd_saved_by_hand_is_noticed(self):
        job, f = psd("ps-behind", "tin-1080x1350", (1080, 1350), [HEAD, LOGO])
        self.assertFalse(self.P.behind(f))
        f.write_bytes(f.read_bytes() + b"1")
        self.assertTrue(self.P.behind(f))
        (job / "exports/photoshop/tin-1080x1350.json").write_text("{", encoding="utf-8")
        self.assertTrue(self.P.behind(f))
