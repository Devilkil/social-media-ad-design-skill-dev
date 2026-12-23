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

## Pictures
The same, for photographs alone. Briefs: [briefs-pictures.md](briefs-pictures.md).

1. **One prompt per brief,** by fresh agents with the same model and the same task. Only the guide they read differs, or there is none.
2. **One picture per prompt, the first one.** Same generator, same model, same format, nothing chosen, nothing repaired. When a download fails, the picture that was made is fetched, not a new one.
3. **Judges** from two different models see the pictures of a brief side by side in random order, without a name, put them in order, give 1 to 10 and name the worst fault of each.
4. **No near-twins on one sheet.** A picture and its corrected version side by side make each other look staged: one that had beaten its rival 4 to 0 lost to the same rival 0 to 4 when its twin lay beside it.
5. The guide may be changed after the development set. After the held-out set it may not: a new version needs new briefs.

## Taste
1. **People first.** Take pictures people have already voted on (contest results, accepted and refused nominations). Let the reader order or judge them without the outcome, then count how often it agrees. Link the pictures, don't copy them.
2. **A page for the critic has to beat no page.** The model sees a lot by itself.
3. **Criticism has to beat another try** with the same number of pictures. A neutral picker chooses between first and second in both arms.
4. **Fix the measures before the first result is read,** and swap the sides for half of the judges. Smaller models often choose by side.
