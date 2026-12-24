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

## Run 7, 23 Dec 2026: photographs
Until now the picture guide had only been tried, never compared. The question this time was the photograph alone, before any headline: 36 briefs in three sets ([briefs](briefs-pictures.md), [every prompt](data/picture-prompts.json)). One prompt per brief, the first picture, nothing chosen, nothing repaired, unless it says so. The first set was made with Google Flow (Nano Banana 2.1), the other two with Higgsfield (Nano Banana 3, 2K).

**In short:** our old recipe was worse than no advice. The new guide with a simple order form won 7 of 12 fresh briefs and lost 4, which can still be luck. Criticism and a second picture for the six weakest turned that into 8 won, 1 lost, 3 tied.

**What was missing.** One blind labeller sorted 60 of our pictures and 56 by working photographers. Distance, angle, light and crop were alike. Three things were not: a scene somebody had built for the picture (ours 10%, theirs 34%), nobody in the picture (57% and 32%), people who act (18% and 29%).

**Development, first round:** no guide, the guide of 1.5, a first draft of a new one. Twelve briefs, four judges (two models), 36 pictures.

| Prompt written with | Mean place of 3 | First of 48 | Mean mark |
|---|---|---|---|
| **first draft** | **1.65** | **28** | **7.0** |
| no guide | 1.96 | 14 | 6.7 |
| the guide of 1.5 | 2.40 | 6 | 6.1 |

By brief: draft against 1.5 9 won, 2 lost, 1 tied. Draft against no guide 8, 3, 1. **1.5 against no guide 2 won, 6 lost, 4 tied:** our own recipe (one smooth wall, one light, three quiet colours) made pictures worse than no advice.

**Why the draft lost where it lost:** the joke hid the product (a rider fed a snack while her sari covers the low seat), the stage was full, and "a beginner" climbed like an expert. The next version asks for a product that is the reason for what happens, one event, and an emptier stage.

**Development, second round:** the same with the new version. Nine briefs; three pictures were still on their way when the judges began.

| Prompt written with | Mean place of 4 | First of 36 | Mean mark |
|---|---|---|---|
| **1.6** | **1.92** | **16** | **7.3** |
| first draft | 2.17 | 13 | 6.9 |
| no guide | 2.69 | 4 | 6.5 |
| the guide of 1.5 | 3.22 | 3 | 6.1 |

1.6 against no guide 7 won, 1 lost, 1 tied; against 1.5 6, 1, 2; against its own draft 3, 2, 4, which is no difference anybody could rely on. Its weakest picture was the watchmaker: a craftsman at work, seen over the shoulder, is still everybody's picture.

**Second set: the form alone is good.** From here on every prompt is written on one form, from CONCEPT to OUTPUT (`picture_prompt.py`). Twelve new briefs, two arms: the form with one filled example, and the form with our guide. Four judges, two models.

| Prompt written with | Briefs won | Of 48 votes | Mean mark | Looks artificial |
|---|---|---|---|---|
| form only | 5 | 24 | 7.0 | 0 |
| guide and form | 5 | 24 | 6.9 | 2 |

Two ties. **The guide added nothing.** It had asked for a story every time. The form alone won where one comparison could be read at once (a 480-gram jacket on a scale against four lemons, 4 to 0), the guide where one person did one odd thing on a calm ground (tea, chest-deep in the sea, 4 to 0). So it now asks for three pictures, a comparison, an act and a strange one, and takes the one that reads at the size of a stamp.

**Fresh set:** twelve briefs by somebody else, guide and prompts frozen before a picture existed.

| Prompt written with | Briefs won | Of 48 votes | Mean mark | Looks artificial |
|---|---|---|---|---|
| form only | 4 | 15 | 6.6 | 1 |
| **guide and form** | **7** | **33** | **7.2** | 3 |

One tie. Seven to four alone could be chance (0.55). Six of the seven were unanimous, all four losses 3 to 1. Three of the four lost ones show somebody posing with the thing and smiling at the camera; that is in the guide now.

**Criticism and a second picture.** A critic with the guide, but without the votes, marked the twelve pictures of the guide. Its order agreed with the judges' (rank correlation 0.86), and its six lowest contained the five the judges liked least. Four of the six got another picture, two a single correction. Then all three versions lay side by side:

| | F02 | F06 | F07 | F10 | F11 | F12 | Mean mark |
|---|---|---|---|---|---|---|---|
| second version against the first | 4:0 | 3:1 | 4:0 | 4:0 | 4:0 | 4:0 | 7.0 and 5.6 |
| second version against form only | 2:2 | 3:1 | 4:0 | 3:1 | 2:2 | 2:2 | 7.0 and 6.4 |

F11 and F12 are the corrections, and their 4:0 says little: near-twins on one sheet hurt each other (the first version of F11 had beaten its rival 4 to 0 and now lost to it 0 to 4). The four new pictures count.

**All twelve fresh briefs with this step: 8 won, 1 lost, 3 tied** against the form alone (chance 0.04). The cost: 18 pictures against 12.

![Eight fresh briefs: form only against guide and form, then the first against the second version](../assets/pictures-before-after.jpg)

Eight of the twelve fresh briefs. AI-made photographs.

**The one that stayed lost** (F09, an architect's cool rooms) got three more, as different as we could make them: a melted and a whole kulfi on either side of the threshold, a grandmother buttoning her cardigan at noon, five street dogs asleep up to the edge of the shade. Two judges put dogs and kulfi first, two the child asleep on the stone floor that the form alone had made. Mean places of five: child 2.25, dogs 2.5, kulfi 3.25, our first 3.25, cardigan 3.75. Not won.

**References.** Six pictures. An attached picture is rebuilt, down to the cracks in its wall and the shadow of its tree, also when the prompt lists what to take and what to leave. The same lesson in words gives a picture of its own.

**Small repairs** (second development round). A separate critic looked at the twelve pictures of the new version and had to name one fault, why it hurts, and the sentence that puts it right, or leave the picture alone. It left seven alone. Four of the five corrections had arrived in time and were compared blind with their originals: one was better for all four judges (a second tie on a man who had taken his off), three ended level, none was worse. Nothing but the named thing had changed. So the rule is: repair what a stranger would notice, skip the rest.

### Tried and left out
- **A longer checklist for the critic.** 24 pictures, twelve with a planted fault, eight of those unmistakable. The short page already in the skill found 7 of 8 and never blamed a clean picture. Ten steps found the same seven, two under a wrong name.
- **Enlargements and level lines for the critic:** 5 of 8, worse than without.
- **Measuring grain, tilt and skin.** The first measurement said our pictures had four times the grain. It was the compression of the others; under equal conditions 0.52 and 0.35, and none of 292 pictures had a real problem.
- **"Professional or ours" as a test of taste.** Dropped before it ran: a professional's picture isn't the better one by itself.
- **Reading the picture cold.** Two readers said what each of 24 pictures advertises, without the brief. How well they guessed didn't predict which one the judges chose.

**Limits.** The judges are AI models, four per brief, and the two models can disagree completely, as on F09. No human has voted. Nobody tested a second try without criticism: some of the gain on the six weakest would have come from simply trying again. Of the 36 pictures first ordered for the second set 20 had arrived when work with Google Flow was stopped; they were never judged, and the set was made again with Higgsfield. In all 63 of its pictures were used, at 0.75 credits each.

## Run 8, 23 Dec 2026: does it see, does it judge, and does criticism beat another try?
Three questions Run 7 left open. The people here are real: visitors of Wikimedia Commons who voted in photo contests and reviewers who accepted or turned down nominated photographs. The AI judges are named as such. Every order, verdict, prompt and vote is in [taste.json](data/taste.json); the Commons pictures are linked, not copied.

**In short:** the model already sees which picture people love, with or without our page. Our new guide made better first pictures on 6 of 8 briefs (1 lost, 1 tied; chance 0.13). Criticism did not beat simply trying again: 2 briefs won, 4 lost. It wins where it orders another idea and loses where it repairs. On finished ads it's another matter: after one review the corrected ads got 14 of 16 votes.

### 1. Recognition, measured against people
25 contests were studied, 24 others kept for the test. Each sheet holds the winner, one from the middle and two pictures almost nobody chose, as letters in random order. Two models put them in order, with no page, with the critic's page of 1.6 and with the new one.

| Reader | Page | People's winner put first (chance 25%) | Winner above the unloved (chance 50%) | All pairs |
|---|---|---|---|---|
| Sonnet | none | 18 of 24 | 45 of 48 | 80% |
| Sonnet | 1.6 | 18 | 44 | 78% |
| Sonnet | new | 18 | 44 | 76% |
| Haiku | none | 15 | 38 | 69% |
| Haiku | 1.6 | 18 | 41 | 71% |
| Haiku | new | 16 | 41 | 72% |

**No page made a difference.** Telling loved from unloved is something the model can do; no instructions improved it. What all six readers missed: a very wide panorama that was tiny on our sheet, and a bottle opener that looks like a mouth full of teeth. In "Mirrors" people took a soap bubble, four of the six readers a postcard lake. It looks as if they lean towards the tidy picture; three themes don't prove it.

### 2. Criticism, measured against people
27 photographs nominated as outstanding: 12 accepted, 15 turned down with written reasons. One reader per page (Sonnet), pictures one at a time, without the outcome.

| Page | Accepted marked above turned down | Accepted called strong | Turned down still called strong | Fault named is the fault people named |
|---|---|---|---|---|
| none | 79% of pairs | 9 of 12 | 6 of 15 | 7 of 9, 2 partly |
| 1.6 | 78% | 10 | 6 | 6 of 9, 2 partly |
| new | 78% | 9 | 5 | 8 of 10, 2 partly |

When it finds a fault, it is nearly always the one people name. **But it passes a third of what people turned down.** It overlooked dark corners added afterwards, blur as an effect and softness that only shows at full size. The first two are in the questions now; the third needs the full-size file.

### 3. First pictures: guide 1.6 against the new guide
Eight briefs by an agent that knew neither guide. Each client has a world of its own, from quiet daylight to a frame filled to the edges, from openly rendered to strict symmetry. One prompt each, the first picture, Nano Banana 3 at 2K. Four judges (two models), sides swapped for the second pair.

| | Briefs | Votes of 32 | More in the client's world | Called excellent |
|---|---|---|---|---|
| guide 1.6 | 1 | 10 | 4 | 13 of 32 |
| **new guide** | **6** | **22** | **24** | **25** |

One tie. Asked for the more exceptional picture whatever the brief says, the judges split 17 to 15 for the old one: the gain is that the picture belongs to the client, not that it is more astonishing.

![Eight briefs, guide 1.6 on the left, the new guide on the right, with the judges' votes](../assets/taste-before-after.jpg)

- **The clear loss (0 to 4)** was the lantern festival. A paper fish as long as two people beat our whole riverside procession: also in a full picture one thing has to be found first. It is in the guide now.
- **People were asked afterwards** (24 December): the maintainer, and one ranking from a group of friends, letters without names. The maintainer put each guide first 4 times of 8, the friends the new one 6 times: 10 of 16 together. That points the same way as the judges' 22 of 32, but more weakly, and chance alone could give it. The AI judges were surer than people are.
- **The test favours the new guide.** The briefs ask for worlds the old one advised against. That was the point of the change, but it isn't proof for briefs without a world of their own.

### 4. Criticism against another try
A critic (Opus) with the new questions saw the eight new pictures: two strong and left alone, three with one fault, three ordinary. The six got one more picture each: a correction or a new idea. The other arm got one more picture from the unchanged prompt. A neutral picker chose between first and second in both arms, and four judges compared the results.

| | Skincare | Motorcycle | Chocolate | Headphones | Table | League | Briefs | Votes |
|---|---|---|---|---|---|---|---|---|
| ordered by the critic | new idea | correction | new idea | new idea | correction | correction | | |
| criticism : another try | **3 : 1** | 0 : 4 | **4 : 0** | 1 : 3* | 1 : 3 | 1 : 3 | **2 : 4** | 10 : 14 |

\* The picker had kept the first picture, not the new idea.

- **A new idea wins, a correction doesn't.** Both new ideas that reached the judges won. All three corrections lost, although the generator had done what was asked: the gap was there, the logos were gone. What stayed was the frame.
- So the three corrected briefs were made once more, **with the criticism written into the prompt and no picture attached: 1 won, 1 lost, 1 tied, 7 of 12 votes.** The corrections had 2 of 12 on the same briefs. The picker, however, still preferred the first picture on two of the three. A hint, no proof.
- **What only the critic saw:** a real sports logo on a boy's shorts and a battery that read as a petrol can. The winning second try of the league has such logos too. The picker saw them, none of the four judges mentioned them. Whoever counts votes only would have published them.

![Five briefs: first picture, same prompt again, after criticism, criticism written into the prompt](../assets/criticism-or-again.jpg)

**What changed because of it.** Corrections are for one thing (a mark, a hand, a size, ordered with a measure). A frame that loses the product or its point means a changed prompt and a fresh picture, an ordinary picture another idea. The first one may still win.

### 5. Criticism of the finished ad
Four of the briefs became finished ads in Photoshop. A reviewer (Opus) who had made none of them named up to three faults each, with place and correction. Ten of the twelve were corrected, and four judges compared the first with the corrected version, sides swapped.

| | Jewellery | Chocolate | League | Festival | Votes |
|---|---|---|---|---|---|
| corrected : first | 4 : 0 | 2 : 2 | 4 : 0 | 4 : 0 | **14 : 2** |

Clearer: the corrected version 13 times, the first never, 3 the same. The finer design: 12 to 4, three of the four from one judge.

- **Here criticism pays, unlike with photographs.** The faults were decisions, not details: nowhere did the league's ad say "register", free entry was the smallest line of the festival's poster, the holidays were missing from a gift box.
- **It doesn't show that a review beats a second attempt.** Nobody made the ads a second time without one.
- **The tie was a true fault, rightly corrected and yet a loss.** The cut chocolate was twice the size of its cup. At the right size two judges missed the filling. The final version has a size in between; nobody has judged it.
- **One size can be corrected by reference** when the order gives a measure ("half as large, it would fit into the empty cup"): nothing else in the frame moved.

![Four ads: first version above, after one review below](../assets/review-before-after.jpg)

### 6. What it cost
| Step | Pictures | Tokens | Time |
|---|---|---|---|
| Eight prompts, guide 1.6 / new | 8 / 8 | 94,000 / 96,000 | 68 / 78 s |
| Another try, six briefs | 6 | none | none |
| Criticism and six orders | 6 | 154,000 | 4.5 min |
| Three prompts rewritten | 3 | 109,000 | 2.5 min |
| One judge, eight pairs | | about 105,000 | 45 to 60 s |
| One review of four ads | 2 | 137,000 | 4 min |
| One judge, four pairs of ads | | about 101,000 | 33 to 48 s |

33 pictures at 0.75 credits. The new guide's prompts are longer (315 words against 266).

**Limits.** Contest visitors are photographers, not buyers, and they vote on photographs, not on ads. One reader per page. Eight briefs, six and three: small numbers. The two smaller judges often chose by side (8 of 8 left, 6 of 6 right); swapping cancels that out but makes their votes weak. Without them the new guide has 11 of 16 votes, the other try 7 of 12. No designer has judged any of these pictures.

## Run 9, 24 Dec 2026: eight ads that were "too bad"
The person who had ordered eight ads said they looked too bad and asked for more references. 990 pins were looked through, 24 strong ads measured, and the eight ads rebuilt four times. Judges are AI models that saw letters, not versions; left and right were mixed. Every vote is in [ads-rounds.json](data/ads-rounds.json). **No designer and no buyer has judged them yet.**

**In short:** two rebuilds that followed good advice lost to the first versions. The one that won put the idea first and added little: shadows that touch, one light, product and letters woven together.

![Eight ads: first version, the rebuild that lost, the rebuild that won](../assets/three-rounds.jpg)

### 1. The rounds
| Version | What changed | Judges | New : first version |
|---|---|---|---|
| 2 | logo, type and button placed anew in every ad | 1 | 3 : 5 |
| 3 | more of the same | none | not judged, dropped by eye |
| 4 | walls, floors, haze, bevelled and reflected letters, rain, props as buttons | 1 | **1 : 7** |
| 5 | first ideas complete again, big letters, contact shadows, one light | 3 | **7 : 1** (votes 6, 4 and 7 of 8) |

Version 5 by ad, votes new : first: chocolates 3 : 0, cold coffee 3 : 0, pump, raincoat, trail shoe, burger and night cream 2 : 1, football league 1 : 2.

- **Why version 4 lost.** The judge named the same things again and again: effects standing in for light, an idea that had lost a part (nine chocolates and one name where 24 had been divided among five, "GROUND lets go first" without "THE"), buttons turned into props that lay on the picture. Its maker had called it the best yet.
- **What the winners share, in a judge's words:** message, brand and product folded into one object. The name on the bottle, the headline on the sail, price and order in one sticker.
- **Counting is part of the idea.** Judges found 17 hours under "Eighteen hours late". It had passed every check and every look.
- **The judges don't agree about flat or lit.** The smaller model gave 4 : 4; in two of its four votes for the old version it named the flat, loud colour as the reason.

### 2. Beside real ads
Each new ad beside two much-saved ads of its trade, ranked by finish (one judge per version; the references are private and not shown):

| | First | Second | Last |
|---|---|---|---|
| Version 4 | 1 | 3 | 4 |
| Version 5 | 3 | 2 | 3 |

Last places: raincoat (sea, quay and tag look assembled), chocolates (icing and names lie on the photograph, not in it), football (a cut-out before a gradient; rebuilt afterwards). What the best references had and ours don't is one photograph in which everything happened together.

### 3. The prompt form
A designer's prompt written as a table, `SELECT '...' AS subject, ...`, against ours. Eight clients, one picture per form, one judge.

| Form | First of 8 | Pairs won of 16 |
|---|---|---|
| 1.7 (CONCEPT: ..., SUBJECT: ...) | 4 | 11 |
| the table alone | 0 | 3 |
| the table with our seven rules | 4 | 10 |

What is asked for matters, not the notation. The table replaces the old form because it also asks for the instant and for three depths; it hasn't shown better pictures.

**Limits.** Eight ads by one maker, and AI judges with a taste of their own: 7 : 1 would come by chance about once in fourteen tries. The judge of version 4 and the first judge of version 5 had this project's notes in view, which favour depth and light; the other two were told to ignore them. The first judge of version 5 saw the football and night cream ads before their last correction, and the shoe's lettering and the football ad's shadow colour were changed after the last vote. All brands, prices and places are invented; the French, Spanish, Norwegian and Korean lines need a native reader.

## Run 10, 24 Dec 2026: version 1.10.0 lost to no skill
Six new briefs with invented brands: sardines, face balm, a phone, an electric motorcycle, a sea swimming club, a shared house for people over 60. Both sides had the same two photographs per brief and built in Photoshop, without a picture generator or the web. Four fresh makers on the same model made three ads each, two makers with the skill and two without. Three judges saw the pairs without knowing which was which; a fourth ranked each pair among two real ads from the library. Every vote: [with-without.json](data/with-without.json).

| Brief | Votes with : without |
|---|---|
| Sardines | **2 : 1** |
| Face balm | **2 : 1** |
| Phone | 0 : 3 |
| Electric motorcycle | 0 : 3 |
| Sea club | 0 : 3 |
| Shared house | 0 : 3 |

**Without the skill won four briefs of six, and 14 of 18 votes.** Mean scores, with : without: idea 7.2 : 7.8, craft 6.2 : 7.4, clear within two seconds 6.3 : 8.1, fit 7.1 : 8.2. Beside two real ads, the mean place in finish was 3.0 with, 2.2 without.

What the judges named again and again in the ads made with the skill:
- lines that have to be decoded, because the guide asked for something odd in every idea;
- text in four to seven places;
- props drawn as buttons, and accents that weren't in the photograph;
- added things that look unfinished: a label without light, numbers lying on a table like stickers.

Five of the twelve "strong" real ads came last in finish, so that mark was given too easily. It was checked again for 1.11.0.

**So the good result of Run 6 doesn't hold for 1.10.0.** Which version between them lost it isn't known: 1.6 to 1.9 weren't in this test.

**Cost, three ads each:** with the skill 293,000 and 295,000 tokens, 47 and 48 minutes; without 254,000 and 277,000 tokens, 43 and 46 minutes. **Limits:** six briefs, and 4 : 2 happens often by chance; two makers per side, so the ads aren't independent; AI judges; the makers did the skill's two-second test themselves.

## Run 11, 24 Dec 2026: version 1.11.0 lost again, more narrowly
The same rules as in Run 10 with six other briefs: headphones, a dentist, winter tyres, a dining table, harbour divers, a cinema. Four fresh makers, three ads each; three blind judges, one of them another model; a fourth with two real ads beside each pair. The tested files are commit `32d4d58`. Every vote: [with-without.json](data/with-without.json).

| Brief | Votes with : without |
|---|---|
| Headphones | 0 : 3 |
| Dentist | 1 : 2 |
| Winter tyres | 1 : 2 |
| Dining table | **3 : 0** |
| Harbour divers | 1 : 2 |
| Cinema | 1 : 2 |

**Without the skill won five briefs of six, and 11 of 18 votes.** 13 of the 18 were called slight. Mean scores, with : without: idea 7.3 : 7.7, craft 7.1 : 6.8, clear within two seconds 8.0 : 7.5, fit 7.8 : 7.9. Beside two real ads, the mean place in finish was 3.2 with, 2.8 without, 2.0 for the real ads.

| | 1.10.0 | 1.11.0 |
|---|---|---|
| Votes for the skill | 4 of 18 | 7 of 18 |
| Idea, difference to no skill | -0.6 | -0.4 |
| Craft | -1.2 | +0.3 |
| Clear within two seconds | -1.8 | +0.5 |
| Fit | -1.1 | -0.1 |

The briefs differ between the two runs, so the table is a hint, not a proof.

What decided it: on five briefs both sides had chosen the same photograph. The ads without the skill added one thing that explained it, such as the days and the hours left over five heads, or a price in pen on a signed sheet. Ours set a clear line beside a picture nobody explained. The one clear win, the table, had a line that spoke to people who move, and a picture that proved it. Both sides shared a fault: price and facts in small print at the foot.

**Cost, three ads each:** with the skill 269,000 and 279,000 tokens, 39 minutes each; without 234,000 and 250,000 tokens, 34 and 42 minutes. **Limits:** as in Run 10.

A person looked at the twelve ads afterwards, with the labels on, so not blind: the ones without the skill looked better.

## Run 12, 24 Dec 2026: a trial of version 1.12.0, one brief of three
1.12.0 asked for a "tie" between line and picture, because the ads that had one won Run 11. One fresh maker made three ads for briefs 1.10.0 had lost 0 : 3 in Run 10; three blind judges compared them with the ads made there without a skill. Every vote: [with-without.json](data/with-without.json).

| Brief | Votes with : without |
|---|---|
| Phone | **3 : 0** |
| Sea club | 0 : 3 |
| Shared house | 0 : 3 |

Mean scores, with : without: idea 7.3 : 8.4, craft 6.9 : 6.9, clear within two seconds 8.0 : 7.3, fit 8.1 : 8.3.

The layouts had caught up, the ideas had not. The maker's file shows why: "Your own door. One long table." stood there as a first thought, and the guide said to avoid first thoughts; "Quiet upstairs. Company downstairs." won. For the sea club the plainer line lost to a joke ("We're only in it for the tea"). The tie won once, a price printed on the battery in her hand, and lost twice, as small captions pushed into gaps.

**Cost:** 271,000 tokens and 22 minutes for three ads. **Limits:** three briefs and one maker; the judges' remarks from Run 10 had gone into 1.12.0, so the briefs weren't fresh for it.

## Run 13, 24 Dec 2026: the lean version 1.13.0, about even
From 1.10.0 to 1.12.0 the skill told the designer what to avoid before the first idea. 1.13.0 leaves the idea alone, prints one page of what judges had said about finished ads, and keeps the tools and checks. Four briefs and eight photographs no version had seen. Two makers with a frozen copy of the skill, two without any, the same model, each with two briefs. Three blind judges, the third on another model, saw every pair, sides mixed. Every vote: [with-without.json](data/with-without.json).

| Brief | Votes with : without | Why |
|---|---|---|
| Chilli crisp | 0 : 3 | the same joke twice; the other maker had drawn a label on the jar |
| Physiotherapy | 0 : 3 | "You've been sitting on this for months." against "Get your back here." |
| Watch repair | **3 : 0** | "In three weeks, this will be Grandad's watch again." over the watch in pieces |
| Work gloves | **2 : 1** | "Tell her the gloves get in the way." against "Try this in your old gloves." |

**5 of 12 votes, 2 of 4 briefs.** Nine of the twelve margins were slight. Mean scores, with : without: idea 7.8 : 8.2, craft 7.2 : 7.5, clear within two seconds 7.8 : 7.6, fit 8.2 : 8.4.

![Eight ads: chilli crisp, physiotherapy, watch repair and work gloves, above with version 1.13.0, below without a skill](../assets/with-and-without-1.13.jpg)

**What decided.** In three pairs both makers had taken the same photograph, so the line and the facts decided. The line that says what these people have done or heard for months won three times. Facts as part of the scene were praised when they could be read (the label) and blamed when small or distorted (words inside a watch dial, the cut scale on the mat). Both sides crowd the foot of the ad.

**Cost, two ads each:** with the skill 251,000 and 234,000 tokens, 63 and 50 calls; without 241,000 and 197,000 tokens, 57 and 41 calls; all four about 33 minutes, much of it waiting for one shared Photoshop.

**Changed afterwards,** so the published version isn't quite the one tried: the three lessons above on the start page, a sheet of the ad's words in 48 typefaces (every maker had written one alone), an arched wordmark, a sketch that survives an unreadable font, better picked facts.

**Limits:** four briefs, judges that are models, one computer. With twelve votes, 5 : 7 is no difference anyone can prove.
