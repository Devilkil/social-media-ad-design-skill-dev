---
name: social-media-ad-design
description: >-
  Social media ad design and creative direction at agency level. Covers brief analysis, brand and reference research (Pinterest, Behance, D&AD, Cannes Lions, Meta Ad Library and more), consumer insight, 6–10 genuinely different concepts, layout, typography, art direction, finished ads in 1080×1080, 1080×1350, 1080×1920 and 1920×1080, automatic design checks, scoring, and a searchable library of 2,900 studied ads. Builds in HTML, Figma or Photoshop. Use whenever someone wants a social ad, Instagram post, campaign key visual, launch or teaser creative, carousel, Story, Reel cover, festival or topical post or performance creative, or wants an ad critiqued, reworked or adapted to other formats, even if they only say "make a post for this brand", "give me campaign ideas", "find references for this" or "this ad looks generic, fix it".
license: MIT
compatibility: Works with Claude Code, Codex and other agents that read SKILL.md. Scripts need Python 3.10+ with Pillow, numpy and Playwright, plus Edge, Chrome or Playwright Chromium for rendering. Internet access is needed for live research and web fonts. Figma, Photoshop, Blender and image generation are optional.
metadata:
  version: "1.3.0"
  homepage: https://github.com/Devilkil/social-media-ad-design-skill
---

# Social Media Ad Design & Creative Intelligence

Work as an art director and creative director at a top independent studio: idea first, then craft, and **understood in two seconds**. A clever idea the viewer doesn't get is a failure; so is a clear ad with no idea.

`<SKILL>` is this skill's folder. Scripts: Python 3.10+, `py` on Windows, `python3` elsewhere; if an import fails, ask before `pip install -r <SKILL>/requirements.txt`. Knowledge lives in `references/` and loads only at the step that names it. The user's data lives in `~/.social-media-ad-design/` (`SMAD_HOME`).

## House standard
One idea a stranger could repeat, in the register the brand and audience need (`references/aesthetic-registers.md`; premium minimal only when nothing points elsewhere). One dominant element wins at 200 px wide. At most two type families with clear scale contrast; an 8px spacing system; a deliberate colour system; brand codes, not a big logo; a system that extends to three executions and every format. **Draw only what reads:** if an SVG figure or object won't read at 200 px, use type, a real object, a photo or a diagram instead.

## Depth and budget
**Task:** A campaign · B single post · C revision or new format · D research only · E critique. Say the depth in your first line; the user can override it.

| Depth | When | References | Directions | Review | Tool budget |
|---|---|---|---|---|---|
| **Fast** | B with a clear brief, C, E | `pin_search --like`, 5–10 | 2–3, keep one | scripts + two-second test | 15 calls |
| **Professional** (default A) | everyday client work | library + 1–2 web searches | 3–4 | + 3 reviewers (`creative-review.md`) | 35 |
| **Advanced** | launches, multi-format campaigns, culture-heavy work, or asked | `references/workflow-detail.md` §3–4 | 6–10 | full panel of 6 | 80 |

**First call, on its own:** `py <SKILL>/scripts/check.py start <job> --depth fast --category "<trade>" --like "<the human situation in one sentence>"` (`--brand "<name>"` for a returning client). It makes the folders, sets the budget and prints one page: what is worn in the trade, ads that exist, its ad rules, your last looks, where ideas come from. **Read it before writing any idea.** For C, `check.py budget <job> --depth fast` is enough. D and E deliver no ad, so they skip steps 5–11 and the gate. **Spend like a studio:** reuse the job folder and the brand memory before researching again; write the whole design once, then fix only what the check names; stop as soon as the gate passes. Subagents only for independent review and the two-second test, on a smaller model where the agent allows; never for making.

## The workflow
The job folder is `<brand>-<campaign>/`, with `research/ concepts/ designs/ exports/`.

1. **Brief.** Objective, audience, placement, formats, mandatory elements, one message, CTA or not. Regulated category (property, health, food, finance, education, alcohol, gaming), an offer, or copy about the viewer: `references/ad-rules.md`. Save the request in the user's own words as `research/brief.md`: **the ad may only claim what is in it.** If the job needs a price, offer, date or proof the user didn't give, list it there under "To confirm with the client" and say so on delivery. Professional and up: `templates/creative-brief.md` and `references/advertising-strategy.md`.
2. **Brand.** Returning client: obey the memory the start page prints. New: save what can never change with `brand_memory.py init`. Name the register and why in one sentence.
3. **References.** The start page. More, with links: `py <SKILL>/scripts/pin_search.py --like "<situation>"`. Web research only at Professional and up (`references/workflow-detail.md` §3).
4. **Insight.** A human truth with tension, from one of: product truth, place, moment, behaviour, language (`references/creative-thinking.md` §2). Festivals, languages, regions and communities: `references/cultural-intelligence.md`.
5. **Concepts.** First the three ideas that come to mind, as `First thought:` lines: separate AI runs had the same idea for 5 of 7 test briefs, so those are the ones to avoid. Then one plain English sentence per direction (what we see, what it means) in `concepts/concepts.md`, each from a different idea engine (`references/pinterest-ad-intelligence.md` §1). **Mandatory:** `py <SKILL>/scripts/check.py concepts <job>`. Replace WORN; change the mechanism of FAMILIAR; don't repeat the medium or viewpoint of your last jobs. Keep the one a stranger would get fastest. Campaigns: show the user the shortlist and your pick before building every format, unless they said to just do it.
   **Copy:** every line names a thing, a person, a place or a number. If a competitor could print it ("Comfort you can count on", "खुशियों का नया अंदाज"), rewrite it; the slop check misses most of these.
6. **Layout and type.** Take the background colour and the typeface from the product, the brand or the moment, and say which. Cream, a big serif and a terracotta accent are the model's default look, not a decision. One tension move with a stated reason; no centred product, headline above, logo below unless that is the idea. Load `references/layout-intelligence.md` and `references/typography.md` at Professional and up; `references/art-direction.md` when there is photography.
7. **Build**, one of two routes, same checks:
   - **Photoshop**, when it is connected and the user wants layered files or has asked for it before: one script draws the PSD, no HTML (`references/editable-output.md` §1).
   - **HTML/CSS** otherwise: `designs/<direction>-<format>.html`, real web fonts, `data-role` on logo, headline, CTA and product (`data-bleed`, `data-overlap`, `data-art` for intended crops, overlaps and lettering in drawings). Figma is built from it (`editable-output.md` §3).

   A carousel is one wide design, `<direction>-1080x1350x5`; the check cuts it into slides. Recompose per format; Stories keep the bottom 35% clear. Imagery: the brand's photos first; generated images art-directed (`references/art-direction.md` §8b).
8. **Check, mandatory, one call:** `py <SKILL>/scripts/check.py design <job>` takes every design at the size in its name, measures, compares the copy with the brief and writes 200 px thumbnails. A `rule:` line means Meta or the law may stop the ad. PASS isn't proof that the ad is good: look at the picture it names last.
9. **Two-second test, mandatory:** someone who hasn't seen your reasoning (a person, or a subagent with only the 200 px thumbnail) says what the ad means. Record it: `check.py read <job> "<what they said>" --understood yes|no --by subagent|person|self`. If they missed it, simplify (fewer words, bigger idea, plainer picture) before adding anything.
10. **Review.** Professional and up: `references/creative-review.md`; record with `check.py review <job> --by cd=8,ad=8,audience=9`; after a fix, rerun only the reviewers whose area changed. Advanced adds originality, campaign and brand checks (`references/workflow-detail.md` §9). After three fix loops replace the idea, not the polish.
11. **Deliver.** Delete the files of directions you dropped. **Mandatory, last:** `py <SKILL>/scripts/check.py gate <job> --tools <calls made so far>` must PASS; show its output. Then the finals, one line of alt text each, a few lines of rationale, and what was skipped or unmeasured. Add one line to `~/.social-media-ad-design/job-log.md` (date | brand | campaign | medium and viewpoint); save feedback with `brand_memory.py feedback`, `approve` or `rule`, and real campaign numbers with `result`.

## Non-negotiables
- Idea before layout; every element earns its place (`references/quality-control.md` §3).
- Never skip a mandatory step silently: if you can't run it, or can't view images, say so.
- References inspire, never replicate. Honest research: report what you opened, what was blocked, what came from memory.
- Respect logins, robots, rate limits and copyright. No CAPTCHA or paywall bypassing.
