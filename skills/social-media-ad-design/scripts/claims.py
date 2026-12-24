"""Does the ad promise something the brief doesn't say, or break a rule that gets ads rejected? Used by check.py; not a command of its own.

An ad may only state a price, discount, offer, deadline, award or proof that the client gave. Each row of CLAIMS is one
promise: how an ad says it (English, Hinglish, Hindi) and what in the brief backs it, in any of those languages. Amounts
are compared by value and kind, so "30% off" isn't backed by "30 outlets" and ₹1 lakh isn't ₹1 crore.
It can't see a promise made by the picture, or one said in words that aren't listed here: a person still reads the copy.
"""
from __future__ import annotations

import datetime
import re
import unicodedata

# Word edges that also work next to a Hindi vowel sign, where \b fails ("\bदादी\b" never matches).
L, R = r"(?<![\w\u0900-\u097f])", r"(?![\w\u0900-\u097f])"
FREE = r"free|muft|gratis|gratuit\w*|kostenlos\w*|complimentary|मुफ़्त|मुफ्त|फ़्री|फ्री|निःशुल्क|नि:शुल्क"
# "free" that promises nothing: free speech, feel free, are you free on Sunday
NOT_AN_OFFER = re.compile(r"\b(?:feel|set|sets|setting|break|breaks|breaking|run|runs|roam|be|been|being|i'?m|i am|you'?re|are you|we'?re|finally) free\b"
                          r"|\bsets? (?:\w+ ){1,3}free\b|\bfree (?:your|the|my|our|speech|time|spirit|spirited|will|fall|hand|kick|kicks|verse|world|country|press|range|bird|birds)\b"
                          r"|\b(?:hands|care|worry|stress|hassle|guilt|drama)[- ]free\b", re.I)
WITHOUT = r"sugar|gluten|lactose|dairy|paraben|sul(?:ph|f)ate|cruelty|toxin|chemical|fat|gmo|alcohol|fragrance|pesticide|preservative|interest|nut|egg|tax|risk"
CLAIMS = [  # (promise, how an ad says it, what backs it in the brief when that is wider than the ad's own words)
    ("free", FREE, FREE + r"|no charge|no cost"),
    ("half price", r"half[- ]price|half the price|half off|aadhe? (?:daam|dam|rate)|आधे दाम|आधी क़?ीमत|आधी कीमत", r"half|50 ?(?:%|percent)|aadh\w*|आध\S*"),
    ("one free with one", r"bogo|buy (?:one|1),? get (?:one|1)|(?:2|two) for (?:1|one)|ek (?:pe|par|ke saath) ek|एक (?:पर|पे|के साथ) एक", None),
    ("discount", r"discount\w*|rebate|chh?(?:oo|u)t|छूट|(?:flash|mega|big|diwali|holi|eid|summer|winter|season|festive?|clearance|weekend) sale|on sale|sale (?:is on|ends|starts)|the sale|सेल",
     r"discount\w*|rebate|off|sale|\d ?%|reduced|छूट|सेल|chh?(?:oo|u)t"),
    ("cashback", r"cash ?-?back|कैशबैक", None),
    ("guarantee", r"guarant\w+|money[- ]back|गारंटी|गारन्टी", r"guarant\w+|money[- ]back|refund\w*|गारंटी|गारन्टी"),
    ("warranty", r"warrant(?:y|ies)|वारंटी|वॉरंटी", r"warrant\w+|guarant\w+|वारंटी|वॉरंटी"),
    ("number one", r"(?<!platform )(?<!gate )(?<!bus )(?<!room )(?<!rule )(?<!shop )(?:no\.? ?1|number (?:one|1)|# ?1|नंबर ?(?:वन|1|एक))",
     r"no\.? ?1|number (?:one|1)|# ?1|नंबर ?(?:वन|1|एक)|market leader|largest"),
    ("award", r"award[- ]winning|awarded|पुरस्कार\S*", r"award\w*|won|winner|पुरस्कार\S*"),
    ("popularity", r"best[- ]?sell\w+|most (?:loved|trusted|popular|awarded)|trusted by|सबसे भरोसेमंद", r"best[- ]?sell\w+|most (?:loved|trusted|popular|awarded)|trusted|units sold|customers|सबसे भरोसेमंद"),
    ("proof", r"clinical(?:ly)?|lab[- ]tested|scientifically|proven to|doctor[- ](?:recommended|approved)|dermatolog\w+[- ]?\w*",
     r"clinical\w*|lab|trials?|stud(?:y|ies)|proven|tested|dermatolog\w+|doctor[- ]\w+ed"),
    ("certificate", r"certif\w+|iso ?\d{4}|iso|fssai|प्रमाणित", r"certif\w+|iso|fssai|approved|प्रमाणित"),
    ("organic", r"organic\w*|जैविक", None),
    ("vegan", r"vegan|plant[- ]based", r"vegan|plant[- ]based|no animal\w*"),
    ("limited", r"limited (?:time|period|stock|seats|edition|offer|pieces)|last chance|hurry up|while stocks? lasts?|सीमित (?:समय|स्टॉक)",
     r"limited|until|till|ends?|valid|expir\w+|only|last|deadline|stocks?|seats|सीमित|तक|tak"),
]
CLAIMS = [(n, re.compile(f"{L}(?:{ad}){R}", re.I), re.compile(f"{L}(?:{brief or ad}){R}", re.I)) for n, ad, brief in CLAIMS]
FREE_OF = re.compile(rf"\b([a-z]+)-free\b|\b({WITHOUT})s? free\b", re.I)
ENDS = re.compile(r"\bends? (?:on |this )?(sunday|monday|tuesday|wednesday|thursday|friday|saturday|today|tonight|tomorrow|soon)\b", re.I)

UNIT = {"k": 1e3, "thousand": 1e3, "hazaa?r": 1e3, "हज़ार": 1e3, "हजार": 1e3, "lakhs?": 1e5, "lacs?": 1e5, "लाख": 1e5,
        "crores?": 1e7, "cr": 1e7, "करोड़": 1e7, "million": 1e6, "mn": 1e6, "billion": 1e9}
_N = r"(\d[\d,]*(?:\.\d+)?) ?(" + "|".join(UNIT) + rf")?{R}"
_CUR = r"[$€£₹¥₦₩]|\b(?:rs\.?|inr|usd|eur|idr|rp)"
_COIN = r"rupees?|rupaye|rupay|rs|dollars?|euros?|pounds?|रुपये|रुपए|रुपया|रु\.?|[₹€£]"
SHORT = {"l": 1e5, "m": 1e6}  # only after a currency sign: ₹85 L is 85 lakh, 5 L of oil is litres
MONEY = re.compile(rf"(?:{_CUR}) ?(\d[\d,]*(?:\.\d+)?)(?: ?({'|'.join((*UNIT, *SHORT))}){R})?|{_N}(?:/-| ?(?:{_COIN}){R})", re.I)
PERCENT = re.compile(r"(\d[\d,]*(?:\.\d+)?) ?(?:%|percent|per cent|प्रतिशत|फ़ीसदी|फीसदी)", re.I)
RATING = re.compile(r"(\d(?:\.\d)?) ?(?:-?stars?\b|★|/ ?5\b|out of 5\b)", re.I)
CROWD = re.compile(rf"{_N}\+? (?:\w+ )?(?:customers|families|people|users|homes|patients|students|downloads|reviews|doctors|परिवार\S*|ग्राहक\S*|लोग\S*)", re.I)
NUMBER = re.compile(_N, re.I)
# "500 g" in the brief doesn't back "₹500" in the ad
MEASURE = re.compile(r"\d[\d,.]*[ -]?(?:g|gm|grams?|kg|ml|l|litres?|liters?|km|kms|m|cm|mm|inch\w*|sq|hours?|hrs?|h|minutes?|mins?|days?|nights?|weeks?|months?|years?|"
                     r"women|men|people|outlets?|stores?|branches|seats|pieces|pcs|am|pm|साल|दिन|घंटे|मिनट|किलो|ग्राम)" + R, re.I)


def plain(s: str) -> str:
    """Digits of every script as 0-9, composed letters, single spaces."""
    s = unicodedata.normalize("NFC", s or "").replace("\u2019", "'").replace("\u00a0", " ")
    return re.sub(r"[ \t\n]+", " ", "".join(str(unicodedata.digit(c)) if c.isdigit() and not c.isascii() and unicodedata.digit(c, None) is not None else c for c in s))


def value(num: str, unit: str | None) -> float:
    n = float(num.replace(",", "") or 0)
    return n * next((v for k, v in {**UNIT, **SHORT}.items() if unit and re.fullmatch(k, unit, re.I)), 1)


def amounts(rx, text) -> list[tuple[str, float]]:
    out = []
    for m in rx.finditer(text):
        g = [x for x in m.groups()]
        pairs = [(g[i], g[i + 1] if i + 1 < len(g) else None) for i in range(0, len(g), 2)]
        num, unit = next((p for p in pairs if p[0]), (None, None))
        if num:
            out.append((m.group(0).strip(), value(num, unit)))
    return out


# A brief also says what must not be said. "Never say 50% off" backed "50% off". Ordinary wording only: on a list of unusual ones
# ("nobody says free here") it caught 1 of 8, and stopped 0 of 12 honest lines. An order counts ("Don't mention ...", "must not promise ..."),
# a description doesn't ("we never use preservatives"), nor does a condition ("don't say free without the minimum order").
_SAY = r"(?:say|write|print|mention|claim|promise|offer|advertise|quote|state|show|use|call|imply|put|include|talk about|refer to)"
BAN = re.compile(rf"^\W*(?:(?:please|and|also|so|but|in the ad|we) )*(?:(?:never(?:,? ever)?|do not|don'?t|dont) {_SAY}\b|leave out\b|avoid(?: \w+ing)?\b|no mention of\b"
                 r"|(?:never|don'?ts|do not|not allowed|forbidden|banned|off[- ]limits|no[- ]gos?|avoid|(?:things|what|words) (?:we|you|to|the ad) (?:must|can|should|may)? ?(?:not|never|avoid)[^:]*|not to (?:say|mention|use)) ?:)"
                 rf"|\b(?:must|should|may|can|shall|are|is|ca) ?(?:never|not|n'?t)(?: be| allowed to)? {_SAY}|\bnot to {_SAY}\b|\b(?:under no circumstances|on no account)\b"
                 r"|^\W*(?:keep off|keep away from|stay away from|steer clear of)\b|\b(?:skip|drop|leave out|no) (?:the |any |all )?(?:[\w%]+ ){0,3}(?:talk|language|wording)\b"
                 r"|\b(?:hates?|dislikes?|can'?t stand|bans|banned|forbids?|prohibits?) (?:the |our )?(?:words?|phrases?|terms?)\b|मत (?:लिख|बोल|कह|दिखा)|(?:न|नहीं) (?:लिखें|बोलें|कहें)"
                 r"|\b(?:mat|nahi|nahin) (?:likh|bol|keh|kah|dikha)", re.I)
DESCRIBES = re.compile(rf"^\W*we (?:never|do not|don'?t) (?:use|offer|show|put|include|call|print)\b|\b(?:unless|except|only if|until|without)\b", re.I)
SENTENCE = re.compile(r"(?<=[.!?।])(?<!\brs\.)(?<!\bno\.)\s+|\n+|;|,? (?=(?:but|instead|rather)\b)", re.I)
SAID = re.compile(r"""(?<!\w)["'“‘]([^"“”‘]{2,40}?)["'”’](?!\w)""")
PRICES = re.compile(r"\b(?:prices?|costs?|fees?|rates?|rupees?)(?: at all| anywhere| in (?:the|any) ads?)?\W*$", re.I)
LISTED = re.compile(r"\b(?:say|write|print|use the words?) (?!that\b)(?:the words? )?([^\"'“‘:]{2,60})", re.I)


def orders(brief: str) -> tuple[str, str, list[str]]:
    """The brief without its bans, the bans, and the words they name."""
    parts = [p for p in SENTENCE.split((brief or "").replace("\u2019s", "'s")) if p]
    bans = [plain(p) for p in parts if BAN.search(plain(p)) and not DESCRIBES.search(plain(p))]
    rest = " \n ".join(plain(p) for p in parts if plain(p) not in bans)
    words = [w for b in bans for w in SAID.findall(b)]
    words += [w for b in bans for m in LISTED.finditer(b) for w in re.split(r",| or | and |/", re.sub(r" (?:anywhere|at all|ever|again|please|(?:in|on) (?:the|any) ads?)\W*$", "", m[1])) if 0 < len(w.split()) < 4]
    return rest, " \n ".join(bans), list(dict.fromkeys(w.strip(" .!?\"'").lower() for w in words if len(w.strip(" .!?\"'")) > 2))


# "No free delivery", "discount nahi": a refusal backs nothing
DENIED = re.compile(r"\b(?:no|not|never|without|zero|isn't|aren't) (?!only |just )(?:\w+ )?$", re.I)
DENIED_AFTER = re.compile(r" (?:[\w\u0900-\u097f]+ ){0,2}(?:nahin?|mat|नहीं|मत)(?![\w\u0900-\u097f])", re.I)


def backed(rx, said: str) -> bool:
    return any(not DENIED.search(said[:m.start()]) and not DENIED_AFTER.match(said, m.end()) for m in rx.finditer(said))


def whole(lines: list[str]) -> list[str]:
    """Lines as a reader sees them: a small ₹ or % set as its own piece belongs to the number beside it."""
    t = "\n".join(plain(x).strip() for x in lines)
    t = re.sub(rf"(?im)(^|[^\d\s] ?)({_CUR})\n(?=\d)", r"\1\2", t)
    return re.sub(r"(?i)(?<=\d)\n(?=%|/-|(?:percent|rupees?|रुपये|रुपए)(?![\w\u0900-\u097f]))", "", t).split("\n")


def compare(lines: list[str], brief: str) -> dict:
    """{"unbacked": promises the brief doesn't contain or forbids, "numbers": other numbers it doesn't contain (only worth a look)}."""
    (said, ban, named), bad, nums = orders(brief), [], []
    brief = said.replace(" \n ", " ")
    percents = {v for _, v in amounts(PERCENT, brief)}
    if re.search(r"\bhalf\b", brief, re.I):
        percents.add(50.0)
    loose = PERCENT.sub(" ", brief)  # a percentage in the brief never backs a price
    known = {v for _, v in amounts(NUMBER, loose)}
    prices = {v for _, v in amounts(MONEY, loose) + amounts(NUMBER, MEASURE.sub(" ", loose))}
    everything = known | percents | {v for v, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)
                                     if re.search(rf"\b{w}\b", brief, re.I)}  # "One litre" in the brief, "1 litre" in the ad
    lines, ad = whole(lines), plain(" \n ".join(lines))
    stacked = FREE_OF.sub(" ", NOT_AN_OFFER.sub(" ", " ".join(lines)))
    for t in dict.fromkeys(lines):
        rest = NOT_AN_OFFER.sub(" ", t)
        for m in FREE_OF.finditer(rest):
            what = (m[1] or m[2]).lower()
            if not re.search(rf"\b{re.escape(what)}", brief, re.I):
                bad.append(m[0])
        rest = FREE_OF.sub(" ", rest)
        bad += [m[0] for _, says, backs in CLAIMS if (m := says.search(rest)) and not backed(backs, said)]
        bad += [m[0] for m in ENDS.finditer(t) if not re.search(rf"\b{m[1]}\b", brief, re.I)]
        seen = []
        for rx, have in ((PERCENT, percents), (MONEY, prices), (RATING, known), (CROWD, known)):
            for words, v in amounts(rx, t):
                seen.append(v)
                if v not in have and not (rx is CROWD and v < 100):
                    bad.append(words)
        nums += [w for w, v in amounts(NUMBER, t) if v not in everything and v not in seen]
    bad += [m[0] for _, says, backs in CLAIMS if not any(says.search(t) for t in lines) and (m := says.search(stacked)) and not backed(backs, said)]  # "Buy one / get one"
    for words, v in amounts(PERCENT, ad):  # "up to 40% off" must not become "40% off"
        if re.search(rf"\b(?:up ?to|upto|max(?:imum)?) (?:flat )?{v:g} ?(?:%|percent)", brief, re.I) and not re.search(r"\b(?:up ?to|upto|max|tak)\b|तक", ad, re.I):
            bad.append(f"{words} without \"up to\"")
    bad = [b for b in dict.fromkeys(bad) if not any(b != c and b.lower() in c.lower() for c in bad)]
    if ban:
        no = [m[0] for w in named for m in re.finditer(L + re.escape(w) + R, ad, re.I)]
        no += [m[0] for _, says, _ in CLAIMS for m in [says.search(NOT_AN_OFFER.sub(" ", ad))] if m and says.search(ban)]
        no += [w for rx in (PERCENT, MONEY) for w, v in amounts(rx, ad) if v in {x for _, x in amounts(rx, ban)} or rx is MONEY and any(PRICES.search(b) for b in ban.split(" \n "))]
        no = [n for n in dict.fromkeys(no) if not any(n != m and n.lower() in m.lower() for m in no)]
        bad = [b for b in bad if not any(n.lower() in b.lower() or b.lower() in n.lower() for n in no)] + [f"{n} (the brief says not to)" for n in no]
    return {"unbacked": bad[:8], "numbers": list(dict.fromkeys(nums))[:8]}


# --- Rules that get an ad rejected or fined (references/ad-rules.md). Something to look at, never a stop. ---
_ILL = (r"diabet\w*|depress(?:ion|ed)|anxiety|arthritis|cancer|asthma|acne|eczema|psoriasis|infertil\w+|obes\w+|deafness|hearing loss|hair ?loss|baldness"
        r"|cataracts?|blood pressure|insomnia|thyroid|migraines?")
_OWE = r"debts?|bad credit|bankruptcy"
_WHO = r"christians?|catholics?|muslims?|hindus?|sikhs?|jains?|buddhists?|jewish|jews|black|asian|hispanic|dalits?|gay|lesbian|bisexual|trans(?:gender)?|queer|disabled|autistic"
_AM = r"diabetic|depressed|anxious|overweight|obese|fat|bald(?:ing)?|deaf|infertile|pregnant|bankrupt|broke|in debt|unemployed|jobless"
_HI = (r"sugar|diabetes|motap\w+|wazan|vazan|karz\w*|ganj[ae]\w*|depression|bp|शुगर|डायबिटीज|मधुमेह|मोटाप\S*|वज़?न|कर्ज़?\S*|गंज\S*|डिप्रेशन|कम (?:सुनाई|दिखाई)|kam (?:sunai|dikhai)\w*")
_BODY = r"body|belly|tummy|thighs?|arms?|legs?|nose|skin|smile|teeth|face|chin|hips?|stretch marks|cellulite|wrinkles|love handles"
_TIME = r"(?:in|within|sirf|only|bas|मात्र|सिर्फ) (?:just |only |sirf )?(?:\d+|an?|one|two|three|ek|एक) ?-?(?:days?|weeks?|months?|din|hafte|mahine?|दिन|हफ़?्ते|महीने)"
_LOOK = r"weight|kg|kilos?|pounds|lbs|inch(?:es)?|fair\w*|white(?:r|ning)|glow\w*|skin|slim\w*|fat|hair|abs|wrinkles?|acne|वज़?न|किलो|गोरा\S*"
_SICK = r"diabetes|madhumeh|sugar|deafness|blindness|cataracts?|obesity|motap\w+|blood pressure|bp|impoten\w+|infertility|cancer|मधुमेह|डायबिटीज|शुगर|बहरापन|मोटाप\S*"
RULES = [  # (rule, what the copy says, why it matters)
    ("viewer", rf"are you (?:an? |still |also )?(?:{_WHO}|{_AM}|(?:over |under |past )?\d\d(?: years old)?)(?! to)|^(?:{_AM})\?|(?:other|fellow) (?:{_WHO})"
               rf"|your (?!weight in)(?:\w+ )?(?:{_ILL}|{_OWE})|is your (?:blood pressure|sugar|weight|cholesterol)"
               rf"|(?:do you have|(?:suffering|struggling|living|battling|drowning|diagnosed) (?:from|with|in)) (?:\w+ ){{0,3}}(?:{_ILL}|{_OWE})"
               rf"|(?:losing|lost) your (?:hearing|hair|sight|eyesight|memory)|going (?:bald|deaf|blind)|(?:{_ILL}) (?:getting|keeping|holding|dragging) you"
               rf"|(?:since|now that) you'?re \d\d|(?:aap|tum)\w* (?:\w+ ){{0,2}}(?:{_HI})|(?:आप|तुम)\S* (?:\S+ ){{0,2}}(?:{_HI})",
     "tells viewers what they are. Meta rejects that: talk about the product or the moment"),
    ("body", rf"(?:hate|ashamed of|embarrassed (?:by|about|of)|insecure about) your (?:\w+ )?(?:{_BODY})|(?:ugly|flabby|saggy|disgusting|gross|unsightly|fat) (?:\w+ )?(?:{_BODY})"
             rf"|(?:nobody|no one) (?:likes|wants|loves) (?:an? |your )?(?:\w+ )?(?:{_BODY})",
     "makes people feel bad about their body. Meta rejects that"),
    ("result", rf"(?:lose|drop|shed|burn) (?:up to )?(?:\d+|an?|one|two|three|four|five|ten) ?(?:kg|kilos?|pounds|lbs|inch\w*|(?:dress |jeans |trouser )sizes?)|(?:{_LOOK}) .{{0,24}}{_TIME}", "promises a body result by a date. Meta calls that clickbait"),
    ("coaching", r"(?:guarant\w+|assured|sure[- ]shot|100 ?%|pakk[ai]|गारंटी|पक्क[ाी]) .{0,24}(?:selection|rank|admission|jobs?|placement|marks|iit|सिलेक्शन|नौकरी)"
                 r"|(?:selection|rank|admission|jobs?|placement|marks|सिलेक्शन|नौकरी) .{0,12}(?:guarant\w+|assured|pakk[ai]|गारंटी|पक्क[ाी])", "guarantees a result. India's rules for coaching ads forbid it"),
    ("cure", rf"(?:cur(?:e|es|ed|ing)|revers(?:e|es|ed|ing)|treats?|heals?|ends|ilaa?j|इलाज) .{{0,24}}(?:{_SICK})|(?:{_SICK}) .{{0,24}}(?:cured?|reversed|healed|gone|khatam|ilaa?j|इलाज|ख़?त्म|खत्म)",
     "promises a cure. India bans ads for medicines and remedies that say so about listed diseases (diabetes, deafness, obesity, blood pressure and more)"),
]
RULES = [(k, re.compile(f"{L}(?:{rx}){R}" if not rx.startswith("^") else rx, re.I), why) for k, rx, why in RULES]
INDIA = re.compile(r"₹|[\u0900-\u097f]|\b(?:rs\.?|rupees?|lakhs?|crores?|bhk|india\w*|mumbai|delhi|ben?galuru|bangalore|pune|chennai|hyderabad|kolkata|ahmedabad|jaipur|lucknow|nagpur|indore|kochi|goa|surat|"
                   r"noida|gurugram|gurgaon|thane|nashik|kota|lonavala|chandigarh|bhopal|patna|kerala|maharashtra|karnataka|gujarat|rajasthan|punjab|tamil nadu|telangana)\b", re.I)
SELLS_HOMES = re.compile(r"^(?!.*\b(?:interior|furnitur\w*|mattress|cleaning|paint\w*|movers|decor)\b)(?=.*\b(?:bhk|apartments?|flats|villas?|plots?|township|real[- ]estate|housing project)\b)"
                         r"(?=.*\b(?:builders?|developers?|launch|possession|bookings?|buyers?|for sale|lakhs?|crores?)\b)", re.I | re.S)
SELLS_INSURANCE = re.compile(r"(?<!free )(?<!accepts )(?<!takes )(?<!with )(?<!includes )(?<!including )\b(?:(?:term|life|health|motor|car|bike|travel|crop|home|general) (?:insurance|insurer|assurance)|term (?:plan|cover)"
                             r"|insur(?:er|tech)|insurance (?:company|agent|app|brand|broker|plans?|polic\w+|startup)|mediclaim|ulips?|lic)\b", re.I)
NEEDS = [  # (rule, the brief is about, the ad must then say, why)
    ("property", SELLS_HOMES, re.compile("rera", re.I), "property ads in India must show the project's RERA number and the RERA website: ask the client for them"),
    ("funds", re.compile(r"\b(?:[Mm]utual [Ff]unds?|AMC|NFO|SIPs?)\b"), re.compile(r"market risks?|जोखिम", re.I), "mutual fund ads in India must carry the standard risk warning, word for word"),
    ("insurance", SELLS_INSURANCE, re.compile(r"irdai|\buin\b|sales brochure", re.I), "insurance ads in India need the insurer's registered name and the lines its advertisement committee sets: ask the client for them (IRDAI number, UIN, sales-brochure line)"),
    ("games", re.compile(r"\breal[- ](?:money|cash)\b|\brummy\b|\bteen ?patti\b|\bbetting\b|\bcasino\b|\bsatta\b|\bfantasy (?:cricket|league|sports?|team)\b", re.I), None,
     "ads for online money games are banned in India: tell the client before designing"),
]


def rules(lines: list[str], brief: str) -> list[dict]:
    """[{"rule", "words", "why"}]: copy that Meta or Indian ad rules reject, and lines the category needs."""
    ad = [plain(x) for x in lines]
    out = {}
    for t in (*ad, " ".join(ad)):  # a headline is often one layer per line
        for k, rx, why in RULES:
            m = rx.search(t)
            if m and k not in out:
                out[k] = {"rule": k, "words": m[0], "why": why}
    if INDIA.search(brief):
        for k, about, must, why in NEEDS:
            if about.search(brief) and not (must and must.search(" ".join(ad))):
                out[k] = {"rule": k, "words": "", "why": why}
    return list(out.values())


# "Must be on it: our name, the 40 hours, a button." An ad without its button passed every check on 24 December 2026.
DEMANDS = re.compile(r"^[\W_]*(?:(?:it |the ad )?(?:must|has to|have to|should)(?: all)?(?: be)? ?(?:on|in|include|show|contain|say|appear(?: on)?)?(?: (?:it|the (?:ad|post|picture)))?|must[- ]haves?|mandatory(?: elements?| content)?|required(?: elements?| on it)?)[\W_]*:[ \t*_]*(.*(?:\n[ \t]*[-*\u2022] .+)*)", re.I | re.M)
_WORDS = {w: n for n, w in enumerate("two three four five six seven eight nine ten eleven twelve".split(), 2)} | dict(zip("fifteen twenty thirty forty fifty sixty seventy eighty ninety".split(), (15, 20, 30, 40, 50, 60, 70, 80, 90)))
_COUNTED = re.compile(rf"\b({'|'.join(_WORDS)})[- ](?=(?:minutes?|hours?|days?|weeks?|months?|years?|met(?:er|re)s?|km|kilomet|kilos?|grams?|lit(?:er|re)s?|seats?|people|percent|euros?|dollars?|rupees|rooms?|times?|o.clock)\b)", re.I)


_MONEY = re.compile(rf"(?:{_CUR}) ?\d|\d ?(?:{_CUR})|\d ?(?:euros?|dollars?|rupees|pounds)\b", re.I)


def _figures(t: str) -> set[str]:
    t = plain(t)
    out = {re.sub(r"[.,](?=\d{3}\b)", "", x).replace(",", ".").rstrip(".") for x in re.findall(r"\d(?:[\d.,]*\d)?", t)}
    return out | {str(_WORDS[m.lower()]) for m in _COUNTED.findall(t)}


def demanded(brief: str) -> list[str]:
    """What the brief says must be on the ad, one entry each. Something in brackets behind an entry takes it out: "a button (goes in the caption)"."""
    m = DEMANDS.search(brief or "")
    return [x.strip(" .-*\u2022\t") for x in re.split(r"[,;\n](?![^(]*\))|\.\s", m[1]) if len(x.strip(" .-*\u2022\t")) > 2] if m else []


def missing(lines: list[str], button: bool, brief: str) -> list[str]:
    """The demanded buttons and figures that aren't there. Words can be said differently, so they are left to the eye."""
    copy = " ".join(lines)
    have, out = _figures(copy) | {str(v) for w, v in _WORDS.items() if re.search(rf"\b{w}\b", copy, re.I)}, []
    for x in demanded(brief):
        if re.search(r"\(.+\)", x) or re.search(r"\bor\b", x):
            continue
        need = _figures(x)
        if re.search(r"\bbutton\b|\bcta\b|\bcall[- ]to[- ]action\b", x, re.I):
            if not button:
                out.append(x)
        elif re.search(r"\bprices?\b|\bcosts?\b", x, re.I) and not need:
            if _MONEY.search(plain(brief)) and not _MONEY.search(plain(copy)):
                out.append(x)
        elif need and not all(n in have or n.isdigit() and str(int(n) + 12) in have for n in need):
            out.append(x)
    return out


_DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
_MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_M = r"(?P<m>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?"
_D = r"(?P<a>\d{1,2})(?:st|nd|rd|th)?(?: ?(?:[-\u2013]|to|and|&) ?(?P<b>\d{1,2})(?:st|nd|rd|th)?)?"
_DATES = [re.compile(r"\b(?:(?P<wd>" + "|".join(d[:3] for d in _DAYS) + r")[a-z]*\.?,? )?" + x + r"(?:,? (?P<y>20\d\d))?\b", re.I)
          for x in (_D + r"(?: of)? " + _M, _M + " " + _D)]


def dates(lines: list[str], today: datetime.date | None = None) -> list[str]:
    """Which weekday the dates in the copy fall on. A festival from Sunday to Tuesday, or a cheerful line on a day people mourn, is easy to miss."""
    today, out = today or datetime.date.today(), []

    def day(d, y):
        return datetime.date(y, _MONTHS.index(m["m"][:3].lower()) + 1, int(d))
    for m in (m for x in lines for rx in _DATES for m in rx.finditer(" ".join(x.split()))):
        try:  # without a year, the next time that day comes round
            first = day(m["a"], int(m["y"] or today.year))
            if not m["y"] and first < today:
                first = day(m["a"], today.year + 1)
            last = day(m["b"], first.year) if m["b"] else first
        except ValueError:
            out.append(f"\"{m[0]}\" is no date in the calendar")
            continue
        a, b = _DAYS[first.weekday()], _DAYS[last.weekday()]
        if m["wd"] and not a.lower().startswith(m["wd"].lower()):
            out.append(f"\"{m[0]}\" is wrong: that day is a {a} in {first.year}")
        elif m["y"] and not m["wd"]:
            out.append(f"\"{m[0]}\" is a {a}" + (f" to {b}" if last != first else ""))
    return list(dict.fromkeys(out))
