"""Split text at sentence boundaries into chunks within an engine's size limit."""
import re

SENT_RE = re.compile(r"(?<=[.!?।॥])\s+")


def split_text(text: str, max_chars: int = 400) -> list:
    chunks, cur = [], ""
    for s in (s for s in SENT_RE.split(text.strip()) if s):
        while len(s) > max_chars:  # very long sentence: hard split on whitespace
            cut = s.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(s[:cut])
            s = s[cut:].lstrip()
        if cur and len(cur) + 1 + len(s) <= max_chars:
            cur += " " + s
        else:
            if cur:
                chunks.append(cur)
            cur = s
    if cur:
        chunks.append(cur)
    return chunks
