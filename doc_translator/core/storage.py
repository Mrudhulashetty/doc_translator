"""Atomic JSON helpers with corrupted-file recovery (used by memory, glossary, history)."""
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def save_json(path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def load_json(path, default):
    """Return (data, notice). Missing file -> default; corrupt/wrong type -> backup + default."""
    path = Path(path)
    if not path.exists():
        save_json(path, default)
        return default, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if type(data) is not type(default):
            raise ValueError("unexpected structure")
        return data, None
    except (json.JSONDecodeError, ValueError, UnicodeDecodeError, OSError) as exc:
        backup = path.with_name(f"{path.name}.corrupt-{datetime.now():%Y%m%d%H%M%S}")
        try:
            path.replace(backup)
        except OSError:
            pass
        save_json(path, default)
        return default, f"{path.name} was unreadable ({exc}); backed up to {backup.name} and reset."
