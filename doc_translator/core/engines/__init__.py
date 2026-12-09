from .base import EngineError, Translator
from .claude_api import ClaudeEngine
from .google_free import GoogleEngine
from .mock import MockEngine

ENGINE_LABELS = {"mock": "Mock demo (offline, word-level)", "google": "Google (deep-translator, internet)",
                 "claude": "Claude API (key required)"}


def get_engine(key: str = "mock", api_key: str = "") -> Translator:
    if key == "google":
        return GoogleEngine()
    if key == "claude":
        return ClaudeEngine(api_key)
    return MockEngine()
