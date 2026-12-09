"""MOCK demo engine: small bilingual word/phrase dictionary. NOT a real translator.

Translates known words and phrases one by one (no grammar or reordering) and leaves unknown
words untouched, so the quality checker can flag them. Pairs between two Indian languages pivot
through English. Odia, Urdu and Assamese have no vocabulary here and raise EngineError.
"""
import re

from ..languages import LANGUAGES
from .base import EngineError, Translator

ORDER = ["hi", "te", "ta", "kn", "ml", "bn", "mr", "gu", "pa"]
ROWS = [
    ("hello", "नमस्ते", "నమస్కారం", "வணக்கம்", "ನಮಸ್ಕಾರ", "നമസ്കാരം", "নমস্কার", "नमस्कार", "નમસ્તે", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ"),
    ("thank you", "धन्यवाद", "ధన్యవాదాలు", "நன்றி", "ಧನ್ಯವಾದಗಳು", "നന്ദി", "ধন্যবাদ", "धन्यवाद", "આભાર", "ਧੰਨਵਾਦ"),
    ("welcome", "स्वागत", "స్వాగతం", "வரவேற்பு", "ಸ್ವಾಗತ", "സ്വാഗതം", "স্বাগতম", "स्वागत", "સ્વાગત", "ਜੀ ਆਇਆਂ ਨੂੰ"),
    ("good morning", "सुप्रभात", "శుభోదయం", "காலை வணக்கம்", "ಶುಭೋದಯ", "സുപ്രഭാതം", "সুপ্রভাত", "शुभ प्रभात", "સુપ્રભાત", "ਸ਼ੁਭ ਸਵੇਰ"),
    ("yes", "हाँ", "అవును", "ஆம்", "ಹೌದು", "അതെ", "হ্যাঁ", "होय", "હા", "ਹਾਂ"),
    ("no", "नहीं", "లేదు", "இல்லை", "ಇಲ್ಲ", "ഇല്ല", "না", "नाही", "ના", "ਨਹੀਂ"),
    ("please", "कृपया", "దయచేసి", "தயவுசெய்து", "ದಯವಿಟ್ಟು", "ദയവായി", "অনুগ্রহ করে", "कृपया", "કૃપા કરીને", "ਕਿਰਪਾ ਕਰਕੇ"),
    ("name", "नाम", "పేరు", "பெயர்", "ಹೆಸರು", "പേര്", "নাম", "नाव", "નામ", "ਨਾਮ"),
    ("address", "पता", "చిరునామా", "முகவரி", "ವಿಳಾಸ", "വിലാസം", "ঠিকানা", "पत्ता", "સરનામું", "ਪਤਾ"),
    ("date", "तारीख", "తేదీ", "தேதி", "ದಿನಾಂಕ", "തീയതി", "তারিখ", "तारीख", "તારીખ", "ਤਾਰੀਖ"),
    ("school", "विद्यालय", "పాఠశాల", "பள்ளி", "ಶಾಲೆ", "സ്കൂൾ", "বিদ্যালয়", "शाळा", "શાળા", "ਸਕੂਲ"),
    ("student", "छात्र", "విద్యార్థి", "மாணவர்", "ವಿದ್ಯಾರ್ಥಿ", "വിദ്യാർത്ഥി", "ছাত্র", "विद्यार्थी", "વિદ્યાર્થી", "ਵਿਦਿਆਰਥੀ"),
    ("teacher", "शिक्षक", "ఉపాధ్యాయుడు", "ஆசிரியர்", "ಶಿಕ್ಷಕ", "അധ്യാപകൻ", "শিক্ষক", "शिक्षक", "શિક્ષક", "ਅਧਿਆਪਕ"),
    ("hospital", "अस्पताल", "ఆసుపత్రి", "மருத்துவமனை", "ಆಸ್ಪತ್ರೆ", "ആശുപത്രി", "হাসপাতাল", "रुग्णालय", "હોસ્પિટલ", "ਹਸਪਤਾਲ"),
    ("doctor", "चिकित्सक", "వైద్యుడు", "மருத்துவர்", "ವೈದ್ಯ", "ഡോക്ടർ", "ডাক্তার", "डॉक्टर", "ડૉક્ટર", "ਡਾਕਟਰ"),
    ("water", "पानी", "నీరు", "தண்ணீர்", "ನೀರು", "വെള്ളം", "জল", "पाणी", "પાણી", "ਪਾਣੀ"),
    ("government", "सरकार", "ప్రభుత్వం", "அரசு", "ಸರ್ಕಾರ", "സർക്കാർ", "সরকার", "सरकार", "સરકાર", "ਸਰਕਾਰ"),
    ("india", "भारत", "భారతదేశం", "இந்தியா", "ಭಾರತ", "ഇന്ത്യ", "ভারত", "भारत", "ભારત", "ਭਾਰਤ"),
    ("document", "दस्तावेज़", "పత్రం", "ஆவணம்", "ದಾಖಲೆ", "രേഖ", "নথি", "दस्तऐवज", "દસ્તાવેજ", "ਦਸਤਾਵੇਜ਼"),
    ("application", "आवेदन", "దరఖాస్తు", "விண்ணப்பம்", "ಅರ್ಜಿ", "അപേക്ഷ", "আবেদন", "अर्ज", "અરજી", "ਅਰਜ਼ੀ"),
    ("phone", "फ़ोन", "ఫోన్", "தொலைபேசி", "ಫೋನ್", "ഫോൺ", "ফোন", "फोन", "ફોન", "ਫ਼ੋਨ"),
    ("signature", "हस्ताक्षर", "సంతకం", "கையொப்பம்", "ಸಹಿ", "ഒപ്പ്", "স্বাক্ষর", "स्वाक्षरी", "સહી", "ਦਸਤਖ਼ਤ"),
]
FWD = {lang: {r[0]: r[i + 1] for r in ROWS} for i, lang in enumerate(ORDER)}
INV = {lang: {v.lower(): k for k, v in t.items()} for lang, t in FWD.items()}
SEP = r"\s.,;:!?()\[\]{}\"“”‘’।॥"
TOKEN_RE = re.compile(f"[{SEP}]+|[^{SEP}]+")
SEP_RE = re.compile(f"[{SEP}]+")


def _apply(text: str, table: dict) -> str:
    maxn = max((len(k.split()) for k in table), default=1)
    toks, out, i = TOKEN_RE.findall(text), [], 0
    while i < len(toks):
        if SEP_RE.fullmatch(toks[i]):
            out.append(toks[i])
            i += 1
            continue
        for n in range(maxn, 0, -1):
            last = i + 2 * (n - 1)
            if last >= len(toks):
                continue
            words = [toks[i + 2 * k] for k in range(n)]
            if all(toks[i + 2 * k + 1] == " " for k in range(n - 1)) and not any(SEP_RE.fullmatch(w) for w in words):
                key = " ".join(words).lower()
                if key in table:
                    out.append(table[key])
                    i = last + 1
                    break
        else:
            out.append(toks[i])
            i += 1
    return "".join(out)


class MockEngine(Translator):
    name = "mock"
    max_chars = 500

    def translate(self, text: str, src: str, tgt: str) -> str:
        for c in (src, tgt):
            if c != "en" and c not in FWD:
                raise EngineError(f"Mock demo engine has no vocabulary for {LANGUAGES.get(c, c)}. "
                                  "Use a real engine (Settings) for this language.")
        if src == "en":
            return _apply(text, FWD[tgt])
        english = _apply(text, INV[src])
        return english if tgt == "en" else _apply(english, FWD[tgt])
