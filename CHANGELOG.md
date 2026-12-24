# Changelog

Versions follow [Semantic Versioning](https://semver.org). A major version changes how you install or call the skill, a minor version adds something, and a patch fixes something.

## [1.13.0] - Unreleased

The designer's own taste leads. No skill beat 1.10.0, 1.11.0 and 1.12.0 in blind comparisons, each time in the score for the idea, and a person who saw the ads of 1.11.0 with their labels preferred those without. The lean version was tried on four new briefs: two of four, 5 of 12 votes. Not better than no skill yet, but no longer clearly worse.

### Added
- **`find_fonts.py "your words" --sheet faces.png`** draws the ad's own words in 48 installed typefaces that differ as much as possible, upright and italic; `--page 2` shows the next. Every designer of the trial had written such a sheet alone.
- **`arch` in the Photoshop kit:** a wordmark whose lower edge arches over a head, held below the point where the middle letters fold (a designer's RACKETT had read RACKFTT).

### Changed
- **One ad starts with one page** (`check.py start --depth fast`): the trade's ad rules, the brand's memory, what judges said about finished ads, and how to build. What is worn in the trade, which ads exist, the form for ideas and the idea check now belong to Professional and Advanced depth, or to `--study`. In 1.12.0's trial the maker had crossed out "Your own door. One long table." as a first thought; "Quiet upstairs. Company downstairs." then beat it.
- **Gone from the guides:** "avoid the first three ideas", "when two are left, the plainer one", "only one of the two may be clever", "text in two places", "start with one family".
- **New in them:** another expressive typeface for every ad beside a quiet one, one graphic thing made from a fact and big enough for a phone, colour with courage, a line that says what these people have done or heard for months, the product with its name on it; no captions squeezed into gaps, no sentence cut in two around a head, no name, facts and button lined up on a dark fade.
- **`SKILL.md` is a quarter shorter** and has six steps for one ad.

### Fixed
- **`check.py sketch` stopped at one font the browser couldn't read.** It leaves that one out and names it.
- **Waiting for Photoshop** is reported every half minute, with the seconds. It was said once, then silence.
- **Facts for icons:** each once, in its shortest wording, and also in words ("three weeks", "cut level E", "free estimate").
- **False alarms:** "text places" counted a button apart from the block it stands in, and warned at four; type sizes counted the name and the price.
- **An idea nobody chose stops nothing.** The gate failed over a worn idea although another one had been built.
- **Indian ad rules for ads elsewhere.** A house in Melbourne got the RERA rules. The brief's currency and places decide now.

## [1.12.0] - Unreleased

**Tried on 24 December 2026 on three briefs 1.10.0 had lost 0 : 3, against the same ads made without a skill: one brief of three, 3 of 9 votes.** Clearer (8.0 : 7.3), weaker in idea (7.3 : 8.4).

### Added
- **The tie.** Cover the headline: if a stranger would ask why the picture is there, one added thing must answer, made from a fact of the brief and standing on what it is about: the hours left above each head, the price in pen on the sheet they hold, half the line above the water and half below. The start page, the idea form, the layout page and the design check ask for it. In the comparison of 1.11.0 the ad that had it won five of six briefs.
- **`check.py design` and the gate read "Must be on it: ..." in the brief** and stop when a button, a number or a price from that list is missing. An ad without the button its brief asked for had passed every check. Something in brackets behind an item takes it out.
- **`find_fonts.py --hand`** lists installed handwriting that looks like a pen or a marker, not like a wedding card.
- **Saturation rows** for tyres and cinema.

### Changed
- **`check.py sketch` sets every other headline large,** also over quiet texture such as a ceiling or water. Before, all of them stood small in the same calm corner.
- **Layout:** the photograph fills the page; a bar, a fade to black or a colour panel under it is the layout every ad has. The price is the second thing people read.
- **Several jobs in a row:** the page after the idea check prints only what is different for the second and third (12.6 KB, then 6.8 and 5.6).

### Fixed
- **False alarms:** "copy load" when the brief itself demands five things; "mirror-symmetric" when only the photograph is; a dark photograph taken for a product on black.
- **A price one pixel larger than the small print** no longer passes as prominent.

## [1.11.0] - Unreleased

Icons and other graphic elements, headline sketches on the real photograph, calmer layouts. **Judged on 24 December 2026 against no skill, and it lost, more narrowly than 1.10.0:** one brief of six, 7 of 18 votes, most of them close. Its ads scored higher in craft and clarity, lower in idea.

### Added
- **Icons and hand marks:** 221 line icons (Lucide and Feather, free licences) and 20 marks drawn by hand, such as circle, underline, arrow, tick and price tag, in `scripts/icons.json`. **`icons.py`** finds the ones that say a fact ("12 hours, 4.8 kg, free delivery"), reads them out of a brief, and prints SVG. A feeling gets no icon.
- **Kit `icon()`, `mark()`, `facts()` and `callout()`:** live vector icons in Photoshop, marks that go round, under or through a price, two to five facts in a row or a column, and a thin line from a part of the product to its label. `shape()` draws lines and dashes.
- **`check.py sketch`** (`sketch.py`) puts several headlines, each in another typeface, on the real photograph, in its calm places, with name, price and button in one block. Choose there, before anything is built.
- **366 ads with graphic elements:** icons, tables, routes, labels, numbers, badges. 41 strong property ads instead of 3. **`pin_search.py --with icons`** finds them, `--refs` makes a board of chosen ads.
- **[graphic-elements.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/skills/social-media-ad-design/knowledge-base/graphic-elements.md):** which element suits which fact, and how often strong ads use it well. Icons are the element most often used badly.
- **The page after the idea check** names three strong ads of the trade to look at, the facts in your brief an icon could carry, and leaves out how to generate a picture when you brought photographs.
- **Two notes in the design check:** text in more than three places, and icons that are too many or too small.

### Changed
- **Clear first, then clever.** An idea needs a fact only this brand can state; something odd in the picture is welcome, no longer required. The headline is the plainest of six.
- **Calmer layouts:** one headline and one block with name, price and a plain button; colours from the photograph, one accent.
- **Every "strong" mark was judged again** for its finish alone: 269 of 1,346 fell. The figures in placement-and-pictures.md are new.

### Fixed
- **Trades:** a retirement home got insurance rules, "food" showed pet food first, "motorcycle", "smartphone" and "tax accountant" weren't known to the library search.
- **`find_fonts.py --family`** failed without letters to look for.
- **Kit `image()`** puts a picture with a clear border exactly where it is told with `whole: true`.
- **Photoshop looked frozen** while it was busy: after 30 seconds the check says what it is waiting for.

## [1.10.0] - Unreleased

The library has 6,114 studied ads instead of 2,907, and says of each one where things stand and what kind of picture it is. **Judged on 24 December 2026, and it lost:** on six new briefs the ads made without the skill won four, with 14 of 18 votes. No new dependencies, and the guides didn't get longer.

### Added
- **3,207 ads**, each with trade, idea and search words; 1,129 are marked strong, with why they work. 1,692 come from boards of the first study that only had a run note, 1,515 from newer searches.
- **Placement and picture for 6,111 ads:** the ninth of the page where subject, headline and logo stand, their size, what the headline lies on, the kind of picture, shot, light and ground. Brightness, colours and letter height are measured. Three older entries have lost their picture.
- **`pin_search.py`** filters by `--trade`, `--subject`, `--headline`, `--logo`, `--look`, `--bright` and `--strong`. `--where` counts where things stand. `--board` now draws hits from the web, so it works without a local library.
- **The start page** shows two strong ads of the trade, with why they work and how they are laid out, beside four older ones.
- **[placement-and-pictures.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/skills/social-media-ad-design/knowledge-base/placement-and-pictures.md):** what is usual, trade by trade, and what goes with strong ads. Their line is small twice as often (17% against 8%), and their logo stands at the foot more often (41% against 26%).

### Measured
- **60 ads described twice, the second time blind:** subject in the same or the next ninth in 95%, headline always, photographic or drawn in 98%. The kind of shot and the light agreed only in about 6 of 10, so the search calls them rough. All figures: [research.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/docs/research.md).

### Fixed
- **`concept_check.py` called unusual ideas worn once the library had doubled:** with twice as many ads, two everyday words (house, street) meet by chance. A match now needs a real share of both the idea and the ad. On the 93 labelled ideas: 32 of 39 unusual ones pass as fresh (30 before) and none of the 15 repeats does, as before. Of the 39 worn ones 30 are still called worn, but 7 instead of 5 pass as fresh.

## [1.9.0] - Unreleased

Letters that belong to the place in the photograph. Made after studying eight tutorials and 589 more pins, and tried on six new ads in Photoshop. **Not judged yet:** no blind comparison has been made, so nothing here claims better ads, only that these things can now be done. No new dependencies, and the guides didn't get longer.

### Added
- **`scene.py` `light()`:** takes the shadows, folds and plaster out of a photograph and leaves the ground's own colour behind, also behind a figure standing before it.
- **Kit `lit()`:** lays that light on a painted word or a printed name, which stays live text. On one ad the two calls gave the same picture as the hand-made layers (mean difference 0.5 of 255).
- **`[glow]` in a layer's name** for light the letters give off themselves, such as a scoreboard's.

### Fixed
- Letters with a glow were measured against their own glow: amber lamps on black were reported at 2.2:1.
- `onto` stopped with "Numeric value expected" for a single letter on a surface seen nearly straight on.

## [1.8.0] - Unreleased

Made after the person who ordered eight ads called them "too bad". They were rebuilt until blind judges preferred them, and only what won went into the guides. No new dependencies, and the guides didn't get longer.

### Measured
[Run 9](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/benchmark/results.md): the same eight ads, five versions, AI judges who didn't know which was which.
- **More varied places for logo, type and button alone: lost, 3 ads to 5.** (One judge.)
- **Walls, haze, bevelled letters, reflections and rain: lost, 1 to 7.** (One judge.) The ideas had got thinner and the effects stood in for light.
- **The ideas whole again, big letters, product and letters woven together, one honest shadow: won, 7 ads to 1**, 17 of 24 votes from three judges (6, 4 and 7 of 8; chance 0.07). The football ad still loses to its first version.
- **Beside two real, much-saved ads of the same trade** ours came first three times, second twice, last three times.
- **A prompt form written as a table (`'what one sees' AS field`)** with our seven rules drew level with the form of 1.7 (4 to 4); the bare table lost to it (1 to 7). The table replaces the old form because it also asks for the instant and the depth of the place, not because it makes better pictures.
- **People on Run 8:** the maintainer was undecided between the guides of 1.6 and 1.7 (4 to 4), a group of friends preferred 1.7 (6 to 2).

### Added
- **`scene.py`:** a wall lit from one side, a floor, the shadow of a cut-out on either, crumbs of the thing itself. Numbers, not a generated picture. The kit's `put()` lays each piece where it belongs.
- **Photoshop kit:** `behind()` (a leg through an O), `bend()` (a label round a bottle, a pressed word), `arrow()`, and the options `tall` and `outline`.
- **`campaign_check.py --varied`** for separate ads: names a logo, request, headline spot, typeface or margin that repeats in too many of them.

### Changed
- [layout-intelligence.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/skills/social-media-ad-design/references/layout-intelligence.md) §3 and §4 are new: the idea whole, then contact and one light; every element by decision.
- `picture_prompt.py` writes the table form. Prompts in the older form are still read.
- An echo of a line that can be read elsewhere may fade, and somebody may stand before a letter when the layer says `[faint] [overlap]`. Both used to fail.

### Fixed
- A table without its heading in pinterest-ad-intelligence.md, and two references to sections that had moved.

## [1.7.0] - Unreleased

Judgement instead of house style. The guides no longer prescribe one light, one accent, calm space or an odd event; they say what each choice does and when it fits. No new dependencies, no new scripts, and the guides are no longer than before.

### Measured
[Run 8](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/benchmark/results.md), for the first time against votes by people (Wikimedia Commons), and an [audit](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/docs/visual-audit-2026-12-23.md) of what the skill can see.
- **First pictures:** the new guide won 6 of 8 briefs against 1.6, lost 1, tied 1 (chance 0.13; votes 22 to 10). In 24 of 32 judgements its picture was more in the client's own world, in 4 the old one.
- **Seeing:** the model puts the people's favourite first in 18 of 24 contests. With our critic's page it does no better.
- **Criticism against another try, same number of pictures: lost, 2 briefs to 4.** Both new ideas that reached the judges won, all three corrections lost.
- **On finished ads criticism pays:** four ads corrected after one review got 14 of 16 blind votes against their first versions.
- **What people turned down,** the critic still calls strong in a third of the cases.

### Added
- **Lessons know how far they reach.** `picture_prompt.py log --holds once|generator|trade|general`; `general` needs `--tested`, `generator` the model's name. `brand_memory.py promote --trade` keeps a rule for one trade once two of its clients have shown it, and the start page shows it only there.
- Four [examples](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/docs/examples.md) for clients with loud, classic, opulent and hand-printed worlds.

### Changed
- [photo-direction.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/skills/social-media-ad-design/references/photo-direction.md) is written anew from 25 contests: what winners had and the others didn't, seven kinds of picture including plain product, abundance and openly built worlds, light by purpose with one to four sources, colour as relations.
- **After a criticism:** a correction for one thing, ordered with a measure ("half as large, it fits the empty cup"). A frame that loses the product or its point means a changed prompt and a fresh picture; an ordinary picture, another idea.
- `check.py pick` asks what the frame is built from and what the average picture of the subject would look like. If none is strong, choose none.
- 20 fixed rules in eight guides became choices: centred and symmetrical layouts, several typefaces, more than one accent, CGI, crowded frames.
- "All text centred" is no longer called a fault when symmetry is the idea.

## [1.6.0] - Unreleased

Photographs in which something happens because of the product. The old picture recipe is gone: in a blind test it did worse than no advice at all. No new dependencies, and the guides didn't get longer.

### Measured
[Run 7](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/benchmark/results.md) compares photographs alone, one picture per prompt, judged blind by two AI models. Every brief and every prompt is published.
- **Twelve fresh briefs, guide frozen before.** Against a simple order form without a guide: 7 won, 4 lost, 1 tied. That can be chance. After criticism and a second picture for the six weakest: 8 won, 1 lost, 3 tied (chance 0.04), with 18 pictures instead of 12.
- **The first version of this guide drew level, 5 to 5.** It asked for a story every time, and a comparison one can read at a glance often beat it. The guide now asks for both and takes the clearer one.
- **Our own recipe was the problem.** One smooth wall, one light, three quiet colours: prompts written without any guide beat it 6 briefs to 2, with 4 ties.
- **What professionals did and we didn't:** build a scene for the picture. 34% of 56 professional pictures had one, 10% of our 60. Distance, angle and light were alike.
- **Repair what a stranger would notice, replace what is weak.** One of four small repairs was better for all four judges, three ended level. Four new pictures for the weakest took 15 of 16 votes against the first ones.
- **An attached reference is rebuilt,** down to the cracks in its wall. Described in words, it gives a picture of its own.
- **Tried and left out:** a ten-step checklist for the critic, enlargements for the critic, and automatic measures for grain, tilt and skin.

### Added
- **One form for every picture prompt.** `picture_prompt.py new` writes a clause per decision, from CONCEPT to OUTPUT, and what earlier pictures taught. `check` finds gaps, contradictions and a repeated picture before it costs anything, `log` keeps wins and failures. 41 experiments are in it.
- **Higgsfield with Nano Banana 3** beside Google Flow. Its pictures carry no logo.
- **A picture memory per client.** `brand_memory.py feedback ... --picture scene.png` keeps what the client took and refused; the next job starts with a board of both.
- **Twelve industries from work we looked at:** the picture everybody in the trade already has, and what goes on in the good ones.

### Changed
- [photo-direction.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/skills/social-media-ad-design/references/photo-direction.md) is new: strike the obvious picture, choose a verb, make the product the reason, clear the stage, put the calm part where the scene has one. It replaces three versions of the old recipe.
- `check.py pick` asks what happens in a picture and whether the product keeps its own promise. Then it wants one fault, why it hurts, and the sentence that puts it right, or nothing. Three rounds at most, and the client hears what couldn't be reached.
- The warning about crowded pictures no longer recommends a plain wall.

## [1.5.0] - 2026-12-23

Finds ideas that already exist in other words, compares your product with your own photo, builds campaigns in Figma and looks at ads close up. No new dependencies.

### Measured
Every test, with its data and the numbers that didn't improve, is in [docs/roadmap-1.5.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/docs/roadmap-1.5.md).
- **The ads:** on twelve briefs nobody had worked with, four blind AI judges put 1.5 above the same model without a skill nine times and never below it. v1.3.0 and 1.4.0 were no better than no skill. [All results](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/benchmark/results.md), no human votes yet.
- **The same idea in other words:** 60 studied ads were retold with other words, another picture or in another language. The original was among the first eight suggestions 93% of the time, before 3%.
- **A changed product:** 49 of 50 stretched, recoloured, covered or redrawn packs are stopped, and 48 of 48 harmless changes pass. There was no check before.
- **Reading less:** a question to the guides returns about 280 words instead of a whole guide, and had the right rule for 30 of 30 questions.
- **Figma:** 14 of 14 older HTML ads arrive as editable frames with one call each. Six lose nothing; for the others the script names what is missing.
- **Tried and taken out:** a rule that every page takes its form from the idea, and a stop until a second idea was built. Both sounded right, and neither made better ads in the next blind test.
- **Not better:** reviewers found 17 of 20 planted faults, before 16. They also list more small faults on good ads, and cost as much as before.

### Added
- **`check.py product`.** Put the client's product photo into `assets/client/`. Every check compares the ad with it and stops when the pack was stretched, recoloured, covered or redrawn.
- **Ideas compared by meaning.** Each direction also says itself in 20 to 40 other plain words. `check.py concepts` then shows the studied ads that may work the same way.
- **A close-up of every ad.** `check.py design` writes one sheet: whole, phone size, squinted at, and its letters, edges and joins at full size.
- **`check.py pick`** waits for a generator's new pictures and lays them side by side with what to look for. It also finds pictures that arrived before it began to wait.
- **Three faults the judges saw and no check did:** a letter whose tail is cut off by the box of the next line (web pages and Photoshop files), dark small print on grey stone that passes the contrast formula and may still drown (a warning), and an offer set as the smallest line of an ad that sells an offer.
- **`guide.py "<question>"`** answers with the one rule or table row that fits.
- **Eighteen visual languages**, from Swiss and quiet Japanese to neo-brutalist, modern Indian, data-driven and loud retail: what each believes, how to build it, what it is wrong for and how the fake looks.
- **Nine reviewers, chosen by what the ad depends on,** with twelve strong, halfway and weak examples on one picture to compare with.
- **Figma from one script.** `layer_spec.py --script figma` builds every format of a campaign: live text, colour variables, text styles, the sign-off as a component with a variant per format. Then it reads the file back and reports what differs.
- **A profile per client:** position, audience, photographs, type, layout, culture, limits, and what may change.
- **Learning with proof.** `brand_memory.py lessons` groups what clients said. A remark becomes a rule for everybody only after three jobs of two clients and a test, and can be retired.
- **Wear from real numbers.** `brand_memory.py trend` says whether an ad is wearing out, has no trend, or has too few clicks to tell.
- **Campaign planning:** teaser, launch and sustain, what stays and what changes, and what to do with results.

### Changed
- One guide to visual languages replaces `aesthetic-registers.md` and `premium-minimal.md`. The guides are shorter than in 1.4.0, and a test keeps them so.
- Prices and offers need 32 px or more, and lowercase letters set too loosely are named.
- One letter that sinks into the picture is named with its place, however long the line is. Before, a letter was 2% of the ink and nobody heard of it.
- When Photoshop runs short of memory and writes noise instead of an export, the ad is exported again. Before, the design got the blame.
- Text fitted to a width keeps the line spacing you asked for. Before, the spacing shrank with the letters and lines could land on top of each other. The check now stops lines printed over each other.
- Older Photoshop designs find the drawing kit again after the skill was updated or moved.
- A design script you changed but didn't draw again is named. Before, its old PSD passed as "unchanged".
- `find_fonts.py` leaves out trial versions that only say so in their style, such as Mont Heavy DEMO.
- "Brand awareness, no offer" in a brief no longer brings up the rules for offers.
- `check.py start` refuses a placeholder instead of a trade, and `render.py` says that a rendered ad isn't a checked one.
- Pages with many small texts are checked much faster: 13 seconds instead of 84 for a wall of 120 numbers. A fault that many lines share is said once.
- SVG text fitted with `textLength` is no longer called hidden.
- The review sheet asks six questions instead of adding up ten scores.
- The benchmark briefs are split by brand into development, validation and held-out.

## [1.4.0] - 2026-12-22

Ten ways to make a post instead of one, ads with photographs built in Photoshop, and a final check that holds. **Update if you use v1.3.0:** its gate could be passed without doing the checks (below).

### Measured
The full record of every audit round is in [docs/audit-2026-12-22.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/docs/audit-2026-12-22.md).
- **The final check:** 8 or more of 11 attempts to pass it without the work got through in v1.3.0, none do now.
- **The look:** strong ads leave 30 to 70% of the picture calm. Our seven earlier ads left 17%, the ten new posts 55%.
- **Speed:** one format in Photoshop takes 17.2 s instead of 28.3 s.
- **Not better:** the one direct comparison took 83 calls with the skill and 49 without. No human judges yet, except the owner.

### Added
- **Ten design approaches:** typography-led, editorial, conceptual, minimal, storytelling, experimental, mixed media, visual treatment, product photograph and design system. Every direction names one, a set can't share one, and the next job is told which ones you used last. [One post for each](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/docs/examples.md).
- **A photographer's call sheet for generated pictures:** one plain wall in a chosen colour, one light, two or three colours, wear on the subject and not on the wall.
- **Treatments in Photoshop:** film grade, halftone, one-ink pictures, scissors-cut edges, paper flecks, soft shadows. `check.py photo --cut` takes objects out of a picture.
- **Photoshop without HTML.** With Photoshop open on Windows, `check.py design` draws a short script as a new PSD with live text, vector shapes and named layers, exports it and runs the same checks as on a web page. No connector is needed. It never builds over a file you changed by hand.
- **Photographs.** The main picture is a photograph: the brand's own first, otherwise generated (Google Flow, or what is connected). `check.py photo` takes the generator's logo out with Generative Fill, removes stray objects and makes a Story out of a post. The pictures stay AI-made, and the skill says so in the delivery note.
- **Words on a surface.** Live text can be laid on a road, a wall or a van seen at an angle (`onto`) and wear like old paint (`worn`).
- **`check.py start`.** One page before any idea: what is worn out in the trade, what is rare, ads that exist, its ad rules, your last looks.
- **Ideas need something odd.** Each direction names the first thoughts it avoids and the one thing in its picture that is wrong, missing or out of place. Approaches that live from type don't need it.
- **Ad rules.** A sourced page on what Meta rejects and what Indian property, fund, insurance, coaching and health ads need, with notes from the check. Not legal advice.
- **`find_fonts.py`.** Installed typefaces that have every letter the ad needs (₹, Hindi, accents).
- **Weekdays.** `check.py design` names the weekday of every full date in the copy: one of our own posts had a festival from Sunday to Tuesday.
- Carousels from one wide design; safe zones for LinkedIn, Pinterest and TikTok sizes.

### Changed
- The gate ties every result to the file it was made from. An ad changed after its check, a picture no check has seen, an offer the brief doesn't contain or an open blocker of a reviewer stops the delivery.
- What the client forbids ("never say 50% off") no longer counts as permission.
- One look at all formats on one picture instead of one per format.
- The call budget of a job is a note, not a failure.
- 3D has its own page, read only when the brief asks for it.
- The model's default look (cream, a big serif, a terracotta accent) has to be argued for.
- `check.py design` warns about a crowded picture without a colour plan. It would also have warned about 1 in 6 of the strong ads we studied, so it only warns.

### Fixed
- **The gate of v1.3.0 could be passed without the work:** 8 or more of 11 attempts got through, among them a design changed after its check. The README of that version promised otherwise.
- **Stories named by size were drawn and passed at 1080x1350** in v1.3.0.
- A blocker of one reviewer vanished when anyone else reviewed; raising the budget cancelled the reviews; `.htm` pages and text after 200 characters of a layer weren't checked.
- Contrast under film grain was read up to 10% too kind. Hindi vowel signs cut off at the edge weren't seen.
- `slop_check.py` called any JSON file clean and caught 18 of 80 stock lines; now 75 of 80, and 3 of 302 real headlines are flagged. On lines it has never seen it still finds few.
- Adding a second folder to the reference library wiped the earlier notes; a search without a token emptied the candidates file; the capture server accepted look-alike hosts.
- One line in a style sheet, or a picture set to load late, could make the checker hang; damaged exports, wrong files and briefs in other encodings now get a plain message.
- A ₹ or Hindi line garbled by a wrong text encoding ("â‚¹150") went unnoticed.
- A Photoshop script edited while it was being drawn counted as drawn, and the old picture passed as the new one.

### Known limits
- The Photoshop route was tested on Windows with Photoshop 2027 only. Generative Fill needs an Adobe account and may use its credits.
- All judges so far were AI. Whether the start page leads to better ideas is not proven.
- The claims and rule checks read words. They can't see what a picture promises.
- Lines set too close together, and copies pasted into a Story about half the time, go unnoticed.

## [1.3.0] - 2026-12-19

A speed, clarity and reliability update.

### Measured
Blind test on four briefs, three AI judges, 12 votes ([details](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/benchmark/results.md)):
- v1.3 was picked 7 times, v1.2 twice and the same model without the skill 3 times. Clarity rose from 6.5 to 7.8 and craft from 6.2 to 6.9.
- Against v1.2, total tokens fell 9% and time fell 31%. The skill's extra cost over the plain model fell 62% in tokens and 48% in time.
- **Not improved:** tool calls (41 against 38), and idea scores, which are level with v1.2 and the plain model. The targets of 30–50% fewer tokens, 40–50% fewer tool calls and half the time were not met in total. No human judges yet.

### Added
- `check.py`: one call renders, validates and runs the slop checks, and skips unchanged files. `gate` refuses delivery when a required check is missing or failed, the job is over budget, or a budget is set and no usage was logged.
- Photoshop: stable layer ids, coloured words kept inside one text layer, drawings placed as one artwork layer (`render.py --art`), images scaled to their box, and `ps_plan.py fidelity`, a pixel comparison with the approved render.
- `concept_check.py --embed`: optional multilingual matching with a model you already have. Never downloads one. Not yet measured.

### Changed
- `SKILL.md` is less than half as long. The detail moved to `references/workflow-detail.md`, which Fast depth doesn't load.
- Photoshop revisions cover tracking, leading, alignment, text box, opacity and images, and hide removed layers instead of deleting them.
- `job_cost.py` shows unmeasured usage as n/a, not 0.
- Concept files can use numbered lists or plain lines, not only `-` bullets.

### Fixed
- Test runs on `main` were cancelled when GitHub had no free macOS runners. Newer pushes now replace older runs.
- Changing text in Photoshop dropped coloured words; revisions now restore them.

### Known limits
- The Photoshop route was tested in Photoshop 2027 on Windows, not on a real Mac.

## [1.2.0] - 2026-12-18

### Added
- Three depths (Fast, Professional, Advanced) chosen from the brief, with research, direction and review budgets and an early stop. The task types (campaign, post, revision, research, critique) stay as before.
- `ps_plan.py`: native Photoshop through [photoshop-mcp](https://github.com/alisaitteke/photoshop-mcp) (MIT, Ali Sait Teke). Turns an approved render into the exact tool calls (live text, smart objects, named layers), keeps unsupported steps out of the plan, verifies the layers Photoshop reports, and revises only changed layers.
- `slop_check.py` now looks at rendered images: violet default palettes, colour-to-colour gradients, mirror-symmetric templates, glow and oversaturation.
- `job_cost.py`: tokens, tool calls, time and cache hits per job; cost only from your own price list.
- Image analysis is cached by content hash, so studied images are never analysed twice.
- Figma build and verification rules; revision-only reviews in the panel.
- 100 benchmark briefs with a 10-brief regression set; cost is now part of the benchmark score.

## [1.1.0] - 2026-12-18

### Added
- `concept_check.py`: checks whether an idea is already common, by meaning, against 2,907 studied ads and the overused ideas for the category. Also flags directions in one set that are too alike.
- `slop_check.py`: flags generated-looking copy (elevate, "where X meets Y", lists of three adjectives, emoji) and styling (purple gradients, glassmorphism, rounded cards, default fonts).
- `brand_memory.py`: remembers each client's fixed rules, feedback, rejected ideas and approved work between jobs, and checks designs against them.
- `campaign_check.py`: checks that the pieces of a campaign share one system (type, logo, colours, margins, formats).
- `layer_spec.py`: turns a rendered design into named, editable layers for Figma, and a script for Photoshop.
- `pin_search.py --like`: search by meaning, not only keywords.
- Guides for ten aesthetic registers, cultural intelligence, an independent review panel of specialist agents, and editable Figma and Photoshop files.
- A photography route and type by register in the craft guides.
- A benchmark kit (`benchmark/`) for blind tests against work made without the skill.
- A token budget per mode in `SKILL.md`.

### Changed
- Premium minimal is no longer forced on every job: the skill chooses a register from the brand, audience and idea.

## [1.0.0] - 2026-12-16

First stable release.

### Added
- Installs as a Claude Code plugin, a Codex plugin, or with `npx skills`.
- An 11-step workflow with five modes, from quick post to full campaign.
- 13 design and strategy guides, including 29 idea engines and a map of overused ideas in 78 categories and festivals.
- A library of 2,907 studied references from Pinterest and Behance, as links and notes.
- 21 scripts for research, rendering, design checks and originality checks.
- A Photoshop build route next to HTML and Figma.
- Documentation, example ads, automatic tests and contribution guidelines.

### Changed
- References you add, your job log and extra feeds now live in `~/.social-media-ad-design/`, so updates don't erase them.

[1.5.0]: https://github.com/Devilkil/social-media-ad-design-skill/releases/tag/v1.5.0
[1.4.0]: https://github.com/Devilkil/social-media-ad-design-skill/releases/tag/v1.4.0
[1.3.0]: https://github.com/Devilkil/social-media-ad-design-skill/releases/tag/v1.3.0
[1.2.0]: https://github.com/Devilkil/social-media-ad-design-skill/releases/tag/v1.2.0
[1.1.0]: https://github.com/Devilkil/social-media-ad-design-skill/releases/tag/v1.1.0
[1.0.0]: https://github.com/Devilkil/social-media-ad-design-skill/releases/tag/v1.0.0
