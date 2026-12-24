# Ten ways to make a post

Load before layout. The page printed after the idea check already holds the sections for your directions.

"A picture with a line on it" is one way out of ten. When every post uses it, a feed looks generated, however good each picture is. **Let the idea choose the approach**, give every direction a different one, and don't repeat the last two jobs' unless the brand runs a series.

| What the post has to do | Look here first |
|---|---|
| Launch or show a product | product photograph, conceptual |
| Be remembered, make one point | conceptual, typography-led, minimal |
| Justify a price, explain how | editorial |
| Mark a birthday, keep regulars | storytelling |
| Fill an event | experimental, typography-led |
| Sell what can't be seen (a service, a sound, care) | typography-led, visual treatment |
| Reach people who don't care yet | conceptual, mixed media |
| Run every week, cover many items | design system |

**What strong work shares.** Medians of 120 admired posts and seven of our own that looked generated (December 2026):

| | Calm, without detail | Covered by its three commonest colours |
|---|---|---|
| Still life | 70% | 60% |
| Editorial | 42% | 55% |
| Type | 46% | 57% |
| Japanese and Korean graphics | 45% | 73% |
| Luxury and fashion | 30% | 37% |
| Mixed media | 31% | 57% |
| **Ours that looked generated** | **17%** | **28%** |

Read the table as a warning, not as a target: ours were busy without a rule. A full page works when one rule orders it (`photo-direction.md` §1). Type is usually huge and tight or small and quiet. The idea sits in the object or in the treatment, not in the caption.

*Kit* lines are for `photoshop_kit.jsx`; capitals are your decisions. In HTML build the same structure. *Seen* is an example, not a template: never reuse it.

## typography-led
**For** a message that is a sound, a word, a number or something people say out loud. No picture.
**How:** the letters do what the line says: fade, crowd, stretch, lose a part, count. The longest line runs exactly from margin to margin, tracking -35 to -50. One face with a voice, one field, one ink, at most one tint; everything else at least six times smaller.
**Fails as** a slogan set large: if nothing happens to the letters, there is no idea yet.
**Kit:** `text("headline | papa [faint]", [["P", {color: TINT}], "apa,"], 64, 72, {font: FACE, fit: 952, tracking: -38, color: INK})`: each part can have its own colour, face and size. `[faint]` allows letters that are meant to vanish while the rest reads.
**Seen:** a hearing clinic sets "Papa, chai." with P, p and ch almost gone, the consonants age takes first.

## editorial
**For** a price to justify, or a true story, process or list worth 40 to 80 words.
**How:** a magazine page. Four columns (left edges 60, 310, 560, 810) and everything hangs from them; one picture that runs off an edge and covers less than a third; a large light title that crosses the picture's edge; figures as ornament; text of 27 to 30 px. The page colour comes from the picture's wall. Facts only, checked at a source.
**Fails as** grey text in boxes, a picture that decorates, "VOL. 01" props.
**Kit:** `image("photo | clay", FILE, 386, -62, 752, null, {show: [560, 0, 520, 762]})` shows one window of a picture. Break narrow columns by hand (`\n`).
**Seen:** an attar maker prints the five honest steps of "How to bottle rain", each number beside the real pot, pipe or flask, and ends "Or open ours."

## conceptual
**For** being remembered. The product goes where it doesn't belong, or one thing is swapped.
**How:** one object on one coloured field, one hard or low light, one long shadow. The odd thing has the purest colour and is large: crop until the object runs out of the frame. The line is dry and leaves the last step to the reader.
**Fails as** a scene with five props, two jokes at once, a line that explains the picture, an object parked in the middle.
**Kit:** a picture larger than the canvas: `image("photo | shehnai", FILE, -236, -196, 1400)`.
**Seen:** a giant earplug in the bell of a shehnai: "New hobby next door?"

## minimal
**For** a product whose effect is a state: dark, quiet, clean, cool, light.
**How:** 70 to 90% of the frame is one tone with real texture in it (cloth, plaster, paper, water). One event near an edge. One sentence of 55 to 65 px; brand and product on one line at the foot. With a time or a price, a face whose figures can't be misread.
**Fails as** an empty gradient with a logo in the middle, or as small texts in every corner.
**Kit:** `grade("#0c0a0b", "#fff3dc", {sat: -38})` gives the picture the page's own black, white and quietness.
**Seen:** a room as dark as night, a hand lets in one blade of sun. The headline is only the time: "11:40 a.m."

## storytelling
**For** loyalty, birthdays, anything that took time.
**How:** the same thing shown three times. Only facts change, and the reader adds them up. Show traces, not people: a third spoon, a red crayon. The headline names the series, not the feeling.
**Fails as** "memories", hugging families, an ending somebody explains.
**Kit:** `turned(x, y, .2, function () { text("receipt [art]", LINES, x, y, {font: TILL, size: 28, color: INK, blend: "multiply", opacity: .9}); })` prints on a photographed card or receipt; figures go on their own right-aligned layer.
**Seen:** three receipts from one café table, the oldest yellow and nearly faded: a coffee; two coffees and a cake; then warm milk and a crayon. "Table six, so far."

## experimental
**For** music, dance, sport, craft, data: whatever has a rhythm or a rule of its own.
**How:** draw the subject's real rule, count by count. Two inks and paper, overprinted, with grain. The pattern breaks once, and the headline stands in the gap. Check the rule at a source: every insider sees a wrong count.
**Fails as** shapes that mean nothing.
**Kit:** loops of `O(x, y, w, h)` in one `shape()` per ink, the second ink with `blend: "multiply"`, then `flecks(4); grain(5);`.
**Seen:** the sixteen beats of Teental as a score in which the left hand rests for four. Those four stay empty; the words stand in one line below.

## mixed media
**For** two worlds that meet: city and farm, past and present, hand and machine.
**How:** each world in its own material, one printed in a single ink, one cut out in full colour (without the white rim every collage app draws); three materials at most. One piece is far too big and leaves the frame. The offer sits on a scrap of paper.
**Fails as** stickers spread evenly, torn paper as decoration.
**Kit:** `image("photo | flats", FILE, 0, -146, 1442, null, {halftone: [5, 45, 200, 1.35], ink: INK, blend: "multiply"})`. `check.py photo <job> <picture> --cut 120,300,600,900=tomato` cuts objects out; `snip("tomato [bleed]", "../assets/tomato.png", -96, 560, 600, {paper: PAPER, rotate: -4, edge: 11})` places them.
**Seen:** one real tomato vine grows down a block of flats printed in blue, as tall as the building; "Farm, fourth floor" stands on the roof like a sign.

## visual treatment
**For** a change nobody can photograph: forgetting, ageing, noise, speed, trust.
**How:** one picture, one process, in steps the eye can follow: copied, folded, melted, scanned. The headline goes through the same process. The page around it is calm and has exactly the paper's white.
**Fails as** glitch, grain or duotone put on like a filter.
**Kit:** the same picture in strips with `show`, each with a harder `grade(DARK, PAPER, {curve: [[52, 16], [84, 140], [116, 253]], clip: true})` and more `flecks()`.
**Seen:** a portrait photocopied from its own copy, seven times: "Each telling loses a little."

## product photograph
**For** an object that is handsome, new or proudly cheap.
**How:** light made for its material (`photo-direction.md` §5), one exact angle, and a set that makes the argument: a single prop, a rich still life with ranks, or strict symmetry for a classic house. It touches something real. Colours start from the product's. Darken the wall behind the words, as a printer burns in a sky; never a box.
**Fails as** podium, splash, petals, a glow behind a floating pack.
**Kit:** `rect("shade | wall", 0, 0, 1080, 560, ["#17211cb0", "#17211c00"], {angle: -90})` in the wall's own dark, then `grain(4)` over everything.
**Seen:** a clay water bottle on a steel counter, damp and beaded, beside a socket it doesn't need: "Runs on nothing."

## design system
**For** a series: a course, a menu, weekly posts, many items.
**How:** one rule, one grid, one face. One thing changes, and the colour pair with it. Make four at once: if the fifth would take long, the rule is wrong. Each frame works alone.
**Fails as** one template with other photographs, or four ideas in four frames.
**Kit:** `designs/<name>-1080x1350x4.jsx` with one function called four times, or one script per post and the shared parts in `designs/words.jsx`.
**Seen:** the dot of the i leaves the word and shows what it means: in, behind, beside, without.

## Before you call it finished
1. **Crop.** Does anything leave the frame, or does everything sit politely inside it?
2. **Edges.** Count the left edges: two are a layout, five are an accident.
3. **White and black.** The page's and the picture's are the same.
4. **Take one thing away.** Better? Leave it out.
5. **The last three posts side by side** (`campaign_check.py --varied`). Headline in the same corner, same kind of background or letters, all of it left-aligned, every line one dry sentence with a full stop? Change the next one: a question, only a time or a price, a title without a full stop, or small words because the picture is the headline.
6. **Between two campaigns you admire, at the same size:** what is smaller, softer or more timid in yours?
7. **Somebody who didn't make it checks the facts.** Does the picture show the very things the words name? Does each date fall on the right weekday, and what else is that day known for? Does a business of an invented name exist in the same trade? In our ten posts their maker had missed one of each.
