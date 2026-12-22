# Usage

Describe the job in plain words. The skill starts on requests like "make an Instagram ad", "give me campaign ideas" or "critique this post".

You can also call it by name: `/social-media-ad-design` in Claude Code (`/social-media-ad-design:social-media-ad-design` if you installed the plugin), or `$social-media-ad-design` in Codex.

## What to tell it

- **Product and offer:** what it is, the price or date if there is one.
- **Audience:** who should stop scrolling.
- **Goal:** awareness, launch, sales, festival.
- **Formats:** feed, Story, Reel cover, landscape.
- **Your material:** logo, product photos, fonts, colours, and any words that must appear.

If something important is missing, it asks.

## Tasks

| Task | Use it for | What it does |
|---|---|---|
| Full assignment | Launches, campaigns, key visuals | All 11 steps, 3–10 concepts depending on depth |
| Quick creative | One post | Light research and 2–4 concepts |
| Revision | Feedback or a new format | Recomposes the approved design |
| Research | References and competitor ads | A report with links and real counts |
| Critique | An ad that isn't working | Scores with reasons, and fixes |

It picks the task from your request. Name one if you want to be sure.

## A typical campaign

1. **Brief:** "Launch campaign for a kokum sherbet from Devgad. Three posts and a Story. Here are the logo and a bottle photo."
2. **Choose a direction:** it shows its shortlist and its pick. Choose one, or ask for more. Say "just do it" to skip this.
3. **Design:** it builds the posts and shows the PNGs.
4. **Feedback:** "Make the headline bigger and lose the second line."
5. **Formats:** "Now the Story and a landscape version."

## Choose how a post is made

Each idea picks one of ten [approaches](examples.md): typography-led, editorial, conceptual, minimal, storytelling, experimental, mixed media, visual treatment, product photograph or design system. You can name one:

> Three posts for our repair shop, each made in a different way. One of them only with type.

It remembers which ones your last posts used and suggests others.

## What you get

```text
<brand>-<campaign>/
├── research/    brief, references, report
├── concepts/    directions
├── designs/     editable PSD or HTML (or a link to the Figma file)
├── exports/     final PNGs
└── checks.json  what was checked, and on which version of each file
```

It saves your request as `research/brief.md`. The ad may only claim what is in it.

## Remember a client

```bash
python3 scripts/brand_memory.py init "Mitti Nursery" --colours "#e8643a,#24120b" --fonts "Young Serif" --avoid "elevate"
python3 scripts/brand_memory.py feedback "Mitti Nursery" "Too cute. They want honesty." --verdict reject --tags tone
python3 scripts/brand_memory.py brief "Mitti Nursery"
```

Run these in the skill's folder. On Windows use `py` instead of `python3`.

The skill reads the brief at the start of every job for that client and records new feedback at the end.

After the campaign has run, save what happened. It tells you whether the difference is more than chance, and the skill uses it next time:

```bash
python3 scripts/brand_memory.py result "Mitti Nursery" --what "gravestone label vs price tag" --a 412/19800 --b 268/20100
```

## Check an idea before designing it

```bash
python3 scripts/concept_check.py --category coffee "A cup of coffee drawn as a battery"
```

## Figma and Photoshop

**Photoshop:** on a Windows computer, open Photoshop; there is nothing else to set up. The skill then builds there by itself. It writes one script that draws the ad in a new document as live text, vector shapes and smart objects, with no HTML step. It saves the PSD, exports the PNGs and runs the same checks on them as on an HTML ad. A carousel is one wide PSD, so a picture can run across the slides. Say "in HTML" if you don't want this. On a Mac, ask for it: the commands are written but nobody has tested them there.

It never touches the documents you have open. Once you have changed the PSD yourself, it won't build over it: it edits the open document instead. That, and cutting a product out of its background, needs Node 18+ and [photoshop-mcp](https://github.com/alisaitteke/photoshop-mcp):

```bash
claude mcp add photoshop -- npx -y @alisaitteke/photoshop-mcp
```

For Codex or Cursor, add the same command (`npx -y @alisaitteke/photoshop-mcp`) to the agent's MCP config.

Before choosing a typeface, it can list the installed ones that have every letter the ad needs. This also works on its own:

```bash
python3 scripts/find_fonts.py "₹349"
```

Already have the ad in HTML? Say "turn it into a PSD".

**Figma:** connect a Figma MCP server and say "build it in Figma".

## Photographs

The main picture of an ad is a photograph. Give the skill your own, or connect a picture generator such as Google Flow and it writes the prompts. Photoshop then makes the generated picture usable:

```bash
python3 scripts/check.py photo my-job scene.png --fill corner --name scene
python3 scripts/check.py photo my-job my-job/assets/scene.png --grow 1080x1920 --at 0.35 --name scene-story
python3 scripts/check.py photo my-job market.png --cut 120,300,600,900=tomato --cut 760,280,400,820=gourd
python3 scripts/check.py photo my-job --make "A clay bottle on a pale stone shelf, soft light from the left" --name bottle
```

The first line takes the generator's logo out, the second makes a Story picture out of a post. Both use Generative Fill, which needs an Adobe account and may use its credits. The picture is still AI-made: say so, and set the platform's AI label when you post it.

**Google Flow's daily limits**, as [Google stated them](https://support.google.com/flow/answer/16729550?hl=en) on 22 December 2026: Nano Banana 2.1 and 2 Lite together make 400 pictures a day without a plan and 1,000 with one; Nano Banana 3 makes 20 without a plan and 150 with Plus or Pro. A day starts with your first picture, and failed ones don't count. The ten posts in our [examples](examples.md) took 22 pictures, so one account is enough for most campaigns. In a team, everybody can use their own. Don't open extra accounts to get round a limit: Google's [terms](https://policies.google.com/terms?hl=en) forbid fake accounts and bypassing its protective measures. For more, there is a higher plan.

## Choose the depth

Say "fast", "professional" or "advanced" in your request, or let the skill choose. Fast is for one ad in any number of formats and for revisions; Advanced is for large launch campaigns. Each depth has a tool-call budget (20, 35 or 80).

## Checks before delivery

The skill runs these itself. You can run them too, from your project folder; put the path of the skill's folder before `scripts`. On Windows use `py` instead of `python3`.

| Command | What it does |
|---|---|
| `python3 scripts/check.py start my-job --depth fast --category coffee --like "a night nurse on her third cup"` | Makes the job folders, sets the budget and prints one page to read before any idea: worn and rare ideas in the trade, ads that exist, its ad rules and your last looks. Add `--brand "Name"` for a returning client |
| `python3 scripts/check.py concepts my-job` | Marks each idea in `concepts/concepts.md` as FRESH, FAMILIAR, WORN or UNCHECKED |
| `python3 scripts/check.py design my-job` | Checks every HTML or PSD design and its claims, writes small thumbnails and names one picture that shows every format |
| `python3 scripts/check.py read my-job "what the reader said" --understood yes --by person` | Records the two-second test |
| `python3 scripts/check.py review my-job --by cd=8,ad=8,audience=9` | Records reviewers' scores, at Professional and Advanced |
| `python3 scripts/check.py gate my-job --tools 12` | Says PASS or FAIL. `--tools` is the number of tool calls made in the job so far |

A `rule:` line from `design` or `gate` means Meta or the law may stop the ad. It is a warning, not a failure: read it and decide. The rules are in [ad-rules.md](../skills/social-media-ad-design/references/ad-rules.md).

The gate says FAIL and lists what is missing if a required check was skipped, a design changed after its check, the ad claims something the brief doesn't, `exports/` holds a picture that no check has seen, or no usage was logged. A job over its budget still passes, with a note. If you drop a design, delete its file.

## Search the reference library

Run these in the skill's folder. On Windows use `py` instead of `python3`.

```bash
python3 scripts/pin_search.py "coffee"
python3 scripts/pin_search.py "food" --engine E19
python3 scripts/pin_search.py --engines
python3 scripts/pin_search.py --like "a night nurse on her third cup"
```

`--like` searches with a sentence about the situation instead of keywords.

## Check any ad

```bash
python3 scripts/render.py my-ad.html --format 1080x1350 --outdir exports
python3 scripts/design_validation.py exports/my-ad-1080x1350.png
python3 scripts/originality_check.py exports/my-ad-1080x1350.png --refs "references/*.jpg"
```

A pass means only that these checks passed. Look at the ad too.
