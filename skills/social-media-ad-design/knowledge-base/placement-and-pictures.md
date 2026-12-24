# Where things stand in 6,111 studied ads, and what kind of picture they use

Every ad in the library was looked at for its layout in December 2026: in which ninth of the picture the subject, the headline and the logo stand, how big they are, what the headline lies on, and what kind of picture it is. Brightness, colours and the height of the letters were measured. Ask for your own cut: `py scripts/pin_search.py --trade <trade> --where`, or see examples with `--trade <trade> --strong --headline left --board layouts.jpg`.

**What is usual is not what is right.** Use the numbers to know what the viewer has already seen today, then decide.

## All ads
- **Subject:** in the middle of the page in 78%, large in 83%, cut by the edge in only 9%, a group or a crowd of things in 39%. A subject off the centre or cut by the edge is still rare.
- **Headline:** top third 32%, middle 28%, bottom 19%, none 21%. Of those with one, 49% lies on plain ground, 35% over the picture, 8% is part of the scene, 6% is woven with the subject and 2% has a panel of its own. Capital letters are about 6% of the picture's height at the median.
- **Logo:** bottom third 33%, top third 24%, only on the product 10%, none 27%.
- **Picture:** photograph or photo composite 76%, CGI 13%, drawn or graphic 7%, type only 4%. Plain or graded ground 52%, a real place 41%.

## What strong ads do more often than others of the same trade
1,129 of the 3,207 ads added on 24 December 2026 were marked strong: an idea one can retell, and made well. Compared trade against trade and source against source with the 2,078 others:

| | Strong | Others | Odds (95% range) |
|---|---|---|---|
| Headline small | 17% | 8% | **2.1** (1.7 to 2.6) |
| Headline giant | 30% | 40% | **0.6** (0.5 to 0.7) |
| Headline a part of the scene (a sign, a label, letters in the place) | 6% | 3% | **2.3** (1.6 to 3.2) |
| Headline in the bottom third | 21% | 16% | **1.4** (1.2 to 1.7) |
| No headline at all | 16% | 19% | **0.8** (0.6 to 1.0) |
| Logo in the bottom third | 41% | 26% | **2.1** (1.8 to 2.5) |
| Logo bottom right | 22% | 10% | **2.6** (2.1 to 3.2) |
| Logo in the top third | 23% | 30% | **0.7** (0.6 to 0.8) |
| No logo | 19% | 27% | **0.6** (0.5 to 0.8) |
| Subject small or medium instead of large | 20% | 15% | **1.4** (1.1 to 1.7) |
| In a real place (room, street, landscape) | 48% | 41% | **1.4** (1.2 to 1.6) |
| Plain or graded ground | 44% | 53% | **0.7** (0.6 to 0.8) |
| Photograph or photo composite | 75% | 70% | **1.3** (1.1 to 1.6) |
| Subject off centre | 19% | 20% | 0.9 (0.8 to 1.1) |
| Subject cut by the edge | 10% | 9% | 1.1 (0.8 to 1.4) |
| Dark | 18% | 17% | 1.0 (0.9 to 1.3) |
| Light | 19% | 17% | 1.1 (0.9 to 1.3) |

**Read it like this.** The picture carries the idea, a little more often in a real place than on a plain ground. The line is smaller and may stand at the foot; the letters are 5% of the height against 7%. The sender signs quietly below instead of heading the page. Whether the subject stands off the centre, and whether the page is dark or light, made no difference that could be measured.

**It is not a recipe.** The same eyes marked an ad strong and described its layout, many strong ads are print campaigns with time to be read, and nobody measured sales or attention. A small line on a weak idea is only a small line, and in a feed the ad must still be read at 200 pixels.

## By trade
Percent. Headline: top · middle · bottom · none. Letters: median height of the headline's letters in % of the picture. Logo: top · bottom · only on the product · none.

| Trade | Ads | Headline | Letters | Logo | Photograph | Real place | Dark · light |
|---|---|---|---|---|---|---|---|
| Food | 813 | 34 · 23 · 20 · 23 | 6 | 29 · 29 · 14 · 22 | 81 | 34 | 20 · 18 |
| Film, music, media | 558 | 33 · 43 · 15 · 10 | 8 | 14 · 32 · 1 · 46 | 68 | 41 | 15 · 19 |
| Fashion | 459 | 29 · 26 · 12 · 33 | 7 | 21 · 18 · 2 · 45 | 85 | 35 | 14 · 23 |
| Drinks | 435 | 34 · 20 · 17 · 28 | 7 | 25 · 23 · 36 · 13 | 83 | 43 | 12 · 18 |
| Sport | 423 | 30 · 30 · 18 · 22 | 8 | 31 · 26 · 2 · 32 | 85 | 55 | 18 · 10 |
| Beauty | 418 | 27 · 23 · 13 · 36 | 5 | 19 · 19 · 36 · 19 | 83 | 35 | 10 · 22 |
| Home | 375 | 34 · 21 · 21 · 24 | 5 | 23 · 45 · 6 · 21 | 79 | 45 | 13 · 30 |
| Agencies, studios | 283 | 40 · 35 · 22 · 4 | 6 | 39 · 31 · 0 · 28 | 61 | 32 | 26 · 26 |
| Health | 250 | 25 · 24 · 36 · 15 | 4 | 20 · 62 · 4 · 12 | 80 | 36 | 16 · 28 |
| Cars, bikes | 228 | 32 · 18 · 23 · 26 | 4 | 25 · 45 · 4 · 23 | 71 | 50 | 25 · 25 |
| Technology | 197 | 32 · 24 · 19 · 25 | 5 | 40 · 23 · 5 · 24 | 73 | 44 | 14 · 18 |
| Travel | 195 | 36 · 26 · 17 · 21 | 4 | 20 · 47 · 2 · 23 | 78 | 62 | 9 · 23 |
| Charity | 183 | 25 · 37 · 26 · 11 | 4 | 15 · 55 · 0 · 28 | 64 | 38 | 13 · 33 |
| Alcohol | 152 | 33 · 23 · 15 · 29 | 8 | 15 · 28 · 39 · 11 | 78 | 47 | 16 · 11 |
| Finance | 143 | 30 · 34 · 17 · 19 | 7 | 21 · 51 · 3 · 20 | 65 | 38 | 17 · 28 |
| Public, politics | 134 | 20 · 49 · 28 · 3 | 5 | 16 · 37 · 0 · 45 | 67 | 37 | 25 · 19 |
| Retail | 132 | 30 · 29 · 21 · 20 | 7 | 24 · 33 · 6 · 28 | 76 | 39 | 10 · 25 |
| Business to business | 127 | 35 · 32 · 23 · 10 | 5 | 28 · 49 · 3 · 17 | 69 | 54 | 19 · 19 |
| Education | 84 | 50 · 25 · 24 · 1 | 6 | 21 · 49 · 0 · 27 | 56 | 38 | 13 · 35 |
| Telecom | 62 | 52 · 21 · 16 · 11 | 5 | 42 · 42 · 3 · 8 | 81 | 42 | 13 · 18 |

Smaller trades (property, toys, pets, energy, games) have too few ads for percentages; look at the ads themselves.

## How far to trust this
One AI reviewer looked at every ad on boards of 35. A second look at 60 ads, without the first notes, put the subject in the same or the next ninth in 95%, saw a headline or none alike in 93%, placed it in the same or the next ninth every time, agreed whether a picture is photographic or drawn in 98% (CGI counts as photographic, and telling it from a photograph is much less sure: 62%), and on a real place or not in 87%. Shot and light agreed only in about 6 of 10, so they are not used here. Text recognition found the headlines too, and every ad where it disagreed was looked at again. More: [docs/research.md](https://github.com/Devilkil/social-media-ad-design-skill/blob/main/docs/research.md).
