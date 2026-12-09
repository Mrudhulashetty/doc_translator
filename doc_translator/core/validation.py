"""Defensive validation for uploads, text and language pairs."""
from pathlib import Path

from .languages import LANGUAGES

ALLOWED_EXT = {".txt", ".docx", ".pdf"}
MAX_BYTES = 5 * 1024 * 1024
MAX_CHARS = 200_000


def validate_upload(name: str, size: int) -> list:
    errs = []
    if Path(name or "").suffix.lower() not in ALLOWED_EXT:
        errs.append(f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXT))}.")
    if size <= 0:
        errs.append("The file is empty.")
    if size > MAX_BYTES:
        errs.append(f"File is too large ({size / 1e6:.1f} MB; limit {MAX_BYTES // 1024 // 1024} MB).")
    return errs


def validate_text(text: str) -> list:
    if not text or not text.strip():
        return ["There is no text to translate."]
    if len(text) > MAX_CHARS:
        return [f"Text is too long ({len(text):,} > {MAX_CHARS:,} characters)."]
    return []


def validate_pair(src: str, tgt: str) -> list:
    errs = []
    if src != "auto" and src not in LANGUAGES:
        errs.append(f"Unknown source language: {src}.")
    if tgt not in LANGUAGES:
        errs.append(f"Unknown target language: {tgt}.")
    if src == tgt:
        errs.append("Source and target languages must be different.")
    return errs
