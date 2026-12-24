# Layout Intelligence

Composition is argument. Choose the layout that makes the idea land; never the one that's easiest.

---

## 1. The default nobody decided
**Centred product, headline above, logo below** reads as "ad" before it reads as an idea. Symmetry chosen for ceremony, authority or a straight-faced joke is strong, and then exact to the pixel.

## 2. Fundamentals for small screens

- **One first read.** At 375px wide in a feed you get one. A big element (3:1 or more), a rhythm, a colour or a crowd that obeys one rule can give it.
- **Optical vs. mathematical centre.** Optical centre sits ~3–5% above geometric; heavy elements need more space beneath.
- **Edges are active.** Cropping at the frame edge creates tension and implies a world beyond. Margins of 0 (full-bleed) or generous (≥6% of width) — the middle (2–3%) looks accidental.
- **Reading path:** focal point, message, brand; never end on legal copy.
- **Tension.** Unbalanced, oversized, close, interrupted, or so exact that it hums. Calm that nobody made is invisible.

## 3. The idea whole, then contact and one light
Eight ads rebuilt with walls, haze, bevels, reflections and a thinner idea lost 7 of 8 blind comparisons. With idea and big letters back and only honest shadows added, they won 7 of 8. So:

1. **Nothing may cost the idea.** Every word of the sentence, all 24 chocolates, the letters at full size. Count what the line promises: a judge found 17 rows under "eighteen hours".
2. **Weave, don't stack.** The leg goes through the O, the word is crushed by the burger, the headline is printed on the sail, the shoe carries the name. Paint on a photographed wall takes its perspective and shadow: `light()`, then `lit()`. Two of these beat ten effects.
3. **Contact.** What stands has a narrow dark line at its foot, softer further out. What flies throws its shadow on letters and wall behind, all shadows to one side. It also parts white cloth from cream letters; tinted like the ground, not grey.
4. **The ground is lit, not filled:** a little brighter towards the light, about 13 of 100 steps in 24 strong ads. Whoever notices a gradient has found a fault.
5. **No effect instead of light.** Bevel, mirror image, glow round a face, rain laid over a dry coat: the first thing judges name. A generated cut-out with a halo is repaired or left out.

Two hue families, the accent 2 to 5%, one grain over everything. Plain colour stays right for pure type and drawing. `scripts/scene.py` draws walls, shadows; `put()`, `lit()`, `behind()`, `bend()` join them (`editable-output.md` §1).

## 4. Every element by decision
Nothing sits where it sat last time. In 1,077 strong ads the line was smaller than in 2,496 others, the logo lower, the ground more often a real place (`knowledge-base/placement-and-pictures.md`). For each, one sentence of reason:

- **Logo, by its role.** On the thing itself (bottle, shoe, sail), following its slope and weave; split where the picture is split; the last word of the reading path; a seal on the frame. About 16% wide, sharing an edge with something.
- **Request:** a plain button in the block with name and price, saying what happens ("Book a test ride"). As the last row of a timetable, or on a price tag, only where that thing is really there: buttons drawn as batteries and labels weren't recognised by blind judges.
- **Type** follows what it lies on. The word with the point is never cropped; if somebody stands before it, its tops stay free.
- **Text in two places,** three at most, on one edge: headline, and one block. Ads with text in four to seven places lost to calmer ones.
- **Icons, numbers, marks, tables** only for facts that decide, two to four (`knowledge-base/graphic-elements.md`).
- **Space** in one large piece. Outer margin 5 to 11%.

For several ads, `campaign_check.py exports/*.layout.json --varied` names what repeats.

## 5. Archetypes
When, how, and what goes wrong.

| Layout | For | Mind |
|---|---|---|
| Swiss grid: flush left, rules, numbers | clarity, authority | cold without one human piece |
| Asymmetric: heavy mass against small dense type | energy with order | counterweight too weak |
| Oversized word or number | the message is the hero | a poster without a brand |
| Copy as image | a truly sharp line | needs great copy |
| Modular grid, one module breaks it | range, menus | catalogue |
| Broken grid | editorial energy | no grid was there to break |
| Cinematic: a moment, title-card type | emotion, launches | the brand gets lost |
| Product hero: exact angle, decided set | a beautiful new product | packshot boredom |
| Extreme close-up | material, food, beauty | unrecognisable |
| Split: the seam is the message | contrast, before and after | cliché |
| Layers: type between ground and subject | depth | mud |
| Full-bleed photograph | a strong picture | overlays to save a weak one |
| Negative space, 60 to 85% | luxury, quiet | empty without precision |
| Diagonal from the subject itself | speed, pour, slope | decoration |
| Forced perspective | scale as joke or claim | must convince as a photo |
| Magazine cover | fashion, people | parody |
| Brutalist | streetwear, culture | careless |
| Collage under one rule | youth, music | chaos |
| Photo meets drawing | plan and reality | a gimmick without meaning |
| Type in the scene, product through type | cars, events, food, launches | wrong light, kitsch |
| Frame in a frame: mirror, window, keyhole | the familiar made new | confusion |
| Sequence, panorama | carousels | slide 1 must work alone; no face on a seam |
| Dense editorial with one large anchor | menus, events, finance | unreadable without the anchor |

## 6. Grids for social formats

All dimensions in px at 1080 width.
- **Margins:** 64 (6%) standard; 88–108 luxury/editorial; 0 for full-bleed.
- **Columns:** 6 or 12 columns, 24px gutters for structured layouts; 4 columns for type-led.
- **Baseline:** 8px baseline grid; set leading to multiples of 8.
- **1080×1080:** square tolerates central weight least — push off-centre.
- **1080×1350 (4:5):** the feed workhorse — 25% more height than square. Use the extra height for a vertical reading path.
- **1080×1920 (9:16):** design inside the safe zone (see §8). Vertical stacks, tall product, type in the upper-middle third.
- **1920×1080 (16:9):** cinematic; works for YouTube, LinkedIn, X, display. Lateral reading path.
- **Other platforms** (any size works: put it in the file name, `…-1000x1500.html`): Pinterest 1000×1500, taller gets cut off in the feed; LinkedIn 1200×1200 or 1200×628, and 4:5 only on phones (both read on the platforms' own pages, 22 December 2026). X 1200×1200 or 1200×628 (its older help page; the current one couldn't be read, so check it).
- **A phone shows every ad about 390 points wide, whatever its pixels.** 24px type on a 1080-wide ad is 43px on a 1920-wide one. The validator scales its limits with the width; do the same with margins and type.

## 7. Recomposing across formats (never stretch)
1. Name the **non-negotiable relationship** (the product cutting the headline) and keep it in every format.
2. Re-anchor elements to the new ratio; don't scale the whole thing.
3. **9:16:** crop the image tighter rather than shrinking it; move type into the safe zone and make it larger. **1:1:** tighten, drop a line. **16:9:** rebuild sideways, subject one side, type the other.
4. Export every format and look at them side by side.

## 8. Safe zones by placement (keep text and logos inside)

Checked 2026-12-15. Platforms change these, so recheck for a high-stakes delivery.
- **Instagram Stories and Reels ads (1080×1920):** Meta asks for the top 14% (≈270px), **bottom 35% (≈670px)** and 6% each side (≈65px) empty: no text, logo or key element. Safe: x 65–1015, y 270–1248, not the old 20% (Meta Ads Guide).
- **TikTok in-feed (1080×1920):** keep text inside x 120–960, y 240–1260, and 180px clear on the right beside the buttons. A third party's measurement of TikTok's templates; overlay the official template for paid work.
- **Compose for it:** in 9:16 the picture can fill the frame, but the message lives in the middle half. Put the type high and let the image run down under the interface.
- **Export size:** Meta recommends 1440px wide (1440×1800 feed, 1440×2560 Stories and Reels). Design at 1080 and export with `render.py --scale 1.3334`.
- **Feed 4:5 / 1:1:** no platform UI over the image, but Instagram's profile grid shows only the centre 3:4 (measured on live profiles, December 2026). A 4:5 post loses 34px each side (safe x 34–1046); a **1:1 post loses 135px each side** (safe x 135–945). Keep text ≥64px from edges.
- **Reel cover:** the grid shows the centre 3:4 (y 240–1680) at a third of the size: title and subject inside it, all type 40px or more. Crop and look before delivering.
- `design_validation.py --placement` encodes these values.

## 9. Layout decision procedure
1. Say the idea in one sentence. What must be seen first?
2. `check.py sketch` puts the lines on the photograph in several faces and places; without a picture, three archetypes as grey blocks.
3. Keep the one that reads in under a second. Write the reason in one line.
