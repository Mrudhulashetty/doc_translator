"""Supported languages and Unicode script helpers."""
LANGUAGES = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil", "kn": "Kannada",
             "ml": "Malayalam", "bn": "Bengali", "mr": "Marathi", "gu": "Gujarati", "pa": "Punjabi",
             "or": "Odia", "ur": "Urdu", "as": "Assamese"}
NATIVE = {"en": "English", "hi": "हिन्दी", "te": "తెలుగు", "ta": "தமிழ்", "kn": "ಕನ್ನಡ", "ml": "മലയാളം",
          "bn": "বাংলা", "mr": "मराठी", "gu": "ગુજરાતી", "pa": "ਪੰਜਾਬੀ", "or": "ଓଡ଼ିଆ", "ur": "اردو", "as": "অসমীয়া"}
SCRIPT_RANGES = {"devanagari": (0x0900, 0x097F), "bengali": (0x0980, 0x09FF), "gurmukhi": (0x0A00, 0x0A7F),
                 "gujarati": (0x0A80, 0x0AFF), "odia": (0x0B00, 0x0B7F), "tamil": (0x0B80, 0x0BFF),
                 "telugu": (0x0C00, 0x0C7F), "kannada": (0x0C80, 0x0CFF), "malayalam": (0x0D00, 0x0D7F),
                 "arabic": (0x0600, 0x06FF)}
LANG_SCRIPT = {"en": "latin", "hi": "devanagari", "mr": "devanagari", "bn": "bengali", "as": "bengali",
               "pa": "gurmukhi", "gu": "gujarati", "or": "odia", "ta": "tamil", "te": "telugu",
               "kn": "kannada", "ml": "malayalam", "ur": "arabic"}


def label(code: str) -> str:
    return LANGUAGES[code] if code == "en" else f"{LANGUAGES[code]} ({NATIVE[code]})"


def script_of(ch: str):
    """Script name for a character, or None for digits/punctuation/space."""
    o = ord(ch)
    if (0x41 <= o <= 0x5A) or (0x61 <= o <= 0x7A):
        return "latin"
    if o in (0x0964, 0x0965):  # danda marks are punctuation
        return None
    for name, (lo, hi) in SCRIPT_RANGES.items():
        if lo <= o <= hi and not ch.isdigit():
            return name
    return None
