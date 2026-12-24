# Where things stand in 6,477 studied ads, and what kind of picture they use

Every ad in the library was looked at for its layout in December 2026: in which ninth of the picture the subject, the headline and the logo stand, how big they are, what the headline lies on, and what kind of picture it is. Brightness, colours and the height of the letters were measured. Ask for your own cut: `py scripts/pin_search.py --trade <trade> --where`, or see examples with `--trade <trade> --strong --headline left --board layouts.jpg`.

**What is usual is not what is right.** Use the numbers to know what the viewer has already seen today, then decide.

## All ads
- **Subject:** in the middle of the page in 78%, large in 82%, cut by the edge in only 9%, a group or a crowd of things in 38%. A subject off the centre or cut by the edge is still rare.
- **Headline:** top third 33%, middle 28%, bottom 19%, none 21%. Of those with one, 50% lies on plain ground, 33% over the picture, 8% is part of the scene, 6% is woven with the subject and 2% has a panel of its own. Capital letters are about 6% of the picture's height at the median.
- **Logo:** bottom third 32%, top third 24%, only on the product 9%, none 28%.
- **Picture:** photograph or photo composite 75%, CGI 14%, drawn or graphic 7%, type only 4%. Plain or graded ground 52%, a real place 41%.

## What strong ads do more often than others of the same trade
1,077 of the 3,573 ads added on 24 December 2026 are marked strong: an idea one can retell, and made well. (1,346 were at first; a second look at the finish alone took the mark from 269.) Compared trade against trade and source against source with the 2,496 others:

| | Strong | Others | Odds (95% range) |
|---|---|---|---|
| Headline small | 16% | 8% | **1.9** (1.5 to 2.4) |
| Headline giant | 29% | 37% | **0.7** (0.6 to 0.8) |
| Headline a part of the scene (a sign, a label, letters in the place) | 6% | 3% | **1.9** (1.4 to 2.7) |
| Headline in the bottom third | 18% | 16% | 1.2 (1.0 to 1.4) |
| No headline at all | 18% | 18% | 1.0 (0.8 to 1.2) |
| Logo in the bottom third | 41% | 25% | **2.3** (2.0 to 2.7) |
| Logo bottom right | 22% | 9% | **2.8** (2.2 to 3.4) |
| Logo in the top third | 19% | 32% | **0.5** (0.4 to 0.6) |
| No logo | 23% | 26% | **0.8** (0.6 to 0.9) |
| Subject small or medium instead of large | 23% | 16% | **1.4** (1.2 to 1.7) |
| In a real place (room, street, landscape) | 48% | 42% | **1.3** (1.1 to 1.5) |
| Plain or graded ground | 44% | 52% | **0.7** (0.6 to 0.9) |
| Photograph or photo composite | 76% | 67% | **1.6** (1.4 to 1.9) |
| Subject off centre | 21% | 21% | 1.0 (0.9 to 1.2) |
| Subject cut by the edge | 11% | 9% | 1.2 (1.0 to 1.6) |
| Dark | 17% | 17% | 1.1 (0.9 to 1.3) |
| Light | 22% | 18% | **1.2** (1.0 to 1.5) |

**Read it like this.** The picture carries the idea, a little more often in a real place than on a plain ground. The line is smaller, its letters 5% of the height against 6%, and more often a part of the scene. The sender signs quietly below instead of heading the page. Whether the subject stands off the centre or is cut by the edge, whether there is a headline at all or at the foot, and whether the page is dark made no difference that could be measured.

**It is not a recipe.** The same eyes marked an ad strong and described its layout, many strong ads are print campaigns with time to be read, and nobody measured sales or attention. A small line on a weak idea is only a small line, and in a feed the ad must still be read at 200 pixels.

## By trade
Percent. Headline: top · middle · bottom · none. Letters: median height of the headline's letters in % of the picture. Logo: top · bottom · only on the product · none.

| Trade | Ads | Headline | Letters | Logo | Photograph | Real place | Dark · light |
|---|---|---|---|---|---|---|---|
| Food | 825 | 34 · 23 · 19 · 24 | 6 | 28 · 28 · 14 · 22 | 81 | 34 | 20 · 18 |
| Film, music, media | 566 | 33 · 42 · 15 · 10 | 8 | 14 · 32 · 1 · 46 | 68 | 41 | 16 · 19 |
| Beauty | 477 | 30 · 21 · 12 · 36 | 5 | 19 · 18 · 35 · 23 | 83 | 36 | 9 · 28 |
| Fashion | 463 | 30 · 26 · 12 · 33 | 7 | 21 · 17 · 2 · 45 | 84 | 35 | 14 · 23 |
| Drinks | 439 | 35 · 20 · 17 · 28 | 7 | 24 · 23 · 36 · 13 | 83 | 43 | 12 · 18 |
| Sport | 426 | 30 · 30 · 18 · 22 | 8 | 31 · 26 · 2 · 32 | 85 | 55 | 19 · 11 |
| Home | 378 | 34 · 21 · 21 · 24 | 5 | 23 · 45 · 6 · 21 | 79 | 45 | 12 · 30 |
| Agencies, studios | 294 | 41 · 35 · 21 · 4 | 6 | 39 · 31 · 0 · 28 | 61 | 31 | 26 · 27 |
| Health | 270 | 27 · 23 · 35 · 14 | 4 | 20 · 58 · 6 · 13 | 80 | 36 | 16 · 29 |
| Cars, bikes | 256 | 36 · 18 · 21 · 24 | 4 | 31 · 40 · 3 · 22 | 68 | 52 | 27 · 24 |
| Technology | 231 | 35 · 24 · 19 · 23 | 5 | 38 · 23 · 4 · 27 | 65 | 42 | 17 · 21 |
| Travel | 216 | 36 · 28 · 16 · 20 | 5 | 19 · 44 · 1 · 26 | 78 | 61 | 9 · 24 |
| Charity | 185 | 26 · 37 · 26 · 11 | 4 | 15 · 55 · 0 · 28 | 64 | 37 | 14 · 33 |
| Property | 169 | 53 · 28 · 15 · 4 | 5 | 45 · 34 · 0 · 17 | 56 | 65 | 12 · 15 |
| Finance | 153 | 31 · 34 · 17 · 18 | 7 | 22 · 50 · 3 · 20 | 65 | 38 | 16 · 28 |
| Alcohol | 152 | 33 · 23 · 15 · 29 | 8 | 15 · 28 · 39 · 11 | 78 | 47 | 16 · 11 |
| Retail | 138 | 29 · 30 · 20 · 21 | 7 | 24 · 32 · 6 · 30 | 74 | 38 | 9 · 25 |
| Public, politics | 137 | 20 · 50 · 27 · 3 | 5 | 16 · 37 · 0 · 45 | 66 | 36 | 24 · 20 |
| Business to business | 132 | 33 · 34 · 22 · 11 | 5 | 27 · 48 · 3 · 17 | 66 | 52 | 20 · 18 |
| Education | 87 | 49 · 25 · 23 · 2 | 6 | 22 · 47 · 0 · 29 | 56 | 38 | 13 · 33 |
| Telecom | 66 | 52 · 21 · 17 · 11 | 5 | 39 · 44 · 3 · 9 | 80 | 42 | 12 · 17 |

Smaller trades (toys, pets, energy, games) have too few ads for percentages; look at the ads themselves.

## How far to trust this
One AI reviewer looked at every ad on boards of 35. A second look at 60 ads, without the first notes, put the subject in the same or the next ninth in 95%, saw a headline or none alike in 93%, placed it in the same or the next ninth every time, agreed whether a picture is photographic or drawn in 98% (CGI counts as photographic, and telling it from a photograph is much less sure: 62%), and on a real place or not in 87%. "Strong" was given at that first look for the idea and the whole; on the same day all 1,346 marks were judged again on boards of 40 for the finish alone, and 269 fell. It is still one reviewer. Shot and light agreed only in about 6 of 10, so they are not used here. Text recognition found the headlines too, and every ad where it disagreed was looked at again. More: [docs/research.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/docs/research.md).
