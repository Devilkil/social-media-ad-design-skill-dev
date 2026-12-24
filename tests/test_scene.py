"""scene.py: a lit place, shadows that fall away from the light, and layers that know where they lie."""
import json
import re
import shutil
import subprocess
import sys
import unittest

import numpy as np
from PIL import Image

from tests.test_skill import SCRIPTS, T, run

sys.path.insert(0, str(SCRIPTS))
from scene import Scene  # noqa: E402


def places(folder):
    return {k: json.loads(v) for k, v in re.findall(r'^AT\["(.+?)"\] = (\[.+?\]);$', (folder / "places.jsx").read_text(encoding="utf-8"), re.M)}


def job(name):
    """A page of 400 x 500 with one cut-out: a block on two feet of different length."""
    folder = T / name
    s = Scene(folder, 400, 500)
    a = np.zeros((300, 200, 4), "uint8")
    a[20:200, 20:180] = a[200:280, 20:60] = a[200:270, 140:180] = (200, 120, 40, 255)
    Image.fromarray(a).save(folder / "block.png")
    return folder, s


class Place(unittest.TestCase):
    def test_a_lit_wall_is_calm_but_never_flat(self):
        folder, s = job("scene-wall")
        s.wall("wall.png", ["#401020", "#c02050", "#ff80a0"], light=(100, 100, 260))
        a = np.asarray(Image.open(folder / "wall.png").convert("L")).astype(float)
        self.assertGreater(a[60:140, 60:140].mean(), a[-80:, -80:].mean() + 20)
        said = run("scene.py", folder / "wall.png").stdout
        self.assertTrue(all(int(n) >= 4 for n in re.findall(r"\d+", said.split(":")[1])), said)

    def test_shadows_fall_away_from_the_light_and_know_their_place(self):
        folder, s = job("scene-shadow")
        b = s.cut("block.png", 100, 100, 160)  # the empty rim of the file doesn't count: the visible block begins at 100, 100
        self.assertEqual(b.getchannel("A").getbbox()[:3], (100, 100, 260))
        s.shadow("wall.png", b, 40, 30, 4, "#200010", .5)
        s.shadow("left.png", b, -40, 30, 4, "#200010", .5)
        at = places(folder)
        self.assertLess(at["left.png"][0], 100)
        self.assertTrue(125 <= at["wall.png"][0] <= 140 and 115 <= at["wall.png"][1] <= 130, at)
        self.assertEqual(Image.open(folder / "wall.png").width, at["wall.png"][2])
        self.assertAlmostEqual(np.asarray(Image.open(folder / "wall.png").getchannel("A")).max() / 255, .5, delta=.03)

    def test_every_foot_touches_the_floor(self):
        """The contact line lay only under the lowest point, so the shorter foot of a machine hung in the air."""
        folder, s = job("scene-stand")
        s.stand("floor.png", s.cut("block.png", 100, 100, 160), strength=.7)
        x, y, w = places(folder)["floor.png"]
        page = np.zeros((500, 400))
        a = np.asarray(Image.open(folder / "floor.png").getchannel("A"))
        page[y:y + a.shape[0], x:x + a.shape[1]] = a
        self.assertGreater(page[355:366, 110:130].max(), 120)
        self.assertGreater(page[345:356, 230:250].max(), 90)

    def test_paint_gets_the_shadow_of_its_wall_and_not_its_colour(self):
        """Letters laid flat on a photographed wall looked stuck on: the leaves' shadow stopped at their edge."""
        folder, s = job("scene-light")
        wall = np.full((1000, 800, 3), (60, 130, 150), float)
        wall[:, :200] *= .4  # a shadow on the left
        wall[300:700, 300:500] = (230, 180, 40)  # somebody in yellow before it
        Image.fromarray(wall.astype("uint8")).save(folder / "street.png")
        Image.new("RGBA", (200, 400), (230, 180, 40, 255)).save(folder / "figure.png")
        s.light("light.png", "street.png", (260, 20, 390, 480), without=s.cut("figure.png", 150, 150, 100))
        a = np.asarray(Image.open(folder / "light.png")).astype(int)
        self.assertEqual(a.shape, (500, 400, 3))
        self.assertTrue((a[50:450, 280:380] > 240).all(), "fully lit wall leaves paint as it is, whatever the wall's colour")
        self.assertAlmostEqual(a[250, 40].mean() / 255, .4, delta=.04)
        self.assertLess(np.ptp(a[200:300, 152:158].mean((0, 1))), 12)  # no yellow at the figure's edge
        with self.assertRaisesRegex(SystemExit, "no free ground"):
            s.light("light.png", "street.png", (160, 160, 240, 340), without=s.cut("figure.png", 150, 150, 100))
        Image.fromarray(wall[:500].astype("uint8")).save(folder / "low.png")
        with self.assertRaisesRegex(SystemExit, "Crop or extend"):
            s.light("light.png", "low.png", (260, 20, 390, 240))

    def test_crumbs_come_from_the_thing_itself_and_errors_say_what_to_do(self):
        folder, s = job("scene-crumbs")
        s.crumbs("crumbs.png", "block.png", [(80, 80, 30), (320, 400, 20)], box=(20, 20, 180, 200))
        a = np.asarray(Image.open(folder / "crumbs.png"))
        solid = a[a[..., 3] > 250][:, :3].mean(0)
        self.assertGreater(solid[0], solid[2] + 60)
        with self.assertRaisesRegex(SystemExit, "no solid piece"):
            s.crumbs("none.png", "block.png", [(80, 80, 60)], box=(60, 200, 140, 280))
        with self.assertRaisesRegex(SystemExit, "nothing of it lies on the page"):
            s.shadow("out.png", s.cut("block.png", 100, 100, 160), 900, 0, 4)
        with self.assertRaisesRegex(SystemExit, "hex colour"):
            s.wall("bad.png", ["red", "#ffffff"])


@unittest.skipUnless(shutil.which("node"), "runs the kit's own code in Node")
class Kit(unittest.TestCase):
    def test_an_arrow_keeps_to_its_length_and_height(self):
        """Arrows typed as letters ran out of their buttons; drawn ones end exactly where they are told to."""
        js = "const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0};\n" + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + """
          console.log(JSON.stringify(smad.arrow(100, 50, 60, 6, 14)));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        head = [float(v) for v in re.findall(r"-?[\d.]+", json.loads(got.stdout or got.stderr)[1])]
        x, y = head[::2], head[1::2]
        self.assertEqual((max(x), y[x.index(max(x))]), (160, 50))
        self.assertTrue(min(x) > 100 and 50 - 14 - 5 < min(y) and max(y) < 50 + 14 + 5, head)

    def test_a_bend_sends_its_16_points_and_a_layer_without_a_place_is_refused(self):
        js = """
          const stringIDToTypeID = s => s, charIDToTypeID = s => s, DialogModes = {NO: 0}, px = v => ({as: () => v});
          class Bag { constructor() { this.v = {}; } }
          for (const n of ["Boolean", "Integer", "Double", "UnitDouble", "String", "Enumerated", "Object", "List", "Reference", "Class", "Path", "Identifier"])
            Bag.prototype["put" + n] = function (k, ...a) { if (this.list) this.list.push(a[a.length - 1] || k); this.v[k] = a[a.length - 1]; };
          const ActionDescriptor = Bag, ActionReference = Bag, ActionList = class extends Bag { constructor() { super(); this.list = []; } putObject(k, d) { this.list.push(d.v); } };
          let sent; const executeAction = (what, d) => { if (what === "Trnf") sent = d.v; };
          const app = {activeDocument: {activeLayer: null, layers: [{}]}}, AT = {}, $ = {evalFile: () => { AT["wall.png"] = [0, 0, 400]; }};
          class File { constructor(p) { this.fsName = p; this.parent = p.replace(/.[^/]*$/, ""); this.name = p.split("/").pop(); this.exists = !p.startsWith("/none/"); } }
          """ + (SCRIPTS / "photoshop_kit.jsx").read_text(encoding="utf-8") + """
          const says = f => { try { f(); return "nothing"; } catch (e) { return e.message; } };
          const layer = {id: 7, boundsNoEffects: [100, 200, 400, 500].map(px)}, grid = [];
          for (let i = 0; i < 16; i++) grid.push([100 + 100 * (i % 4), 200 + 100 * Math.floor(i / 4) + (i > 3 && i < 12 ? 40 : 0)]);
          const few = says(() => smad.bend(layer, grid.slice(1))); says(() => smad.bend(layer, grid));  // stops after the warp: no page is open here
          app.activeDocument.width = px(400); app.activeDocument.activeLayer = {name: "headline-1 | bring it back [overlap] [bleed]"}; let lamp = says(() => smad.lit("/none/light.png"));
          const w = sent.warp.v, at = w.customEnvelopeWarp.v.meshPoints.list.map(p => [p["Hrzn"], p["Vrtc"]]);
          console.log(JSON.stringify([says(() => smad.put("ground | wall", "/none/wall.png")), says(() => smad.put("ground | wall", "/job/floor.png")), few, lamp, at, grid, w.bounds.v]));"""
        got = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
        said = json.loads(got.stdout or json.dumps([got.stderr[:900], "", "", "", [], [], {}]))
        self.assertIn("no places.jsx beside", said[0])
        self.assertIn("run its scene script again", said[1])
        self.assertIn("needs 16 points, 4 rows of 4, got 15", said[2])
        self.assertIn("/none/light.png", said[3])
        self.assertEqual((len(said[4]), said[4]), (16, said[5]))
        self.assertEqual(said[6], {"Top ": 200, "Left": 100, "Btom": 500, "Rght": 400})
