"""Claude API engine (needs `pip install anthropic` and an API key)."""
import os

from ..languages import LANGUAGES
from .base import EngineError, Translator

MODEL = "claude-sonnet-5-5"


class ClaudeEngine(Translator):
    name = "claude"
    max_chars = 3000

    def __init__(self, api_key: str = ""):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")

    def translate(self, text: str, src: str, tgt: str) -> str:
        if not self.api_key:
            raise EngineError("No Anthropic API key set.")
        try:
            import anthropic
        except ImportError:
            raise EngineError("anthropic is not installed (pip install anthropic).")
        try:
            client = anthropic.Anthropic(api_key=self.api_key, timeout=30.0)
            msg = client.messages.create(
                model=MODEL, max_tokens=2000,
                system="You are a professional translator. Return ONLY the translation, no notes. "
                       "Keep tokens like XQ0X unchanged.",
                messages=[{"role": "user", "content":
                           f"Translate from {LANGUAGES.get(src, src)} to {LANGUAGES[tgt]}:\n\n{text}"}])
            return msg.content[0].text.strip()
        except Exception as e:
            raise EngineError(f"Claude engine failed: {type(e).__name__}: {e}")
