# Rules that stop an ad

Load in step 1 when the category is regulated (property, health, food, finance, education, alcohol, gaming, transport), the ad shows an offer, or the copy speaks about the viewer. An ad that gets rejected or fined is not a good ad.

Read on 22 December 2026. Meta's rules come from its own pages; most of the Indian ones from law firms' summaries, because the government pages couldn't be opened. This is a checklist, not legal advice: confirm the current text before a launch.

## 1. First question: may this be advertised here, now?
If the service itself is disputed or licensed, find out before designing and tell the client. Example: bike taxis in Karnataka were halted in 2025 and allowed again by the High Court in January 2026; the Supreme Court dismissed the State's appeal that November.

## 2. Any ad on Facebook or Instagram
- **Never tell viewers what they are.** Meta rejects copy that says or implies it knows someone's religion, race, age, sexuality, disability, health, money trouble, criminal record or name. Talk about the product, the moment or other people instead. This usually makes a better line too.
  - ✗ "Losing your hearing?" ✓ "Festival families repeat everything twice."
  - ✗ "Struggling with debt?" ✓ "A loan that shows the total first."
- **Never make people feel bad about their body.** No insults, no ideal body to live up to, no pinched fat.
- **Before and after:** not side by side for weight loss or wrinkles.
- **No unqualified body or health result by a date** ("5 kg in 30 days"). Meta calls it clickbait.
- **AI-made pictures have to be declared.** Meta adds "AI info" when it detects one, next to "Sponsored" if a lifelike person is shown, and wants advertisers to disclose it themselves in political and social-issue ads. In India large platforms must ask the uploader to declare realistic AI pictures and label them (IT Rules, since 20 February 2026). Taking the generator's logo out of the layout changes nothing about that: say in the delivery note that the picture is AI-made and that the label must be set when posting.
- **A generated picture of what is sold is a claim.** The dish, the flat, the photographer's work, the result of a treatment: if the client can't deliver exactly that, the picture misleads. Use their own photograph, or make it plain that the scene is staged.
- Weight loss, supplements and cosmetic products: target adults only. Put it in the delivery note.
- Alcohol: adults only, and not at all in some places, including Bihar, Gujarat, Lakshadweep, Manipur and Nagaland. The minimum age differs by state (25 in Maharashtra and Delhi).

## 3. India: what the category needs

| Category | The ad must | The ad may not |
|---|---|---|
| **Property** (real estate, senior living, apartments, villas, plots) | show the project's RERA registration number and the authority's website; some states add a QR code or a type size | run before the project is registered |
| **Coaching** (exam coaching, tuition, education) | with a successful student: show rank, course and whether it was paid, and have written consent given after the result | guarantee a selection, rank, mark or job; invent urgency |
| **Medicines and remedies** (ayurveda, herbal, pharmacy, health, hospitals) | | promise to cure, prevent or diagnose a listed disease, among them diabetes, deafness, cataract, blindness, obesity, blood pressure and impotence |
| **Food** (snacks, spices, sweets, milk, ghee, honey, flour, bakery, tea, coffee, soft drinks, ice cream, restaurants) | meet set conditions for "natural", "fresh", "pure", "original", "traditional", "authentic" | say "home-made" or "recommended by doctors", or run down another maker's food |
| **Mutual funds** (finance, investment) | carry the standard risk warning word for word; a new common code was approved in September 2026, so ask which text applies | show a celebrity without approval |
| **Insurance** (life, health, motor cover) | be recognisable as insurance and show the insurer's registered name; since 2024 each insurer's own advertisement committee sets the rest, so ask for its lines (usually IRDAI registration number, UIN, "read the sales brochure") | show a benefit as guaranteed when it isn't; claim a market rank; be run by a partner to sell a policy |
| **Online money games** (rummy, poker, betting, casino) | | be advertised at all (2025 Act) |
| **Alcohol, tobacco** (beer, wine, whisky, rum, vodka, cigarettes) | | hide behind another product with the same name |
| **Any offer** | have the stock; state the limits; set conditions in the claim's language and typeface | say "free" when packing or delivery is charged |

**European Union:** a price cut shows the lowest price of the last 30 days, and prices include tax. **Anywhere else:** search the regulator's own site for "<category> advertising", and Meta's page for the category.

## 4. What it changes in the job
- Put the required line in the first layout as `data-role="legal"` (`legal | …` in Photoshop). Added at the end it ruins the composition.
- Ask for the number or the exact wording; never invent it. Until it arrives, list it under "To confirm with the client".
- `check.py design` prints a `rule:` line for what it recognises: viewer, body, result by a date, guaranteed result, cure, missing RERA number, risk warning or insurer's lines, money games. It knows common wordings in English and some in Hindi, and can't judge a picture.

## Sources
Meta: [personal attributes](https://transparency.meta.com/policies/ad-standards/objectionable-content/privacy-violations-personal-attributes/), [health and wellness](https://transparency.meta.com/policies/ad-standards/restricted-goods-services/health-wellness/), [alcohol](https://transparency.meta.com/policies/ad-standards/restricted-goods-services/alcohol/). India: [property](https://taxguru.in/?p=696551), [state rules](https://www.livelaw.in/consumer-cases/west-bengal-rera-registration-website-addresses-advertisements-252995), [offers and disclaimers](https://forumias.com/blog/?p=194697), [free and bait offers](https://www.indialaw.in/blog/civil/ccpa-misleading-ads-endorsements/), [coaching](https://chambers.com/articles/ensuring-transparency-2024-guidelines-on-preventing-misleading-ads-in-the-coaching-sector), [medicines](https://en.wikipedia.org/wiki/Drugs_and_Magic_Remedies_(Objectionable_Advertisements)_Act,_1954), [food](https://www.legal500.com/intelligence/india/food-drugs-healthcare-life-sciences/food-safety-and-standards-advertising-and-claims-regulations-2018-a-deeper-dive-into-compliance-wef-july2019), [money games](https://prsindia.org/billtrack/prs-products/prs-bill-summary-1755751535), [mutual funds](https://vinodkothari.com/2026/06/sebis-new-advertisement-code-dil-khol-ke-advertise-kar/), [insurance](https://www.legal500.com/intelligence/india/media-telecoms-it-entertainment/looking-ahead-the-future-of-insurance-advertising-norms-in-india), [bike taxis](https://www.barandbench.com/news/supreme-court-allows-bike-taxis-in-karnataka-rejects-states-appeal-to-restore-ban). EU: [unfair pricing](https://europa.eu/youreurope/citizens/consumers/unfair-treatment/unfair-pricing/index_en.htm). AI pictures: [Meta's label](https://www.meta.com/help/artificial-intelligence/355108217670024/), [Meta on ads](https://about.fb.com/news/2025/02/gen-ai-transparency-metas-ads-products/), [who must label in India](https://chambers.com/articles/who-must-label-ai-content-in-india-it-rules-2026), [the IT Rules amendment](https://www.nishithdesai.com/research-and-articles/hotline/technology-law-analysis/deepfakes-disclosure-and-due-diligence-unpacking-indias-sgi-amendments-15532).
