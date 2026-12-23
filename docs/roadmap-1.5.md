# Upgrade 1.5: what is missing, what comes first, how we know it worked

Written on 22 December 2026, before the work began. The rule for everything here: an addition stays only if it makes a measured difference to the ads, to what the checks find, or to what a job costs.

## Where we stand
| Measured before | Value |
|---|---|
| Steps for three posts by a session that had only the instructions | 257 calls: 76 to look at pictures, 46 to wait for the image generator, 17 to read guides (about 40,000 tokens that every later step carries along) |
| Steps for one ad with the skill, without it | 83, 49 |
| Faults that reviewers find in a finished ad | never measured |
| Ideas recognised when told in other words or another language | never measured |
| Distorted products that a check finds | no check exists |
| Editable Figma files built and read back | none |
| People who judged our ads, besides the client | none |

## Gaps
| Area | Works already | Weak or unproven | Missing | What 1.5 does | Measure |
|---|---|---|---|---|---|
| 1 Judgement | Rubric, hard fails, medians of 120 admired posts | Reviewers give numbers without anything to compare with | Examples of strong, average, weak; close-ups | Calibration board, one inspection sheet per ad, faults looked for by kind | Planted faults found, before and after |
| 2 Originality | Word search over 2,907 ads, map of worn ideas | Finds an idea only in similar words | Other languages, other objects, the finished picture | The idea is also searched as the maker and a stranger retell it | Same idea found among the first eight |
| 3 References | Search by situation, capture scripts | Results resemble each other | Variety | Ranking that avoids repeats | Different mechanisms among the first eight |
| 4 Range | Ten approaches, ten registers | Registers are one line each | Design traditions as principles | One guide to fifteen, replacing two | Blind comparison |
| 5 Photographs | Call sheet, light and camera table, cleaning | Choosing between pictures from memory | A comparison with named weaknesses | One sheet and one list per round | Looks and waits per picture |
| 6 Product | A paragraph | | A check against the client's own photograph | `check.py product` | Planted distortions found, false alarms |
| 7 Brand | Colours, fonts, voice, banned words, rules, approvals, one file per client | | Position, photo language, composition; fixed or flexible | Fields in the same file | Conflicts found |
| 8 Learning | Feedback per brand, real results | Repeated feedback changes nothing | Scope, evidence, proof before a lesson counts for everybody | `lessons` | No lesson without evidence |
| 9 Review | Six reviewers | Always the same three | Typographer, photographer, strategist | Chosen by the approach | Faults found per token |
| 10 Production | Photoshop: live text, smart objects, adjustment layers, perspective, several formats | macOS | Figma: variables, styles, components, proof | A tested Figma kit | File read back against the design |
| 11 Campaigns | Consistency check, chance or real difference in A/B tests | Phases | Fatigue | Plan by phases, fatigue from real numbers | Tests |
| 12 Generated look | Copy and page habits, looks of the last jobs | Page habits aren't seen in Photoshop files | | Same check for both | Labelled set |
| 13 Cost | Budgets, unchanged work isn't checked twice | Guides are read whole | Look-up by question, one wait | `guide`, `pick` | Calls and guide words per job |
| 14 Benchmark | 100 briefs, three runs, blind AI judges | No split, development briefs reused | Held-out briefs, human votes, alternatives | Split 40 / 30 / 30, a voting page for people | Published with losses |
| 15 Reliability | 153 tests on three systems, audit of 19 rounds | | | A test for every new part | Suite on three systems |

## What came out
| Area | Before | After | How it was measured |
|---|---|---|---|
| 1 Judgement | 16 of 20 planted faults | 17 of 20; with the close-up sheet in the check 20 of 20, before 18 | Twenty ads with one hidden fault each, blind reviewers. **No real gain in the reviewers themselves**, and 2.6 to 3.9 small faults listed on ads without a planted one, before 2.2 to 2.4 |
| 2 Originality | 3% | 93% | 60 studied ads retold in other words, with another picture or in another language: is the original among the first eight? |
| 2 The last step, by the agent | | 26 of 27 recognised, 2 of 30 wrongly called taken | Claude Sonnet, blind, half of the ideas only share their things with an ad. A small model (Claude Haiku): 27 of 27, but 12 of 30 wrongly |
| 3 References | 28%, 40% | 45%, 87% | A fitting ad among the first five for an idea, for plain words |
| 5 Photographs | several looks per round | one sheet per round, made in 1.4 s | `check.py pick` |
| 6 Product | no check | 49 of 50 faults stopped, 0 of 48 false alarms | Packs stretched, recoloured, covered, redrawn; harmless: smaller, turned a little, in shade |
| 7, 8 Brand, learning | | a rule for everybody is refused without three jobs of two clients and a test | Automatic tests |
| 10 Figma | none | 14 of 14 older ads arrive in one call, 6 without losses; a second run changes nothing | Real file in Figma, compared with the approved picture |
| 13 Guides | about 24,000 words to search | about 280 words per question, 30 of 30 right | 30 questions somebody would ask while working |
| 14 The ads themselves | v1.3.0 and 1.4.0: no better than the same model without a skill | 1.5: above it on 9 of 12 briefs, below it on none, 3 tied | Briefs nobody had worked with, four blind AI judges each ([runs 4 to 6](../benchmark/results.md)). No people have voted yet |
| 4, 12 A form for every page | first in 4 of 4 briefs, by hindsight | **no better: taken out again** | The rule was tested on four new briefs before it was kept |
| 9 A second idea before choosing | every maker kept its first idea | **they still did, no better: taken out again** | A stop until two were built, tested on four more briefs |
| 9, 12 Faults the judges named | passed every check | cut-off letters and buried offers are stopped, small print that may drown is named | 36 benchmark ads and 97 older pages: one false warning, no false stop |
| 13 One finished ad | no skill: 107,000 tokens, 13 calls, 2.0 minutes. v1.3.0: 113,000, 14, 2.1. 1.4.0: 110,000, 14, 1.8 | 1.5: 115,000 tokens, 14 calls, 2.5 minutes | Averages of the benchmark's makers, at most 30 calls each, photographs given |
| 13 One check of a page with 120 small texts | 84 s | 13 s | The page of a benchmark maker, seven checks long |
| 13 Guide length | 27,875 words | 27,790 words | A test stops the guides from growing |

## Order
1. Judgement, originality, product: they decide what gets approved.
2. Range, photographs, cost: they decide what gets made, and for how much.
3. Brand, learning, campaigns, Figma.
4. Benchmark on briefs nobody used during the work, then the report. The first run changed the skill, so two more on new briefs decided what stays.

## Limits
- **The judges are models,** two of the four the same model that made the ads. Twelve briefs are few. A page where people can rank the same ads is ready; nobody has voted yet.
- **We don't know which change helped.** 1.5 was tested as a whole. The two parts tested alone, the form rule and the second idea, did nothing.
- **The released version wasn't compared as a whole.** Its guides and templates are, word for word, those that won three runs. Its checks are newer; two trial jobs passed them without a stop.
- **Makers follow a skill loosely.** Of twenty that worked with 1.5, one left it after the start page and four never ran the final gate. None built a second idea by itself, and those that had to kept the first.
- **Some limits rest on few cases.** The small-print warning comes from one photograph, the limit for loosely set letters from a handful of ads. The other words for the 2,907 studied ads were written by a small model.
- **Reviewers find no more planted faults than before,** for the same cost, and list more small ones.
- **Not tested:** Photoshop on a Mac, agents other than Claude Code, a real campaign with real results. Figma was tested on a starter plan with about 20 writing calls a month.
- **Generated photographs** stay AI-made and have to be declared. Things drawn into a photograph look like stickers.

## What should come next
1. People rank the benchmark ads. Only that shows whether the AI judges are right.
2. New held-out briefs, written by somebody who doesn't know the skill.
3. The parts one at a time, first with and without the start page.
4. One real job from the brief to the clicks.

## Not planned
- A language or image model to download: it costs every user hundreds of megabytes. The agent that uses the skill already understands both; it gets the right ten candidates to judge.
- More guides. The guides may not grow: new ones replace old ones.
- Scores as proof. An ad isn't good because a number says so.
