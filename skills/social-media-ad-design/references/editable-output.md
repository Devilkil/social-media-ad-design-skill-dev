# Layered files: Photoshop and Figma

Load in step 7 when the ad is built in Photoshop or Figma, or when an HTML ad has to become a layered file.

## 1. Photoshop, built natively (no HTML)
One script draws the whole ad as real layers (live text, vector shapes, smart objects), saves the PSD and exports what `check.py` reads. The checks and the gate are the same as for HTML.

**Setup, once:** [photoshop-mcp](https://github.com/alisaitteke/photoshop-mcp) by Ali Sait Teke (MIT), Photoshop on Windows or macOS, Node 18+: `claude mcp add photoshop -- npx -y @alisaitteke/photoshop-mcp`; other agents add the same command to their MCP config. Photoshop must be open.

1. `photoshop_ping` (retry once while Photoshop starts). Typeface: `py <SKILL>/scripts/find_fonts.py "₹349"` lists the installed families that have every letter you give it, with the PostScript names the script wants. A font that isn't installed stops the build, because Photoshop would silently draw another.
2. **Photos:** cut the product out in a document of its own (`photoshop_open_image`, `photoshop_recipe_remove_background`, `photoshop_export_as` PNG), then place the PNG with `image()`.
3. Write `designs/<direction>-1080x1350.jsx`. The size is in the name; `<direction>-1080x1350x5` is one wide design cut into five carousel slides, so a picture can run across the seams.

```js
$.evalFile(File("<SKILL>/scripts/photoshop_kit.jsx"));
ad($.fileName, function () {                       // makes <direction>-1080x1350.psd next to this script
  rect("background | field", 0, 0, 1080, 1350, "#0e7c45");
  group("product", function () {
    shape("product | tin", R(240, 420, 600, 640, 40), "#f4c20d");
    shape("rivets", [O(270, 450, 24), O(786, 450, 24)], "#0b3d26");      // one layer, many parts
  });
  var a = text("headline | sold out", "SOLD OUT BY 11", 80, 96, {font: "Anton-Regular", fit: 920, color: "#ffffff"});
  text("body | when", "Baked once, at 5 am.", 80, a.bottom + 32, {font: "MonaSans-Bold", size: 44, color: "#ffffff"});
});
```

4. Run it in one `photoshop_execute_script` call with `document_id: null` and `timeout_ms: 180000`: `return $.evalFile(File("<job>/designs/<direction>-1080x1350.jsx"));` It works in a new document and never touches the user's open ones. Allow about half a second per layer.
5. `py <SKILL>/scripts/check.py design <job> <job>/designs/*.psd` writes the final PNGs to `exports/`, and names one picture that shows every format. Look at it.
6. **Changes:** edit the script and run it again. Once somebody has changed the PSD itself, the kit refuses to build over it: change the open document with the `photoshop_*` tools instead, then run `$.evalFile(File("<SKILL>/scripts/photoshop_kit.jsx")); return smad.again();` to save and export it. That line also prepares any other open PSD for the checks, as long as it lies in `<job>/designs/`.

| Call | What it draws |
|---|---|
| `R(x,y,w,h,r)`, `O(x,y,w,h)` | outlines: rectangle (one radius or four), oval. Or any SVG path data with M L H V C Q Z |
| `shape(name, outline or [outlines], fill, o)`, `rect(name,x,y,w,h,fill,o)`, `oval(…)` | one vector layer; a second outline inside one string cuts a hole; also `o.at`, `o.scale` |
| fill | `"#0e7c45"`, or a gradient `["#00000000", "#000000cc 60%"]` with `o.angle` (0 to the right, 90 upwards) or `o.radial` |
| `text(name, words, x, y, o)` | live text. `o`: `font`, `size` or `fit` (letters exactly this wide), `color`, `align`, `tracking`, `leading`, `caps`, `box: [w,h]`, `arc`, `taper` (lettering on a road). Words can be parts: `["Sold by ", ["11", {color: "#ff0"}]]`. Returns `{x, y, w, h, right, bottom, size}` |
| `stack(name, lines, x, y, width, gap, o)` | lines that all fill one width, like a painted sign |
| `image(name, file, x, y, w, h, o)` | an embedded smart object; `w` is the width of what shows (a clear border around a cut-out doesn't count); with `h` it is cropped to fill the box |
| `turned(x, y, degrees, fn)` | print on a card, sign or page that stands at an angle: draw it straight with its top left corner at `x, y`, and all of it turns about that corner. Add `blend: "multiply"` and dark ink takes the paper's light |
| `group(name, fn)`, `smart(group)`, `copy(layer, name, x, y, k)`, `drop(layer)`, `grain(4)` | structure, one object to repeat, a copy k times the size, remove, fine film grain |
| `o` on every layer | `opacity` (0.4 or 40), `blend`, `rotate`, `blur`, `shade: [dx, dy, colour]` (hard painted shadow), `stroke: [px, colour]`, `clip` (only inside the layer below) |

`x, y` is where the letters or the shape begin, measured, not a line box. Later calls sit on top. One layer per part a person would name, not per rectangle. Any other ExtendScript may go in the same script; it is ES3 (no `forEach`, `trim`, arrow functions) and reads `a || b && c` and nested `? :` the wrong way round, so use parentheses.

## 2. Naming and structure (both tools)
- Layer names start with the role: `headline | …`, `body | …`, `cta | …`, `logo | …`, `product | …`, `legal | …`, `price | …`. The checks read it. Tags at the end do what the `data-` attributes do in HTML: `[bleed]` may be cut off, `[overlap]` may touch, `[art]` is lettering inside a drawing.
- One document or frame per format; recompose, don't scale. In Figma name it `<campaign> / <direction> / <format>`.
- Text stays live text, never outlined or rasterised. Words inside a smart object are read as copy, but their contrast and cropping can't be measured: keep copy out of them, and tag lettering that belongs to a drawing `[art]`. Images go in as smart objects (Photoshop) or image fills in named frames (Figma), not flattened.
- In Figma, colours are variables named by role (`ink`, `field`, `accent`), not raw hex scattered across layers.

## 3. Figma
- Load the figma-use skill before `use_figma`. Search existing components and styles in the client's file first; use their variables when they exist.
- Build from the approved HTML: `render.py` writes `<name>.layout.json`, and `py <SKILL>/scripts/layer_spec.py exports/x.layout.json --out designs/x.layers.json` lists every layer back to front with position, font, size, colour, tracking and leading. One frame per format, text as live text with those exact values. Create colour variables and text styles once and bind every layer to them, so campaign variants change in one place.
- Auto layout only where the content will change (body copy, CTA); keep the art direction absolute. Place the frames inside one section named after the campaign, with a text note on fonts, colours and image sources.
- **Verify:** take a screenshot of each frame and compare it with the render; check the layer names and fonts in the file. Report any font Figma substituted.

## 4. From an HTML ad to a PSD
For an ad that already exists in HTML. The render stays the master and the PSD must match it.

1. `render.py --art` also writes `<name>-art.png`, everything except the live text, which becomes one locked artwork layer. Then `py <SKILL>/scripts/ps_plan.py plan exports/x.layout.json --psd <job>/designs/x.psd --fonts fonts.txt --out designs/x.ps-plan.json`, where `fonts.txt` is the saved `photoshop_list_fonts` output: it stops on a missing font (install it with `photoshop_install_font`, or substitute with `--font-map "Young Serif=Georgia"` and tell the user). With `--tools tools.txt`, the server's tool list, steps it doesn't offer move to `fallbacks`.
2. Run the steps in order in a new document, passing its id as `document_id` on every call.
3. **Verify:** `ps_plan.py verify designs/x.ps-plan.json layers.json` on saved `photoshop_get_layers` output, then export a PNG and `ps_plan.py fidelity exports/x.png designs/x-photoshop.png`, which names the areas that differ. A substituted font changes line breaks, so expect it to fail there.
4. **Revisions:** `ps_plan.py revise exports/old.layout.json exports/new.layout.json` finds layers by stable id (`headline-1 | …`, so keep the part before the bar) and lists only what changed. Removed layers are hidden, not deleted. Never rebuild the document for a copy change.

If Photoshop isn't running or a step fails, say so and deliver the HTML version. Generative tools (`generative_fill` and others) need an Adobe account; use them only when the user asks.

## 5. Hand-off note
Write in the delivery: file path or link, fonts (with licence status), colour values, image sources and rights, and which layers change per execution.
