# Benchmark protocol: with the skill vs without

The question: does the skill make better ads than the same agent without it?

## Run
1. **Makers.** For each brief, two fresh agents with the same model. A uses the skill. B is told not to use any skill and gets only the brief and the same HTML-to-PNG renderer (`render.py`), so tooling is equal. Neither sees the other's work. Each makes one PNG and writes one line on its idea.
2. **Blind sheet.** `python3 benchmark/blind.py make <run folder>` puts each pair on a sheet in random left/right order and writes a sealed key.
3. **Judges.** At least three judges per pair who don't know which is which: fresh agents with only the sheet and the brief, and real people where possible (designers and members of the audience). Each picks the stronger ad and scores idea, craft, clarity in 2 seconds and brand fit from 1 to 10.
4. **Score.** `python3 benchmark/blind.py score <run folder>` opens the key and reports wins and mean scores per side.

## Rules
- Same brief text, model and time budget for both sides.
- Judges never see the maker's explanation, file names or scores.
- Report every result, including losses. Agent judges share the makers' model and may share their taste; people break the tie.

## Several makers at once
For a release: the last stable version, the version before the work, the new one, the same model without a skill, and another skill for the same task. `compare.py` does what `blind.py` does, for any number of makers.

1. **Briefs** come from the held-out set of [briefs-100.md](briefs-100.md), one per job, drawn by chance.
2. **Every maker gets the same:** model, brief, client photographs, renderer, and a limit of 30 tool calls. No picture generator, no Photoshop, no web. They differ in one sentence of the task: which skill folder to follow, or none.
3. `python3 benchmark/compare.py make <run> --sheets <judges>` writes a sheet per judge, each in another random order.
4. **Judges** see one sheet per brief and the brief. They order the ads from best to weakest and name the weakest thing in each. AI judges come from two different models. People vote on a page with the same sheets.
5. `python3 benchmark/compare.py score <run>` counts AI judges and people in separate tables, and a brief once per pair, however many judges looked at it.

**What counts as a win:** with four briefs nothing is proved. Say how often chance would do the same (`score` prints it), and publish every ad, also the ones that lost.
