#!/usr/bin/env python3
"""Search the studied references (Pinterest and Behance) by brief: words, trade, layout, idea engine. Prints links, optional visual board.

  py pin_search.py "coffee ice" --limit 12
  py pin_search.py --codes FOOD,CONC --engine E4 --board out.jpg --lib <library folder>
  py pin_search.py --like "a mother checks the time while the kettle boils"   search by meaning, not keywords
  py pin_search.py "running shoe" --headline top-left --logo bottom --bright dark    by where things stand and how the picture looks
  py pin_search.py --trade property --with icons   ads with a graphic element: icons, labels, numbers, a badge, a route ...
  py pin_search.py --trade food --where            where subject, headline and logo stand in all ads of a trade
  py pin_search.py --engines                       list engines with match counts
  py pin_search.py build --lib <library>           rebuild knowledge-base/pinterest-shortlist.jsonl after new research

Searches two files in knowledge-base/ (links and notes only, no images): pinterest-shortlist.jsonl, rebuilt by "build",
and research-shortlist.jsonl, hand-written notes from later research (Pinterest searches, Behance case studies).
Every ad was looked at for its layout: "place" holds subject, headline and logo as letters of a 3 x 3 grid (a b c / d e f / g h i),
"look" the kind of picture, shot, light and ground. "bright", "calm", "colours" and "letters" (height of the headline's letters,
1 = the whole picture) are measured.
"with" names the graphic elements, noted for the 366 ads of the last study only. Looking twice at 60 ads gave the same or the next grid field in 95% for the subject and always
for the headline, but the same light or shot only in 6 of 10: read those two as a hint. docs/research.md has the figures.
--board draws the images from the web, or from the local library (--lib).
Engines were hand-assigned (one primary engine per pin) from the viewing notes, for the idea-led pins only.
Some engines have very few examples: run --engines to see how many examples each has.
Whole words and plurals match ("app" no longer finds "apple"), related words count for less, and weak matches are
dropped rather than used to fill the list. Results are capped per board so one collector's taste does not fill the list.
"""
import argparse, json, random, re, sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import positive, cli, load_image, prefetch  # noqa: E402
KB = Path(__file__).resolve().parent.parent / "knowledge-base" / "pinterest-shortlist.jsonl"
EXTRA = KB.with_name("research-shortlist.jsonl")
ENGINES = {
    "E1": "Object becomes another thing",
    "E2": "Type and image interact",
    "E3": "Made of real things (letters, numbers)",
    "E4": "Scale shock",
    "E5": "Problem caught in the act",
    "E6": "Consequence played straight",
    "E7": "Data as drama",
    "E8": "Witty or long headline",
    "E9": "The medium does the work",
    "E10": "Monochrome product world",
    "E11": "Balanced set design",
    "E12": "Rebus sentence",
    "E13": "Brand code as hero graphic",
    "E14": "Macro sensation",
    "E15": "Figure becomes symbol",
    "E16": "Contraption still life",
    "E17": "Borrowed icon or hero",
    "E18": "Burden made of words",
    "E19": "Many units, one picture",
    "E20": "Shadow or reflection reveals",
    "E21": "Double read",
    "E22": "Erased or pixelated",
    "E23": "Borrowed sign or interface",
    "E24": "Landscape as symbol",
    "E25": "Material truth",
    "E26": "Right place, right moment",
    "E27": "Line that edits itself",
    "E28": "Deliberate flaw",
    "E29": "Ordinary thing given prestige",
}

# Subject words: what else the notes might call it, and the category code that covers it (only for broad categories).
# A query word listed here is a subject; results must match at least one subject. Others ("ice", "running") only sharpen.
SUBJECTS = [
    ("skincare serum moisturiser moisturizer lotion sunscreen spf", "skin vaseline nivea moisturizer cream_jar face_cream eye_cream acne", "BEAUTY"),
    ("beauty cosmetic makeup mascara", "lipstick eyeshadow mascara nail", "BEAUTY"),
    ("perfume fragrance cologne", "scent", None), ("shampoo haircare salon haircut hairdresser barber", "hair conditioner scissors comb", None),
    ("coffee espresso latte cafe", "nescafe nescaf starbucks cappuccino", None), ("tea matcha", "teabag teapot", None),
    ("burger hamburger", "mcdonald whopper bun", None), ("pizza", "domino", None), ("fries chips crisps", "", None), ("icecream gelato popsicle", "icelolly cone", None),
    ("chocolate candy sweet", "cocoa kitkat lollipop", None), ("bakery bread pastry", "croissant toast donut cake bun", None),
    ("beer lager", "heineken guinness corona pint", None), ("wine champagne cocktail whisky vodka gin", "cocktail absolut", None),
    ("soda cola softdrink", "coca pepsi fanta sprite can", None), ("juice smoothie", "fruit lemon", None), ("milk dairy yogurt cheese", "", None),
    ("restaurant food snack meal", "eating plate", "FOOD"),
    ("shoe sneaker trainer footwear boot", "nike adidas converse puma sandal heel", None), ("sport gym fitness workout", "athlete training", "SPORT"),
    ("football soccer", "goal pitch", None), ("tennis basketball golf swimming", "", None),
    ("fashion clothing apparel saree kurta ethnic textile", "dress jacket denim fabric shirt", "FASH"), ("bag handbag luggage", "suitcase backpack", None), ("watch jewellery jewelry", "necklace diamond rolex ring bracelet earring pearl", None),
    ("sunglasses eyewear glasses", "rayban lens", None),
    ("car automotive suv ev electric_car vehicle", "porsche bmw mercedes audi volkswagen tyre headlight", "AUTO"), ("bike bicycle motorbike scooter", "motorcycle cyclist", None),
    ("bank finance fintech loan credit insurance mutual fund investment stock", "money coin wallet bank credit_card piggy dollar invoice", None),
    ("app software saas website startup crm b2b", "interface notification", "TECH"), ("phone smartphone mobile", "iphone samsung nokia", None), ("headphone earbud speaker audio", "earphone bud", None),
    ("laptop computer tech gadget", "keyboard mouse intel", "TECH"), ("furniture sofa chair home interior", "ikea lamp", None),
    ("travel airline flight hotel resort holiday", "airplane airlines emirates airport passport boarding suitcase", None), ("delivery courier logistics grocery", "parcel fedex dhl zomato", None),
    ("school education learning university college nursery exam coaching tuition", "classroom student homework children university college school nursery", None), ("health hospital medical pharma medicine pharmacy chemist doctor clinic orthopaedic orthopedic knee nurse", "pill doctor lungs bandage hospital clinic", None),
    ("charity ngo nonprofit fundraising awareness climate environment recycling sustainability", "ocean pollution plastic_waste extinction", None), ("pet dog cat", "puppy kitten", None), ("toy game gaming", "lego controller", None),
    ("christmas xmas", "santa reindeer", None), ("diwali deepavali", "diya rangoli festival_of_lights", None), ("eid ramadan", "crescent", None),
    ("easter halloween valentine", "", None), ("mother father", "", None), ("festival festive occasion", "christmas crescent diya", "OCC"), ("bulb lighting lamp", "lightbulb", None),
    ("cookware pan pot kitchen appliance", "frying wok saucepan kettle oven", None), ("cleaning detergent laundry", "washing vacuum stain", None), ("toothpaste dental toothbrush dentist orthodontist", "teeth tooth", None), ("property estate building construction builder architect cement", "house_for_sale skyline brick apartment plaster real_estate", None),
    ("hiring recruitment job career vacancy", "office interview boss resume workplace", None), ("wedding bride", "bride ring couple marriage", None),
    ("spice masala rice grain farmer", "chilli pepper turmeric seed grain wheat", None), ("petrol fuel solar electricity energy", "battery charging bulb gauge", None),
    ("security vpn cyber antivirus", "hacker password encrypted scam phishing lock", None), ("podcast radio", "headphone microphone listening", None),
    ("election politics voting", "vote president ballot", None), ("baby nappy diaper", "newborn toddler cradle", None), ("condom contraception", "pregnancy sex", None),
    ("book bookshop bookstore library newspaper magazine", "reading reader page", None), ("museum gallery exhibition", "sculpture painting mummy", None),
    ("tax accountant accounting audit chartered bookkeeping", "calculator receipt deduction invoice", None), ("law lawyer legal attorney advocate", "gavel court judge", None),
    ("pest mosquito cockroach insect termite repellent", "roach fly spray bug", None), ("plant gardening garden florist", "pot cactus seed leaf soil watering", None),
    ("mechanic garage repair detailing", "engine dent spanner", None), ("coworking office workspace", "desk meeting_room boss colleague", None),
    ("streaming ott", "netflix hotstar player_bar episode spotify", None), ("telecom broadband wifi internet network recharge", "vodafone airtel data router signal", None),
    ("dating matrimony matrimonial matchmaking", "tinder bumble hinge marriage biodata match couple", None), ("hearing deaf", "ear loud listening", None),
    ("cement steel concrete brick tile construction", "rebar mason wall", None), ("glue adhesive waterproofing", "bond stick fevicol", None),
    ("namkeen farsan bhujia sev", "papdi makhana haldiram", None), ("biscuit cookie", "parle digestive wafer", None), ("blood organ donation donor", "transfusion heart kidney", None),
    ("sankranti uttarayan pongal lohri kite", "til laddu", None), ("rakhi raksha bandhan", "brother sister sibling thread", None), ("holi", "gulal colour_powder water_gun", None),
    ("ganesh ganpati ganesha chaturthi", "modak trunk", None), ("republic independence", "flag tricolour constitution", None),
    ("metro subway train tram bus transit commute", "railway station platform underground tube commuter passenger seat grab_rail", None),
]
GRID = {"top": "abc", "middle": "def", "bottom": "ghi", "left": "adg", "centre": "beh", "center": "beh", "right": "cfi"}
WHERE = dict(zip("abcdefghi", ("top left", "top centre", "top right", "middle left", "centre", "middle right", "bottom left", "bottom centre", "bottom right")))
RELATION = {"o": "over the picture", "p": "on plain ground", "w": "part of the scene", "b": "woven with the subject", "s": "in its own panel"}
SIZE = {"L": "large", "M": "medium", "S": "small", "g": "giant", "m": "medium", "s": "small"}
LOOKS = {"photo": "fmg", "drawn": "i", "graphic": "u", "type": "t"}  # photo, composite and CGI are hard to tell apart on small pictures: one kind
KIND = {"f": "photo", "m": "composite photo", "g": "CGI", "i": "drawing", "u": "graphic shapes", "t": "type only"}
SHOT = {"w": "wide", "m": "medium shot", "c": "close", "x": "macro", "t": "from above", "k": "cut-out or pack"}
LIGHT = {"h": "hard light", "s": "soft light", "d": "dark light", "b": "light from behind", "n": "coloured light", "e": "even light"}
GROUND = {"p": "plain ground", "g": "gradient ground", "r": "real place", "x": "textured ground", "s": "built set", "w": "white ground"}
WITH = {"icons": "icons with labels", "lines": "thin lines to a part", "labels": "label plates", "numbers": "large numbers or a row of facts", "badge": "badge, tag or sticker", "marks": "hand-drawn marks",
        "route": "one line or route through the page", "table": "a table or comparison", "screen": "parts of a screen", "frame": "a frame or window", "pattern": "a pattern", "drawing": "a drawing or diagram"}
TRADES = "food drink alcohol beauty fashion sport auto tech telecom finance health home retail travel media charity public education b2b pets energy property agency games transport toys office other".split()
# what people call a trade -> its name in the library
ALSO = {t: k for k, names in {
    "auto": "car cars motorcycle motorbike bike scooter ev automotive vehicle tyre detailing garage", "property": "housing house flat apartment building builder villa real-estate realestate estate rental senior retirement architecture interior coworking office",
    "beauty": "skincare cosmetic makeup perfume hair salon balm soap barber toothpaste", "food": "restaurant bakery snack seafood grocery chocolate icecream spice sauce pickle biscuit namkeen bread pizza burger", "drink": "coffee tea chai juice soda water cafe", "tech": "phone gadget software app electronics computer headphone laptop camera cyber saas audio",
    "alcohol": "beer wine whisky bar", "fashion": "clothing shoe jewellery watch eyewear bag sari saree ring luggage", "sport": "gym fitness club football running swimming yoga", "health": "hospital clinic pharmacy medicine dentist doctor wellness sleep pain cold blood hearing",
    "home": "furniture appliance cookware kitchen cleaning paint mattress sofa detergent laundry tile adhesive waterproofing plant garden gardening pest", "travel": "hotel airline flight resort tourism holiday", "media": "news book film music podcast streaming ott radio concert festival event", "charity": "ngo donation right accessibility disability", "public": "government city museum culture library election",
    "education": "school university course coaching", "b2b": "industry industrial cement steel", "pets": "pet dog cat vet", "energy": "solar electricity fuel", "agency": "studio design marketing photographer photography", "transport": "courier logistics delivery parcel taxi metro train bus transit commuting",
    "finance": "bank insurance loan fintech tax accountant accounting pension", "telecom": "broadband wifi mobile", "toys": "toy baby nappy", "games": "game gaming console", "retail": "shop store supermarket ecommerce commerce"}.items() for t in names.split()}
FILL = set("the a an and or of to for in on with by ad ads advert campaign post poster design creative idea brand launch social media style new".split())


# words of a search phrase that say how it was searched, not what it was about
HOW = set("clever witty idea copy copywriting print creative minimal award awarded india indian experimental 2026 direction art photography outdoor billboard new".split())


def trade_of(said):
    """A trade of the library, by its own name or by what people call it: motorcycle is auto, housing is property."""
    s = said.strip().lower()
    for w in [s, *words_of(s)]:
        if t := next((t for t in (w, f"{w}s") if t in TRADES), None) or ALSO.get(w) or ALSO.get(w[:-1] if w.endswith("s") else w): return t
    for w in words_of(s):  # smartphone, motorhome
        if t := next((k for name, k in ALSO.items() if len(name) > 4 and w.endswith(name)), None): return t
    raise argparse.ArgumentTypeError(f"no trade \"{said}\" in the library. It has: {', '.join(TRADES)}")


def topic_of(ref):
    """What a note was collected under: 'search:law-firm-accountant-tax-print-ad#Y141' -> law firm accountant tax."""
    if not ref.startswith("search:"): return " "
    return f" {' '.join(w for w in words_of(ref[7:].split('#')[0].replace('-', ' ')) if w not in FILL and w not in HOW)} "


def stem(t):
    if len(t) > 4 and t.endswith(("ies", "ie")): return t[:-3 if t[-1] == "s" else -2] + "y"  # movie, movies
    if len(t) > 4 and re.search(r"(ss|x|z|ch|sh)es$", t): return t[:-2]
    return t[:-1] if len(t) > 3 and t.endswith("s") and not re.search(r"(ss|us|is)$", t) else t


SAME_WORD = {"saree": "sari", "deepavali": "diwali", "deepawali": "diwali", "jewelry": "jewellery", "chili": "chilli", "diaper": "nappy", "moisturizer": "moisturiser", "apartment": "flat", "commuter": "commute", "commuting": "commute"}


def words_of(t): return [SAME_WORD.get(stem(w), stem(w)) for w in re.findall(r"[^\W_]+", re.sub(r"ice[ -]creams?", "icecream", (t or "").lower()))]


def search(rows, query, limit=12, per_board=3):
    """Returns (results, notes). Fewer, relevant results beat a full page: weak matches are dropped, not used as padding."""
    terms = [w for w in dict.fromkeys(words_of(query)) if w not in FILL]
    docs = [(f" {' '.join(words_of(r['note']))} ", f" {' '.join(words_of(r['title']))} ".replace(" pin page ", " ")) for r in rows]
    docs = [(n.replace(" power bank ", " powerbank "), t, topic_of(r["ref"])) for r, (n, t) in zip(rows, docs)]
    groups = {}  # one group per subject ("skincare" and "serum" are one), one per other word
    for t in terms:
        ids = [i for i, (names, _, _) in enumerate(SUBJECTS) if t in words_of(names)]
        g = groups.setdefault(ids[0] if ids else t, {"terms": [], "same": set(), "name": set(), "codes": set(), "subject": bool(ids)})
        g["terms"].append(t)
        for i in ids:
            g["same"] |= {stem(x) if "_" not in x else " ".join(stem(y) for y in x.split("_")) for x in SUBJECTS[i][1].split()}
            g["name"] |= set(words_of(SUBJECTS[i][0])) - FILL
            if SUBJECTS[i][2]: g["codes"].add(SUBJECTS[i][2])
    groups = list(groups.values()); nsubj = sum(g["subject"] for g in groups)
    hit = {t: 0 for t in terms}; scored = []
    for r, (n, ti, top) in zip(rows, docs):
        s, subj, full, exact, noted = 0.0, [], 0, False, False
        trust = 1.0 if len(ti.split()) <= 12 else 0.5  # long titles are captions or auto-written blurbs that mention anything
        for gi, g in enumerate(groups):
            v, said = 0.0, 0
            for t in g["terms"]:
                w = 3.0 if f" {t} " in n else 2.0 * trust if f" {t} " in ti else 2.2 if f" {t} " in top else 0
                hit[t] += bool(w); noted |= w == 3.0 and g["subject"]; said += bool(w); v = max(v, w)
            v += 0.5 * max(0, said - 1)
            # another name for the same trade ("charity" for "ngo") beats a thing seen near it ("ocean")
            rel = 2.4 if any(f" {x} " in n for x in g["name"]) else 2.1 if any(f" {x} " in n for x in g["same"]) else 0.8 * trust if any(f" {x} " in ti for x in g["same"]) else 0
            under = any(f" {x} " in top for x in g["name"])  # collected under this subject
            if not v: v = max(rel, 2.2 if under else 0)
            if g["codes"] & set(r["codes"]): v = 2.0 if 0 < v < 2 else v or 1.7  # tagged category + related word beats a stray word
            s += v; full += v > 0
            if g["subject"] and v >= 1.6: subj.append(gi)
            exact |= (bool(said) or under) and v >= 2 and (g["subject"] or not nsubj)
        if s and (subj or not nsubj): scored.append((s + 2 * (full == len(groups) and full > 1), r, subj, exact, noted))
    if nsubj > 1:  # several subjects: the rarest one is the point of the query ("dog" in "dog food", "bank" in "bank app")
        n_of = Counter(i for x in scored for i in x[2])
        if n_of:
            rare = min(n_of, key=n_of.get)
            scored = [x for x in scored if rare in x[2]]
    # related words and category tags are a fallback: they only appear when fewer than 3 pins name the subject itself
    named = [x for x in scored if x[3]]
    # (a title can mention anything, so at least 3 must say it in the hand-written note, or 6 in all)
    if sum(x[4] for x in named) >= 3 or len(named) >= (6 if nsubj else 3): scored = named
    related = {x[1]["ref"] for x in scored if not x[3]}
    scored = [x[:2] for x in scored]
    scored.sort(key=lambda x: -x[0])
    if scored: scored = [x for x in scored if x[0] >= 0.3 * scored[0][0]]
    missing = [t for t in terms if not hit[t]]
    out = pick([r for _, r in scored], limit, per_board)
    for r in out: r["related"] = r["ref"] in related
    return out, len(scored), missing


def pick(rows, limit, per_board):
    c, out, notes = Counter(), [], set()
    for r in rows:
        if r["note"] in notes: continue  # near-identical frames of one series
        notes.add(r["note"]); b = r["ref"].split("#")[0]
        # a "search:" ref collects many people's pins, so the one-collector cap does not apply
        if c[b] < per_board or b.startswith("search:"): c[b] += 1; out.append(r)
        if len(out) >= limit: break
    return out


def spots(said):
    """'top-left' -> a, 'bottom' -> g h i, 'none' -> -, for the logo also 'product' (t) and 'headline' (n)."""
    if said in ("none", "product", "headline"): return {"none": "-", "product": "t", "headline": "n"}[said]
    if said in list("abcdefghi"): return said
    out = set("abcdefghi")
    for w in re.split(r"[-_ ]+", said.lower()):
        if w not in GRID: raise argparse.ArgumentTypeError(f"'{said}': say top, middle, bottom, left, centre, right, two of them (top-left) or none")
        out &= set(GRID[w])
    if not out: raise argparse.ArgumentTypeError(f"'{said}' is no place on the page")
    return "".join(sorted(out))


def laid_out(r):
    """What was seen and measured on one ad, in words."""
    if not r.get("place"): return ""
    (s, h, m), k = r["place"].split(), r["look"]
    big = f", letters {r['letters']:.0%} of the height" if r.get("letters") else ""
    out = ["no subject, type only" if s[0] == "0" else f"subject {WHERE[s[0]]}, {SIZE[s[1]]}{', cut by the edge' if 'x' in s else ''}{', many things' if '*' in s else ''}",
           "no headline" if h == "-" else f"headline {WHERE[h[0]]}, {SIZE[h[2]]}, {RELATION[h[1]]}{big}",
           {"-": "no logo", "t": "logo only on the product", "n": "the headline is the logo"}.get(m) or f"logo {WHERE[m]}",
           ", ".join(x for x in (KIND[k[0]], GROUND.get(k[3])) if x) + (f" (roughly: {rough})" if (rough := ", ".join(x for x in (SHOT.get(k[1]), LIGHT.get(k[2])) if x)) else "")]
    if r.get("with"): out.append("with " + ", ".join(WITH[w] for w in r["with"]))
    if "bright" in r: out.append(f"{'dark' if r['bright'] < .3 else 'light' if r['bright'] > .7 else 'mid-tone'}, {r['calm']:.0%} calm, {' '.join(r['colours'])}")
    return " | ".join(out)


def where(rows):
    """Where subject, headline and logo stand in these ads: a 3 x 3 grid in percent each."""
    rows = [r for r in rows if r.get("place")]
    if not rows: return print("No ad with a described layout fits.")
    P = [r["place"].split() for r in rows]; n = len(P); pc = lambda x: f"{100 * x / n:.0f}%"  # noqa: E731
    C = [Counter(p[i][0] for p in P) for i in range(3)]
    print(f"{n} ads, {sum(bool(r.get('strong')) for r in rows)} of them marked strong. Share of all ads per field of the page:\n")
    print("subject           headline          logo")
    for y in range(3): print("   ".join("".join(f"{pc(c['abcdefghi'[y * 3 + x]]):>5}" for x in range(3)) for c in C))
    print(f"\nno subject, type only {pc(C[0]['0'])} | no headline {pc(C[1]['-'])} | no logo {pc(C[2]['-'])}, only on the product {pc(C[2]['t'])}, the headline is the logo {pc(C[2]['n'])}")
    H = [p[1] for p in P if p[1] != "-"]; L = sorted(r["letters"] for r in rows if r.get("letters")); B = [r["bright"] for r in rows if "bright" in r]
    if H: print("headline: " + ", ".join(f"{RELATION[k]} {v / len(H):.0%}" for k, v in Counter(h[1] for h in H).most_common()) + "; " + ", ".join(f"{SIZE[k]} {v / len(H):.0%}" for k, v in Counter(h[2] for h in H).most_common()))
    if L: print(f"height of its letters: half of them between {L[len(L) // 4]:.0%} and {L[3 * len(L) // 4]:.0%} of the picture, one in ten above {L[9 * len(L) // 10]:.0%}")
    print("picture: " + ", ".join(f"{k} {pc(sum(r['look'][0] in v for r in rows))}" for k, v in LOOKS.items()) + f"; subject cut by the edge {pc(sum('x' in p[0] for p in P))}; "
          + (f"dark {sum(b < .3 for b in B) / len(B):.0%}, light {sum(b > .7 for b in B) / len(B):.0%}" if B else ""))
    print("\nThis is what is usual, not what is right. In a set, give every ad another field for the logo and the headline.")


def varied(rows):
    """No words to rank by: another selection every day, strong ads first, and as many different layouts as there are."""
    rows = list(rows); random.Random(date.today().toordinal()).shuffle(rows)
    rows.sort(key=lambda r: not r.get("strong")); n, out = Counter(), []
    for r in rows:
        k = tuple(x[0] for x in r.get("place", "- - -").split()[1:]); out.append((n[k], r)); n[k] += 1
    return [r for _, r in sorted(out, key=lambda x: x[0])]


def examples(category, facts=False, n=3):
    """Strong ads to look at before the layout, each with its headline somewhere else: about the category first, then of its trade, then any;
    one of them with icons, numbers or a table when the brief has facts."""
    rows = [r for r in (read(KB) + read(EXTRA) if KB.exists() and EXTRA.exists() else []) if r.get("strong") and r.get("place") and r["place"].split()[1] != "-"]
    try: trade = trade_of(category)
    except argparse.ArgumentTypeError: trade = None
    said = set(words_of(category)) - FILL; random.Random(f"{category}{date.today()}").shuffle(rows)
    rows.sort(key=lambda r: (not said & set(words_of(f"{r['note']} {r.get('also', '')}")), r.get("trade") != trade))
    out, told = [], [r for r in rows if set(r.get("with", ())) & {"icons", "numbers", "table"}] if facts else []
    for r in told[:1] + rows:
        if len(out) < n and all(x["note"] != r["note"] and x["place"].split()[1][0] != r["place"].split()[1][0] for x in out): out.append(r)
    return out


def alike(rows, text, limit):
    """Ads that mean something near this sentence, not three times the same one: a near copy of a better match is skipped."""
    from semantic import Finder, cosine, vector
    f = Finder([r for r in rows if r["note"]]); out, seen = [], []
    found = f.best(text, limit * 5)
    for s, r in found:
        v = vector(r["note"], f.idf)
        if s < .25 * found[0][0] or any(cosine(v, x) > .5 for x in seen): continue
        out.append(r); seen.append(v)
        if len(out) >= limit: break
    return out, len(out), []


def read(p): return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

def build(lib):
    rows, seen = [], set()
    ef = Path(lib) / "engines.json"
    eng = json.loads(ef.read_text()) if ef.exists() else {}
    for r in read(Path(lib) / "index.jsonl"):
        if r["status"] != "shortlisted" or r["hash"] in seen: continue
        seen.add(r["hash"])
        rows.append({"ref": f"{r['board']}#{r['order']}", "url": r["pin_url"], "codes": [t for t in r["tags"] if t.isupper() or t == "3D"],
                     "engine": eng.get(f"{r['board']}#{r['order']}"), "note": re.sub(r"\s*(â€”|â€¦)\s*", " ", r.get("note", "")), "title": r.get("title", "")[:90], "origin": r["origin"], "local": r["local"], "image": r.get("image", "")})
    keep = ("also", "trade", "place", "look", "bright", "calm", "colours", "letters", "with")  # written or measured once, not in the index
    old = {r["ref"]: {k: r[k] for k in keep if k in r} for r in (read(KB) if KB.exists() else [])}
    rows = [{**r, **old.get(r["ref"], {})} for r in rows]
    KB.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    print(f"{len(rows)} pins -> {KB}")

def board(rows, lib, out):
    from PIL import Image, ImageDraw, ImageFont
    try: f = ImageFont.truetype("arialbd.ttf", 26)
    except OSError: f = ImageFont.load_default()
    n, C = min(4, len(rows)), 440
    s = Image.new("RGB", (n * (C + 8) + 8, -(-len(rows) // n) * (C + 8) + 8), "#1b1b1b"); d = ImageDraw.Draw(s)
    prefetch([r["image"] for r in rows if r.get("image") and not (lib and r.get("local") and (Path(lib) / r["local"]).exists())])
    for i, r in enumerate(rows):
        x, y = 8 + i % n * (C + 8), 8 + i // n * (C + 8); p = Path(lib) / r["local"] if lib and r.get("local") else None
        im = None
        try:
            if p and p.exists(): im = Image.open(p).convert("RGB")
            elif r.get("image"): im = load_image(r["image"])
        except Exception as e: print(f"no picture for {r['ref']}: {e.__class__.__name__}", file=sys.stderr)
        if im: im.thumbnail((C, C)); s.paste(im, (x + (C - im.width) // 2, y + (C - im.height) // 2))
        d.rectangle([x, y, x + 46, y + 34], fill="#ffde00"); d.text((x + 6, y + 2), str(i + 1), fill="#000", font=f)
    s.save(out, quality=88); print("board ->", out)

def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("query", nargs="?", default=""); a.add_argument("--codes", default=""); a.add_argument("--engine", choices=ENGINES)
    a.add_argument("--limit", type=positive, default=12); a.add_argument("--per-board", type=positive, default=3)
    a.add_argument("--lib"); a.add_argument("--board"); a.add_argument("--engines", action="store_true")
    a.add_argument("--trade", type=trade_of, metavar="TRADE", help=", ".join(TRADES))
    for x in ("subject", "headline", "logo"):
        a.add_argument(f"--{x}", type=spots, metavar="PLACE", help="top, middle, bottom, left, centre, right, two of them (top-left) or none" + ("; also product, headline" if x == "logo" else ""))
    a.add_argument("--look", choices=LOOKS, help="kind of picture; photo includes composites and CGI"); a.add_argument("--bright", choices=("dark", "light"))
    a.add_argument("--with", dest="element", choices=WITH, help="a graphic element: " + "; ".join(f"{k}: {v}" for k, v in WITH.items()))
    a.add_argument("--strong", action="store_true", help="only the ads marked strong, in idea and in finish (from the third study on; the first 2,907 carry no such mark)"); a.add_argument("--where", action="store_true", help="count where things stand instead of listing ads")
    a.add_argument("--refs", help="these ads only, by name, separated by commas (for --board)")
    a.add_argument("--like", help="a sentence describing an idea or situation; ranks by meaning (related words count)")
    a = a.parse_args()
    if a.query == "build":
        if not a.lib: sys.exit("build needs --lib <library folder>")
        return build(a.lib)
    if not KB.exists(): sys.exit("No shortlist yet. Run: pin_search.py build --lib <library folder>")
    rows = read(KB) + (read(EXTRA) if EXTRA.exists() else [])
    if a.engines:
        for k, n in ENGINES.items(): print(f"{k:4} {n:40} {sum(r.get('engine') == k for r in rows):4}")
        return
    by_layout = a.trade or a.subject or a.headline or a.logo or a.look or a.bright or a.strong or a.element or a.where or a.refs
    if not (a.query.strip() or (a.like or "").strip() or a.codes.strip() or a.engine or by_layout):
        raise ValueError("say what to look for: words, --like \"the situation in one sentence\", --trade, --headline, --codes or --engine")
    want = {c.strip().upper() for c in a.codes.split(",") if c.strip()}
    rows = [r for r in rows if want <= set(r["codes"]) and (not a.engine or r.get("engine") == a.engine)]
    if a.trade: rows = [r for r in rows if r.get("trade") == a.trade]
    if a.strong: rows = [r for r in rows if r.get("strong")]
    if a.refs: rows = [r for r in rows if r["ref"] in a.refs.split(",")]
    if a.element: rows = [r for r in rows if a.element in r.get("with", ())]
    if a.look: rows = [r for r in rows if r.get("look", " ")[0] in LOOKS[a.look]]
    if a.bright: rows = [r for r in rows if "bright" in r and (r["bright"] < .3 if a.bright == "dark" else r["bright"] > .7)]
    for i, x in enumerate((a.subject, a.headline, a.logo)):
        if x: rows = [r for r in rows if r.get("place") and r["place"].split()[i][0] in x.replace("-", "0" if i == 0 else "-")]
    if a.where:
        return where(search(rows, a.query, len(rows), len(rows))[0] if a.query.strip() else rows)
    if a.like:
        out, total, missing = alike(rows, a.like, a.limit)
    elif a.query.strip():
        out, total, missing = search(rows, a.query, a.limit, a.per_board)
    else:
        out, total, missing = pick(varied(rows), a.limit, a.per_board), len(rows), []
    print(f"{total} matches, showing {len(out)}")
    if missing: print(f"No pin mentions: {', '.join(missing)}. {'These are related subjects; ' if out else ''}Search outside the library too.")
    elif total < 4: print("Thin coverage: search outside the library too.")
    raw = sum(r.get("checked") is False for r in out)
    if raw: print(f"{raw} of these notes were written from a small picture and not checked again: open the link before you rely on a detail.")
    for i, r in enumerate(out, 1): print(f"{i:2}. {r['ref']}{' (related)' if r.get('related') else ''} [{' '.join(r['codes'])}{' ' + r['engine'] if r.get('engine') else ''}] {r['note'][:130]}\n    {r['url'] or '(no pin link)'}" + "".join(f"\n    {x}" for x in (laid_out(r), r.get("why") and f"why it works: {r['why']}") if x))
    if a.board and out: board(out, a.lib, a.board)

if __name__ == "__main__": cli(main)
