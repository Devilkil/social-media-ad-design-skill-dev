# Creative Research

How to find, inspect and deconstruct references so that the work ends up original, not derivative.

---

## 1. Source map

| Source | Best for | Access route | Notes |
|---|---|---|---|
| **Ads of the World** | Award-level print/OOH/social, agency credits | WebSearch `site:adsoftheworld.com`, browser | Credits usually on page — record agency, CD, date |
| **D&AD** | Pencil-winning craft, typography, art direction | browser `dandad.org/awards/archive` | Some archive pages need an account |
| **Cannes Lions** | Effectiveness + idea scale | WebSearch, `lovethework.com` (paid), press coverage | Treat case-film claims as claims |
| **The One Club / ADC** | Art-direction and design craft | `oneclub.org/awards` archive | |
| **Behance** | Studio case studies, full campaign systems, key visual + adaptations | browser + `behance_capture.js` → `behance_ingest.py` (capture-methods §2c) | Curated galleries first; read the case study, not the cover |
| **Dribbble** | Graphic detail, type experiments (weaker on ad ideas) | browser | Filter out UI shots |
| **Pinterest** | Volume, adjacent aesthetics, boards curated by ADs | browser + `pinterest_capture.js` → `pinterest_ingest.py` → `reference_board.py` (capture-methods §2b) | Follow the board, not just the pin. Always trace to original source. Heavy AI pastiche: beige room, vase, centred serif, a motivational line, invented studio logos. Switch on "Less AI" and prefer pins that trace to a real studio |
| **Instagram** | How a brand behaves week to week, series, voice, cover devices | user's own signed-in Chrome, read-only (capture-methods §2d) | Official handles only, from the brand's site |
| **Awwwards** | Editorial/type systems, art direction from web | `awwwards` MCP: `search_sites`, `get_site_details`, `get_collections` | Borrow typography + grid, not website layouts |
| **It's Nice That / Creative Review / BP&O / Brand New** | Current studio work, identity systems, critique | `reference_discovery.py rss --q "…"` + browser | BP&O + Brand New are identity-heavy: great for brand-intelligence |
| **Designspiration / Savee / Are.na** | Curated mood, cross-discipline | Are.na via `reference_discovery.py arena --q "…"` (public API); others browser | Are.na channels by designers are gold for unexpected references |
| **Meta Ad Library** | What the brand and competitors actually run now | browser `facebook.com/ads/library`; API with token (`reference_discovery.py meta --q "…"`) | Performance reality check, not inspiration ceiling |
| **TikTok Creative Center** | Top ads by industry/region, hooks, trends | browser `ads.tiktok.com/business/creativecenter` | Mostly video — study hooks and frames |
| **Agency/studio sites** | Wieden+Kennedy, Mother, Droga5, AMV BBDO, Rethink, Pentagram, Collins, Koto, Mucho, DesignStudio, Base, Snask… | browser | Their own case pages have the cleanest images and credits |
| **inspo MCP** | Real production website screens, palettes, fonts | `recommend`, `search_screens` | Use for type/colour systems; one recommend + 1–2 searches is enough |

## 2. Query strategy
Write subject + problem, never just "<industry> ad" and never style words alone (numbers: `creative-thinking.md` §1).

- **Idea:** `<subject> print ad clever idea`, `<subject> <customer problem> campaign`, `<subject> billboard witty copy`.
- **Donor industry:** name the problem in the abstract and search an industry that solved it (`industry-playbooks.md`). Car launch → `watch campaign macro`.
- **Brand:** `<brand> campaign <year>`, `<brand> agency`, `<competitor> ad library`.
- **Time:** a recent year and an older decade; 1990s–2000s print is under-used.
- **Awards, on award sites only:** `site:adsoftheworld.com <theme>`, `D&AD pencil <discipline> <year>`. On Pinterest "award" returns trophies.
- **Craft, last:** once the idea exists, search the one technique it needs (`hard light glass product photography`).

Follow every strong hit: the studio's other work, the designer's profile, the board it sits on. Deep trails beat long lists.

## 3. Volume targets and honesty rules

Advanced depth target, where access allows: **discover hundreds → inspect 50–100 → shortlist 15–25**. Quality and diversity over count: the shortlist should cover at least 4 different layout archetypes and at least 3 industries.

Rules:
- "Inspected" means you saw the image (screenshot, Read of a downloaded file, or browser view). Metadata alone is "discovered".
- Log counts honestly in the report: discovered / inspected / shortlisted / blocked (with which sources and why).
- Never invent a URL, agency, award or year. If you know a campaign from memory and couldn't verify it, label it "from memory — unverified".
- Respect robots, logins, rate limits. Don't bypass CAPTCHAs. Don't mass-download copyrighted artwork — store URL + analysis; keep local copies only for analysis in a scratch folder and delete after.

## 4. The 21-point deconstruction lens
Short, specific notes for each shortlisted reference. Skip what doesn't apply.

- **Idea:** 1 concept in one line, or "no idea" · 2 what it makes you feel, and whether it works in-feed at 375px · 3 visual tension: what is slightly wrong or unresolved
- **Order:** 4 what is seen 1st, 2nd, 3rd, and when the brand registers · 5 reading path and where it ends · 6 legible at 30% scale
- **Structure:** 7 archetype, balance, focal point · 8 grid and where it is broken · 9 alignment: shared edges, rhythm · 10 negative space: how much, and does the emptiness *mean* something · 11 crop: what is cut and why
- **Type:** 12 class, weight, case, scale ratio, tracking · 13 its relation to the image: caption, counterpoint, masking, contact
- **Colour:** 14 palette (`visual_analysis.py`), relationship, temperature
- **Photography:** 15 genre, set or location, styling · 16 camera angle, lens feel, distance · 17 light: hardness, direction, colour, shadow shape · 18 depth: layers, focus, overlap
- **Brand:** 19 product scale, angle, shown or withheld · 20 logo, and recognition without it · 21 graphic elements: structural or decoration

Then **why it works** (2–3 sentences) and the **transferable principle** (one sentence, free of the execution).

## 5. The transfer test

A principle is transferable only if you can state it without naming anything visible in the reference.
- ❌ "Big red circle behind the product like the X poster."
- ✅ "A single saturated field occupying 70% of frame turns the product into a punctuation mark — scale contrast does the shouting so copy can whisper."

If your concept, held next to any reference, would make a juror say "that's X", kill or mutate it. Change at least two of: idea, composition archetype, type approach, photographic language.

## 6. Research report checklist

Use `templates/research-report.md`. It must contain: research scope and counts; source coverage and blocks; brand findings; competitor patterns (what the category does → what to avoid); the curated shortlist with links, credits and one-line takeaways; 5–8 cross-reference insights (patterns across the shortlist); white-space opportunities (what nobody in the category is doing).
