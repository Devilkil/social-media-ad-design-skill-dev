<p align="center"><img src="assets/social-preview.png" alt="Social Media Ad Design Skill: five example ads made with the skill" width="100%"></p>

# Social Media Ad Design Skill

[![Tests](https://github.com/Devilkil/social-media-ad-design-skill/actions/workflows/test.yml/badge.svg)](https://github.com/Devilkil/social-media-ad-design-skill/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Devilkil/social-media-ad-design-skill)](https://github.com/Devilkil/social-media-ad-design-skill/releases)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-24292f)](LICENSE)

An open-source **AI graphic design and creative direction skill** for Claude Code, Codex and other agents that read `SKILL.md`. Give it a brief. It researches the category, finds ideas, designs the ad in Photoshop, HTML or Figma, checks the result and exports every format.

**[Install](#install)** · **[Examples](#examples)** · **[How it works](#how-it-works)** · **[Documentation](#documentation)** · **[Contribute](CONTRIBUTING.md)**

## Install

**Any agent** (Claude Code, Codex, Cursor and others), with Node.js:

```bash
npx skills add Devilkil/social-media-ad-design-skill
```

**Claude Code**, as a plugin:

```text
/plugin marketplace add Devilkil/social-media-ad-design-skill
/plugin install social-media-ad-design@social-media-ad-design-skill
```

**Codex**, as a plugin:

```bash
codex plugin marketplace add Devilkil/social-media-ad-design-skill
codex plugin add social-media-ad-design@social-media-ad-design-skill
```

The scripts need Python 3.10+ and three packages. See [installation](docs/installation.md) for those, manual setup, updating and removal.

## Try it

Start a new chat and describe the job in plain words:

> Make an Instagram feed ad for a small bakery in Pune. Offer: fresh sourdough every Saturday. Audience: young families.

| You want | Say |
|---|---|
| A full campaign | "Plan a launch campaign for our new cold brew, with three posts and a Story" |
| Ideas only | "Give me six different directions for this brief. Don't design yet" |
| A critique | "Why does this ad feel generic? Fix it" |
| Other formats | "Turn this post into a Story and a landscape ad" |
| References | "Find ads that solved the same problem as ours in other industries" |

More in the [usage guide](docs/usage.md).

## Examples

Practice ads made with this skill. The brands are invented. Under each is the idea, then the type of idea ("engine") behind it.

<table>
<tr>
<td width="25%" valign="top"><img src="assets/examples/chhaunk.jpg" alt="Chhaunk, mustard oil ad"><br><b>Chhaunk, mustard oil</b><br>The seeds sit still and spell "Not yet." because the oil isn't hot.<br><sub>E25 Material truth</sub></td>
<td width="25%" valign="top"><img src="assets/examples/seedhi.jpg" alt="Seedhi, knee clinic ad"><br><b>Seedhi, knee clinic</b><br>One patient has worn the 1 off the lift panel.<br><sub>E5 Problem caught in the act</sub></td>
<td width="25%" valign="top"><img src="assets/examples/mitti.jpg" alt="Mitti, plant nursery ad"><br><b>Mitti, plant nursery</b><br>The plant label stands like a gravestone, with the cause of death.<br><sub>E21 Double read</sub></td>
<td width="25%" valign="top"><img src="assets/examples/ratamba.jpg" alt="Ratamba, kokum sherbet ad"><br><b>Ratamba, kokum sherbet</b><br>The stain is the proof that the fruit is real.<br><sub>E28 Deliberate flaw</sub></td>
</tr>
<tr>
<td width="25%" valign="top"><img src="assets/examples/kanosa.jpg" alt="Kanosa, hearing clinic ad"><br><b>Kanosa, hearing clinic</b><br>The festival greeting says "speak sweetly". The reply: "a little louder."<br><sub>E2 Type and image interact</sub></td>
<td width="25%" valign="top"><img src="assets/examples/nukkad.jpg" alt="Nukkad Chai, Republic Day ad"><br><b>Nukkad Chai, Republic Day</b><br>Free speech, served at the tea stall.<br><sub>E8 Witty headline</sub></td>
<td width="25%" valign="top"><img src="assets/examples/aadha.jpg" alt="Aadha, mattress ad"><br><b>Aadha, mattress</b><br>The duvet is a chart of who had how much bed, hour by hour.<br><sub>E7 Data as drama</sub></td>
<td width="25%" valign="top"><img src="assets/examples/second-molar.jpg" alt="Second Molar, dentist ad"><br><b>Second Molar, dentist</b><br>The floss box tells on you.<br><sub>E7 Data as drama</sub></td>
</tr>
</table>

[More practice pieces and the thinking behind them](docs/examples.md)

## What it does

- **Starts from an idea.** It names the human truth, then writes directions that each use a different one of 29 idea engines.
- **Checks ideas, not just pictures.** It tells you when a concept is already common in your category, even if it would look different.
- **Spots AI slop.** It flags generic copy and template styling before you see them.
- **Fits the brand's style.** It chooses from ten registers, from premium minimal to loud retail, meme-native and festive.
- **Gets an independent review.** A panel of specialist reviewer agents judges the work without seeing the maker's reasoning.
- **Knows what is overused.** A map of 78 categories and festivals lists the worn-out ideas to avoid.
- **Searches real work.** 2,907 studied ads from Pinterest and Behance, stored as links and notes.
- **Designs properly.** Layout, typography (including Hindi and other Indian scripts), light, colour and art direction guides.
- **Recomposes each format.** 1080×1350, 1080×1080, 1080×1920 and 1920×1080, with Story and Reel safe zones.
- **Checks its work.** Scripts measure contrast, text size, overlaps, cut-off text, missing fonts and similarity to the references.
- **Can't quietly skip a check.** A gate refuses delivery until the idea, design, two-second and review checks have passed for the exact files being delivered.
- **Doesn't invent offers.** Prices, discounts, offers and proof in the ad are compared with your brief; anything you didn't say is stopped.
- **Knows what gets an ad stopped.** It flags copy that Meta rejects ("Are you diabetic?") and legal lines that Indian property and mutual fund ads need.
- **Remembers each client.** Rules, feedback, rejected ideas and approved work carry over to the next job.
- **Keeps campaigns consistent.** It checks type, logo, colour and margins across every piece and format.
- **Builds in Photoshop.** With Photoshop open on a Windows computer it draws the ad as a native PSD with live text, vector shapes, smart objects and named layers, with no HTML step, and runs the same checks on it. Figma works through a Figma connector.
- **Uses photographs.** Yours, or generated ones: it writes the prompts, and Photoshop takes the generator's logo out and makes the other formats. Words can stand on a road or a wall in the picture, in its perspective, and stay live text.
- **Makes real carousels.** One wide design becomes the slides, so the picture can run across the swipe.
- **Spends only what the job needs.** Fast, Professional and Advanced depth; cached analysis; cost tracking per job.

## How it works

1. **Brief:** objective, audience, placement and the one message.
2. **Research:** the brand, its category and ads from other industries.
3. **Ideas:** different concepts, checked against overused ones.
4. **Design:** layouts, then the best direction built in Photoshop, HTML or Figma.
5. **Review:** automatic checks, a two-second test, independent reviewers for bigger jobs, and fixes.
6. **Delivery:** PNGs per format, editable sources and a short rationale.

A quick post skips most of the research. A critique or a resize runs only the steps it needs.

## Compatibility

| | Works with |
|---|---|
| Agents | Built for Claude Code and packaged for Codex. Other agents that support [Agent Skills](https://agentskills.io) should work, but are not tested |
| Design tools | HTML to PNG out of the box. Photoshop on Windows, directly (written for the Mac too, not tested). Figma through an MCP server you connect |
| Pictures | Your own photographs first. Otherwise a generator you connect, such as Google Flow; Photoshop takes its logo out and makes the other formats |
| Systems | Windows, macOS, Linux, with Python 3.10+ |

## Documentation

| Guide | What's in it |
|---|---|
| [Installation](docs/installation.md) | Every install method, requirements, updating, removal |
| [Usage](docs/usage.md) | Modes, prompts, a full workflow, what you get |
| [Examples](docs/examples.md) | Practice pieces with idea, medium and type |
| [Scripts](docs/scripts.md) | What each script does, and which use the network |
| [Research](docs/research.md) | Where the 2,907 references came from, and their limits |
| [Benchmark](benchmark/protocol.md) | How to test it against work made without the skill, and the latest results |
| [Changelog](CHANGELOG.md) | What changed in each version |

The design guides are useful on their own, even without an AI agent:

| You want to… | Read |
|---|---|
| Find a stronger idea | [creative-thinking.md](skills/social-media-ad-design/references/creative-thinking.md), [creative-techniques.md](skills/social-media-ad-design/references/creative-techniques.md) |
| Avoid overused ideas in your category | [saturation-map.md](skills/social-media-ad-design/knowledge-base/saturation-map.md), [industry-playbooks.md](skills/social-media-ad-design/references/industry-playbooks.md) |
| Plan the layout | [layout-intelligence.md](skills/social-media-ad-design/references/layout-intelligence.md), [layout-patterns.md](skills/social-media-ad-design/knowledge-base/layout-patterns.md) |
| Choose and set type | [typography.md](skills/social-media-ad-design/references/typography.md) |
| Direct photos, light and colour | [art-direction.md](skills/social-media-ad-design/references/art-direction.md) |
| Get a clean, premium look | [premium-minimal.md](skills/social-media-ad-design/references/premium-minimal.md) |
| Match the approach to the goal | [advertising-strategy.md](skills/social-media-ad-design/references/advertising-strategy.md) |
| Check what Meta and Indian law allow | [ad-rules.md](skills/social-media-ad-design/references/ad-rules.md) |
| Judge a finished ad | [quality-control.md](skills/social-media-ad-design/references/quality-control.md) |

## FAQ

**Does it need Figma or Photoshop?** No. Without them it builds ads as HTML and exports PNGs. If Photoshop is open on your Windows computer, it builds there and you get the layered file too; say "in HTML" if you'd rather not.

**Does it create photos?** Not by itself. It uses your photos first. If your agent has an image generator, such as Google Flow, it writes the prompts and cleans the results in Photoshop. Those pictures are AI-made, and it tells you to declare them.

**Does it copy other ads?** It's built not to. It studies principles, then compares each design with its references. That check can miss redrawn or heavily changed copies, so look too.

**Are the scores proof that an ad is good?** No. The reviewers are AI agents too. Test important ads with real people.

**Which languages?** The guides are in English and include rules for Indian scripts. Ask a native speaker to check the copy.

## Contribute

Found an overused idea, a better reference or a bug? See [CONTRIBUTING.md](CONTRIBUTING.md). If the skill helps you, a star makes it easier for other designers to find.

## Licence

[MIT](LICENSE) for the code, guides and notes. The ads it links to belong to their owners and aren't covered. Not affiliated with Anthropic, OpenAI, Meta, Pinterest, Behance, Figma or Adobe.
