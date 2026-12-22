# Advertising Strategy for Social

## 1. Objective → creative approach

| Objective | What it must do | Copy load | CTA | Strong lanes | Typical formats |
|---|---|---|---|---|---|
| **Brand awareness** | be remembered, build distinctive assets | minimal (0–7 words) | usually none | concept, metaphor, type-led, cinematic | 4:5, 9:16, 16:9 |
| **Product launch** | make the new thing desirable and understood | headline + 1 line | soft ("Available now", "Discover") | product art direction, cinematic, product × type | key visual + carousel + story |
| **Teaser** | create curiosity, withhold | 0–3 words + date | none or "Coming [date]" | extreme close-up, crop, silhouette, cryptic type | sequence of 3–5 posts, stories |
| **Performance / conversion** | stop, explain, convert fast | headline + benefit + offer | explicit, single | high-impact performance, before/after, UGC-native, problem→solution | 4:5, 9:16, many variants |
| **Promotional / sale** | communicate offer clearly and urgently | offer is the headline | explicit | oversized numbers, type-led, modular product grid | 1:1, 4:5, story |
| **Festival / seasonal** | brand in a cultural moment without cliché | short | rarely | cultural insight, product transformation, visual metaphor | 4:5, story |
| **Topical / reactive** | speed + wit | a line | no | type-led, minimal metaphor | 1:1, 4:5 |
| **Product feature** | one feature, made vivid | headline + spec | optional | exaggeration, macro, split screen, demonstration | 4:5, carousel |
| **Carousel story** | earn swipes | per slide ≤10 words | last slide | sequential, panoramic, reveal | 1080×1350 × 3–10 |
| **Instagram Story** | thumb-stopping in 1–2s, vertical | large, short | swipe/link sticker area clear | vertical type stacks, full-bleed | 1080×1920 |
| **Reel cover** | promise the video | 2–5 word title | no | type-led on frame | 1080×1920 (centre-safe) |
| **E-commerce** | product, price, reason to buy | product name + price + benefit | explicit | product-centric, modular | 1:1, 4:5, catalog |

## 2. The scroll-stop
The feed decision takes well under a second, so something must break the pattern. Besides the tension moves in `styles.md`: a line that speaks to *me* in my words, a face or hands doing something, something unfinished (a crop, a reveal, a question), or stillness in a noisy feed. The idea must then resolve within 2–3 seconds, ending on the brand.

## 3. Message discipline

- **One message per ad.** Multiple selling points → carousel, or several ads.
- Headline = benefit or tension, not description ("Silence, at 120km/h" beats "Advanced noise-cancelling cabin").
- Brand present early (performance) or as the resolution (awareness).

## 4. Performance specifics

- 3–5 variants per concept, *one difference each* (picture, headline, offer, format), named by that difference. Never predict a result: `brand_memory.py result` says whether a real one is luck.
- Native-feeling creative (lo-fi, UGC-style, text-on-photo) often outperforms polished in performance; keep brand craft in type and colour even when "lo-fi".
- Offer clarity beats cleverness at the bottom of the funnel. Cleverness wins attention at the top.

## 5. Carousel structure

1. **Cover:** the hook; must work alone in feed.
2. **Turn:** surprise or escalate.
3–n. **Beats:** one idea per slide, visual continuity (consistent grid, a running element crossing seams).
Last: **resolution + brand + (CTA)**. Number of slides: 3–5 for ads, up to 10 for content.

**Give the swipe a meaning.** Ask what the gesture itself could be: climbing, unpacking, waiting, walking away; or make the seam the subject: a crack, a fold, a border, a door (glue test: every pot on one long shelf is broken exactly where two slides meet; bike taxi: every slide is the back of a stuck vehicle, and the bike slips through at the seams). Then the format carries the idea. Draw one wide picture, so a line or edge runs across each seam, and break that line once, at the turn or the arrival. Name the file by its slides, `<direction>-1080x1350x5` (`.jsx` for Photoshop, or `.html` with one `data-canvas` element `calc(var(--w) * var(--slides))` wide): `check.py design` cuts it, checks each slide and writes them side by side as `…-strip.png`. Change one thing per slide and keep the type still; give the first and last slide the same large type so the ending answers the opening. Check every slide alone: nothing important within about 60px of a seam.

## 6. Festivals and topical days
About 8 in 10 of 646 festival pins (16 Dec 2026) turn the product into the festival's symbol: kite, crescent, trunk, rakhi, tree, heart. It only says "we know the date". Instead:
1. List the **custom** in verbs and words: what people say, eat, wear, repair, avoid, and at what hour. Check it with a source and someone who keeps the festival.
2. Find the custom your product makes possible, or gets wrong. "Til-gul ghya, god god bola" (take the sweet, speak sweetly) becomes a hearing clinic's "A little louder."
3. Write it in the language the custom is spoken in. Colours and objects come from the custom (black is worn at Sankranti in Maharashtra), not from the symbol.
4. Nothing to add? Don't post. Never joke with a deity, a national symbol, partition or mourning.
Rows per festival: `knowledge-base/saturation-map.md`.

## 7. Campaigns
**One idea in one sentence**; everything is an expression of it. Plan by what people already know:

| Phase | They know | The ad |
|---|---|---|
| Teaser, 3 to 5 | nothing | the odd thing without its explanation, a date |
| Launch | something is coming | the whole idea, product and sender plain: key visual, carousel, Story |
| Sustain | the idea | new subjects under the same rule, each clear to somebody who saw none before |
| Topical | the idea and the day | only when that day fits the idea |
| Conversion | the product | the same look, the offer first |

**Fixed:** idea, language, type pair, margin, sender's place. **Free:** subject, word, field, format. Two audiences: change the situation and the words, not the system. A series fixes one rule and changes one thing; the third piece must surprise again. `campaign_check.py` finds drift.
**The loop:** ask for real weekly numbers. `brand_memory.py trend` tells wear from chance: worn means a new execution, seldom a new idea.

## 8. Platform behaviour notes
Instagram feed: 4:5 takes the most screen; the grid shows the centre 3:4. Stories and Reels: designed for sound off, 9:16, UI over top and bottom. TikTok: creator-led, hook at the top; a static ad should look like a frame worth screenshotting. LinkedIn: 1:1 or 4:5, data-led. Facebook: older audience, clearer message. X: 16:9 or 1:1, wit. Pinterest: 2:3 (1000×1500), with text that names the idea.
