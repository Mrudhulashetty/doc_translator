"""Google Translate through deep-translator (needs internet; no API key)."""
from .base import EngineError, Translator


class GoogleEngine(Translator):
    name = "google"
    max_chars = 4500

    def translate(self, text: str, src: str, tgt: str) -> str:
        try:
            from deep_translator import GoogleTranslator
        except ImportError:
            raise EngineError("deep-translator is not installed (pip install deep-translator).")
        try:
            return GoogleTranslator(source=src, target=tgt).translate(text) or ""
        except Exception as e:  # network, rate limit, unsupported code...
            raise EngineError(f"Google engine failed: {type(e).__name__}: {e}")
