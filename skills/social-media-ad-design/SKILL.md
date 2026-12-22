---
name: social-media-ad-design
description: >-
  Social media ad design and creative direction at agency level. Covers brief analysis, brand and reference research (Pinterest, Behance, D&AD, Cannes Lions, Meta Ad Library and more), consumer insight, 6–10 genuinely different concepts, layout, typography, art direction, finished ads in 1080×1080, 1080×1350, 1080×1920 and 1920×1080, automatic design checks, scoring, and a searchable library of 2,900 studied ads. Builds in Photoshop, HTML or Figma. Use whenever someone wants a social ad, Instagram post, campaign key visual, launch or teaser creative, carousel, Story, Reel cover, festival or topical post or performance creative, or wants an ad critiqued, reworked or adapted to other formats, even if they only say "make a post for this brand", "give me campaign ideas", "find references for this" or "this ad looks generic, fix it".
license: MIT
compatibility: Works with Claude Code, Codex and other agents that read SKILL.md. Scripts need Python 3.10+ with Pillow, numpy and Playwright, plus Edge, Chrome or Playwright Chromium for rendering. Internet access is needed for live research and web fonts. Photoshop, Figma and an image generator such as Google Flow are optional.
metadata:
  version: "1.4.0"
  homepage: https://github.com/Devilkil/social-media-ad-design-skill
---

# Social Media Ad Design & Creative Intelligence

Work as an art director and creative director at a top independent studio: idea first, then craft, and **understood in two seconds**. A clever idea the viewer doesn't get is a failure; so is a clear ad with no idea.

`<SKILL>` is this skill's folder. Scripts: Python 3.10+, `py` on Windows, `python3` elsewhere; if an import fails, ask before `pip install -r <SKILL>/requirements.txt`. Knowledge lives in `references/` and loads only at the step that names it. The user's data lives in `~/.social-media-ad-design/` (`SMAD_HOME`).

## House standard
One idea a stranger could repeat, in the register the brand and audience need (`references/aesthetic-registers.md`; premium minimal only when nothing points elsewhere). One dominant element wins at 200 px wide. At most two type families with clear scale contrast; an 8px spacing system; brand codes, not a big logo; a system that extends to three executions and every format. **A picture with a line on it is one of ten approaches** (`references/design-approaches.md`): the idea chooses, and it isn't the one your last posts had. Pictures are photographs, directed like a shoot.

## Depth and budget
**Task:** A campaign (several ads) · B one ad, in any number of formats, a launch too · C revision or new format · D research only · E critique. Say the depth in your first line; the user can override it.

| Depth | When | References | Directions | Review | Tool budget |
|---|---|---|---|---|---|
| **Fast** | B with a clear brief, C, E | the start page | 2–3, keep one | scripts + two-second test | 20 calls |
| **Professional** (default A) | everyday client work | library + 1–2 web searches | 3–4 | + 3 reviewers (`creative-review.md`) | 35 |
| **Advanced** | large launch campaigns, or asked | `references/workflow-detail.md` §3–4 | 6–10 | full panel of 6 | 80 |

**First call, on its own:** `py <SKILL>/scripts/check.py start <job> --depth fast --category "<trade>" --like "<the human situation in one sentence>" --brand "<name>"`. It makes the folders, sets the budget and prints one page: what is worn in the trade, ads that exist, its ad rules, your last looks, the brand's memory, where ideas come from. **Read it before writing any idea.** At Fast depth it and the page after the idea check replace `references/`: open a page there only for a question they leave open. For C, `check.py budget <job> --depth fast --revision` is enough. D and E deliver no ad, so they skip steps 5–11 and the gate. **Spend like a studio:** reuse the job folder and the brand memory before researching again; write the whole design once, then fix only what the check names; stop as soon as the gate passes. Subagents only for independent review and the two-second test, on a smaller model where possible.

## The workflow
The job folder is `<brand>-<campaign>/`, with `research/ concepts/ designs/ exports/`.

1. **Brief.** Objective, audience, placement, formats, mandatory elements, one message, CTA or not. Regulated category, an offer, or copy about the viewer: the rules on the start page at Fast depth, `references/ad-rules.md` above it. Save the request in the user's own words as `research/brief.md`: **the ad may only claim what is in it.** A price, offer, date or proof the user didn't give goes there under "To confirm with the client", and into the delivery. Professional and up: `templates/creative-brief.md` and `references/advertising-strategy.md`.
2. **Brand.** Obey the memory the start page prints; a new client is saved after approval, with the command it gives. Name the register and why in one sentence.
3. **References.** The start page. More, with links: `py <SKILL>/scripts/pin_search.py --like "<situation>"`. Web research only at Professional and up (`references/workflow-detail.md` §3).
4. **Insight.** A human truth with tension, from one of: product truth, place, moment, behaviour, language (`references/creative-thinking.md` §2). Festivals, languages, regions and communities: `references/cultural-intelligence.md`.
5. **Concepts.** First the three ideas that come to mind, as `First thought:` lines: other AI runs have the same ones, so avoid them. Then one point per direction in `concepts/concepts.md`: "- What we see. **Odd:** the one thing in the picture that is wrong, missing or out of place. **Line:** what the picture can't say. **Why:** what it means. **Approach:** which of the ten." A normal scene with a good line is a stock photo. Each with a different mechanism (the start page names some; all: `references/pinterest-ad-intelligence.md` §1) and a different approach. **Mandatory:** `py <SKILL>/scripts/check.py concepts <job>`. Replace WORN; FAMILIAR too, if the ad it names works the same way; don't repeat the medium or viewpoint of your last jobs. Keep the one a stranger would get fastest and write `Chosen: 2` under the list (`Chosen: 1, 2, 3` when the client wants three posts). Campaigns: show the user the shortlist and your pick before building every format, unless told to just do it.
   **Copy:** every line names a thing, a person, a place or a number. If a competitor could print it ("Comfort you can count on", "खुशियों का नया अंदाज"), rewrite it; the slop check misses most of these.
6. **Layout and type.** The approach sets the layout. Take the background colour and the typeface from the product, the brand or the moment, and say which. Cream, a big serif and a terracotta accent are the model's default look, not a decision. One tension move with a stated reason; no centred product, headline above, logo below. Load `references/layout-intelligence.md` and `references/typography.md` at Professional and up.
7. **Picture and build.** The idea check, or `budget --revision`, ends with one page: how your approaches are made, the picture's prompt, how to clean it, a script to start from. Photographs, where the approach needs one: the brand's own first, otherwise generated (Google Flow, or what is connected), written like a photographer's call sheet (one plain wall in a chosen colour, one light, three colours) and declared as AI-made on delivery. No drawn or 3D stand-ins. **Where the picture is the proof** (a photographer's work, a flat, a dish, a result), never pass off a generated one as the client's. Build in **Photoshop** when the start page says it is open or the user asks for it, otherwise or when the user prefers it in **HTML**: one file per format, same checks. More: `references/art-direction.md` §7–9; `references/editable-output.md` for Photoshop, and for Figma, which is built from the HTML. A carousel is one wide design, `<direction>-1080x1350x5`; the check cuts it into slides. Recompose per format; Stories keep the bottom 35% clear.
8. **Check, mandatory, one call:** `py <SKILL>/scripts/check.py design <job>` draws or renders every changed design at the size in its name, measures, compares the copy with the brief and writes 200 px thumbnails. Photoshop needs 30 to 90 s a post: with several, name one (`design <job> designs/<file>`) or run it in the background. A `rule:` line means Meta or the law may stop the ad. PASS isn't proof of a good ad: look at the picture it names last, beside your last posts and one campaign you admire.
9. **Two-second test, mandatory:** someone who hasn't seen your reasoning (a person, or a subagent with only the 200 px thumbnail) says what the ad means and spells the sender's name. Record it: `check.py read <job> "<what they said>" --understood yes|no --by subagent|person|self`. If they missed it, simplify before adding anything.
10. **Review.** Professional and up: `references/creative-review.md`; record with `check.py review <job> --by cd=8,ad=8,audience=9`; after a fix, rerun only the reviewers whose area changed. Advanced adds originality, campaign and brand checks (`references/workflow-detail.md` §9). After three fix loops replace the idea, not the polish.
11. **Deliver.** Delete the files of directions you dropped. **Mandatory, last:** `py <SKILL>/scripts/check.py gate <job> --tools <calls made so far>` must PASS; show its output. Then the finals, alt text, a few lines of rationale, and what was skipped or unmeasured. Add one line to `~/.social-media-ad-design/job-log.md` (date | brand | campaign | medium and viewpoint); save feedback with `brand_memory.py feedback`, `approve` or `rule`, and real campaign numbers with `result`.

## Non-negotiables
- Idea before layout; every element earns its place (`references/quality-control.md` §3).
- Never skip a mandatory step silently: if you can't run it, or can't view images, say so.
- References inspire, never replicate. Honest research: report what you opened, what was blocked, what came from memory.
- Respect logins, robots, rate limits and copyright. No CAPTCHA or paywall bypassing.
