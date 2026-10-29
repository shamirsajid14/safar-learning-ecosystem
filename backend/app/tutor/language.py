"""Which language/script a child wrote in, so fixed replies come back the same way.
D1: Urdu means both Urdu script and Roman Urdu; children also mix in English."""

import re
import unicodedata
from typing import Literal

Language = Literal["ur", "roman", "en"]

_ARABIC_SCRIPT = re.compile("[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufefe]")
_ROMAN_URDU_WORDS = frozenset(
    [
        "hai",
        "hain",
        "nahi",
        "nahin",
        "mujhe",
        "mera",
        "meri",
        "mere",
        "kya",
        "kyun",
        "kaise",
        "karo",
        "karna",
        "batao",
        "bata",
        "tum",
        "aap",
        "ap",
        "hum",
        "main",
        "mein",
        "ka",
        "ki",
        "ke",
        "ko",
        "se",
        "ho",
        "tha",
        "thi",
        "raha",
        "rahi",
        "wala",
        "wali",
        "acha",
        "accha",
        "theek",
        "bohat",
        "bahut",
        "kuch",
        "koi",
        "abhi",
        "phir",
        "chahta",
        "chahti",
        "samajh",
        "sakta",
        "sakti",
        "yeh",
        "woh",
        "aur",
        "kitna",
        "kitne",
        "kitni",
        "hoga",
        "hogi",
        "hoon",
        "hun",
        "dein",
        "dena",
        "karein",
        "kar",
        "kahan",
        "kab",
        "kaun",
        "lekin",
        "magar",
        "bhi",
        "sirf",
        "chahiye",
        "matlab",
        "yaar",
        "ji",
        "jaise",
        "zarb",
        "jama",
    ]
)

# Variant letters that look alike (Arabic vs Urdu forms) and marks that don't change a word.
_URDU_FOLD = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ه": "ہ", "ة": "ہ", "ۃ": "ہ"})


def detect_language(text: str) -> Language:
    if _ARABIC_SCRIPT.search(text):
        return "ur"
    words = re.findall(r"[a-z]+", text.lower())
    if words and sum(w in _ROMAN_URDU_WORDS for w in words) / len(words) >= 0.2:
        return "roman"
    return "en"


def normalize(text: str) -> str:
    """Lower-case, fold Urdu letter variants, drop diacritics and zero-width marks,
    collapse whitespace. Used for keyword matching only, never shown to anyone."""
    text = unicodedata.normalize("NFKC", text).translate(_URDU_FOLD).lower()
    text = "".join(
        ch for ch in text if unicodedata.category(ch) not in ("Mn", "Cf")  # marks, ZWJ/ZWNJ
    )
    return re.sub(r"\s+", " ", text).strip()
