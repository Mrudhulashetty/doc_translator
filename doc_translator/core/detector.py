"""Language detection via Unicode script counts plus small Marathi/Assamese heuristics."""
from collections import Counter

from .languages import script_of

MARATHI = {"आहे", "आणि", "नाही", "होय", "तुम्ही", "आहेत", "काय", "मी", "पाणी", "शाळा"}
HINDI = {"है", "और", "नहीं", "हाँ", "मैं", "आप", "क्या", "हैं", "पानी", "में", "का", "की", "के"}


def detect_language(text: str):
    """Return (code, confidence 0-1). Defaults to ('en', 0.0) when no letters are found."""
    counts = Counter(s for s in map(script_of, text) if s)
    total = sum(counts.values())
    if not total:
        return "en", 0.0
    script, n = counts.most_common(1)[0]
    conf = round(n / total, 2)
    if script == "devanagari":
        words = set(text.replace("।", " ").split())
        return ("mr" if len(words & MARATHI) > len(words & HINDI) else "hi"), conf
    if script == "bengali":
        return ("as" if any(c in text for c in "ৰৱ") else "bn"), conf
    code = {"latin": "en", "gurmukhi": "pa", "gujarati": "gu", "odia": "or", "tamil": "ta",
            "telugu": "te", "kannada": "kn", "malayalam": "ml", "arabic": "ur"}[script]
    return code, conf
