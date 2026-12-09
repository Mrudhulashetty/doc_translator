"""Protected terms: kept as-is, or forced to a specific translation per language."""
import re

from .storage import DATA_DIR, load_json, save_json

GLOSSARY_PATH = DATA_DIR / "glossary.json"
DEFAULT_TERMS = [{"term": t, "mode": "keep", "replacements": {}} for t in ("Aadhaar", "PAN", "UPI", "GST", "IFSC")]


class Glossary:
    def __init__(self, path=GLOSSARY_PATH):
        self.path = path
        self.terms, self.notice = load_json(path, list(DEFAULT_TERMS))

    def save(self):
        save_json(self.path, self.terms)

    def add(self, term: str, mode: str = "keep", replacements: dict = None):
        term = term.strip()
        if not term:
            raise ValueError("Term cannot be empty.")
        self.terms = [t for t in self.terms if t["term"].lower() != term.lower()]
        self.terms.append({"term": term, "mode": mode, "replacements": replacements or {}})
        self.save()

    def remove(self, term: str):
        self.terms = [t for t in self.terms if t["term"] != term]
        self.save()

    def protect(self, text: str):
        """Swap glossary terms for placeholders (XQ0X…) before translation."""
        mapping, n = {}, 0
        for entry in sorted(self.terms, key=lambda t: -len(t["term"])):
            def repl(m, entry=entry):
                nonlocal n
                ph = f"XQ{n}X"
                n += 1
                mapping[ph] = (m.group(0), entry)
                return ph
            text = re.sub(rf"(?<!\w){re.escape(entry['term'])}(?!\w)", repl, text, flags=re.I)
        return text, mapping

    def restore(self, text: str, mapping: dict, tgt: str) -> str:
        for ph, (original, entry) in mapping.items():
            value = entry["replacements"].get(tgt) if entry["mode"] == "replace" else None
            text = re.sub(re.escape(ph), lambda _m, v=value or original: v, text, flags=re.I)
        return text
