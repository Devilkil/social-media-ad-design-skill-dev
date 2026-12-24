<p align="center"><img src="assets/social-preview.jpg" alt="Ten posts made with the Social Media Ad Design Skill, each in another design approach" width="100%"></p>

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
| Posts that don't look alike | "Three posts, each made in a different way. One only with type" |
| A critique | "Why does this ad feel generic? Fix it" |
| Other formats | "Turn this post into a Story and a landscape ad" |
| References | "Find ads that solved the same problem as ours in other industries" |

More in the [usage guide](docs/usage.md).

## Examples

A picture with a line on it is only one way to make a post. The skill knows ten and remembers which ones your last posts used. All ten were built in Photoshop with live text; the brands, prices and dates are invented. The photographs are AI-made (Google Flow) and have to be declared as such when posted; the typography-led, experimental and design system posts contain none.

<table>
<tr>
<td width="20%" valign="top"><img src="assets/approaches/typography-led.jpg" alt="Kaan, hearing clinic: typography-led post"><br><b>Typography-led</b><br>Kaan, hearing clinic. "Papa, chai." as he hears it: age takes the consonants first.</td>
<td width="20%" valign="top"><img src="assets/approaches/editorial.jpg" alt="Baarish, mitti attar: editorial post"><br><b>Editorial</b><br>Baarish, mitti attar. The honest recipe for bottling the smell of rain, each number beside the real thing. Or open theirs.</td>
<td width="20%" valign="top"><img src="assets/approaches/conceptual.jpg" alt="Chup, earplugs: conceptual post"><br><b>Conceptual</b><br>Chup, earplugs. The plug goes into the neighbour's shehnai, not into the ear.</td>
<td width="20%" valign="top"><img src="assets/approaches/minimal.jpg" alt="Raat, blackout curtains: minimal post"><br><b>Minimal</b><br>Raat, blackout curtains. A room like night until a hand lets in one blade of sun. The headline is only the time.</td>
<td width="20%" valign="top"><img src="assets/approaches/storytelling.jpg" alt="Café Ittefaq: storytelling post"><br><b>Storytelling</b><br>Café Ittefaq. Three receipts from one table, 2016 to 2026. The last has warm milk and a crayon.</td>
</tr>
<tr>
<td width="20%" valign="top"><img src="assets/approaches/experimental.jpg" alt="Khali, percussion festival: experimental post"><br><b>Experimental</b><br>Khali, percussion festival. A sixteen-beat rhythm drawn as a score; for four beats the left hand is silent, and so is the page.</td>
<td width="20%" valign="top"><img src="assets/approaches/mixed-media.jpg" alt="Chhajja, balcony garden kit: mixed media post"><br><b>Mixed media</b><br>Chhajja, balcony garden kit. A real tomato plant hangs five floors down a block of flats printed in one ink.</td>
<td width="20%" valign="top"><img src="assets/approaches/visual-treatment.jpg" alt="Yaad, recorded life stories: visual treatment post"><br><b>Visual treatment</b><br>Yaad, recorded life stories. A grandmother's portrait, each strip a photocopy of the last.</td>
<td width="20%" valign="top"><img src="assets/approaches/product-photograph.jpg" alt="Surahi, clay water bottle: product photograph post"><br><b>Product photograph</b><br>Surahi, clay water bottle. It stands beside a socket it doesn't need.</td>
<td width="20%" valign="top"><img src="assets/approaches/design-system.jpg" alt="Bol, spoken English: design system post"><br><b>Design system</b><br>Bol, spoken English. The dot of the i shows what the word means. Any preposition makes the next post.</td>
</tr>
</table>

Does it work for somebody who didn't build it? A new session got the skill and one short brief, for an invented shop that darns clothes invisibly. It made these three, without help:

<table>
<tr>
<td width="33%" valign="top"><img src="assets/rafu/sentence.jpg" alt="Rafu: We closed every hole in this sentence. The round letters are filled in"></td>
<td width="33%" valign="top"><img src="assets/rafu/kite.jpg" alt="Rafu: a pink paper kite mended with white tape"></td>
<td width="33%" valign="top"><img src="assets/rafu/album.jpg" alt="Rafu: an album page with a photo of a hole and four empty photo corners"></td>
</tr>
</table>

[More practice pieces and the thinking behind them](docs/examples.md)

## Does it help?

**With the look of an ad: not yet proven.** It lost three times on 24 December 2026; the lean version since then came close to even. We make each ad twice with the same model, from the same brief and photographs, once with the skill and once without. Judges see the pairs without knowing which is which. The judges are models.

| Version | Briefs won with the skill | Votes with : without |
|---|---|---|
| 1.3.0 and 1.4.0 | no better than no skill | |
| 1.5 | 9 of 12, 3 level | |
| 1.10.0 | 2 of 6 | 4 : 14 |
| 1.11.0 | 1 of 6 | 7 : 11 |
| 1.12.0 | 1 of 3 | 3 : 6 |
| 1.13.0 | 2 of 4 | 5 : 7 |

The skill had told the designer what to avoid before the first idea, and the ideas got weaker. Since 1.13.0 the idea is the designer's own, and the skill brings the tools and the checks. Both sides now make ads the judges call close; the ads without the skill are still a little ahead in the idea (8.2 : 7.8) and in craft (7.5 : 7.2). What the skill surely adds is the checking: prices, claims, the button, contrast, safe zones, every format.

![Four briefs, each made with the lean version 1.13.0 and without any skill: chilli crisp 0 to 3 votes, physiotherapy 0 to 3, watch repair 3 to 0, work gloves 2 to 1](assets/with-and-without-1.13.jpg)

The brands are invented and the photographs were made with AI.

[All results, losses included](benchmark/results.md)

## What it does

- **Leaves the idea to the designer.** For one ad it prints one page: ad rules, the client's memory, what judges said about finished ads, and how to build.
- **Studies first on bigger jobs.** For a campaign it lists the worn-out ideas in your trade and ads that already exist there, and warns when a concept is already common, also in other words, another picture or another language.
- **Knows ten ways to make a post.** Typography, magazine page, concept, minimal, story, experiment, mixed media, treatment, product photograph or system.
- **Flags generic work.** It catches some stock copy and template styling. It misses many new stock lines.
- **Fits the brand's style.** Eighteen visual languages, from Swiss, editorial and quiet Japanese to neo-brutalist, modern Indian and loud retail. None of them is the default.
- **Protects your product.** Give it your own product photo: it compares the ad with it and stops when the pack was stretched, recoloured, covered or redrawn.
- **Turns hard facts into graphics.** 221 line icons, hand-drawn circles, arrows and price tags, thin lines from a part to its label, rows of facts: as live vectors in Photoshop or SVG, chosen by what a fact says. No fact, no icon.
- **Tries the headline first.** Several lines, each in another typeface, on your real photograph before anything is built.
- **Designs properly.** Guides for layout, type (including Hindi and other Indian scripts), light, colour and art direction.
- **Finds usable fonts.** It draws your own words in 48 installed typefaces, as different from each other as possible, and only in those that have every letter you need, such as ₹ or Hindi.
- **Uses photographs in which something happens.** Yours first. Otherwise it decides what happens because of your product, writes the prompts for a picture generator you connect, criticises what comes back, takes the generator's logo out in Photoshop and makes the other formats. Words can stand on a road or a wall in the picture, in its perspective, and stay live text.
- **Builds in Photoshop or HTML.** With Photoshop open on a Windows computer it draws a PSD with live text, vector shapes and named layers, and runs the same checks on it. Otherwise it builds in HTML. From an HTML ad, one script builds every format in Figma: live text, colour variables, text styles, the sign-off as a component.
- **Makes carousels.** One wide design is cut into the slides, so a picture can run across the swipe.
- **Recomposes each format.** 1080×1350, 1080×1080, 1080×1920 and 1920×1080, with Story and Reel safe zones.
- **Checks its work.** Scripts measure contrast, text size, overlaps, cut-off text and missing fonts, and put all formats on one picture to look at.
- **Watches your claims.** A price, offer or proof that isn't in your brief fails the check. Other new numbers are listed for you to confirm.
- **Warns about ad rules.** A `rule:` note flags some copy that Meta rejects ("Are you diabetic?") and some lines Indian categories need. It isn't legal advice.
- **Has a gate before delivery.** It refuses if a required check is missing, failed or older than the design. It trusts the agent to count its tool calls honestly.
- **Gets a second opinion on bigger jobs.** Separate reviewer agents, chosen by what the ad depends on (type, photograph, copy, strategy, culture), judge the whole, the phone size and the details beside twelve strong, halfway and weak examples. They never see the maker's reasons.
- **Looks for copies and drift.** At Advanced depth it compares designs with their references and checks that campaign pieces share type, logo and colour.
- **Searches studied work.** 6,480 ads from Pinterest and Behance, stored as links and notes, with where the subject, headline and logo stand and what kind of picture it is.
- **Remembers each client.** What is fixed, what may change, feedback and approved work carry over to the next job. One client's taste never becomes a rule for everybody without proof.
- **Reads real results.** Give it clicks and views: it says whether a difference is more than chance, and whether an ad is wearing out.
- **Spends what the job needs.** Fast, Professional and Advanced depth.

## How it works

1. **Brief:** objective, audience, placement and the one message.
2. **Start page:** ad rules, the client's memory, what won and lost with judges, how to build.
3. **Ideas:** the designer's own; on campaigns, several, checked against ads that exist.
4. **Design:** built in Photoshop or HTML.
5. **Check:** automatic checks, a two-second test, and reviewers for bigger jobs.
6. **Delivery:** the gate, then PNGs, editable sources and a short rationale.

A quick post skips most of the research. A critique or a resize runs only the steps it needs.

## Compatibility

| | Works with |
|---|---|
| Agents | Built for Claude Code and packaged for Codex. Other agents that support [Agent Skills](https://agentskills.io) should work, but are not tested |
| Design tools | HTML to PNG out of the box. Photoshop on Windows, directly (written for the Mac too, not tested). Figma through an MCP server you connect |
| Pictures | Your own photographs first. Otherwise a generator you connect, such as Google Flow or Higgsfield; Photoshop takes a generator's logo out and makes the other formats |
| Systems | Windows, macOS, Linux, with Python 3.10+ |

## Documentation

| Guide | What's in it |
|---|---|
| [Installation](docs/installation.md) | Every install method, requirements, updating, removal |
| [Usage](docs/usage.md) | Modes, prompts, a full workflow, what you get |
| [Examples](docs/examples.md) | Practice pieces with idea, medium and type |
| [Scripts](docs/scripts.md) | What each script does, and which use the network |
| [Research](docs/research.md) | Where the 6,480 references came from, and their limits |
| [Benchmark](benchmark/results.md) | Test results against work made without the skill, [how to run the test](benchmark/protocol.md), and [what the skill can and can't see](docs/visual-audit-2026-12-23.md) |
| [Changelog](CHANGELOG.md) | What changed in each version |

The design guides are useful on their own, even without an AI agent:

| You want to… | Read |
|---|---|
| Find a stronger idea | [creative-thinking.md](skills/social-media-ad-design/references/creative-thinking.md), [creative-techniques.md](skills/social-media-ad-design/references/creative-techniques.md) |
| Avoid overused ideas in your category | [saturation-map.md](skills/social-media-ad-design/knowledge-base/saturation-map.md), [industry-playbooks.md](skills/social-media-ad-design/references/industry-playbooks.md) |
| Plan the layout | [layout-intelligence.md](skills/social-media-ad-design/references/layout-intelligence.md), [layout-patterns.md](skills/social-media-ad-design/knowledge-base/layout-patterns.md) |
| Use icons, labels, tables and hand marks well | [graphic-elements.md](skills/social-media-ad-design/knowledge-base/graphic-elements.md) |
| Choose and set type | [typography.md](skills/social-media-ad-design/references/typography.md) |
| Direct photos | [photo-direction.md](skills/social-media-ad-design/references/photo-direction.md) |
| Colour, grading and real products in a scene | [art-direction.md](skills/social-media-ad-design/references/art-direction.md) |
| Choose a visual language (Swiss, brutalist, modern Indian, loud retail and 14 more) | [styles.md](skills/social-media-ad-design/references/styles.md) |
| Match the approach to the goal | [advertising-strategy.md](skills/social-media-ad-design/references/advertising-strategy.md) |
| Check what Meta and Indian law allow | [ad-rules.md](skills/social-media-ad-design/references/ad-rules.md) |
| Judge a finished ad | [quality-control.md](skills/social-media-ad-design/references/quality-control.md) |

## FAQ

**Does it need Figma or Photoshop?** No. Without them it builds ads as HTML and exports PNGs. If Photoshop is open on your Windows computer, it builds there and you get the layered file too; say "in HTML" if you'd rather not.

**Does it create photos?** Not by itself. It uses your photos first. If your agent has an image generator, such as Google Flow or Higgsfield, it writes the prompts, criticises what comes back and cleans the results in Photoshop. Those pictures are AI-made, and it tells you to declare them.

**Does it copy other ads?** It's built not to. It studies principles, then compares each design with its references. That check can miss redrawn or heavily changed copies, so look too.

**Are the scores proof that an ad is good?** No. The reviewers are AI agents too. Test important ads with real people.

**Which languages?** The guides are in English and include rules for Indian scripts. Ask a native speaker to check the copy.

## Contribute

Found an overused idea, a better reference or a bug? See [CONTRIBUTING.md](CONTRIBUTING.md). If the skill helps you, a star makes it easier for other designers to find.

## Licence

[MIT](LICENSE) for the code, guides and notes. The line icons come from [Lucide](https://lucide.dev) (ISC, some from Feather, MIT): [their licence](skills/social-media-ad-design/scripts/icons-LICENSE.txt). The ads it links to belong to their owners and aren't covered. Not affiliated with Anthropic, OpenAI, Meta, Pinterest, Behance, Figma or Adobe.
