# Scripts

All of them are in [`skills/social-media-ad-design/scripts/`](../skills/social-media-ad-design/scripts). Run them from the skill's folder with `python3 scripts/<name>.py` (`py` on Windows). The Python command-line scripts print their options with `--help`.

| Script | What it does | Network |
|---|---|---|
| `reference_discovery.py rss` | Pulls design-press + Behance featured feeds, filters by keywords → JSONL candidates | yes (public RSS) |
| `reference_discovery.py plan` | Builds a query matrix (idea, craft, cross-industry, brand) and ready-to-open search URLs for 13 sources + brand sources → JSONL and clickable Markdown | no |
| `reference_discovery.py arena` | Are.na block search | needs `ARENA_TOKEN` |
| `reference_discovery.py meta` | Meta Ad Library API search | needs `META_ACCESS_TOKEN` |
| `metadata_extraction.py` | URL → title, description, image, author, site, date, award-site credits (agency, client, CD…) | yes (respects robots.txt) |
| `reference_dedup.py` | Collapses duplicates by canonical URL, title and perceptual image hash; optional drop of items already in KB | optional (images) |
| `visual_analysis.py` | Palette, temperature, contrast, colourfulness, complexity, negative space, focal point, thirds-grid weight, symmetry, nearest format, hashes | only for URL images |
| `render.py` | HTML → exact-size PNG at the size in the file name (`launch-1080x1920.html`) or `--format`, with a layout map; `data-role`, `data-bleed`, `data-overlap`, `data-art` marks; `--art` also writes the design without its live text, for Photoshop. A file named `…-1080x1350x4` is one wide design and comes out as four carousel slides. Sets `data-format`/`data-ratio`/`--w`/`--h`/`--slides` so one file can recompose per format; warns on `fill=white/>`-style unquoted values that break SVG | fonts only |
| `photoshop_kit.jsx` | Runs inside Photoshop: draws a whole ad as live text, vector shapes and smart objects from one short script, saves the PSD and exports what the checks need. Lettering can be laid on a road or wall seen at an angle and can wear like old paint. Works in a new document and won't build over changes made by hand; names letters a typeface doesn't have (often ₹), which Photoshop would silently draw in another | no |
| `photoshop_layout.py` | Turns that export into the final PNGs and the same layout map `render.py` makes, so `check.py design` works on a PSD. Contrast is measured on Photoshop's own pixels; words inside smart objects are read as copy, not measured | no |
| `blender_kit.py` | Only when the brief asks for 3D. Runs inside Blender: boxes, turned objects, glass, labels, printed paper (pages, tickets, notes), patchy and rough surfaces, lights (`window()` is evening sun with bar shadows), and `frame()`, which places the scene on a chosen pixel for each format and says where any point lands | no |
| `find_fonts.py` | Lists the installed typefaces that have every letter an ad needs (₹, Hindi, accents), with their weights and the PostScript names Photoshop uses. Reads the font files themselves, Adobe Fonts included; leaves trial versions out | no |
| `grain_bed.py` | Draws a bed of crumbs (soil, coffee, spice, gravel) as a transparent PNG to stand or bury objects in; colours, grain size and seed are options | no |
| `design_validation.py` | Dimensions, safe zones (feed, story, reel, TikTok, reel cover, landscape, Pinterest, LinkedIn), contrast measured from the rendered letters, text touching text, cut-off or hidden text, images and fonts that failed to load, pictures stretched out of proportion or enlarged until soft, text half under a button, a cut-out whose rectangle still shows, headline or logo cut by Instagram's 3:4 profile grid, smallest type for a phone at that width, blurred text, Indian-script leading, letter-spacing and missing glyphs, margins, copy load, font families, hierarchy, missing logo, broken copy (template variables, garbled characters, placeholders, doubled words), banned-default detector, clutter, thumbnail contrast. PASS / CHECK / FAIL / NOT CHECKED; exit 1 on the last two | no |
| `pinterest_search_capture.js` | Run on a signed-in Pinterest search; about 72 pins with links per search, handed to the capture server | browser |
| `behance_capture.js` | Run on Behance: project grids, or whole case studies with their text | browser |
| `behance_ingest.py` | Behance captures → candidates, or one readable sheet per case study | images |
| `pin_search.py` | Searches the 2,907 studied references by subject, category code or idea engine; optional visual board; `build` refreshes it from a library | no |
| `pinterest_board_capture.js` | Run on a signed-in Pinterest board; scrolls it and hands every pin to the capture server | browser |
| `capture_server.py` | Local receiver for captures (127.0.0.1 only, listed design sites only, never overwrites a capture) | no |
| `pinterest_library.py` | Captures → index → images → duplicates → numbered sheets → tags → stats | images |
| `pinterest_capture.js` | Run in the browser pane on a Pinterest search/board; returns pins shown on the page (image URLs; pin links/sources when the user is signed in) | browser |
| `pinterest_ingest.py` | Pinterest capture JSON → candidate JSONL, merging duplicate images | no |
| `reference_board.py` | Numbered boards of 24 candidate images for visual inspection; `--mark` records inspected/shortlisted numbers so research counts stay honest, `--drop` takes one back; a rebuild keeps the marks | images |
| `originality_check.py` | Compares designs to the job's references: same image (also cropped, mirrored or cut to another format), same layout in other colours or words, weight, palette; says when a match is tone and texture only. Exit 1 if flagged, 2 if nothing could be compared | images |
| `contact_sheet.py` | Tiles directions or formats onto one board for comparison | no |
| `check.py` | Start here: `start` makes the folders, sets the budget and prints one page to read before any idea (worn and rare ideas in the trade, ads that exist, its ad rules, your last looks). One call per stage. `design` takes HTML or PSD files, renders what changed, validates it, runs the slop checks and writes a 200 px thumbnail; it also compares prices, discounts, offers and proof in the ad with the brief, and puts every format, or all slides of a carousel, on one picture to look at. Photoshop scripts (`.jsx`) are drawn first when they, a picture they use or a shared script changed. `photo` prepares a generated picture in Photoshop: `--fill corner` takes the generator's logo out, `--fill x,y,w,h` a stray object, both with Generative Fill; `--plain` does small marks without AI; `--grow 1080x1920 --at 0.35` makes a Story out of a post; `--name` is the new file. `concepts`, `read` (the two-second test), `review` (reviewers' scores) and `budget` record the rest; `gate` refuses delivery if a check the depth needs is missing, failed or older than the file it covers, `exports/` holds a picture no check has seen, no budget was set or no usage was logged; a job over its budget passes with a note | fonts only |
| `concept_check.py` | Is the idea already common? Compares concepts by meaning with 2,907 studied ads and the category's overused ideas; flags directions that are too alike. FRESH / FAMILIAR / WORN, or UNCHECKED when there is nothing to compare. `--embed` adds multilingual matching if you already have `sentence-transformers` and a model; it never downloads one | no |
| `claims.py` | Finds offers, prices, awards and numbers in the copy that the brief doesn't contain, copy that Meta rejects ("Are you diabetic?"), and legal lines a category lacks in India (RERA number, risk warning); `check.py design` and `gate` use it | no |
| `slop_check.py` | Flags generated-looking copy (English, Hindi, Hinglish) and styling in HTML, text or layout maps | no |
| `brand_memory.py` | Keeps each client's rules, feedback and approved work; prints a short brief; checks designs against it. `result` records real campaign numbers and says whether the difference is more than chance | no |
| `campaign_check.py` | Checks that a campaign's pieces share one system: type (each script has its own headline face), logo, colours, margins, formats. `--carousel`: the slides need the logo once between them | no |
| `layer_spec.py` | Turns a rendered design into named editable layers for Figma, or a Photoshop script | no |
| `ps_plan.py` | Turns an ad that already exists in HTML into a PSD through photoshop-mcp: the exact calls, a layer check afterwards, revisions that touch only changed layers, and `fidelity`, a pixel comparison of Photoshop's export with the render. New ads for Photoshop use `photoshop_kit.jsx` instead | no |
| `job_cost.py` | Tokens, tool calls, time and cache hits per job. Anything not measured shows as n/a, never 0 | no |
| `kb.py` | add / import / search (TF-IDF + filters) / similar (visual) / show / stats / export the reference library | only for URL images |

Mistakes such as a missing file give one clear line and exit code 2.

## Known limits

- `concept_check.py` and `pin_search.py --like` match words and related words, not true meaning. An idea described in very different words can slip through, and an idea written in Hindi or another non-Latin script can't be compared: it comes back UNCHECKED, so write it as one English sentence. `--embed` is meant to help with that, but hasn't been measured yet.
- The gate ties each result to the contents of the files it covered, so an edited design has to be checked again. It still relies on the agent logging its tool calls honestly, and it can't tell whether an idea is good.
- The Photoshop route was tested in Photoshop 2027 on Windows, Hindi text included. The Python scripts pass their tests on macOS, but the Photoshop route hasn't been tried on a Mac or in older versions.
- `slop_check.py` finds known stock phrases and lines made only of praise words, in English, Hindi and Hinglish. It rarely flags a good line (3 of 302 real headlines) but misses most stock lines it hasn't seen (caught 12 of 44). A gradient or a centred layout can be the idea; keep it if you can say why.
- The image analysis measures things. It doesn't judge whether an ad is good.
- The originality check finds the same picture when it is cropped, mirrored or slightly rotated, and similar layouts. It can miss collages, redrawn copies and large rotations, and it finds an ad pasted into a Story only about half the time.
- Story and Reel safe zones follow Meta's Ads Guide as read on 15 December 2026. The TikTok values come from a third party. Check the current rules before an important launch.
