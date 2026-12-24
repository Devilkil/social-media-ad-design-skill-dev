# Icons, marks, labels, tables: what they are for

From a study of 24 December 2026: 913 pins found by searching for ads *with* such elements, 366 of them ads worth keeping, each looked at and noted by one AI, its finish judged a second time. "Strong" is the share marked strong in idea and in finish. The searches asked for these elements, so the counts don't say how common they are, and shares from 18 to 63 ads are a hint, not a law.
See them: `pin_search.py --with icons` (or `lines, labels, numbers, badge, marks, route, table, screen, frame, pattern, drawing`), add `--trade`, `--strong`, `--board look.jpg`.

| Element | Ads | Strong | Where it earns its place |
|---|---|---|---|
| Drawing, diagram | 29 | 72% | the drawing *is* the picture: a tennis court whose lines are a floor plan; the plan held up so that its lines meet the finished house |
| Table, two halves | 18 | 61% | one question answered: ingredient and what it does in three rows; the rival as an empty outline against the real bottle; a calendar where only the days with something are lit |
| One route or line | 27 | 59% | it sets the order without numbers: four steps in the bends of a road; a line that starts in the logo and ends at the person |
| Hand-drawn marks | 31 | 58% | one ink, one gesture: a word circled with a remark beside it; a price struck through; one roof among hundreds marked with a pen |
| Lines to a part | 28 | 54% | two to four short claims, each line ending on the exact place; a line that winds round the tube so the labels belong to it |
| Badge, tag, sticker, seal | 25 | 44% | a real thing where it would really be: a price tag on a door handle, a sticker on fruit, a stamp on a card |
| Frame, window | 33 | 42% | cut from the brand's own shape, or the grid that holds the facts without boxes |
| Pattern | 20 | 40% | made of the subject's own signs, words sitting in the same grid |
| Label plates | 34 | 35% | sticky notes with the conditions of an offer; a label that is peeled off |
| Numbers, rows of facts | 45 | 33% | one number set as the headline; a column down the side the product leaves free |
| Icons with labels | 63 | 25% | see below |
| Parts of a screen | 28 | 25% | only when the screen carries the claim: one search field that the picture answers |
| None of these | 79 | 37% | a good picture and a clear line need nothing else |

**So icons are the element most often used badly.** The strong ones do one of four things:
1. Two to four in one row or one column on a shared edge, thin rules between them, strokes as thin as the letters, one colour. The fact is large, its label small.
2. Each stands exactly beside or above the thing it explains: three icons over three smears of cream.
3. The icon is the picture or the gauge: a bolt that fills like a level, the stops of a route as its signs.
4. It stands in the sentence in place of a word, as high as the capitals.

**Weak, again and again:** eight to ten facts; two rows of icons; icon tiles, badge, ribbon and contact bar together; a shield, a leaf or a tick that could mean anything; two styles or line widths; a box round every fact; icons for things the picture already shows; round "100%" seals that no shop would print.

**Choose the element from the fact:**

| The fact is | Try first |
|---|---|
| one surprising number, a price, a time | set it huge; or a circle drawn round it in one ink |
| two to four hard facts (hours, rooms, weight, range) | a row or column with icons, or without: figure large, label small |
| something about one part of the thing | a thin line from that part to a few words |
| a comparison, before and after | two equal halves, or a table with ticks and crosses |
| steps, a journey, an address | one route through the page, a pin, a hand-drawn map |
| an offer with conditions | a tag, ticket, receipt or note that would really carry it |
| what customers say | one real sentence, handwritten or marked with a pen, instead of five stars |

**Build it:** Photoshop: `icon`, `facts`, `callout`, `mark` in the kit (`references/editable-output.md`), all editable vector shapes. HTML: `icons.py --svg`. `icons.py "<facts>"` proposes names; 221 drawings under free licences (`scripts/icons-LICENSE.txt`). `design_validation.py` warns at more than five icons, icons too small for a phone, and text in more than three places.
Two such devices in one ad are one too many: of the 92 ads with two or more, 41% were strong, no more than with one (45%). Count again after building, then take one thing away.
