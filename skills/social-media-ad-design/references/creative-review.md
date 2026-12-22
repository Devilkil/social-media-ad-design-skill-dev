# Creative review panel

Load in step 10 at Advanced depth (full panel) or Professional (three reviewers), and whenever the user asks for an independent review. One reviewer that also made the work is biased: it remembers its intentions and sees them in the result. The panel separates making from judging.

## 1. The panel
Each reviewer gets only what a real viewer or client would have: the brief (one paragraph), the PNGs at full size and at 200 px, and for the brand reviewer the brand memory brief. **Not** the concept card, the reasons or the other reviewers' scores.

| Reviewer | Looks at | Answers |
|---|---|---|
| **Creative director** | The idea | In one sentence, what is the idea? Is it ownable by this brand? Has it been done (name it if so)? Would it make a second and third execution? |
| **Art director** | Craft | Hierarchy at 200 px, composition, type, image quality, colour, detail errors. The one change that would improve it most |
| **Copy chief** | Words | Is every line necessary, specific and in the brand's voice? Any cliché or AI phrasing? Is the line doing the idea's work or explaining it? |
| **Audience reader** | First 2 seconds | Describe what you saw and understood in two seconds as the target viewer. Would you stop, save, share? What confused you? |
| **Culture and risk** | Fit and safety | Stereotypes, sacred things, claims that need proof, legal and platform rules (`ad-rules.md`), how it could be misread. And the plain facts: weekday of every date and what else that day is known for, an invented name that already exists in the trade, a picture that shows other things than the words name |
| **Brand guardian** | Consistency | Does it obey the brand memory and the campaign system? Run `brand_memory.py check` and `campaign_check.py` |

## 2. How to run it
- **With subagents** (Claude Code Agent tool, Codex subagents or similar): start one reviewer per row, in parallel, each with its prompt from §3 and nothing else from this conversation. Use a smaller, cheaper model for the audience reader if the agent allows it.
- **Without subagents:** run the reviewers one after another in a fresh context if possible. If you must review in the same context, write each review before reading your own concept notes again, and report "panel run in one context, not independent".
- Professional depth: use three reviewers: creative director, art director and audience reader.

## 3. Prompt template
```
You are the {reviewer} on an ad review panel. You did not make this work and you owe the maker nothing.
Brief: {one paragraph}. Files: {paths}. Look at each image at full size and at 200 px wide.
Answer: {questions from the table}. Then score 1–10 for your area, and list at most three fixes, most important first.
Name anything that looks generated, templated or seen before. Be specific: name the element and the change.
```

## 4. Combine
- Take the **median** score per area, never the mean of hopeful numbers.
- The audience reader's two-second read decides "clear": if it misses the idea, the idea is not clear, whatever the others say.
- A culture and risk concern blocks delivery until it is answered.
- Show the user disagreements, not only the average: "The art director wants the logo bigger, the creative director says it would weaken the idea."
- Record the scores: `check.py review <job> --by cd=8,ad=7,audience=9` (also `copy`, `culture`, `brand`; `--blocker "…"` for a culture or risk stop). The delivery gate wants every reviewer the depth needs, none below 7 and no blocker.
- Fix, re-render, and run only the reviewers whose areas changed.

## 5. Revisions: review only what changed
After a fix, rerun only the reviewers whose area the change touched: copy edits go to the copy chief and the audience reader; layout and type go to the art director and the audience reader; a new idea goes back to the full panel. Give them the previous review and say what changed. Stop when the gate passes: every reviewer at 7 or more, no blocker, and the audience reader gets it and spells the name right. For several posts in one job each reviewer scores every post; record the lowest and fix that post.
