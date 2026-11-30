"""Ge'ez (Ethiopic) script -> Latin letters, for showing Harari to people who don't read Ge'ez.

This is for display only and is deliberately simple and readable:
  * 1st and 4th vowel orders both become "a" (ሐረሪ -> harari), 5th becomes "e" (ጌይ -> gey)
  * ሀ / ሐ / ኀ all become "h"; ሰ / ሠ become "s"; ተ / ጠ become "t"
  * doubled consonants aren't marked
So it can't be turned back into Ge'ez reliably. Ge'ez stays the stored, official spelling.
"""
import re

# vowel for each of the 7 orders (6th order = consonant with no vowel)
_VOWELS = ["a", "u", "i", "a", "e", "", "o"]

# first code point of each consonant family -> Latin consonant
_FAMILIES = {
    0x1200: "h", 0x1208: "l", 0x1210: "h", 0x1218: "m", 0x1220: "s", 0x1228: "r",
    0x1230: "s", 0x1238: "sh", 0x1240: "q", 0x1250: "q", 0x1260: "b", 0x1268: "v",
    0x1270: "t", 0x1278: "ch", 0x1280: "h", 0x1290: "n", 0x1298: "ny", 0x12A0: "",
    0x12A8: "k", 0x12B8: "kh", 0x12C8: "w", 0x12D0: "", 0x12D8: "z", 0x12E0: "zh",
    0x12E8: "y", 0x12F0: "d", 0x12F8: "d", 0x1300: "j", 0x1308: "g", 0x1318: "g",
    0x1320: "t", 0x1328: "ch", 0x1330: "p", 0x1338: "ts", 0x1340: "ts", 0x1348: "f",
    0x1350: "p",
}

# labialized blocks (ቈ ቊ ቋ ቌ ቍ ...): offset -> vowel
_LABIAL = {0x1248: "q", 0x1258: "q", 0x1288: "h", 0x12B0: "k", 0x12C0: "kh", 0x1310: "g"}
_LABIAL_VOWELS = {0: "we", 2: "wi", 3: "wa", 4: "we", 5: "w"}

ETHIOPIC = re.compile(r"[\u1200-\u137f]")
_LETTER = re.compile(r"[\u1200-\u135a]")  # Ethiopic letters only (no punctuation/digits)

_PUNCT = {"።": ".", "፣": ",", "፤": ";", "፥": ":", "፦": ":", "፧": "?", "፨": "", "፡": " "}


def _is_sixth(cp: int) -> bool:
    base = cp - (cp - 0x1200) % 8
    return base in _FAMILIES and cp - base == 5


def _syllable(cp: int) -> str | None:
    base = cp - (cp - 0x1200) % 8
    if base in _FAMILIES:
        cons, order = _FAMILIES[base], cp - base
        if order == 7:  # e.g. ሏ = lwa
            return cons + "wa"
        if cons == "" and order == 5:  # እ / ዕ
            return "i"
        return cons + _VOWELS[order]
    if base in _LABIAL:
        return _LABIAL[base] + _LABIAL_VOWELS.get(cp - base, "wa")
    return None


def romanize(text: str) -> str:
    text = text.replace("፡፡", "።")
    out = []
    for i, ch in enumerate(text):
        if ch in _PUNCT:
            out.append(_PUNCT[ch])
            continue
        cp = ord(ch)
        latin = _syllable(cp) if 0x1200 <= cp <= 0x137F else None
        if latin is None:
            out.append(ch)
            continue
        # A word-initial vowelless consonant before another consonant is said with "i":
        # ይቀራል -> yiqaral, ብርቲ -> birti
        word_start = i == 0 or not _LETTER.match(text[i - 1])
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if word_start and _is_sixth(cp) and latin[-1:] not in ("", "i") and _LETTER.match(nxt or " "):
            latin += "i"
        out.append(latin)
    s = re.sub(r"[ \t]{2,}", " ", "".join(out))
    return re.sub(r" ([.,;:?])", r"\1", s).strip()



def has_geez(text: str) -> bool:
    return bool(ETHIOPIC.search(text))
