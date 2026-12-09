class EngineError(Exception):
    """Raised when an engine cannot translate a segment (offline, timeout, unsupported pair)."""


class Translator:
    name = "base"
    max_chars = 400

    def translate(self, text: str, src: str, tgt: str) -> str:
        raise NotImplementedError
