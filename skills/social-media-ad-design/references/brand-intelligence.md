# Brand intelligence

Every ad must feel like it belongs to that brand, and like the best thing it has done lately.

## 1. What to collect, in this order
1. The user's own files. They override everything public: ask for them at Professional and Advanced depth. Product pictures go into `assets/client/`.
2. **Guidelines:** `<brand> brand guidelines pdf`, press kit: logo files, clear space, colours, typefaces.
3. **Site:** real fonts (`getComputedStyle(el).fontFamily`), colours, photography, tone.
4. **Social grid:** the last 30 posts: layouts that recur, what gets comments and saves, how the logo is used.
5. **Campaigns** (case studies, Ads of the World): the line, the device, the agency. What runs now: Meta Ad Library.
6. **3 to 5 competitors** through the same lens: what they all do is the category's code.

## 2. The brand's DNA: fixed and free
Write it to `research/brand.md`, and into the memory once the client has approved an ad (`brand_memory.py init`, one file per client, never mixed):

| Part | Ask | Option |
|---|---|---|
| Position | what it stands for, against what | `--position` |
| Audience | whose life, which references | `--audience` |
| Feeling | the state it leaves people in, one word | `--feeling` |
| Voice | how it speaks, words it never says | `--voice`, `--avoid` |
| Photographs | light, distance, people or none, what never appears | `--photos` |
| Letters | faces, sizes, how they behave | `--fonts`, `--type` |
| Composition | where things sit, how much air | `--layout` |
| Colour | values, and which one leads | `--colours` |
| Culture | places, languages, what is close to them | `--culture` |
| Limits | law, contract, taste | `--limits`, `rule` |
| **Free** | what may change from ad to ad | `--free` |

Only what their material or an approval shows, with its source; guesses are marked as guesses. Then three lines: **codes to keep** (2 or 3 things that name the brand without its logo), **category codes to break**, **the stretch** (one thing it hasn't done, still itself).

No codes yet? Take one from what it leaves behind in real life: a service's sticker or tag, a delivery brand's tape, a clinic's card. It becomes the sender and the proof at once (Saaf test, 16 Dec: brand presence 6 to 8). Weak identity: propose one type pair, 3 or 4 colours from the product, one rule for the logo and one for pictures, as a recommendation.

## 3. Habits of a kind of brand, and a way out

| Brand | Everybody does | Try |
|---|---|---|
| Old luxury | serif, gold, black, symmetry | a brutal crop, humour, documentary light |
| New luxury | empty space, tone on tone | oversized letters, extreme macro, an odd colour |
| Challenger | loud colour, big claims | deadpan quiet, intelligence |
| Tech | dark, edge light, product hero | an editorial serif, hands, analogue texture |
| Wellness | pastels, soft light | hard sun, graphic shadows, honesty in type |
| Fintech | purple gradient, phone | type-led wit, everyday objects |
| Sport | athlete, diagonal, grit | stillness, abstraction, poetry |
| Food | pack and splash | macro texture, a menu in type, the hand that cooks |

## 4. Learning, without learning nonsense
Save what the client said in their words (`feedback --verdict reject --tags sender --picture scene.png`: pictures taken and refused come back as one board before the next job), approvals, corrections made by hand, and numbers (`result`, `trend`). **One remark is one person on one day** and stays with that job. Said twice: ask whether it is their rule (`rule`). `brand_memory.py lessons` shows what several clients said; it becomes a rule for everybody only with 3 jobs of 2 clients **and** a blind comparison that proved it (`promote`; `--retire` takes it back). Never carry one client's taste, numbers or secrets into another's work.

## 5. Before delivery
Cover the logo. A follower of the brand should still name it. If a rival's follower thinks it is theirs, it fails.
