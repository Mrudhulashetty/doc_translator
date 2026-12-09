"""Job history (JSON): store, reopen, update, delete and search past translations."""
import uuid
from dataclasses import asdict
from datetime import datetime

from .models import JobResult, ParaResult
from .storage import DATA_DIR, load_json, save_json

HISTORY_PATH = DATA_DIR / "history.json"


def load_history(path=HISTORY_PATH):
    return load_json(path, [])


def job_to_record(job: JobResult, filename: str) -> dict:
    d = asdict(job)
    d.update(id=uuid.uuid4().hex[:8], filename=filename, created_at=datetime.now().replace(microsecond=0).isoformat())
    return d


def record_to_job(rec: dict) -> JobResult:
    paras = [ParaResult(**{k: v for k, v in p.items() if k in ParaResult.__dataclass_fields__}) for p in rec["paragraphs"]]
    return JobResult(src=rec["src"], tgt=rec["tgt"], engine=rec["engine"], paragraphs=paras, segments=rec.get("segments", 0),
                     memory_hits=rec.get("memory_hits", 0), failures=rec.get("failures", 0),
                     words=rec.get("words", 0), quality=rec.get("quality", 0.0))


def add_job(job: JobResult, filename: str, path=HISTORY_PATH, created_at: str = None) -> str:
    records, _ = load_history(path)
    rec = job_to_record(job, filename)
    if created_at:
        rec["created_at"] = created_at
    records.append(rec)
    save_json(path, records)
    return rec["id"]


def update_job(rid: str, job: JobResult, path=HISTORY_PATH) -> None:
    records, _ = load_history(path)
    for i, r in enumerate(records):
        if r["id"] == rid:
            new = asdict(job)
            records[i] = {**r, **new}
    save_json(path, records)


def delete_job(rid: str, path=HISTORY_PATH) -> None:
    records, _ = load_history(path)
    save_json(path, [r for r in records if r["id"] != rid])


def search_history(records, keyword="", src=None, tgt=None, date_from=None, date_to=None) -> list:
    kw = keyword.strip().lower()
    out = []
    for r in records:
        d = datetime.fromisoformat(r["created_at"]).date()
        if src and r["src"] not in src or tgt and r["tgt"] not in tgt:
            continue
        if (date_from and d < date_from) or (date_to and d > date_to):
            continue
        if kw and kw not in (r["filename"] + " " + " ".join(p["original"] + " " + p["translated"] for p in r["paragraphs"])).lower():
            continue
        out.append(r)
    return sorted(out, key=lambda r: r["created_at"], reverse=True)
