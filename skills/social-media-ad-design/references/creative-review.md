# Creative review

Load in step 10 at Professional and Advanced depth, whenever the user asks for an independent review, and for a critique. Whoever made the work remembers its intentions and sees them in the result: judging is somebody else's job.

## 1. What a reviewer gets
`check.py design` writes `exports/<ad>-close.png` for every ad: the whole, the size of a phone tile, a squint, six delicate places at full size, and the measures no eye can take. One look at it replaces seven. A reviewer gets **that sheet, the brief in one paragraph, and `references/judging.jpg`**, and nothing else: not the concept, not the reasons, not the other reviews. (The brand guardian also gets the brand memory.)

## 2. What strong, halfway and weak look like
`judging.jpg` shows twelve ads of our own. None is good because it is minimal, loud, symmetrical or quiet: the strong ones have four different looks.

| Ad | Why it works, or where it stops |
|---|---|
| **S1** earplug in a shehnai | One object that shouldn't be there tells the story; the line only points at it. One light, three colours, and the shadow is part of the drawing |
| **S2** Papa, chai | The letters suffer what the reader's father suffers. Take the type away and nothing is left: the form is the idea |
| **S3** Khali | Sixteen beats, and the silent ones are missing. Loud, full, no empty space, and still one rule you can find |
| **S4** How to bottle rain | A page you want to read: the numbers sit on the things they name, so picture and text need each other |
| **H1** Surahi | A good thought (bottle beside a dead socket), but a dramatic wall, a ledge and a moody light sell mood instead. The eye reads "pottery" |
| **H2** the same story as S4 | The picture shows two of five steps, the text explains the rest alone. A nice page with a decoration in the corner |
| **H3** Save me the bottom pot | The insight is true and local. The pot is drawn where appetite needs a photograph, and nine spoons are eight too many to see at tile size |
| **H4** 1/10 | Read in half a second, forgotten in two. Any brand with a number could run it: big type is not yet an idea |
| **W1** clock | The first picture everyone has for "gone by eleven", on the cream, serif and terracotta every machine picks, with a web button |
| **W2** bed from above | A shape has to be decoded before the message can start. If a viewer asks "what is that?", the ad is over |
| **W3** loaf and pint | Two half-ideas glued together (toast? glass?), a coupon fighting the headline, three typefaces |
| **W4** two receipts | Everything is evidence, nothing is first. Small print carries the only fact; the headline shouts something else |

## 3. Who reviews
Choose by what the ad is made of. Professional: creative director, audience reader and the **one** craft reviewer it depends on. Advanced: everyone whose area the ad touches.

| Reviewer (`--by`) | Judges | Hunts for |
|---|---|---|
| **Creative director** `cd` | The idea in one sentence, ownable, extendable? | two ideas in one ad; the first idea everybody has; a picture that only illustrates the line; a line that explains the picture; a rival could sign it |
| **Audience reader** `audience` | Two seconds as the target viewer, from the phone-size view alone | what it says, who it is from (spell the name), what they would do, what confused them |
| **Art director** `ad` | Order, composition, colour, crop | edges that nearly line up (read the measures); margins that differ for no reason; two things of equal weight; shapes that just touch each other or the frame; a dead corner; a crop that cuts the point off |
| **Typographer** `type`, when letters carry the ad | Voice, spacing, sizes | uneven gaps between letters, a pair that collides or gapes; one word alone on a last line; a line break that splits the sense; two sizes almost alike; straight quotes; a wrong or missing glyph (₹, ’, matras); stretched or fallback letters |
| **Photographer** `photo`, when a picture carries it | Is it more than correct (`check.py pick` 1–4)? Light, material, truth | a subject that only stands in a scene; shadows that disagree or are missing under a thing; a pale or dark rim round a cut-out; a size or perspective that can't be; doubled, melted or missing parts; hands; unreadable lettering on objects; plastic skin; noise or sharpness that differs between parts |
| **Copy chief** `copy` | Every line needed, specific, in the brand's voice | clichés, AI phrasing, a claim nobody could check |
| **Strategist** `strategy` | Does it move this audience to this aim? | a benefit nobody asked for; the reason to act now missing or false; an ask that doesn't fit the aim; a message that needs the caption |
| **Culture and risk** `culture` | Fit and safety | stereotypes, sacred things, rules (`ad-rules.md`), another reading of the line, an invented name that already exists in the trade |
| **Brand guardian** `brand` | The brand memory and the campaign | runs `brand_memory.py check` and `campaign_check.py` |

## 4. The prompt
```
You are the {reviewer} on an ad review. You did not make this work and owe the maker nothing.
Open {ad}-close.png. Before you read on, write what you saw in the first two seconds and what it wants from you.
Brief: {one paragraph}. You judge: {judges}.
1. Facts, whoever you are: every number, price, name, count, date and its weekday against the brief and against each other; any claim the brief doesn't make; does the picture show what the words say?
2. Hunt. Go through every crop and the measures under them, looking for: {hunts for}. List each fault with its place (crop letter or position). Only what you can point at; write "none" if there is none.
3. Compare. Open judging.jpg. Which ad there is this one closest to in quality? Say what it does better and what worse than that one.
4. The one change that would lift it most: the element, why it hurts, the change. If it is strong, say what must not be touched.
5. Score your area from 1 to 10. The strong row is 8 to 9, halfway is 6, weak is 3 to 4.
```
**With subagents:** one per reviewer, in parallel, each with this prompt only; the audience reader on the smallest model. **Without:** write each review before reading your own notes again and report "reviewed by the maker, not independent".

## 5. Put it together
- A named fault that is really there gets fixed whatever the score says; look at the place before you change anything, reviewers also see faults that aren't there.
- **Strong is a verdict too:** say why and stop. When every version is halfway, reject them all and ask for another idea; the least bad is not a choice.
- The audience reader decides "clear". A culture or fact concern stops delivery until it is answered.
- Show the user disagreements, not an average.
- Record: `check.py review <job> --by cd=8,type=7,audience=9` (`--blocker "…"` for a stop). The gate wants the creative director, the audience and a craft reviewer at Professional, all of them at Advanced, nobody below 7 and no blocker. Several posts: the lowest score counts, and that post gets fixed.
- After a fix, rerun only the reviewers whose area changed, with their last review and what is different now. Three rounds, then replace the idea.
- **Passing every automatic check says nothing about whether the ad is good.** If it sits in the halfway row, say so and offer the stronger direction instead of polishing it.
