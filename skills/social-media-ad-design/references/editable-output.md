# Layered files: Photoshop and Figma

Load in step 7 when the ad is built in Photoshop or Figma, or when an HTML ad has to become a layered file.

## 1. Photoshop, built natively (no HTML)
One script draws the whole ad as real layers (live text, vector shapes, smart objects), saves the PSD and exports what `check.py` reads. The checks and the gate are the same as for HTML.

**Setup:** on Windows an open Photoshop is enough: `check.py` drives it directly. The same should work on a Mac; nobody has tried it yet. Only changes to a document somebody edited by hand need [photoshop-mcp](https://github.com/alisaitteke/photoshop-mcp) by Ali Sait Teke (MIT, Node 18+): `claude mcp add photoshop -- npx -y @alisaitteke/photoshop-mcp`; other agents add the same command to their MCP config.

1. Typeface: `py <SKILL>/scripts/find_fonts.py "₹349"` lists the installed families that have every letter you give it, with the PostScript names the script wants. A font that isn't installed stops the build and names the closest ones, because Photoshop would silently draw another.
2. **Photos** go into `assets/`: `check.py photo` cleans and grows a generated one (`art-direction.md` §8b). `check.py photo <job> <picture> --cut 120,300,600,900=tomato` cuts an object out and saves it with a clear ground; place it with `image()` or `snip()`. `scripts/scene.py` draws a lit wall or floor, the cut-out's shadows and crumbs from a few numbers; `py scene.py --help` shows a script to copy.
3. Write `designs/<direction>-1080x1350.jsx`. The size is in the name; `<direction>-1080x1350x5` is one wide design cut into five carousel slides, so a picture can run across the seams. What several formats share goes into a script without a size in its name (`designs/words.jsx`), loaded with `$.evalFile(File(File($.fileName).parent + "/words.jsx"));`.

```js
$.evalFile(File("<SKILL>/scripts/photoshop_kit.jsx"));
ad($.fileName, function () {                       // makes <direction>-1080x1350.psd next to this script
  image("photo | bakery at 11 am", "../assets/bakery.png", 0, 0, 1080, 1350);
  var a = text("headline | sold out", "SOLD OUT BY 11", 80, 96, {font: "Anton-Regular", fit: 920, color: "#f6efe0", worn: 40});
  text("body | when", "Baked once, at 5 am.", 80, a.bottom + 32, {font: "MonaSans-Bold", size: 44, color: "#f6efe0"});
  group("logo | sign", function () {
    shape("board", R(80, 1130, 300, 120, 12), "#0b3d26");
    shape("rivets", [O(96, 1146, 12), O(352, 1146, 12)], "#f4c20d");     // one layer, many parts
  });
});
```

4. `py <SKILL>/scripts/check.py design <job>` runs the scripts in Photoshop, in new documents and never in the user's open ones, writes the final PNGs to `exports/`, checks them, and names one picture that shows every format. Look at it. Allow 10–20 seconds per format.
5. **Changes:** edit the script and check again: only what changed, or uses a changed picture or shared script, is drawn. Once somebody has changed the PSD itself, the kit refuses to build over it: change the open document with the `photoshop_*` tools instead, then run `$.evalFile(File("<SKILL>/scripts/photoshop_kit.jsx")); return smad.again();` to save and export it. That line also prepares any other open PSD for the checks, as long as it lies in `<job>/designs/`.

| Call | What it draws |
|---|---|
| `R(x,y,w,h,r)`, `O(x,y,w,h)` | outlines: rectangle (one radius or four), oval. Or any SVG path data with M L H V C Q Z. `o.pen: 4` draws them as a line, `o.dash` dotted |
| `shape(name, outline or [outlines], fill, o)`, `rect(name,x,y,w,h,fill,o)`, `oval(…)` | one vector layer; a second outline inside one string cuts a hole; also `o.at`, `o.scale` |
| fill | `"#0e7c45"`, or a gradient `["#00000000", "#000000cc 60%"]` with `o.angle` (0 to the right, 90 upwards) or `o.radial` |
| `text(name, words, x, y, o)` | live text. `o`: `font`, `size` or `fit` (letters exactly this wide), `color`, `align`, `tracking`, `leading`, `caps`, `box: [w,h]`, `arc`, `base: true` (`y` is the line the letters stand on), `tall: 140` (letters drawn out to 140% of their height), `onto: [[x, y], …]` (words painted on a road, wall or van seen at an angle: where their four corners go, clockwise from the top left; `x, y` are ignored). Words can be parts: `["Sold by ", ["11", {color: "#ff0"}]]`. Returns `{x, y, w, h, right, bottom, base, size}` |
| `stack(name, lines, x, y, width, gap, o)` | lines that all fill one width, like a painted sign |
| `image(name, file, x, y, w, h, o)` | an embedded smart object; `w` is the width of what shows (a clear border around a cut-out doesn't count; `whole: true` counts it, for a layer as large as the ad); with `h` it is cropped to fill the box. `show: [x, y, w, h]` shows only that window of it; `halftone: [5, 45]` prints it as dots, 5 px apart at 45 degrees (`[5, 45, 200, 1.35]` keeps everything lighter than 200 free of dots and opens the middle tones); `ink: "#1c2c55"` prints it in one colour. All of it stays editable |
| `snip(name, file, x, y, w, {paper, edge, rotate, lift})` | a cut-out with the paper rim scissors leave, and its shadow |
| `grade(dark, light, {sat, curve, clip, name})` | the picture's black and white become the page's, on editable adjustment layers over everything drawn so far (`clip`: only the layer below); `curve: [[60, 52], [190, 196]]` bends the tones, points near 0 or 255 burn them out |
| `put(name, file, o)` | a layer made by `scene.py`, where it noted it; shadows take `blend: "multiply"` |
| `lit(file, strength)` | the photograph's light on the layer just drawn; file from `scene.py` `light()`; small lines: 40 |
| `behind(picture, letters, [x, y, w, h])` | in that box the letters come in front: a leg through an O. End the box where the two don't meet |
| `bend(layer, points)` | a smart object bent like a sheet: a pressed word, a label round a bottle. `bend(layer)` returns the 16 points, 4 rows of 4, to move |
| `arrow(x, y, length, thickness, h)` | an arrow for `shape()`, ending where it should; typed arrows run out of their button |
| `icon(name, "clock", x, y, 64, o)` | one of 221 line icons, live vector; `o.color`, `o.pen` (line width). `scripts/icons.py "12 hours, free returns"` finds names |
| `facts(name, [["clock", "9 min", "to dry"], …], x, y, w, o)` | up to five facts as a row, or `down: true` as a column; `font` for the fact, `light` for its label, `size`, `color`, `accent`, `rule` (hairline colour) |
| `callout(name, [x, y], [x, y], [fact, label], o)` | a thin line from the exact part to its words |
| `mark(name, "circle", what text() returned, o)` | hand marks: circle, underline, strike, arrow, tick, cross, bracket; `mark(name, "tag", x, y, w, h, o)`: tag, ticket, seal, torn, bubble |
| `flecks(4)` | white specks on 4% of the surface where ink or toner didn't take; `{clip: true}` for the layer below |
| `turned(x, y, degrees, fn)` | print on a card, sign or page that stands at an angle: draw it straight with its top left corner at `x, y`, and all of it turns about that corner. Add `blend: "multiply"` and dark ink takes the paper's light |
| `group(name, fn)`, `smart(group)`, `copy(layer, name, x, y, k)`, `drop(layer)`, `grain(4)` | structure, one object to repeat, a copy k times the size, remove, fine film grain |
| `o` on every layer | `lift: [4, 7, 12, "#0b1020", .35]` (a soft shadow: right, down, blur, colour, strength), `opacity` (0.4 or 40), `blend`, `rotate`, `blur`, `shade: [dx, dy, colour]` (hard painted shadow), `stroke: [px, colour]`, `clip` (only inside the layer below), `worn: 40` (paint gone where the picture below is darker than 40 of 255; `[40, 120]` fades it, `[235, 200]` wears dark paint off a light wall) |

`x, y` is where the letters or the shape begin, measured, not a line box. Later calls sit on top. One layer per part a person would name, not per rectangle. Any other ExtendScript may go in the same script; it is ES3 (no `forEach`, `trim`, arrow functions) and reads `a || b && c` and nested `? :` the wrong way round, so use parentheses.

## 2. Naming and structure (both tools)
- Layer names start with the role: `headline | …`, `body | …`, `cta | …`, `logo | …`, `product | …`, `legal | …`, `price | …`. The checks read it. Tags at the end do what the `data-` attributes do in HTML: `[bleed]` may be cut off, `[overlap]` may touch, `[art]` is lettering inside a drawing, `[glow]` light that letters give off, `[faint]` is a big line in which some letters vanish on purpose (a third must read, unless the same line stands elsewhere).
- One document or frame per format; recompose, don't scale. In Figma name it `<campaign> / <direction> / <format>`.
- Text stays live text, never outlined or rasterised. Words inside a smart object are read as copy, but their contrast and cropping can't be measured: keep copy out of them, and tag lettering that belongs to a drawing `[art]`. Images go in as smart objects (Photoshop) or image fills in named frames (Figma), not flattened.
- In Figma, colours are variables named by role (`ink`, `field`, `accent`), not raw hex scattered across layers.

## 3. Figma
- Load the figma-use skill before `use_figma`. Search existing components and styles in the client's file first; use their variables when they exist.
- Build from the approved HTML, all formats in one call: `py <SKILL>/scripts/layer_spec.py exports/x-*.layout.json --script figma --campaign "<name>" --out designs/x.figma.js`. Send that file as the code of `use_figma`. It makes one section for the campaign: a frame per format, live text with the exact breaks, colours as variables, a text style per role, drawings as shapes, and the lines inside `data-group="sign-off"` as one auto-layout component with a variant per format. Sent again it changes nothing; `SPEC[0].replace = true` in front rebuilds.
- **Read what it says.** The script lists what can't be taken over (gradients, filters, `::before`): make that in Figma or place it as a picture. Figma's report lists replaced fonts, layers more than 3 px off, and the pictures still to send with `upload_assets` (raw bytes). Ask Google Fonts for the `opsz` axis where a face has one, or Figma sets it wider.
- **Verify:** a screenshot of each frame beside the render. Report every font Figma substituted.

## 4. From an HTML ad to a PSD
For an ad that already exists in HTML. The render stays the master and the PSD must match it.

1. `render.py --art` also writes `<name>-art.png`, everything except the live text, which becomes one locked artwork layer. Then `py <SKILL>/scripts/ps_plan.py plan exports/x.layout.json --psd <job>/designs/x.psd --fonts fonts.txt --out designs/x.ps-plan.json`, where `fonts.txt` is the saved `photoshop_list_fonts` output: it stops on a missing font (install it with `photoshop_install_font`, or substitute with `--font-map "Young Serif=Georgia"` and tell the user). With `--tools tools.txt`, the server's tool list, steps it doesn't offer move to `fallbacks`.
2. Run the steps in order in a new document, passing its id as `document_id` on every call.
3. **Verify:** `ps_plan.py verify designs/x.ps-plan.json layers.json` on saved `photoshop_get_layers` output, then export a PNG and `ps_plan.py fidelity exports/x.png designs/x-photoshop.png`, which names the areas that differ. A substituted font changes line breaks, so expect it to fail there.
4. **Revisions:** `ps_plan.py revise exports/old.layout.json exports/new.layout.json` finds layers by stable id (`headline-1 | …`, so keep the part before the bar) and lists only what changed. Removed layers are hidden, not deleted. Never rebuild the document for a copy change.

If Photoshop isn't running or a step fails, say so and deliver the HTML version. Generative Fill needs an Adobe account and may use its credits: cleaning and growing a generated picture is part of the job, anything more only when the user asks.

## 5. Hand-off note
Write in the delivery: file path or link, fonts (with licence status), colour values, image sources and rights, and which layers change per execution.
