"""Does the ad promise something the brief doesn't say? Used by check.py; not a command of its own.

An ad may only state a price, discount, offer, deadline, award or proof that the client gave. Each row of CLAIMS is one
promise: how an ad says it (English, Hinglish, Hindi) and what in the brief backs it, in any of those languages. Amounts
are compared by value and kind, so "30% off" isn't backed by "30 outlets" and ₹1 lakh isn't ₹1 crore.
It can't see a promise made by the picture, or one said in words that aren't listed here: a person still reads the copy.
"""
from __future__ import annotations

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
MONEY = re.compile(rf"(?:{_CUR}) ?{_N}|{_N}(?:/-| ?(?:{_COIN}){R})", re.I)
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
    return n * next((v for k, v in UNIT.items() if unit and re.fullmatch(k, unit, re.I)), 1)


def amounts(rx, text) -> list[tuple[str, float]]:
    out = []
    for m in rx.finditer(text):
        g = [x for x in m.groups()]
        pairs = [(g[i], g[i + 1] if i + 1 < len(g) else None) for i in range(0, len(g), 2)]
        num, unit = next((p for p in pairs if p[0]), (None, None))
        if num:
            out.append((m.group(0).strip(), value(num, unit)))
    return out


def compare(lines: list[str], brief: str) -> dict:
    """{"unbacked": promises the brief doesn't contain, "numbers": other numbers it doesn't contain (only worth a look)}."""
    brief, bad, nums = plain(brief), [], []
    percents = {v for _, v in amounts(PERCENT, brief)}
    if re.search(r"\bhalf\b", brief, re.I):
        percents.add(50.0)
    loose = PERCENT.sub(" ", brief)  # a percentage in the brief never backs a price
    known = {v for _, v in amounts(NUMBER, loose)}
    prices = {v for _, v in amounts(NUMBER, MEASURE.sub(" ", loose))}
    everything = known | percents
    ad = plain(" \n ".join(lines))
    for t in dict.fromkeys(plain(x) for x in lines):
        rest = NOT_AN_OFFER.sub(" ", t)
        for m in FREE_OF.finditer(rest):
            what = (m[1] or m[2]).lower()
            if not re.search(rf"\b{re.escape(what)}", brief, re.I):
                bad.append(m[0])
        rest = FREE_OF.sub(" ", rest)
        for _, says, backs in CLAIMS:
            m = says.search(rest)
            if m and not backs.search(brief):
                bad.append(m[0])
        bad += [m[0] for m in ENDS.finditer(t) if not re.search(rf"\b{m[1]}\b", brief, re.I)]
        seen = []
        for rx, have in ((PERCENT, percents), (MONEY, prices), (RATING, known), (CROWD, known)):
            for words, v in amounts(rx, t):
                seen.append(v)
                if v not in have and not (rx is CROWD and v < 100):
                    bad.append(words)
        nums += [w for w, v in amounts(NUMBER, t) if v not in everything and v not in seen]
    for words, v in amounts(PERCENT, ad):  # "up to 40% off" must not become "40% off"
        if re.search(rf"\b(?:up ?to|upto|max(?:imum)?) (?:flat )?{v:g} ?(?:%|percent)", brief, re.I) and not re.search(r"\b(?:up ?to|upto|max|tak)\b|तक", ad, re.I):
            bad.append(f"{words} without \"up to\"")
    bad = [b for b in dict.fromkeys(bad) if not any(b != c and b.lower() in c.lower() for c in bad)]
    return {"unbacked": bad[:8], "numbers": list(dict.fromkeys(nums))[:8]}
