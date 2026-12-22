<p align="center"><img src="assets/social-preview.png" alt="Social Media Ad Design Skill: five example ads made with the skill" width="100%"></p>

# Social Media Ad Design Skill

[![Tests](https://github.com/Devilkil/social-media-ad-design-skill/actions/workflows/test.yml/badge.svg)](https://github.com/Devilkil/social-media-ad-design-skill/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Devilkil/social-media-ad-design-skill)](https://github.com/Devilkil/social-media-ad-design-skill/releases)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-24292f)](LICENSE)

A free, open-source skill for Claude Code, Codex and other AI agents that read `SKILL.md`. You give a brief. The agent finds ideas, designs a social media ad, checks it and exports the PNGs.

**What you need:** an AI agent, Python 3.10+ for the checks, and Edge, Chrome or Playwright's Chromium. Photoshop and Figma are optional.

**[Install](#install)** · **[Your first ad](#your-first-ad)** · **[Examples](#examples)** · **[How it works](#how-it-works)** · **[Documentation](#documentation)** · **[Contribute](CONTRIBUTING.md)**

## Install

Pick one. **Any agent**, with Node.js:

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

The scripts also need three Python packages. See [installation](docs/installation.md) for those, manual setup, updating and removal.

## Your first ad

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

- **Reads before it thinks.** One page lists the worn-out ideas in your trade, ads that already exist there and, for some trades, its ad rules.
- **Starts from an idea.** It names a human truth, then writes directions from 29 idea engines.
- **Checks ideas, not just pictures.** It warns when a concept is already common. The match works on words, so it can miss some.
- **Flags generic work.** It catches some stock copy and template styling. It misses many new stock lines.
- **Fits the brand's style.** Ten registers, from premium minimal to loud retail, meme and festive.
- **Designs properly.** Guides for layout, type (including Hindi and other Indian scripts), light, colour and art direction.
- **Finds usable fonts.** It lists the installed typefaces that have every letter your ad needs, such as ₹ or Hindi.
- **Builds in Photoshop or HTML.** With Photoshop connected through [photoshop-mcp](https://github.com/alisaitteke/photoshop-mcp), it can draw a PSD with live text and named layers. Without it, it builds in HTML. Figma works through a Figma connector.
- **Makes carousels.** One wide design is cut into the slides, so a picture can run across the swipe.
- **Recomposes each format.** 1080×1350, 1080×1080, 1080×1920 and 1920×1080, with Story and Reel safe zones.
- **Checks its work.** Scripts measure contrast, text size, overlaps, cut-off text and missing fonts, and put all formats on one picture to look at.
- **Watches your claims.** A price, offer or proof that isn't in your brief fails the check. Other new numbers are listed for you to confirm.
- **Warns about ad rules.** A `rule:` note flags some copy that Meta rejects ("Are you diabetic?") and some lines Indian categories need. It isn't legal advice.
- **Has a gate before delivery.** It refuses if a required check is missing, failed or older than the design. It trusts the agent to count its tool calls honestly.
- **Gets a second opinion on bigger jobs.** Separate reviewer agents judge the work without seeing the maker's reasons.
- **Looks for copies and drift.** At Advanced depth it compares designs with their references and checks that campaign pieces share type, logo and colour.
- **Searches studied work.** 2,907 ads from Pinterest and Behance, stored as links and notes.
- **Remembers each client.** Rules, feedback and approved work carry over to the next job.
- **Spends what the job needs.** Fast, Professional and Advanced depth.

## How it works

1. **Brief:** objective, audience, placement and the one message.
2. **Start page:** what is worn out, what exists and which rules apply.
3. **Ideas:** different concepts, checked against overused ones.
4. **Design:** the best direction, built in Photoshop or HTML.
5. **Check:** automatic checks, a two-second test, and reviewers for bigger jobs.
6. **Delivery:** the gate, then PNGs, editable sources and a short rationale.

A quick post skips most of the research. A critique or a resize runs only the steps it needs.

## Compatibility

| | Works with |
|---|---|
| Agents | Built for Claude Code and packaged for Codex. Other agents that support [Agent Skills](https://agentskills.io) should work, but are not tested |
| Design tools | HTML to PNG out of the box. Figma and Photoshop through an MCP server you connect. Blender for simple 3D still lifes |
| Systems | Windows, macOS, Linux, with Python 3.10+ |

## Documentation

| Guide | What's in it |
|---|---|
| [Installation](docs/installation.md) | Every install method, requirements, updating, removal |
| [Usage](docs/usage.md) | Modes, prompts, a full workflow, what you get |
| [Examples](docs/examples.md) | Practice pieces with idea, medium and type |
| [Scripts](docs/scripts.md) | What each script does, and which use the network |
| [Research](docs/research.md) | Where the 2,907 references came from, and their limits |
| [Benchmark](benchmark/results.md) | Test results against work made without the skill, and [how to run the test](benchmark/protocol.md) |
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

**Does it need Figma or Photoshop?** No. Without them it builds ads as HTML and exports PNGs. Connect a Photoshop or Figma MCP server if you want layered files. The Photoshop route has been tested on Windows only.

**Does it create photos?** Not by itself. It uses your product photos first, and an image generator only if your agent has one.

**Does it copy other ads?** It's built not to. It studies principles, then compares each design with its references. That check can miss redrawn or heavily changed copies, so look too.

**Are the scores proof that an ad is good?** No. The reviewers are AI agents too. Test important ads with real people.

**Which languages?** The guides are in English and include rules for Indian scripts. Ask a native speaker to check the copy.

## Contribute

Found an overused idea, a better reference or a bug? See [CONTRIBUTING.md](CONTRIBUTING.md). If the skill helps you, a star makes it easier for other designers to find.

## Licence

[MIT](LICENSE) for the code, guides and notes. The ads it links to belong to their owners and aren't covered. Not affiliated with Anthropic, OpenAI, Meta, Pinterest, Behance, Figma or Adobe.
