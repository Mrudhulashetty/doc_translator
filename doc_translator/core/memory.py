"""Translation memory: identical segments are never translated twice (per engine and pair)."""
import hashlib

from .storage import DATA_DIR, load_json, save_json

MEMORY_PATH = DATA_DIR / "memory.json"
MAX_ENTRIES = 5000


class TranslationMemory:
    def __init__(self, path=MEMORY_PATH):
        self.path = path
        self.data, self.notice = load_json(path, {})

    @staticmethod
    def key(engine, src, tgt, text) -> str:
        return f"{engine}|{src}|{tgt}|{hashlib.sha1(text.encode('utf-8')).hexdigest()}"

    def get(self, engine, src, tgt, text):
        return self.data.get(self.key(engine, src, tgt, text))

    def put(self, engine, src, tgt, text, translation) -> None:
        self.data[self.key(engine, src, tgt, text)] = translation
        while len(self.data) > MAX_ENTRIES:
            self.data.pop(next(iter(self.data)))

    def save(self) -> None:
        save_json(self.path, self.data)

    def clear(self) -> None:
        self.data = {}
        self.save()

    def __len__(self):
        return len(self.data)
