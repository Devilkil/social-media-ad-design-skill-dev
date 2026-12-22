# Art Direction & Photography

Every image must look *decided*: a camera position, a lens, a light, a surface, a grade. Generated or shot, the standard is high-end commercial photography.

---

## 1. Art-direction spec

```
Subject & action:
Setting / surface / background:
Camera angle & height:
Lens feel (mm equiv.) & aperture/DoF:
Framing & crop (what's cut, where's the space for type):
Key light (type, direction, hardness, colour temp):
Fill / rim / practicals:
Shadows (shape, length, density):
Materials & textures to feel:
Colour palette & grade:
Mood in three words:
Reference principle (from research):
Type zone (where copy will sit, kept clean in the image):
```

## 2. Camera

| Choice | Effect | Use |
|---|---|---|
| Low angle (camera below subject) | power, monumentality | automotive, sportswear, architecture, hero products |
| High / overhead (flat lay, 90°) | order, graphic, catalogue | food, accessories, kits, modular grids |
| Eye level | honesty, documentary | people, lifestyle, testimonials |
| Dutch tilt | instability, energy | only with a reason (sport, youth) |
| Worm's eye | drama, scale exaggeration | forced perspective, sneakers, cars |
| 14–24mm wide | distortion, immersion, dynamic | action, interiors, forced perspective close to lens |
| 35mm | natural storytelling | lifestyle, street, editorial |
| 50mm | neutral, true | product with context |
| 85–135mm tele | compression, flattering, isolating | portraits, beauty, cars on roads, fashion |
| 100mm macro | texture, material, intimacy | close-ups, cosmetics, food, watches |
| f/1.4–2.8 | shallow DoF, isolation | lifestyle, beauty, hero detail |
| f/8–16 | everything sharp, graphic | packshots, flat lays, architecture |

## 3. Light

- **Hard single source (sun / bare strobe):** graphic shadows, contemporary, confident. Fashion, beverages, summer, Mediterranean.
- **Large soft source (softbox / window):** gentle wraparound, premium, clean. Beauty, tech, skincare.
- **Rim / edge light on black:** silhouette, luxury, mystery. Automotive, spirits, watches, launch teasers.
- **Top light with fall-off:** sculptural, museum-like. Hero products.
- **Gobo / patterned shadow (blinds, leaves):** narrative, time-of-day, warmth.
- **Coloured gels:** night, nightlife, gaming, tech — two-colour split (complementary) at most.
- **Golden hour / blue hour:** emotion, aspiration — automotive, travel, lifestyle.
- **Practicals (lamps, screens in frame):** realism, cinematic interiors.
- Shadows must agree with the light: direction, softness (source size ÷ distance), contact shadow under every object.

## 4. Colour grading
- Palette: brand colours (fixed) → environment colour (supports) → one accent.
- **Tonal:** luxury, calm. **Complementary split:** energy; orange/teal is overused, so try muted red/green, violet/yellow, blue/ochre. **Desaturated with one saturated object:** points at the product.
- **Film references:** Portra (warm skin, soft highlights), Ektachrome (saturated, cool), Cinestill (halation, night).
- Blacks rich but not crushed; highlights rolled off, not clipped.

## 5. Materials and product fidelity

- Product proportions, label, logo, colour, materials, part count must match the real product. Compare side by side with the brand's own packshot before approval.
- Glass: needs a defined edge (dark lines from black cards) and believable refraction.
- Metal: reflects environment — show gradients from studio cards, not random noise.
- Liquid: condensation droplets of varied size, consistent with temperature story.
- Fabric: visible weave at macro; drape responds to gravity.
- Skin: pores and texture retained — no plastic smoothing.
- Reflections must match the environment shown.

## 6. Genre playbook
- **Product hero:** one light idea, a surface with character (stone, paper, metal, coloured acrylic), 15–30° off front, type zone kept clear.
- **Fashion:** attitude over product; hard light; crop at the shoulder or the hand.
- **Food:** appetite is texture, moisture and motion (pour, crumb, steam); overhead for graphic, 45° for hero, macro for craving. No fake steam.
- **Automotive:** low angle, tele compression, rim light in studio, blur only on background or wheels, reflections that tell where it is.
- **Beauty:** large soft light, macro of the product's texture, real skin.
- **Tech:** cool-neutral, edge light on the silhouette, real UI on screens.
- **Lifestyle:** real moments, natural light, 35mm, the product used, not posed.

## 7. The picture prompt

Write it like the call sheet a photographer gets: about 150 words, whole sentences, in this order.

1. **Kind and camera.** "Studio still-life photograph for a design magazine, medium-format camera, 80 mm lens, straight on at the height of the object." Or an editorial portrait, a documentary photograph.
2. **Background as a decided colour.** One smooth wall, paper sweep or cloth; its material and a quiet, named colour that sets off the product: celadon lime plaster, lilac paper, bottle-green card. Nearly plain, from edge to edge, a little darker towards one side.
3. **Subject.** Material, make, where it stands, its share of the height. In a conceptual picture one thing is wrong, missing or out of place, everything else is boringly right: say it as a plain fact with count, size and position, and let it fill a third of the frame.
4. **One light.** From which side, hard or soft, the shadow it throws and where that falls, "its source far outside the picture". "Window light" paints a window into the picture.
5. **Two real traces of use on the subject:** tarnish, a damp line, a crease. None on the wall. Our first recipe asked for three marks of wear in every scene and got peeling paint in every ad.
6. **Empty area,** named: "everything above it is calm, bare plaster".
7. "Three quiet colours only: … Natural grain, true-to-life contrast, dry matte surfaces."

Say what is there, not what isn't: naming a thing can add it, and Photoshop's Generative Fill answers "no people" with bare texture. "Surreal", "cinematic", "8k", golden hour and haze give the look people call AI.

**Tested in December 2026:** nine scenes written this way gave a usable picture at the first or second try. In twenty earlier tests, nine people crowding one socket in a big room vanished at 200 px; objects, gaps, crowds and poses came out right the first time; an idea that hangs on a thin shadow or a reflection falling exactly on somebody failed about every second time.

**Then grade it.** `grade()` in the kit gives picture and page the same black and the same white; take a little saturation out, and put one fine grain over everything last.

## 8. Compositing the real product

When product fidelity matters, generate the *environment* with a matching camera/light description, then composite the brand's real packshot (background removed): match perspective, add a contact shadow (`filter: drop-shadow` is not enough — draw a blurred ellipse under the base plus a soft cast shadow in the light's direction), match colour temperature with a subtle overlay, add grain to both layers equally.

**Words inside the picture** belong to a surface: a wall, a bench, the back of a truck, a page. The best one is the place the idea leaves empty: an ad for a second car that is never at home put its line on the bare asphalt beside a snowed-in one. Leave that surface empty in the picture and set the words live on it. In the Photoshop kit `onto` follows a road or wall seen at an angle, `worn` breaks painted letters where the surface is scratched, `blend: "multiply"` lets a wall's light and stains through dark ink, `turned()` follows a card that hangs askew. For print on a bright page or label, put the picture on top with `multiply` (`mix-blend-mode` in HTML) and the print underneath: it takes the scene's light, and white ink is bare paper.

**No photo and no generator?** Say so, then let what the viewer must believe decide: a licensed photograph, type alone, a plan or diagram, rendered material (`form-that-behaves.md`), scanned or cut-paper texture. Flat vector objects standing in for a photograph are the weakest choice. 3D only when the brief asks for it (`still-life-3d.md`).

**Flat drawing:** correct but lifeless unless the line has a hand. Use `templates/hand-line.html` (pen wobble + paper grain, on the drawing only) and draw what identifies the object (pipes, handles), not just its outline.

## 8b. Photography route: choose before you design
1. **Real photos exist:** art-direct the crop, grade and placement; retouch only light, dust and colour. Where the picture is the proof (a photographer's work, a flat, a dish, a result), this or a shoot is the only honest route; a generated one may only show a scene that is plainly staged.
2. **A shoot is possible:** write a one-page shoot brief: idea in one line, shot list per format, camera height and lens, light (§3), surface and props, wardrobe, what must be real, the three frames that matter most. Shoot every format's crop, not only the hero.
3. **Generated**, with Google Flow, Firefly or whatever is connected (ask before anything that costs money):
   - Prompt from §7, two pictures at a time, 3:4 first (that model has no 4:5), the largest size. Through the Google Flow connector name the model "Nano Banana 2 Lite": on 22 December 2026 the newer ones ended in a download error every time. Try them again now and then. If two tries lose the idea, simplify the picture, not the wording.
   - Every other format starts from the approved picture: pass it as the reference and change only the framing, or grow it (below). A correction works the same way: "The same photograph. Two things are different: …" kept page, light and every detail and changed only what was named. A reference passes its generator's logo on, so look for two. A 4:1 picture is exactly five 4:5 carousel slides; keep faces and the wrong thing off the cuts.
   - Look at it full size for §9. Choose another before repairing much.
   - **Clean it in Photoshop:** `py <SKILL>/scripts/check.py photo <job> <picture> --fill corner --name jam` takes the generator's logo out with Generative Fill (Flow and Gemini put it a sixth of the short side in from the right and the bottom; only the star itself is filled, so a shoe or a hand under it survives) and saves `assets/jam.png` with a sheet to look at: before, after, and the whole picture as small as on a phone. **If the wrong thing doesn't read there, make another picture before you build.** `--fill x,y,w,h` removes a stray object, `--plain` does small marks at once and without AI, `--grow 1080x1920 --at 0.35` makes a Story out of a post (`--at 0` keeps the old picture at the top, 1 at the bottom); look for things that weren't there, like a branch or a track that leads nowhere. Generative Fill needs an Adobe account and may use its credits.
   - Real product in the ad: composite it (§8). The picture stays AI-made after cleaning: write that in the delivery note (`ad-rules.md` §2). Keep the prompts in the job folder.
4. **No photography** when the idea is type, a diagram or a drawing with a hand, not because photos are missing.
Whatever the route, the photo must carry the idea in a 200 px thumbnail.

## 9. AI-tell checklist — reject the image if:
- Plastic skin, too-perfect symmetry, extra fingers, melted text or logos
- Glow/rim light from nowhere, shadows pointing different ways, no contact shadow
- Over-sharpened edges, HDR halos, oversaturated teal-orange
- Random bokeh orbs, floating particles, lens flare as decoration
- Generic "futuristic" backgrounds, neon gradients, holographic nonsense
- Product with wrong proportions, size or logo, invented buttons or details
- Made-up lettering on small things (helmets, labels, papers), two people with the same face, a second picture joined by a hard line, a stranger's hand or shoe at the edge after growing
- A set-up everybody has seen: a broken stone ledge under a slanted window shadow, coral on hard-lit lilac, cut-outs with a white rim on halftone dots, a thin serif running over the photo's edge (all four from our own posts, named by an independent critic)
- A real maker's badge or face on a car, phone or shoe
- **Signs of the wrong community:** the generator gave a Muslim family at Eid bindis and vermilion in the hair. Zoom in on foreheads, hair, wrists, clothes and doorways, and say in the prompt what nobody wears
