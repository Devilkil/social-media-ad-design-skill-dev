# Typography

Type is a visual element with a voice. Choose it like casting an actor.

---

## 1. Classification and personality

| Class | Reads as | Good for | Examples (free/open) |
|---|---|---|---|
| Neo-grotesk | neutral, modern, confident | tech, finance, Swiss editorial | Inter, Inter Tight, Manrope, Hanken Grotesk, Schibsted Grotesk |
| Grotesk with character | contemporary, cultural | studios, fashion, culture | Space Grotesk, Familjen Grotesk, Bricolage Grotesque, Instrument Sans |
| Condensed / compressed | urgency, power, headlines | sport, automotive, launches, posters | Anton, Oswald, Bebas Neue, Barlow Condensed, Big Shoulders Display, Archivo Narrow |
| Extended / wide | technical luxury, speed | automotive, tech, sportswear | Unbounded, Syne, Archivo (wdth axis), Michroma |
| Editorial serif | intelligence, culture, luxury | fashion, publishing, hospitality, finance | Fraunces, Instrument Serif, Playfair Display, Newsreader, DM Serif Display, Cormorant |
| Old-style / text serif | warmth, heritage | food, craft, wellness | EB Garamond, Libre Caslon, Crimson Pro |
| Mono | engineering, honesty, data | tech, product specs | JetBrains Mono, IBM Plex Mono, Space Mono, DM Mono |
| Display / expressive | specific tone | festivals, entertainment | Rubik Mono One, Bungee, Climate Crisis, Rubik Glitch — use sparingly |

**Habits to break:** Anton and Fraunces turned up in most of this project's own test ads. If your first choice is one of them, name a reason from the brand or pick again. Rule: the *brand's* typeface wins. Use these only when the brand has no font or the brief allows campaign type.

## 2. Pairing rules

- **A face that speaks, and a quiet one** for the facts. 18 of 23 strong ads managed with one family; but when five of our own six headlines stood in one heavy wide sans each, they looked like one ad and lost to a fat italic, a narrow poster face and a pen.
- Pair by contrast of structure, harmony of proportion: serif display + grotesk text; condensed headline + regular-width body.
- Two similar grotesks look like a mistake.
- Mono works as a third "voice" for specs/numbers only.
- Italic serif inside a grotesk headline (one word) is a strong editorial move — once per ad.

## 3. Scale and hierarchy

At 1080px width (the asset), seen on a ~375pt phone (≈35% scale):
- **Minimum body/legal:** 26px (feed), 32px (story). The validator fails anything under 24 / 30 (43px on a 1920-wide ad: the limit grows with the width); that is the floor, not the target. A price or an offer: 32px or more.
- **Secondary line and sender:** 36–48px.
- **Headline:** 72–160px for normal; oversized type 200–700px+.
- **Scale ratio between levels:** ≥2× (prefer 3×+). Many levels of similar size = no hierarchy.
- Max **3 levels** of type in an ad (headline, support, sign-off). Legal is not a level.
- Headline length: ≤7 words beside a picture, ≤3 for oversized type, 10–14 when the line is the whole picture.
- Line length for body: 25–40 characters in social ads.

## 4. Spacing

- **Tracking:** large display type needs *tighter* tracking (−1% to −4%); small caps labels need *looser* (+5% to +15%). Never letterspace lowercase body.
- **Kerning:** at display sizes check AV, To, Ty, LT, quotes, numerals; nudge with a `margin-left:-0.04em` span.
- **Leading:** display type 0.85–1.0; headlines 1.0–1.1; body 1.3–1.45. All caps can go tighter (0.85–0.9).
- **Optical alignment:** hang quotes outside the text edge; nudge round letters (O, C) left 2–4% of cap height; align type to the product's visual edge, not its box.
- **Rag:** break lines by meaning; no single word alone on the last.

## 5. Expressive techniques: each needs a reason
- **Oversized:** cropped or covered, the top half must survive.
- **Variable fonts:** vary width or weight across a word to show growth or pressure. **Masking:** only when the image inside the letters adds meaning.
- **Type × product:** behind, in front, on a baseline, replacing a letter, casting a believable shadow.
Never as defaults: glows, bevels, gradient text, emoji, text on a path. Outlines when they mean something (the drawn half beside the real one).

## 5b. Type by register
Premium minimal: one grotesk or a high-contrast serif, wide scale contrast. Loud retail: condensed heavy sans, numerals as large as the headline. Editorial: a text serif with a display cut, small caps, real captions. Vernacular: a regional display face or sign lettering with a clean partner. Meme-native: the platform's own UI type or handwriting, set as it really appears. Festive: one ornamental display face, everything else plain. Technical: a grotesk with tabular numerals, or a mono for data. Avoid defaulting to Inter, Poppins or Montserrat: they read as no decision unless the brand uses them.

## 6. HTML render implementation
Load Google Fonts with `&display=block` so `render.py` (which waits for `document.fonts.ready`) captures the real face. Set `font-kerning:normal; text-rendering:geometricPrecision` on everything, display type at `line-height:.88; letter-spacing:-.04em`, labels at `letter-spacing:.12em; text-transform:uppercase`. Keep text as live text so it stays editable.

## 7. Devanagari and other Indian scripts
Measured on 24 Devanagari Google fonts (December 2026). Have a native reader check every Hindi line.
- **Leading 1.2 minimum** (1.4 for Martel, Eczar, Gotu, Poppins, Glegoo): vowel marks rise above the headline bar and hang below the line, so Latin display leading (.88) makes lines touch.
- **No letter-spacing:** it breaks the joined top bar (shirorekha) into pieces.
- **Size:** the bar sits at about Latin cap height (0.62–0.68 of the size in all 24), so same size reads as same height.
- **Faces:** sans Mukta, Hind, Anek Devanagari, Baloo 2; serif Noto Serif Devanagari, Tiro Devanagari Hindi, Martel; condensed Khand, Teko, Rajdhani; display Rozha One, Yatra One, Modak, Sarpanch. For Hinglish lines use one family that has both scripts; in a bilingual lockup draw the Latin from the Devanagari (shared top bar), not the reverse.
- A Latin-only font silently borrows another face for Hindi. The design check flags all three faults.
- **₹ is missing from most faces** (1,273 of the 2,027 on one designer's computer), and a thin ₹ from a system font ruins a heavy price. The check names it. Pick the price face by its ₹ (`py <SKILL>/scripts/find_fonts.py "₹349"` lists the installed ones that have it; it works for Hindi too), or set the sign alone in a face of the same weight. There, Anton, Inter, Manrope, Mona Sans, Montserrat, Oswald, Poppins and Raleway had it; Bodoni, Franklin Gothic, Futura, Garamond, Gotham, Impact and Syne didn't.
