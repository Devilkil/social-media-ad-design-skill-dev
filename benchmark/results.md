# Results

## Run 1, 18 Dec 2026
Three briefs (B1 bakery, B2 bike-taxi, B3 term insurance) from `briefs.md`, one feed post each. Six fresh makers on the same model and renderer: three with the skill (mode B), three without any skill. Three blind judges on the same model: an art director, a creative director and an ordinary viewer.

| Brief | With the skill | Without | Picks (with–without) |
|---|---|---|---|
| B1 bakery | Loaf sliced into hours, the 11 am slice gone | Clock whose 5–11 wedge is a crust | 1–2 |
| B2 bike-taxi | "Reached office. Coffee still too hot." | Yellow route weaving through traffic | 2–1 |
| B3 insurance | Height chart where each mark is an excuse | Checklist with "term insurance" pushed 14 weeks | 2–1 |

**Total picks: 5 with the skill, 4 without.** Mean scores, with vs without: idea 8.0 vs 7.0, craft 7.6 vs 8.0, clarity 6.7 vs 8.7, brand 7.0 vs 7.0.

What it says: the skill produced more original ideas (judges called the alternatives "the usual picture for this category"), but they took longer to read. The fix in 1.1.0: mode B now ends with an independent two-second test.

Limits: three briefs, agent judges on the same model as the makers, makers skipped parts of mode B to save time. Not proof; a direction. Run it again with real people as judges.

The run also found a false alarm: `concept_check.py` called two good ideas WORN because they shared an audience (parents, office workers) with unrelated ads. WORN now needs two matches at 0.6 or above.

## Run 2, 18 Dec 2026: regression set, v1.2 depths
Four regression briefs (008 scooter, 013 mattress, 039 jollof seasoning, 066 craft beer). Eight fresh makers on the same model with the same 40-call budget; the skill chose its own depth (Fast on all four). One agent judged blind in three roles (art director, creative director, viewer); that is one evaluator's three views, not an independent panel.

| Brief | Picks (with–without) | Note |
|---|---|---|
| 008 scooter, Jakarta | 2–1 | "One day's petrol money lasts ten days" receipt, in Bahasa |
| 013 mattress, USA | 0–3 | the skill's maker skipped concept_check; its sprawling figure read as a blob |
| 039 jollof, Lagos | 3–0 | the only maker that ran concept_check and the reference search; "Save me the bottom pot" |
| 066 craft beer, Melbourne | 1–2 | close; the viewer preferred the skill's version |

**Total 6–6.** Mean scores with vs without: idea 7.5 vs 7.1, craft 7.0 vs 7.2, clarity 6.9 vs 7.3, brand 6.4 vs 6.4.

**Cost:** tokens 394,755 vs 339,110 (+16%), tool calls 38 vs 16, time 517 s vs 186 s. Most of the extra is render-and-validate loops; the validator caught real overlaps and clipped text each time.

What it says: across both runs the skill wins 11 picks to 10, gives better ideas and slightly weaker clarity, and costs more. It wins when its makers use the idea check and loses when Fast skips it. Change in 1.2.0: Fast now always runs `concept_check.py` and the two-second test.

## Photoshop, 18 Dec 2026
`ps_plan.py` was run step by step in Photoshop 2027 (Windows) through photoshop-mcp:
- Built a new 1080×1350 document with a locked background layer, two smart-object image layers and live text layers, all named as planned. The user's seven open documents were not touched.
- The plan's check found a placed image at 549 px tall against a 560 px box (placed images keep their own size), so the guide now says to scale it.
- Missing fonts (Young Serif, Nanum Pen Script) made Photoshop fall back to a default face and drop the colour and text box. `ps_plan.py --fonts` now stops before any layer is made, and `--font-map` substitutes. With an installed font the colour and wrapping were correct.
- A text box's y is its first baseline; the plan now uses that.
Not tested: Photoshop on macOS, the export recipes and the `revise` path inside Photoshop.

## Run 3: v1.3 vs v1.2 vs no skill (regression briefs 008, 013, 039, 066)

Same model makes each arm. v1.2 and no-skill outputs come from run 2; v1.3 was made fresh. Three independent blind judges each saw shuffled three-way sheets with no key: a creative director and an art director on a different model from the makers, and an audience reader on a small model. Twelve votes in all.

| | v1.3 | v1.2 | no skill |
|---|---|---|---|
| Picks (of 12) | **7** | 2 | 3 |
| Idea | 6.8 | 6.8 | 7.0 |
| Craft | 6.9 | 6.2 | 6.9 |
| Clarity | **7.8** | 6.5 | 6.8 |
| Brand | 7.1 | 6.6 | 6.6 |
| Subagent tokens | 360,493 | 394,755 | 339,110 |
| Tool calls | 41 | 38 | 16 |
| Seconds | 358 | 517 | 186 |

- **Token overhead** over no skill went from 55.6k to 21.4k, 62% less. **Time overhead** went from 331 s to 172 s, 48% less.
- **Tool calls did not fall.** Every maker now runs the mandatory concept check, design check and two-second test.
- **Clarity** is the gain: makers fix what check.py names, and an outsider reads the thumbnail before the gate passes.
- **Idea scores are flat** against no skill. The reader preferred the no-skill ads on 013 and 039.
- **Limits:** only four briefs, all judged by models. No human judges yet.

## Run 4, 22 Dec 2026: five makers, held-out briefs
Briefs nobody had worked with (031 running shoe, 023 sunscreen, 055 oat milk, 084 dentist), one post each, two client photographs per brief. Every maker was a fresh Claude Sonnet with the same task sheet, photographs and renderer, and at most 30 calls. Four blind judges (two Claude Sonnet, two Claude Opus) saw the five ads of a brief on one sheet, numbered in a new random order per judge, and ranked them. Counted with `compare.py`.

| Maker | Mean place | First of 16 | Last of 16 | Mean mark | "Looks generated" | Tokens | Calls | Minutes |
|---|---|---|---|---|---|---|---|---|
| **1.5** | **1.50** | **10** | 0 | **7.4** | **0** | 114,735 | 13 | 2.1 |
| no skill | 2.81 | 2 | 0 | 6.1 | 3 | 104,475 | 12 | 1.7 |
| v1.3.0 | 3.50 | 1 | 5 | 5.7 | 3 | 112,604 | 14 | 2.1 |
| 1.4.0 | 3.56 | 3 | 7 | 5.6 | 9 | 110,214 | 14 | 1.8 |
| another art-direction skill | 3.62 | 0 | 4 | 5.6 | 5 | 120,149 | 14 | 1.6 |

- **v1.3.0 and 1.4.0 were no better than no skill at all.** 1.4.0 was even called generated most often.
- One of the four 1.5 makers read the start page, wrote no idea list and worked from its own head. Its ad counts all the same.
- What the judges found in the 1.5 ads: a highlight cut the tail off a g, the product fact was a footnote, the offer was the smallest line. The first and the last are errors in `check.py` now.

## Run 5, 22 Dec 2026: is the improved version better?
From run 4 it looked as if the winner of every brief had a page that took its form from the idea (a list of wishes, a train indicator, a front page, a diagram). That became a rule for every direction, and four new held-out briefs tested it (019 and 044 wedding photographer, 045 mental-health app, 093 security firm). Same rules, four makers, four judges.

| Maker | Mean place | First of 16 | Last of 16 | Mean mark | "Looks generated" | Tokens | Calls | Minutes |
|---|---|---|---|---|---|---|---|---|
| **1.5 before the rule** | **2.19** | 5 | 2 | **6.9** | **0** | 116,893 | 14 | 2.2 |
| another art-direction skill | 2.31 | 4 | 3 | 6.8 | 4 | 116,074 | 12 | 1.4 |
| 1.5 with the rule | 2.62 | 5 | 6 | 6.4 | 4 | 115,620 | 13 | 2.0 |
| no skill | 2.88 | 2 | 5 | 6.4 | 3 | 107,304 | 13 | 1.3 |

- **The rule failed and is out again.** It won one brief clearly (a phishing report with nothing to report). It lost where eight small lines stood before the point, and where a tilted polaroid with script letters looked like a stock card. A pattern found in four results was mostly chance.
- Every maker built only one of its ideas, whatever the instructions said.
- The most frequent complaint, about all makers: small print that drowns in the photograph. Dark letters on grey stone at 5.9:1 pass the usual contrast formula. The check now also counts the steps of grey, on restless ground only: it warns about four of the 36 ads, three of them named by the judges, and about one of 97 older pages, wrongly: soft folds of a pink cloth measure the same as paving. That is why it warns and doesn't stop.

**Runs 4 and 5 together, eight briefs:** 1.5 against the other skill 5 won, 1 lost, 2 tied (chance 0.22; single judgements 24 to 8). The other skill against no skill: 1 won, 2 lost, 5 tied. 1.5 against no skill is under run 6.

**Limits:** the judges are models, two of them the model that made the ads. Eight briefs, one ad each. The brands are invented and the photographs AI-made. No people have voted yet. The makers had no image generator, so kites and pack labels were drawn, and judges saw that.

## Run 6, 23 Dec 2026: does a second idea help?
In runs 4 and 5 every maker kept the first idea it had written and built no other. So the check stopped until a second one was built and both lay side by side. Four validation briefs tested that (022 street-food festival, 046 electric car, 074 rice, 082 public library). Same rules, three makers, four judges.

| Maker | Mean place | First of 16 | Last of 16 | Mean mark | "Looks generated" | Tokens | Calls | Minutes |
|---|---|---|---|---|---|---|---|---|
| **1.5 as in runs 4 and 5** | **1.50** | 8 | 0 | **7.0** | **1** | 113,349 | 13 | 3.1 |
| no skill | 2.12 | 4 | 6 | 6.4 | 2 | 109,220 | 15 | 2.9 |
| 1.5 with the stop | 2.38 | 4 | 10 | 5.9 | 6 | 117,448 | 17 | 6.0 |

- **The stop failed and is out again.** Three makers built a second idea, one talked its way out, and all four kept the idea they had written first. It changed no choice and cost four calls. The version with it won one brief of four against the version without; since no choice changed, part of that is bad luck.
- **Two rules in a row sounded right and did nothing.** Everything the maker reads is therefore back to the wording that came first in all three runs. What stays from later work are checks that only speak when something is wrong.
- **Nine of one maker's thirteen minutes were our own check.** It photographed 120 small chalked numbers one or two at a time, 84 seconds per run, seven runs. It takes 13 seconds now. It had also called a readable headline hidden and listed 120 lines about the numbers before the real faults. All three are fixed. Of 149 older ads 147 measure the same, one differs by a rounded pixel and one is more exact.
- **Seven of the 20 makers that worked with 1.5 were stopped** because the client's photographs of people lay in the folder for product pictures. Fixed too.
- What four judges saw and no check can: an ad says "four Eids" beside a tally of five.

**All three runs, twelve briefs:** 1.5 against no skill 9 won, 0 lost, 3 tied (chance 0.004; single judgements 37 to 11). Without run 4, where it was first noticed: 6 won, 0 lost, 2 tied (chance 0.03).

![The twelve briefs, each made once without the skill and once with version 1.5](../assets/without-and-with.jpg)

Left without the skill, right with 1.5. The numbers say how many of the four judges put each one higher. Invented brands, AI-made photographs.

**Limits:** as in run 5. The version tested three times is commit `95e7419`. The released one gives the maker the same guides and templates, word for word, but its checks are newer. That combination was run twice (briefs 022 and 046) to see that nothing stops it: both ads passed the gate after 14 calls, in 2.9 and 3.6 minutes. Nobody has judged them.
