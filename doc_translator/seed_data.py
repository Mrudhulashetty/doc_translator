"""Create sample documents, default glossary and ~25 demo history jobs (uses the mock engine)."""
import random
from datetime import datetime, timedelta

from core.engines import MockEngine
from core.glossary import Glossary
from core.history import HISTORY_PATH, add_job
from core.memory import TranslationMemory
from core.models import Paragraph
from core.pipeline import translate_document
from core.readers import read_document
from core.storage import DATA_DIR, save_json
from core.writers import to_docx

SAMPLES = DATA_DIR / "samples"
EN = ("School Notice\n"
      "Hello student. Welcome to school. Please write your name, address and phone on the application form.\n"
      "Show Aadhaar at the hospital desk. Thank you.\n")
HI = ("नमस्ते छात्र। विद्यालय में आपका स्वागत है।\n"
      "कृपया अपना नाम, पता और तारीख लिखें। धन्यवाद।\n")
TE = ("నమస్కారం విద్యార్థి. పాఠశాల స్వాగతం.\n"
      "దయచేసి మీ పేరు, చిరునామా, తేదీ రాయండి. ధన్యవాదాలు.\n")


def write_samples():
    SAMPLES.mkdir(parents=True, exist_ok=True)
    (SAMPLES / "sample_en_notice.txt").write_text(EN, encoding="utf-8")
    (SAMPLES / "sample_hi_notice.txt").write_text(HI, encoding="utf-8")
    (SAMPLES / "sample_te_notice.txt").write_text(TE, encoding="utf-8")
    paras = [Paragraph("School Notice", "heading")] + [Paragraph(l) for l in EN.splitlines()[1:] if l.strip()]
    (SAMPLES / "sample_en_notice.docx").write_bytes(to_docx(paras))


def seed(reset=True):
    write_samples()
    save_json(HISTORY_PATH, [])
    gl, mem, eng = Glossary(), TranslationMemory(), MockEngine()
    gl.add("Aadhaar", "keep")
    jobs = [("sample_en_notice.txt", "en", t) for t in ("hi", "te", "ta", "kn", "ml", "bn", "mr", "gu", "pa")]
    jobs += [("sample_en_notice.docx", "en", t) for t in ("hi", "ta", "te")]
    jobs += [("sample_hi_notice.txt", "hi", t) for t in ("en", "te", "mr", "ta")]
    jobs += [("sample_te_notice.txt", "te", t) for t in ("en", "hi", "kn")]
    jobs += [("sample_en_notice.txt", "en", "or"), ("sample_en_notice.txt", "en", "ur")]  # unsupported by mock -> failures
    jobs += [("sample_en_notice.txt", "en", "hi"), ("sample_hi_notice.txt", "hi", "en")]  # repeats -> memory hits
    rnd, now = random.Random(7), datetime.now().replace(microsecond=0)
    for fn, src, tgt in jobs:
        paras = read_document(fn, (SAMPLES / fn).read_bytes())
        job = translate_document(paras, src, tgt, eng, mem, gl)
        add_job(job, fn, created_at=(now - timedelta(days=rnd.randint(0, 25), hours=rnd.randint(0, 20))).isoformat())
    return len(jobs)


if __name__ == "__main__":
    print(f"Seeded {seed()} demo jobs and sample documents in {SAMPLES}")
