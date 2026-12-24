#!/usr/bin/env python3
"""Anti-AI-slop check: the tells that make an ad read as generated or templated, in copy and in the HTML/CSS.

  py slop_check.py designs/x.html                 checks the copy inside the design and its styling
  py slop_check.py --text "Elevate your mornings"  checks a line of copy
  py slop_check.py concepts/concepts.md            checks headlines and body copy in a text file
  py slop_check.py exports/x.layout.json           uses the rendered text, fonts and colours
  py slop_check.py exports/x.png                    looks at the rendered pixels (palette, gradients, symmetry) plus its layout map
Add --json for machine output. Exit 1 when the score reaches 6 (clearly generic), else 0.

Each finding has a weight: 3 = almost always generic, 2 = usually, 1 = only in quantity. It flags habits, not
taste: a gradient or a centred layout can be the idea. Remove what you can't defend, and say why you kept the rest.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import cli, expand, is_thumb, read_layout  # noqa: E402

# Copy tells. (pattern, weight, why)
COPY = [
    (r"\belevat(e|es|ing)\b", 3, "'elevate' is the most common AI ad verb"),
    (r"\bunlock(s|ing)?\b", 2, "'unlock' is a stock benefit verb"),
    (r"\bunleash", 3, "'unleash' is a stock benefit verb"),
    (r"\bredefin(e|es|ing)\b", 2, "'redefine' claims without showing"),
    (r"\bgame[- ]?changer", 3, "cliché"),
    (r"\bseamless(ly)?\b", 2, "'seamless' is filler"),
    (r"\bnext level\b|\blevel up\b", 2, "cliché"),
    (r"\blike never before\b", 3, "cliché"),
    (r"\bwhere \w+(?: \w+)? meets \w+", 3, "'where X meets Y' formula"),
    (r"\b(more|not) (than )?just an?\b", 2, "'not just a…' formula (crowded in real estate and food)"),
    (r"\bembrac(e|es|ing)\b", 2, "'embrace' is filler"),
    (r"\bignite", 2, "'ignite' is filler"),
    (r"\btransform(s|ing)? your\b", 2, "'transform your' formula"),
    (r"\brevolutioni[sz]", 2, "'revolutionise' claims without showing"),
    (r"\bcutting[- ]edge\b|\bstate[- ]of[- ]the[- ]art\b|\binnovative\b", 2, "empty superlative"),
    (r"\bperfect blend\b|\bsymphony of\b|\btapestry\b", 3, "AI cliché"),
    (r"\bsay (goodbye|hello) to\b", 2, "'say goodbye to' formula"),
    (r"\bit'?s time to\b", 1, "'it's time to' is weak"),
    (r"\bthe future of\b", 2, "'the future of' is vague"),
    (r"\bindulge\b", 1, "'indulge' is food-ad filler"),
    (r"\bdive into\b|\bdelve\b", 3, "AI tell"),
    (r"\bin a world where\b", 3, "trailer cliché"),
    (r"\bdiscover the\b|\bexperience the\b", 1, "'discover/experience the' is weak"),
    (r"\b(your|the) (\w+ )?(journey|story)( to [\w ]+?)? (starts|begins)\b", 3, "cliché"),
    (r"\byou deserve\b", 2, "'you deserve' flatters instead of saying something"),
    (r"\b(magic|love|joy|goodness|happiness) in every \w+", 3, "'X in every Y' formula"),
    (r"\b(sip|bite|moment|drop|step|detail|stitch|mile)s? (that )?(counts?|matters?)\b|\bmake every \w+ count\b", 2, "'make every … count' formula"),
    (r"\b(innovation|excellence|quality|comfort|style|design|flavou?rs?|taste) that (inspires?|delights?|speaks?|matters?|lasts?|delivers?|moves?)\b", 2, "'X that inspires' claims without showing"),
    (r"\byour (perfect|ultimate|trusted|ideal) (\w+ )?(companion|partner|destination|choice)\b", 3, "cliché"),
    (r"\b(made|baked|brewed|cooked|served|crafted|built) with (love|passion|care|a smile)\b", 2, "every maker says this"),
    (r"\blife is (too )?short\b", 2, "cliché"),
    (r"\bcrafted (for|with)\b|\bdesigned for you\b", 1, "vague 'crafted for'"),
    (r"\bpremium quality\b|\bhigh[- ]quality\b|\bbest[- ]in[- ]class\b", 2, "claim with no proof"),
    (r"\bready to [a-z ]+\?", 2, "rhetorical 'Ready to…?' opener"),
    (r"\bfeel the difference\b|\btaste the difference\b", 2, "cliché"),
    (r"\bshop now\b|\blearn more\b", 1, "default button text; often no CTA is better"),
]
# Stock lines of Indian advertising, in Latin letters and in Devanagari. A fluent reader still has to judge the copy.
COPY += [
    (r"\bhar (pal|lamh[ae]|khushi|din|rishte)\b.{0,14}\b(kh?aa?s|yaa?dgaa?r|behtar|haseen)", 3, "'har pal ko khaas' stock line"),
    (r"\bkhushiy(on|aan?|an)\b.{0,24}\b(nay[ai]|rang|tyoha?ar|saath|ghar|pal|bharpur)|\bnay[ai] and[ae]az\b", 3, "'khushiyon ka…' stock line"),
    (r"\b(sw|s)[aw]*a+d\b.{0,16}\bdil\b|\bdil jeet|\bdil se dil tak\b", 3, "'swad jo dil jeet le' stock line"),
    (r"\bparampara\b.{0,20}\b(aa?dhunikta|saath|sangam)|\b(ka|ki) (anokha )?sangam\b", 3, "'tradition meets modern' in Hindi"),
    (r"\bab har ghar\b|\baapk[aei] (apna|vishwas|bharos[ae])", 2, "stock line"),
    (r"हर (पल|लम्ह\S*|ख़?ुशी|दिन|रिश्त\S*).{0,16}(ख़?ास|खास|यादगार|बेहतर|हसीन)", 3, "'हर पल को खास' stock line"),
    (r"(ख़ुशियों|खुशियों|खुशियां|खुशियाँ).{0,24}(नया|नई|रंग|त्योहार|साथ|घर|पल|भरपूर|अंदाज)|(नया|नए) अंदाज़?", 3, "'खुशियों का…' stock line"),
    (r"(स्वाद|ज़ायका|जायका).{0,14}दिल|दिल जीत|दिल से दिल तक", 3, "'स्वाद जो दिल जीत ले' stock line"),
    (r"परंपरा.{0,20}(आधुनिकता|साथ|संगम)|(का|की) (अनोखा |अनूठा )?संगम", 3, "'tradition meets modern' in Hindi"),
    (r"अब हर घर|आपक[ाेी] (अपना|विश्वास|भरोस\S*)", 2, "stock line"),
]
# Words any brand could print. A line made only of these says nothing about this product.
VAGUE = set("""luxury luxurious living life live lifestyle reimagined reinvented redefined trusted trust partner companion health healthy
wellness moment moments memory memories era comfort comfortable style stylish beauty beautiful boundaries limits joy happy happiness power
powerful passion passionate dream dreams big bigger better best good great greatness senses sense quality smile smiles shine sparkle glow
radiance radiant bold unforgettable timeless elegance elegant excellence perfection perfect experience experiences journey journeys story
stories world worlds future tomorrow today everyday every day new next begin begins beginning start starts simple simply pure purity natural
nature inspire inspired inspiring inspiration innovation innovative create created creating bring bringing brings make makes making made feel
feeling feelings love loved care caring heart soul spirit together togetherness family families celebrate celebrating celebration special
matter matters delight delightful craft crafted crafting design designed designs premium exclusive ultimate finest true truly real essence
art touch taste flavour flavours flavor flavors goodness fresh freshness energy confidence confident success value values promise tradition
traditional modern modernity heritage legacy culture meets meet blend harmony balance discover explore experience enjoy embrace elevate
transform transforming unlock unleash ignite empower empowering believe imagine possibilities possible endless infinite extraordinary
exceptional remarkable amazing wonderful magic magical welcome choice choose deserve deserves count counts beyond forever always never
stop home reality detail details priority priorities inside outside full delivered delivering unique personal thrive bright brighter brightest smarter smart stronger strong faster easy easier effortless seamless vision mission change""".split())
VAGUE |= set("""rishte rishton rishta mithas khaas khas khushi khushiyan khushiyon zindagi naya nayi naye mod andaaz andaz pal lamhe lamhon har
apno apne apna apni apnon aap aapka aapke aapki aapko saath sath tyohar tyohaar tyoharon dil dilon jeet jeete bharosa bharose bharosemand
vishwas doosra dusra naam pehchan pahchan sapne sapno sapnon behtar behtareen swad swaad zaika rang rangeen pyar pyaar parampara aadhunikta
sangam jashn ehsaas ehsas yaadein yaadgaar shuddh shuddhta sehat gunvatta kal aaj roshni umeed parivar parivaar ghar kahani kahaniyan pasand sach judi juda karein
रिश्ते रिश्तों रिश्ता मिठास खास ख़ास खुशी खुशियां खुशियाँ खुशियों ख़ुशियों ज़िंदगी जिंदगी ज़िन्दगी जिन्दगी नया नई नए मोड़ अंदाज अंदाज़ पल लम्हे लम्हों हर
अपनों अपने अपना अपनी आप आपका आपके आपकी आपको साथ त्योहार त्यौहार त्योहारों दिल दिलों जीत जीते भरोसा भरोसे भरोसेमंद विश्वास दूसरा नाम पहचान सपने
सपनों बेहतर बेहतरीन स्वाद ज़ायका जायका रंग रंगीन प्यार परंपरा आधुनिकता संगम जश्न एहसास अहसास यादें यादगार शुद्ध शुद्धता सेहत गुणवत्ता कल आज रोशनी उम्मीद परिवार घर कहानी कहानियां पसंद सच जुड़ी करें""".split())
GLUE = set("""a an the and or but of to in on at for from with by as is are be been was were it its it's this that these those you your yours we
our ours us i my me they their he she his her can will do don't not no so up into since one all more most than just only when where what who how
here there now turn turns turned come comes give gives get gets let lets because every through between about you're we're
ka ki ke ko se mein me par hai hain ho aur ya bhi liye do ek jo jab tak ab banaye banaen banao le de aaye laye
का की के को से में पर है हैं हो और या भी लिए दो एक जो जब तक अब बनाएं बनाये बनाओ ले दे आए लाए ये यह""".split())


def says_nothing(line: str) -> bool:
    """True when every meaningful word is a praise word that fits any brand: no thing, place, number, name or person."""
    words = re.findall(r"[^\W\d_][\w'\u0900-\u0963\u200c\u200d]*|\d+", line.lower().replace("\u2019", "'"))
    rest = [w for w in words if w not in GLUE]
    return len(words) >= 2 and len(rest) >= 2 and all(w in VAGUE for w in rest)


EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2728\u2B50\u2705\U0001F680]")

# Styling tells in HTML/CSS. (pattern, weight, why)
CSS = [
    (r"linear-gradient\([^)]*(#(?:6|7|8|9|a)[0-9a-f]{2}[c-f][0-9a-f]{2}|purple|violet|indigo|#(?:4f46e5|6366f1|7c3aed|8b5cf6|a855f7))", 3, "purple/indigo gradient: the default AI palette"),
    (r"backdrop-filter\s*:\s*blur", 3, "glassmorphism"),
    (r"background-clip\s*:\s*text", 2, "gradient text"),
    (r"text-shadow\s*:\s*0 0 \d+px", 2, "glow text"),
    (r"animation\s*:[^;]*(float|pulse|bounce)", 1, "decorative motion"),
]
DEFAULT_FONTS = {"inter", "poppins", "montserrat", "roboto", "open sans", "lato", "arial", "helvetica", "system-ui", "sans-serif"}


def copy_findings(text: str):
    out = []
    text = unicodedata.normalize("NFC", text)  # some keyboards type ज़ as one character; the lists here have two
    low = text.lower()
    for pat, w, why in COPY:
        for m in re.finditer(pat, low):
            out.append({"area": "copy", "weight": w, "found": text[m.start():m.end()], "why": why})
    if not out:
        for line in (s.strip() for s in text.split("\n")):
            if says_nothing(line):
                out.append({"area": "copy", "weight": 2, "found": line[:60], "why": "only general words: any brand could print this line. Name a thing, a person, a place or a number"})
    em = EMOJI.findall(text)
    if em:
        out.append({"area": "copy", "weight": 2 if len(em) > 1 else 1, "found": "".join(em[:5]), "why": "emoji in ad copy"})
    if text.count("!") >= 2:
        out.append({"area": "copy", "weight": 1, "found": f"{text.count('!')} exclamation marks", "why": "shouting"})
    if len(re.findall(r"\u2014", text)) >= 3:
        out.append({"area": "copy", "weight": 1, "found": "many em dashes", "why": "AI rhythm"})
    for m in re.finditer(r"\b(\w+), (\w+),? and (\w+)\b|\b(\w+)\. (\w+)\. (\w+)\.", text):
        if all(re.search(r"(ful|ive|ous|less|able|ant|ent|ing|ed|ish)$|^(bold|fresh|pure|smooth|rich|clean|simple|modern|smart|fast|easy)$", x.lower()) for x in m.groups() if x):
            out.append({"area": "copy", "weight": 2, "found": m.group(0), "why": "list of three adjectives"})
    return out


def css_findings(html: str):
    out = []
    low = html.lower()
    for pat, w, why in CSS:
        n = len(re.findall(pat, low))
        if n:
            out.append({"area": "style", "weight": w, "found": f"{n}x", "why": why})
    radius = [int(x) for x in re.findall(r"border-radius\s*:\s*(\d+)px", low)]
    if len([r for r in radius if r >= 16]) >= 2 and "box-shadow" in low:
        out.append({"area": "style", "weight": 2, "found": "rounded cards with shadows", "why": "looks like a web page, not an ad"})
    pills = re.findall(r"border-radius\s*:\s*(?:999|9999|100|50)px", low)
    if pills:
        out.append({"area": "style", "weight": 1, "found": f"{len(pills)} pill shape(s)", "why": "pill buttons and badges read as UI"})
    fams = {f.strip().strip("'\"").lower() for m in re.findall(r"font-family\s*:\s*([^;}\"]+)", low) for f in m.split(",")[:1]}
    fams |= {f.replace("+", " ").lower() for f in re.findall(r"family=([A-Za-z+]+)", html)}
    if fams and fams <= DEFAULT_FONTS:
        out.append({"area": "type", "weight": 2, "found": ", ".join(sorted(fams)), "why": "only default UI fonts: no type voice chosen"})
    centred = len(re.findall(r"text-align\s*:\s*center", low)) + len(re.findall(r"(justify-content|align-items|place-items)\s*:\s*center", low))
    if centred >= 4:
        out.append({"area": "layout", "weight": 1, "found": f"{centred} centring rules", "why": "everything centred is the default layout"})
    if len(set(re.findall(r"#[0-9a-f]{6}\b", low))) > 12:
        out.append({"area": "colour", "weight": 1, "found": f"{len(set(re.findall(r'#[0-9a-f]{6}', low)))} colours", "why": "too many colours"})
    return out


def layout_findings(d: dict):
    out = []
    els = [e for e in d.get("elements", []) if e.get("kind") == "text" and not e.get("art")]
    said, els = els, [e for e in els if not e.get("inside")]  # words inside a smart object: their look isn't known
    fams = {(e.get("font_family") or "").lower() for e in els}
    if fams and fams <= DEFAULT_FONTS:
        out.append({"area": "type", "weight": 2, "found": ", ".join(sorted(fams)), "why": "only default UI fonts"})
    if els and sum(e.get("align") == "center" for e in els) / len(els) > 0.8 and len(els) >= 3:
        out.append({"area": "layout", "weight": 1, "found": "all text centred", "why": "the default layout, unless symmetry is the idea"})
    return out, " \n".join(e.get("text", "") for e in said)


def field(im) -> tuple[str, str]:
    """The colour the ad sits on: (family, hex) of its most common colour, or ("mixed", "") when nothing dominates."""
    import colorsys

    import numpy as np
    a = np.asarray(im.convert("RGB").resize((90, 112))).reshape(-1, 3)
    q = a // 24
    k, n = np.unique(q, axis=0, return_counts=True)
    if n.max() < .2 * len(a):
        return "mixed", ""
    rgb = a[(q == k[n.argmax()]).all(1)].mean(0)
    h, light, s = colorsys.rgb_to_hls(*(rgb / 255))
    hexed = "#" + "".join(f"{round(c):02x}" for c in rgb)
    if light > .8 and 20 <= h * 360 <= 75 and s > .12:
        return "cream", hexed
    if light > .9 or light < .18 or s < .12:
        return ("white" if light > .9 else "black" if light < .18 else "grey"), hexed
    return ("red", "orange", "yellow", "green", "teal", "blue", "purple", "pink")[int((h * 360 + 22) % 360 // 45)], hexed


def image_findings(path: Path):
    """Look at the rendered pixels: the visual habits of generated ads, measured, not guessed."""
    import numpy as np
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB")
    if min(im.size) < 64:
        raise ValueError(f"image is too small to check ({im.width}x{im.height})")
    im.thumbnail((360, 360))
    a = np.asarray(im).astype(float) / 255
    hsv = np.asarray(im.convert("HSV")).astype(float)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    out = []
    sat = s > .35
    if sat.mean() > .15 and ((h > 245) & (h < 300) & sat).sum() / sat.sum() > .35:
        out.append({"area": "colour", "weight": 2, "found": "violet/indigo dominates", "why": "the default AI-ad palette"})
    if field(im)[0] == "cream":
        out.append({"area": "colour", "weight": 2, "found": "cream field", "why": "the model's default background: half of our benchmark ads, 13% of strong real ads. Keep it only if the product or brand is that colour"})
    g = np.asarray(im.convert("L").filter(ImageFilter.FIND_EDGES)).astype(float) / 255
    flat = g < .02
    corners = [a[:20, :20].mean((0, 1)), a[:20, -20:].mean((0, 1)), a[-20:, :20].mean((0, 1)), a[-20:, -20:].mean((0, 1))]
    spread = max(np.abs(c1 - c2).sum() for c1 in corners for c2 in corners)
    H, W = a.shape[:2]
    def smooth_ramp(line):  # colour changes a lot along the line, in small even steps
        d = np.abs(np.diff(line, axis=0)).sum(1)
        tot = np.abs(line[-1] - line[0]).sum()
        chroma = lambda c: c.max() - c.min()
        # a colour-to-colour blend (not a photo's light fall-off or a vignette)
        return tot > .3 and chroma(line[0]) > .25 and chroma(line[-1]) > .25 and d.max() < tot / 4 and d.sum() < tot * 2.2
    k = np.linspace(0, 1, 48)
    diag = np.array([a[int(x * (H - 1)), int(x * (W - 1))] for x in k])
    vert = np.array([a[int(x * (H - 1)), 4] for x in k])
    top = np.array([a[4, int(x * (W - 1))] for x in k])
    if flat.mean() > .55 and spread > .3 and (smooth_ramp(diag) or smooth_ramp(vert) or smooth_ramp(top)):
        out.append({"area": "colour", "weight": 2, "found": "smooth full-frame gradient", "why": "keep it only if it is light in the scene, not a filler behind the product"})
    # symmetry of what is on the field, not of the empty field: a sparse left-aligned ad is not a centred one
    q = (a * 10).astype(int).reshape(-1, 3)
    k, n = np.unique(q, axis=0, return_counts=True)
    drawn = np.abs(a - a.reshape(-1, 3)[(q == k[n.argmax()]).all(1)].mean(0)).max(2)
    drawn = np.maximum(drawn, drawn[:, ::-1])
    drawn[drawn < .08] = 0
    if (drawn > 0).mean() > .01:
        sym = 1 - (np.abs(a - a[:, ::-1]).max(2) * (drawn > 0)).sum() / drawn.sum()
        if sym > .7:
            out.append({"area": "layout", "weight": 1, "found": f"mirror-symmetric ({sym:.2f})", "why": "centred is the default layout; keep it only if symmetry is the idea"})
    return out


def visible_text(html: str) -> str:
    t = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", html)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return re.sub(r"&nbsp;|&amp;|&#\d+;", " ", t)


def check(path=None, text=None):
    f = []
    if text is not None:
        f += copy_findings(text)
    if path:
        p = Path(path)
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            f += image_findings(p)
            lay = p.with_name(p.stem + ".layout.json")
            if lay.exists():  # render.py writes the text and fonts next to the PNG
                told = read_layout(lay)
                mid = (told.get("canvas", {}).get("w") or 1080) / 2
                off = [abs(e["box"]["x"] + e["box"]["w"] / 2 - mid) > .08 * mid for e in told.get("elements", []) if e.get("kind") == "text" and e.get("box") and not e.get("inside") and not e.get("art")]
                if off and sum(off) > .5 * len(off):  # the photograph may be symmetrical, the layout isn't
                    f = [x for x in f if not x["found"].startswith("mirror-symmetric")]
                lf, txt = layout_findings(told)
                f += lf + copy_findings(txt)
            raw = None
        else:
            raw = p.read_text(encoding="utf-8")
        if raw is None:
            pass
        elif p.suffix == ".json":
            lf, txt = layout_findings(read_layout(p))
            f += lf + copy_findings(txt)
        elif p.suffix in (".html", ".htm", ".svg"):
            f += css_findings(raw) + copy_findings(visible_text(raw))
        else:
            f += copy_findings(raw)
    score = sum(x["weight"] for x in f)
    verdict = "GENERIC" if score >= 6 else "CHECK" if score >= 3 else "CLEAN"
    return {"file": str(path) if path else None, "score": score, "verdict": verdict, "findings": f}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--text")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.files and a.text is None:
        ap.error("give a file or --text")
    res = ([check(text=a.text)] if a.text is not None else []) + [check(p) for p in expand(a.files) if not is_thumb(p)]
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for r in res:
            print(f"{r['verdict']} (score {r['score']})  {r['file'] or 'text'}")
            for x in sorted(r["findings"], key=lambda x: -x["weight"]):
                print(f"   {x['weight']}  {x['area']:6} {x['found'][:50]:<30} {x['why']}")
    sys.exit(1 if any(r["score"] >= 6 for r in res) else 0)


if __name__ == "__main__":
    cli(main)
