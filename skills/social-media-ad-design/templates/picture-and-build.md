Next: the picture, then the build. This page is enough for one ad (all of it: references/art-direction.md §7–9, references/editable-output.md §1).

PICTURE. The brand's own photographs come first. Where the picture is the proof (a photographer's work, a flat, a dish, a before and after), a generated one is a false promise: use theirs, or make it plain that the scene is staged, and write "replace with your own" in the delivery note.
Generated, with Google Flow or whatever is connected (ask before anything that costs money): two at a time, 4:5 first, original size. Whole sentences, in this order: picture type and place · who or what, doing what · the one thing that is wrong, missing or out of place, with its count, position and size (a third of the frame) · one light source that explains it · camera height, distance, lens · three marks of wear · two quiet colours · the bare wall, sky or road where the words go · "no text, no logos". Say the odd thing as a fact, never "surreal" or "8k".
Look at full size: fingers, twins, made-up lettering, a real maker's badge, religious marks of the wrong community, hard joins. Then as a thumbnail: if the odd thing doesn't read at 200 px, make another picture before any layout. If two tries lose the idea, simplify the picture, not the wording. While a generator works, choose the typeface and write the scripts. An error after it has started is often only the download: look among the project's pictures (Flow: flow_assets, flow_download) before generating again.
[photoshop]
- Clean it: check.py photo <job> <picture> --fill corner --name scene   (the generator's logo out, nothing around it touched; writes <job>/assets/scene.png and a sheet to look at)
- Story from a post: check.py photo <job> <job>/assets/scene.png --grow 1080x1920 --at 0.5 --name scene-story   (--at 0 keeps the old picture at the top, 1 at the bottom). Only plain wall, sky or ground grows well; otherwise generate again with the approved picture as the reference and change only the framing.
BUILD in Photoshop, one script per format. The size is in the name: designs/<direction>-1080x1350.jsx
  $.evalFile(File("<SKILL>/scripts/photoshop_kit.jsx"));
  ad($.fileName, function () {
    image("photo | what it shows", "../assets/scene.png", 0, 0, 1080, 1350);
    var a = text("headline | first words", "SOLD OUT BY 11", 80, 96, {font: "Anton-Regular", fit: 920, color: "#f6efe0"});
    text("body | when", "Baked once,\nat 5 am.", 80, a.bottom + 32, {font: "MonaSans-Bold", size: 44, leading: 54, color: "#f6efe0"});
    text("logo | brand", "Mitti", 80, 1220, {font: "Anton-Regular", size: 56, color: "#f6efe0"});
  });
x, y is where the letters begin, measured. text() also takes align, tracking, rotate, box: [w, h], base: true (y is the line the letters stand on), onto: [[x, y] × 4] (painted on a road or wall in perspective: the four corners, clockwise from the top left), worn: 40 (old paint), blend: "multiply" (ink on paper). Names begin with headline, body, cta, logo, product, legal or price where one fits, and end with [bleed] or [overlap] where a crop or a touch is meant.
Typeface: find_fonts.py "₹349 Mitti", beside check.py, lists installed families with every letter you need and the names to write.
[html]
- The generator's logo: Flow and Gemini print it a sixth of the short side in from the right and the bottom. Without Photoshop, place the picture so that it falls outside the canvas, or generate again.
- Other formats: generate again with the approved picture as the reference and change only the framing.
BUILD in HTML, one file per format. The size is in the name: designs/<direction>-1080x1350.html. Exact canvas, real web fonts, data-role="logo|headline|cta|product|legal" on those parts, data-bleed or data-overlap where a crop or a touch is meant.
[end]
Stories: no words in the top 14% and the bottom 35%. Then: check.py design <job>
