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

## Order
1. Judgement, originality, product: they decide what gets approved.
2. Range, photographs, cost: they decide what gets made, and for how much.
3. Brand, learning, campaigns, Figma.
4. Benchmark on briefs nobody used during the work, then the report.

## Not planned
- A language or image model to download: it costs every user hundreds of megabytes. The agent that uses the skill already understands both; it gets the right ten candidates to judge.
- More guides. The guides may not grow: new ones replace old ones.
- Scores as proof. An ad isn't good because a number says so.
