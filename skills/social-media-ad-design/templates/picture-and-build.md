Next: how to make it, then the picture, then the build. This page is enough for one ad (all of it: references/design-approaches.md, art-direction.md §7–9, editable-output.md §1).

APPROACH. Take the one the best idea asks for. "Seen" lines are examples, never reuse them.
<APPROACHES>

PICTURE, only if the approach needs one. The brand's own photographs come first. Where the picture is the proof (a photographer's work, a flat, a dish, a before and after), a generated one is a false promise: use theirs, or make it plain that the scene is staged, and write "replace with your own" in the delivery note.
Decide what happens before you decide how it looks: read references/photo-direction.md (three minutes; blind judges preferred its pictures to our old recipe of one wall, one light, three quiet colours by 9 to 2). Strike the picture everybody would make of this brief, and last time's. Then one sentence with a verb in which the product is the reason.
Prompt, 100 to 180 words, whole sentences: what happens · who and what exactly, how many, whose hands · the product, its place and size · where, on what ground · one light, its side, its shadow · camera, distance, what is cut off · a calm quarter for the words that belongs to the place · few colours, one accent. Say what is there, not what isn't. No "8k", "cinematic", "surreal", golden hour, haze.
Generated, with Google Flow or whatever is connected (ask before anything that costs money): two different decisions, not two rolls of the dice; 4:5 or 3:4 first. Through the Flow connector name the model "Nano Banana 2.1". "Tile menu did not open" means the picture exists: when nothing is running, flow_assets lists it and flow_download fetches it by name. Pass your own job ids to flow_wait.
CHOOSE: check.py pick <job> --from <the generator's folder> --new 2   waits for the pictures and lays them on one sheet: whole, phone size, their busiest place and the calmest at full size, with what was measured. Look for fingers, twins, made-up lettering, a real maker's badge, religious marks of the wrong community, hard joins. Then be its critic: what exactly is wrong and where, why it weakens this ad (does the product contradict its own promise?), and the one sentence that puts it right, saying what is there afterwards. Repair what a stranger would notice: the picture as the reference, "The same photograph. One thing is different: ...". Nothing? Leave it alone. Both weak: another event, not other words. After three rounds stop and say what you couldn't reach. While a generator works, choose the typeface and write the scripts.
[photoshop]
- Clean it: check.py photo <job> <picture> --fill corner --name scene   (the generator's logo out, nothing around it touched; writes <job>/assets/scene.png and a sheet to look at)
- Story from a post: check.py photo <job> <job>/assets/scene.png --grow 1080x1920 --at 0.5 --name scene-story   (--at 0 keeps the old picture at the top, 1 at the bottom). Only plain wall, sky or ground grows well; otherwise generate again with the approved picture as the reference and change only the framing.
- Cut objects out: check.py photo <job> <picture> --cut 120,300,600,900=tomato   (or all=tomato; repeat --cut for more)
- No generator, or it failed twice: check.py photo <job> --make "<the prompt>" --grow 1080x1350 --name scene   (Photoshop draws two; good at things and places, weak at faces and hands).
BUILD in Photoshop, one script per format. The size is in the name: designs/<direction>-1080x1350.jsx. Capitals are your decisions:
  $.evalFile(File("<SKILL>/scripts/photoshop_kit.jsx"));
  ad($.fileName, function () {
    rect("background | field", 0, 0, 1080, 1350, FIELD);                      // or image("photo | what it shows", "../assets/scene.png", -40, -120, 1240);
    grade("#121917", "#f9f5ec", {sat: -4});                                    // the picture takes the page's own black and white
    var a = text("headline | first words", "Runs on\nnothing.", 64, 72, {font: FACE, size: 156, leading: 150, tracking: -45, color: INK});
    text("body | when", "One litre.", 64, a.bottom + 48, {font: FACE, size: 30, leading: 40, color: INK});
    text("logo | brand", "Surahi", 1016, 1290, {font: FACE, size: 40, align: "right", base: true, color: INK});
    grain(4);
  });
x, y is where the letters begin, measured. text() also takes fit: 952 (letters exactly that wide), rotate, box: [w, h], base: true (y is the line the letters stand on), onto: [[x, y] × 4] (painted on a road or wall in perspective: the four corners, clockwise from the top left), worn: 40 (old paint), blend: "multiply" (ink on paper). Names begin with headline, body, cta, logo, product, legal or price where one fits, and end with [bleed], [overlap] or [faint] where a crop, a touch or vanishing letters are meant.
Shapes: shape("logo | rivets", [R(80, 80, 200, 90, 12), O(300, 80, 90, 90)], "#0b3d26") draws rectangles, ovals or SVG path data as one layer; rect and oval are its short forms. image(name, file, x, y, w, h) is cropped to fill that box; without h it keeps its height; {show: [x, y, w, h]} as the last argument lets only that part of the ad show it. group("name", function () { ... }) makes a folder.
Typeface: find_fonts.py "₹349 Mitti", beside check.py, lists installed families with every letter you need and the names to write.
[html]
- The generator's logo: Flow and Gemini print it a sixth of the short side in from the right and the bottom. Without Photoshop, place the picture so that it falls outside the canvas, or generate again.
- Other formats: generate again with the approved picture as the reference and change only the framing.
BUILD in HTML, one file per format. The size is in the name: designs/<direction>-1080x1350.html. Exact canvas, real web fonts, data-role="logo|headline|cta|product|legal" on those parts, data-bleed, data-overlap or data-faint where a crop, a touch or vanishing letters are meant.
[end]
Stories: no words in the top 14% and the bottom 35%. Then: check.py design <job>. Look at the picture it names last, and ask:
<FINISH>
