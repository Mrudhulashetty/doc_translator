"""Quality checks on translated paragraphs (script coverage, length sanity, failures)."""
from .languages import LANG_SCRIPT, script_of

MIN_COVERAGE = 0.4


def script_coverage(text: str, tgt: str) -> float:
    """Share of letters written in the target language's script (1.0 when there are no letters)."""
    scripts = [s for s in map(script_of, text) if s]
    if not scripts:
        return 1.0
    return sum(s == LANG_SCRIPT[tgt] for s in scripts) / len(scripts)


def check_paragraph(original: str, translated: str, tgt: str, failed: bool = False, error: str = "") -> list:
    if failed:
        return [f"Translation failed: {error or 'unknown error'}"]
    flags = []
    cov = script_coverage(translated, tgt)
    if cov < MIN_COVERAGE:
        flags.append(f"Mostly untranslated ({cov:.0%} in target script)")
    if len(original) > 20:
        ratio = len(translated) / max(1, len(original))
        if ratio < 0.3 or ratio > 3.5:
            flags.append(f"Length differs a lot from the source (ratio {ratio:.1f})")
    return flags


def paragraph_score(p, tgt: str) -> float:
    return 0.0 if p.failed else script_coverage(p.translated, tgt)


def job_quality(paragraphs, tgt: str) -> float:
    """Average target-script coverage across paragraphs, 0-100 (failed paragraphs count as 0)."""
    if not paragraphs:
        return 0.0
    return round(100 * sum(paragraph_score(p, tgt) for p in paragraphs) / len(paragraphs), 1)
