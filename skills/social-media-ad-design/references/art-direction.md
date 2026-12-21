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

## 7. Image generation prompt anatomy

`[shot type + subject + action], [setting/surface], [camera angle, lens mm, aperture], [lighting setup with direction + quality + colour temp], [materials/textures], [colour palette/grade], [mood], [composition: subject placement + negative space for text on the left/top], [photographic realism cues: "shot on medium format, natural film grain"]`

Avoid "8k, masterpiece, hyperdetailed" and the like: they push toward the generic AI look.

## 8. Compositing the real product

When product fidelity matters, generate the *environment* with a matching camera/light description, then composite the brand's real packshot (background removed) in Photoshop, HTML or Figma: match perspective, add a contact shadow (`filter: drop-shadow` is not enough — draw a blurred ellipse under the base plus a soft cast shadow in the light's direction), match colour temperature with a subtle overlay, add grain to both layers equally.

**Words inside the picture:** render or photograph the scene with a blank white card, page, label or wall, put that picture on top with `blend: "multiply"` (`mix-blend-mode` in HTML) and set the print underneath as live text and shapes. The words take the scene's light and shadow and stay editable; white ink is bare paper. Leave white under everything that already has its colour in the picture. Dark print on a small white card can also go on top, multiplied. `frame()` tells you the pixel any point of a Blender scene lands on; `turned()` in the Photoshop kit prints on a card that hangs at an angle.

**No photo and no generator?** Don't default to flat vector shapes every time. Choose between: a **3D still life in Blender** (`scripts/blender_kit.py`: real glass, light and depth; best when the viewer must believe "this happened to someone"), drawn plan or diagram, rendered material (`form-that-behaves.md`), type alone, scanned or cut-paper texture, or a licensed/brand photograph. Let what the viewer must believe decide.

**Flat drawing:** correct but lifeless unless the line has a hand. Use `templates/hand-line.html` (pen wobble + paper grain, on the drawing only) and draw what identifies the object (pipes, handles), not just its outline.

**3D still life, what made it believable:** printed things are paper, not decals (`paper()` lays a ticket, list or page on a curved book; a stamp printed into the page reads as real; `shoot(view="Standard")` keeps print colours, AgX greys them); light only from where the scene would have it (a fridge lights itself; `window()` throws evening sun with bar shadows on a wall or table); eye level at object height with straight verticals; bevels on every edge and bump on soft things; glass with wall thickness; a label that sits on the object instead of a logo in the corner; one sign that a person was there. `frame()` places the object on a pixel of your choice, so one scene gives every format its own composition; `mottle()` gives clay, plaster and paint their patches. Simple round and boxy objects work. Allow about eight tool calls: a draft at half size, a look, the finals. Don't try people, cloth, cutlery or hands; crumbs need five or more sizes or they look like beads.

## 8b. Photography route: choose before you design
1. **Real photos exist:** art-direct the crop, grade and placement; retouch only light, dust and colour.
2. **A shoot is possible:** write a one-page shoot brief: idea in one line, shot list per format, camera height and lens, light (§3), surface and props, wardrobe, what must be real, the three frames that matter most. Shoot every format's crop, not only the hero.
3. **Generated imagery:** generate the environment and light; composite the real product (§8). Generate 4–8 options, pick by the idea, not by polish. Keep seeds and prompts in the job folder.
4. **No photography:** type, drawing, collage, data or a simple 3D still life (`blender_kit.py`, `grain_bed.py`). Choose this for the idea, not because photos are missing, and say so.
Whatever the route, the photo must carry the idea in a 200 px thumbnail. Check casting, hands, text in the image and product details against §9 before it goes near a layout.

## 9. AI-tell checklist — reject the image if:
- Plastic skin, too-perfect symmetry, extra fingers, melted text or logos
- Glow/rim light from nowhere, shadows pointing different ways, no contact shadow
- Over-sharpened edges, HDR halos, oversaturated teal-orange
- Random bokeh orbs, floating particles, lens flare as decoration
- Generic "futuristic" backgrounds, neon gradients, holographic nonsense
- Product with wrong proportions, wrong logo, invented buttons or details
