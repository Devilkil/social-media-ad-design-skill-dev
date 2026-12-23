# Art Direction & Photography

Every image must look *decided*: a camera position, a lens, a light, a surface, a grade. Generated or shot, the standard is high-end commercial photography.

---

## 1. The spec
The form in `scripts/picture_prompt.py new` serves a shoot as well as a generator: idea, subject, set, light, camera, colour, finish, output. Light by purpose, set, people, balance and colour relations: `photo-direction.md` §4–7. Below is what it doesn't say.

## 2. Camera

| Choice | Effect | Use |
|---|---|---|
| Low angle | power, monumentality | automotive, sportswear, architecture, hero products |
| Overhead, 90° | order, graphic | food, accessories, kits, grids |
| Eye level | honesty, documentary | people, lifestyle, testimonials |
| Dutch tilt | instability, energy | only with a reason |
| 14–24mm wide | distortion, immersion | action, interiors, forced perspective close to the lens |
| 35mm | natural storytelling | lifestyle, street, editorial |
| 85–135mm tele | compression, flattering, isolating | portraits, beauty, cars on roads, fashion |
| 100mm macro | texture, intimacy | cosmetics, food, watches |

## 3. Light with a mood
- **Gobo (blinds, leaves):** time of day; worn on beige walls. **Coloured gels:** two that mix into a third on the subject; more for a stage, a club, a festival. **Golden or blue hour:** travel and cars, when the sun's place in the frame is decided. **Lamps in the frame:** they must light what stands beside them.
- Softness is the size of the source against its distance; it is the same for everything in the picture.

## 4. Grade
- **Tonal:** calm, luxury. **Complementary:** energy; orange and teal is overused, so muted red and green, violet and yellow, blue and ochre. **One saturated thing in a dulled world:** points at it. **Everything saturated:** joy, needs one family in charge and clean whites.
- **Film:** Portra (warm skin, soft highlights), Ektachrome (saturated, cool), Cinestill (halation, night).
- Blacks rich but not crushed; highlights rolled off, not clipped.

## 5. Materials and product fidelity
- Proportions, label, logo, colour, materials and part count match the real product. Compare side by side with the brand's own packshot.
- **Glass:** dark lines from black cards at its edge, believable refraction. **Metal:** clean gradients from studio cards. **Liquid:** droplets of varied size that fit the temperature. **Cloth:** visible weave, folds that obey gravity. **Skin:** pores stay. Reflections show the room that is there.

## 6. What good pictures in the trade have
The trade's clichés: `industry-playbooks.md`.
- **Cars, motorcycles:** one body line drawn by a strip of light; ground, reflection and speed belong to the same place.
- **Beauty:** skin one could touch; the product's own matter (smear, gel, powder) as the landscape.
- **Fashion:** an attitude, a gesture nobody is asked to make, cloth in motion or under strain.
- **Jewellery, watches:** fire in one stone, black lines on metal, real scale, a set that has nerve.
- **Food, drink:** moisture, crumb, char, the moment before the bite; light from behind.
- **Technology:** what it does to a person or a room; the object treated as architecture.
- **Architecture, interiors:** exact verticals, one hour of light, a person or a trace of use for scale.
- **Industry:** scale, heat, dust, order; the worker as an equal.
- **Healthcare:** a particular person doing what they couldn't do before.
- **Sport:** the instant the body gives everything, or the silence after it.
- **Shops, offers:** abundance with an order, the thing at its real, delicious size.
- **Culture, entertainment:** a world with its own rules, or the poster as an artwork.

## 7. The picture
What happens in it, whom to cast, ground, light, camera, prompt and corrections: `photo-direction.md`.

**Fails about every second time:** an idea that hangs on a thin shadow, or on a reflection falling exactly on somebody; a face seen only as a reflection; many people round one small thing.

**Then grade it.** `grade()` in the kit gives picture and page the same black and the same white; take a little saturation out, and put one fine grain over everything last.

## 8. Compositing the real product

When product fidelity matters, generate the *environment* with a matching camera/light description, then composite the brand's real packshot (background removed): match perspective, add a contact shadow (`filter: drop-shadow` is not enough — draw a blurred ellipse under the base plus a soft cast shadow in the light's direction), match colour temperature with a subtle overlay, add grain to both layers equally.

**Words inside the picture** belong to a surface: a wall, a bench, the back of a truck, a page. The best one is the place the idea leaves empty: an ad for a second car that is never at home put its line on the bare asphalt beside a snowed-in one. Leave that surface empty in the picture and set the words live on it. In the Photoshop kit `onto` follows a road or wall seen at an angle, `worn` breaks painted letters where the surface is scratched, `blend: "multiply"` lets a wall's light and stains through dark ink, `turned()` follows a card that hangs askew. For print on a bright page or label, put the picture on top with `multiply` (`mix-blend-mode` in HTML) and the print underneath: it takes the scene's light, and white ink is bare paper.

**No photo and no generator?** Say so, then let what the viewer must believe decide: a licensed photograph, type alone, a plan or diagram, rendered material (`form-that-behaves.md`), scanned or cut-paper texture. Flat vector objects standing in for a photograph are the weakest choice. An openly made world, 3D or model: `still-life-3d.md`.

**Flat drawing:** correct but lifeless unless the line has a hand. Use `templates/hand-line.html` (pen wobble + paper grain, on the drawing only) and draw what identifies the object (pipes, handles), not just its outline.

## 8b. Photography route: choose before you design
1. **Real photos exist:** art-direct the crop, grade and placement; retouch only light, dust and colour. Where the picture is the proof (a photographer's work, a flat, a dish, a result), this or a shoot is the only honest route; a generated one may only show a scene that is plainly staged.
2. **A shoot is possible:** write a one-page shoot brief: idea in one line, shot list per format, camera height and lens, light, surface and props, wardrobe, what must be real, the three frames that matter most. Shoot every format's crop, not only the hero.
3. **Generated**, with Google Flow, Firefly or whatever is connected (ask before anything that costs money):
   - Prompt, criticism and corrections from `photo-direction.md`; commands, sizes and model are on the page after the idea check (`templates/picture-and-build.md`).
   - `check.py photo … --fill corner` takes the generator's logo out (only the star itself, so a hand under it survives), `--fill x,y,w,h` a stray object, `--plain` small marks without AI. After `--grow`, look for things that weren't there, like a track that leads nowhere. Generative Fill needs an Adobe account and may use its credits.
   - Real product in the ad: composite it (§8). The picture stays AI-made after cleaning: write that in the delivery note (`ad-rules.md` §2). Keep the prompts in the job folder.
4. **No photography** when the idea is type, a diagram or a drawing with a hand, not because photos are missing.
Whatever the route, the photo must carry the idea in a 200 px thumbnail.

## 9. AI-tell checklist — reject the image if:
- Plastic skin, faces mirrored left to right, extra fingers, melted text or logos
- Glow/rim light from nowhere, shadows pointing different ways, no contact shadow
- Over-sharpened edges, HDR halos, oversaturated teal-orange
- Random bokeh orbs, floating particles, lens flare as decoration
- Generic "futuristic" backgrounds, neon gradients, holographic nonsense
- Product with wrong proportions, size or logo, invented buttons or details
- Made-up lettering on small things (helmets, labels, papers), two people with the same face, a second picture joined by a hard line, a stranger's hand or shoe at the edge after growing
- A set-up everybody has seen: a broken stone ledge under a slanted window shadow, coral on hard-lit lilac, cut-outs with a white rim on halftone dots, a thin serif running over the photo's edge (all four from our own posts, named by an independent critic)
- A real maker's badge or face on a car, phone or shoe
- **Signs of the wrong community:** the generator gave a Muslim family at Eid bindis and vermilion in the hair. Zoom in on foreheads, hair, wrists, clothes and doorways, and say in the prompt what nobody wears
