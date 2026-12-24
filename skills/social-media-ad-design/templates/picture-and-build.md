Next: approach, picture, layout, build. This page is enough for one ad (more: references/design-approaches.md, art-direction.md §7–9, editable-output.md §1).

APPROACH. Take the one the best idea asks for. "Seen" lines are examples, never reuse them.
<APPROACHES>

PICTURE, only if the approach needs one. The brand's own photographs come first (job folder: assets/client/): find their calm places and strongest line with check.py sketch, and let the layout grow from them. Where the picture is the proof (a photographer's work, a flat, a dish, a before and after), a generated one is a false promise: use theirs, or make it plain that the scene is staged, and write "replace with your own" in the delivery note.
[generate]
Decide what one sees before you decide how it looks: read references/photo-direction.md (three minutes). Three pictures of different kinds (its §2), a sentence each; take the one that says the point fastest, and leave a calm place for the words in it.
Prompt: picture_prompt.py new <job>/prompts/<name>.sql, beside check.py, gives the form; fill it, 280 to 400 words, then picture_prompt.py check. The whole form is the prompt.
Generate with whatever is connected (ask before anything that costs money): two different decisions, 4:5 or 3:4 first. Higgsfield: "nano_banana_3", 2k; check the balance first. Flow: "Nano Banana 2.1"; "Tile menu did not open" means the picture exists: flow_assets lists it, flow_download fetches it by name. Pass your own job ids to flow_wait.
CHOOSE: check.py pick <job> --from <the generator's folder> --new 2   waits for the pictures and lays them on one sheet with the questions to ask. Strong: leave it alone. One small fault: the picture as the reference and "The same photograph. One thing is different: ...". All average: choose none, another kind of picture. After three rounds stop and say what you couldn't reach. Then picture_prompt.py log, failures too.
[end]
[photoshop]
- Clean a picture: check.py photo <job> <picture> --fill corner --name scene   (a generator's logo out). Story from a post: ... <job>/assets/scene.png --grow 1080x1920 --at 0.5 --name scene-story   (only plain wall, sky or ground grows well). Cut out: ... --cut 120,300,600,900=tomato   (or all=tomato). No generator: --make "<the prompt>" --grow 1080x1350 --name scene.
[html]
- A generator's logo stands a sixth of the short side in from the right and the bottom: place the picture so that it falls outside the canvas. Other formats: generate again with the approved picture as the reference and change only the framing.
[end]

<EXAMPLES>
WORDS stand in two places, the headline and one block with name, price, one line and a button, plus the tie. The price is the second thing people read, never the last line of the small print. The photograph fills the page and the words use its quiet places; a bar, a fade to black or a colour panel under it is the layout every ad has. Nothing over a face or the main thing. A button is a plain button and says what happens: "Book a viewing". One accent, from the picture or the brand, once or twice.
THE TIE stands on the very thing it is about, written as it would be there: pen on paper, paint on a wall, print on a ticket in somebody's hand, in its perspective, light and shadow (onto, worn, blend), never in the headline's face. Handwriting that is installed: find_fonts.py "$95" --hand.
FACTS with icons when two to four hard facts decide (hours, rooms, weight): one row or column, one line width as thin as the type's stems, the fact large, its label small. <ICONS>Often stronger: one number set huge; a circle by hand round the price; a thin line from the seam to "stitched by hand"; a table with ticks; a route through the page. A tag, seal or ticket where a real one would hang. Never decoration, never two such devices.
[photoshop]
BUILD in Photoshop, one script per format. The size is in the name: designs/<direction>-1080x1350.jsx. Capitals are your decisions:
  $.evalFile(File("<SKILL>/scripts/photoshop_kit.jsx"));
  ad($.fileName, function () {
    rect("background | field", 0, 0, 1080, 1350, FIELD);                      // or image("photo | what it shows", "../assets/scene.png", -40, -120, 1240);
    grade("#121917", "#f9f5ec", {sat: -4});                                    // the picture takes the page's own black and white
    var a = text("headline | first words", "Runs on\nnothing.", 64, 72, {font: FACE, size: 156, leading: 150, tracking: -45, color: INK});
    facts("facts | why", [["clock", "9 min", "to dry"], ["volume-x", "42 dB", "at night"]], 64, a.bottom + 60, 620, {font: BOLD, light: FACE, size: 46, color: INK, rule: LINE});
    var p = text("price | now", "₹349", 64, 1180, {font: BOLD, size: 72, color: INK});  mark("mark | price", "circle", p, {color: ACCENT});
    text("logo | brand", "Surahi", 1016, 1290, {font: FACE, size: 40, align: "right", base: true, color: INK});
    grain(4);
  });
x, y is where the letters begin, measured. text() also takes fit: 952 (letters exactly that wide), rotate, box: [w, h], base: true (y is the line the letters stand on), onto: [[x, y] × 4] (painted on a road or wall in perspective, clockwise from the top left), worn: 40 (old paint), blend: "multiply" (ink on paper). Names begin with headline, body, cta, logo, product, legal, price or icon where one fits, and end with [bleed], [overlap] or [faint] where a crop, a touch or vanishing letters are meant.
Shapes: shape("logo | rivets", [R(80, 80, 200, 90, 12), O(300, 80, 90, 90)], "#0b3d26") draws rectangles, ovals or SVG path data as one layer; {pen: 4} draws them as a line. rect and oval are its short forms. image(name, file, x, y, w, h) is cropped to fill that box; without h it keeps its height; {show: [x, y, w, h]} as the last argument lets only that part of the ad show it. group("name", function () { ... }) makes a folder.
Icons: icon("icon | 12 h", "clock", x, y, 64, {color, pen}), facts(...) with {down: true} for a column, callout("callout | seam", [610, 840], [820, 700], ["Cork", "grows back in 9 years"], {font, color}), mark(name, "underline" | "strike" | "circle" | "arrow" | "tag" | "seal" ..., x, y, w, {color}) or round what text() returned. icons.py, beside check.py, finds names: icons.py "12 hours, free returns".
Weave, don't stack: behind(picture, letters, [x, y, w, h]) puts a leg through an O. Contact: scene.py, beside check.py, draws the shadow of a cut-out on wall or floor (its --help shows a script), put() places it; what is added gets the photograph's light, shadow and grain, or it looks glued on; soft brown ovals under boots on a colour field did. No bevels, reflections or glows.
Typeface: find_fonts.py "₹349 Mitti", beside check.py, lists installed families with every letter you need and the names to write.
[html]
BUILD in HTML, one file per format. The size is in the name: designs/<direction>-1080x1350.html. Exact canvas, real web fonts, data-role="logo|headline|cta|product|legal" on those parts, data-bleed, data-overlap or data-faint where a crop, a touch or vanishing letters are meant. Icons and hand marks as SVG to paste: icons.py --svg clock,circle --pen 1.6, beside check.py.
[end]
Stories: no words in the top 14% and the bottom 35%. Then: check.py design <job>. Look at the picture it names last, and ask:
<FINISH>
