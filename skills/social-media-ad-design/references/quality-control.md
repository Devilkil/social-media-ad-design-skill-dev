# Quality control

Look at every design as somebody who has seen ten thousand ads and is bored by nine thousand of them.

## 1. Process
1. **Render, then look.** Never judge from code or a description.
2. `check.py design`: fix what it names. Then its `-close.png`: idea at tile size, letters, joins. Read every word and count every number.
3. **Find the weakest answer** in §2 and change that. Three loops, then replace the idea.
4. **Let someone else judge** (`creative-review.md`). Your own score proves nothing: six earlier posts gave themselves 83 to 89 of 100, with small type nobody could read on a phone.

**What the scripts can't see** (each passed the checks in test work): the product reads as another object (a cooker as a frying pan, a purifier as a water heater); the key fact of the story isn't in the picture; lines of the picture cross letters; bright specks behind small type; two equal overlapping circles (a card logo); white on white; an empty lower half in 9:16 (set the message high, run the largest shape under the bar); words drawn inside an image. Ask: *what is the object, who is speaking, what just happened?* A stranger answers all three from the picture.

## 2. Six questions, each with one line of evidence
| Ask | It works because | It fails because |
|---|---|---|
| **Idea** | you can tell it tomorrow in one sentence; picture and line need each other | the picture illustrates the line; two ideas; everybody's first one |
| **Owner** | cover the logo and it is still theirs | a rival could sign it |
| **Order** | first, second, third are plain in a second | two things shout; or all is equal, however tidy |
| **Letters** | the face is a decision, the spacing is set by hand | the default face, sizes almost alike |
| **Picture** | the frame is built from one thing, the light shows the matter, the place is a decision | correct and ordinary, AI tells, mood instead of meaning |
| **Use** | it stops this audience and says what to do or remember | pretty, and nobody knows what it wants |

Quiet, loud, symmetrical, crowded: none of these is a fault or a merit. The question is what it does for the idea.

## 3. Habits to question
Habits of the machine. Each can be right: then say what it does for this idea. Without that, change it:
- **Template layout:** centred product, headline above, logo below, because nobody decided; everything the same size
- **Web-page look:** rounded cards, chat bubbles, glass panels; more than five icons, two icon rows, tiles behind icons, line and filled icons mixed
- **Effects as ideas, or as light:** purple-blue or orange-pink gradients, glows, bevels, mirror images, rain or dust laid over, flares, bokeh, blobs, sparkles, floating spheres (`layout-intelligence.md` §3)
- **Stuck-on selling:** starbursts, ribbons, "premium quality" lines, price bursts on premium goods. A badge, tag or stamp is right where the real thing would hang, with a real fact on it
- **Riddles:** a line one has to work out; a button disguised as a prop; an accent that is nowhere in the picture
- **Stock thinking:** handshakes, laptops on desks, wireframe globes, floating product with random splash, fruit or leaves, festival clutter, a licensed character as the idea
- AI tells (`art-direction.md` §9); more than ~25 words where nobody will stop to read
- An existing campaign's idea or composition (never right)

`scripts/slop_check.py` flags generated-looking copy and styling, `scripts/concept_check.py` common ideas. Both find habits; neither replaces looking. **Another fashionable look is not the cure:** replace a cliché by something from this brand, product or street.

## 4. "It feels generic"
In order: is there an idea (if not, no layout helps)? Does one thing dominate, 3:1 or more? Is anything unexpected? Is the typeface a decision? Does the colour come from the product or the brand? Delete each decoration: is anything lost?

A critique (task E) or a written review: `templates/design-review.md`.
