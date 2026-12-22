# Installation

## Requirements

- An agent that supports Agent Skills, such as Claude Code or Codex.
- Python 3.10 or newer for the scripts.
- Edge, Chrome or Playwright's Chromium, to turn HTML into PNG.
- Optional, for layered files: Photoshop with Node 18+ and [photoshop-mcp](usage.md#figma-and-photoshop), or a Figma connector.

Without Python the guides and workflow still work, but rendering and the automatic checks don't.

## Install the skill

Use one method only, or your agent will list the skill twice.

### Any agent

```bash
npx skills add Devilkil/social-media-ad-design-skill
```

Add `-g` to install it for every project, and `-a claude-code` or `-a codex` to pick the agent.

### Claude Code plugin

```text
/plugin marketplace add Devilkil/social-media-ad-design-skill
/plugin install social-media-ad-design@social-media-ad-design-skill
```

### Codex plugin

```bash
codex plugin marketplace add Devilkil/social-media-ad-design-skill
codex plugin add social-media-ad-design@social-media-ad-design-skill
```

### By hand

Download the zip from the [latest release](https://github.com/Devilkil/social-media-ad-design-skill/releases/latest) and unpack it, so that `SKILL.md` ends up here:

| Agent | Folder |
|---|---|
| Claude Code | `~/.claude/skills/social-media-ad-design/` |
| Codex | `~/.agents/skills/social-media-ad-design/` |

## Install the Python packages

The packages are Pillow, numpy and Playwright. Run this in the skill's folder:

```bash
python3 -m pip install -r requirements.txt     # Windows: py -m pip install -r requirements.txt
python3 -m playwright install chromium         # only if you have neither Edge nor Chrome
```

## Check that it works

Start a new chat and ask: "Use the social-media-ad-design skill to find three studied coffee ads." You should get notes with Pinterest or Behance links.

## Your own data

References you add, client memory, the job log and extra RSS feeds are kept in `~/.social-media-ad-design/`, apart from the skill. Updating or removing the skill leaves them alone.

| Variable | Use |
|---|---|
| `SMAD_HOME` | Keep your data somewhere else |
| `SMAD_CACHE` | Move the image cache (default `~/.cache/social-media-ad-design`) |
| `SMAD_MIN_DELAY` | Seconds between requests to one site (default 1) |
| `ARENA_TOKEN`, `META_ACCESS_TOKEN` | Optional, for Are.na and Meta Ad Library searches |
| `SMAD_DEBUG=1` | Show full Python errors |

## Update or remove

| Installed with | Update | Remove |
|---|---|---|
| `npx skills` | `npx skills update` | `npx skills remove social-media-ad-design` |
| Claude Code plugin | `/plugin marketplace update social-media-ad-design-skill` | `/plugin uninstall social-media-ad-design@social-media-ad-design-skill` |
| Codex plugin | `codex plugin marketplace upgrade social-media-ad-design-skill` | `codex plugin remove social-media-ad-design@social-media-ad-design-skill` |
| By hand | Replace the folder | Delete the folder |
