# Form that behaves

Load in steps 5 to 7 when the brief asks for distinctive, experimental or studio-level work. Learned from 24 boards (1,151 images viewed on contact sheets) and six finished pieces, December 2026.

## The rule
The design performs its subject. If a caption is needed to connect the picture to the idea, the picture is wrong.

1. Write the human truth in one plain sentence.
2. Find the **verb** in it: stretches, loses, tosses, weighs, mends, waits.
3. Make type, layout or colour do that verb. No extra illustration of it.
4. Test: hide the copy. Is something still happening to the form? Then swap the brand for another category. If it still works, it isn't specific enough.

| Verb | What did it |
|---|---|
| stretches | one homography pulls a small label into a headline-sized shadow |
| loses | only the affected letters lose their ink, kept as an emboss |
| tosses | the same letters rotate row by row until one word becomes another |
| weighs | colour areas drawn to the recipe's true proportions |
| mends | the round letter is a hole, darned in the wrong colour |
| waits | everyone looks at the gap, and the copy stands in it |

## Saturated: avoid
Dither and ASCII portraits; words packed into an animal silhouette; CMYK overprinted alphabets; blurred gradient orbs; chrome and liquid; fake coordinates and technical captions; perfume on a stone plinth; beige with a thin serif.

## Craft notes
- **Material without a photo shoot:** words can be built from the product itself with a short numpy script: pack particles inside a letter mask, shade each as a sphere from one low light, give each its own shadow, and move the shadow away as the particle rises. One place cue (the pan's dark edge) turned "gold wall" into "hot oil". For a bed of soil, coffee, salt or spice to bury things in: `scripts/grain_bed.py`. Use either only when the material is the message.
- Make the calm state and the active state with the same script. The difference between two slides is then the idea, not a new style.
- Transformed SVG goes soft when scaled up with `matrix3d`. Draw it at 4x and scale down.
- For a series, fix the rule and let the content change the layout.
- When form deliberately breaks a check (faint letters, busy cloth), keep the rest of the piece fully legible and name the exception on delivery.
- `originality_check.py` may mark flat colour-block layouts "close" against unrelated photos, because they share one big edge. Open both images and decide by eye.
- The checker measures safe zones on the visible ink. It can't see drawn lines or shapes that cross the letters, so check that by eye.
