import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import history, storage
from core.chunker import split_text
from core.detector import detect_language
from core.engines import MockEngine
from core.engines.base import EngineError, Translator
from core.glossary import Glossary
from core.memory import TranslationMemory
from core.models import Paragraph
from core.pipeline import retry_failed, translate_document
from core.quality import check_paragraph
from core.readers import ReaderError, paragraphs_from_text, read_docx, read_document
from core.validation import validate_pair, validate_text, validate_upload
from core.writers import to_docx, to_html


def _ctx(tmp_path):
    return TranslationMemory(tmp_path / "m.json"), Glossary(tmp_path / "g.json")


def test_detector():
    assert detect_language("Hello world")[0] == "en"
    assert detect_language("नमस्ते छात्र। विद्यालय में आपका स्वागत है।")[0] == "hi"
    assert detect_language("मी शाळा आहे आणि पाणी नाही")[0] == "mr"
    assert detect_language("నమస్కారం విద్యార్థి")[0] == "te"
    assert detect_language("வணக்கம் நன்றி")[0] == "ta"
    assert detect_language("12345 !!!") == ("en", 0.0)


def test_chunker():
    assert split_text("One. Two. Three.", 400) == ["One. Two. Three."]
    assert split_text("One. Two. Three.", 9) == ["One. Two.", "Three."]
    assert all(len(c) <= 20 for c in split_text("word " * 50, 20))


def test_mock_engine():
    m = MockEngine()
    assert m.translate("Hello, thank you!", "en", "hi") == "नमस्ते, धन्यवाद!"
    assert m.translate("good morning teacher", "en", "ta") == "காலை வணக்கம் ஆசிரியர்"
    assert m.translate("नमस्ते छात्र", "hi", "en") == "hello student"
    assert m.translate("नमस्ते", "hi", "te") == "నమస్కారం"           # pivot via English
    assert m.translate("unknown word", "en", "hi") == "unknown word"
    try:
        m.translate("hi", "en", "or")
        assert False
    except EngineError:
        pass


def test_glossary(tmp_path):
    g = Glossary(tmp_path / "g.json")
    text, mp = g.protect("Show Aadhaar and PAN, not panic.")
    assert "Aadhaar" not in text and "panic" in text
    assert g.restore(text, mp, "hi") == "Show Aadhaar and PAN, not panic."
    g.add("Delhi", "replace", {"hi": "दिल्ली"})
    t2, m2 = g.protect("Go to Delhi")
    assert g.restore(t2, m2, "hi") == "Go to दिल्ली" and g.restore(t2, m2, "ta") == "Go to Delhi"


def test_pipeline_memory_and_quality(tmp_path):
    mem, gl = _ctx(tmp_path)
    paras = [Paragraph("Notice", "heading"), Paragraph("Hello student. Show Aadhaar at the school.")]
    job = translate_document(paras, "en", "hi", MockEngine(), mem, gl)
    assert job.paragraphs[1].translated.startswith("नमस्ते छात्र") and "Aadhaar" in job.paragraphs[1].translated
    assert job.paragraphs[0].style == "heading" and job.memory_hits == 0
    job2 = translate_document(paras, "auto", "hi", MockEngine(), mem, gl)
    assert job2.memory_hits == job2.segments and job2.src == "en"


def test_failure_and_retry(tmp_path):
    mem, gl = _ctx(tmp_path)
    job = translate_document([Paragraph("Hello")], "en", "or", MockEngine(), mem, gl)
    assert job.failures == 1 and job.paragraphs[0].translated == "Hello" and job.quality == 0.0

    class Fixed(Translator):
        name = "fixed"
        def translate(self, text, src, tgt): return "ଓଡ଼ିଆ"
    retry_failed(job, Fixed(), mem, gl)
    assert job.failures == 0 and job.paragraphs[0].translated == "ଓଡ଼ିଆ"


def test_quality_flags():
    assert check_paragraph("Hello there my friend", "Hello there my friend", "hi")
    assert not check_paragraph("Hello", "नमस्ते", "hi")
    assert check_paragraph("x", "x", "hi", failed=True, error="boom")


def test_docx_roundtrip_and_html():
    paras = [Paragraph("शीर्षक", "heading"), Paragraph("नमस्ते <b> & दुनिया")]
    back = read_docx(to_docx(paras))
    assert [(p.text, p.style) for p in back] == [(p.text, p.style) for p in paras]
    assert "&lt;b&gt;" in to_html(paras)


def test_readers_and_validation():
    assert [p.text for p in paragraphs_from_text("a\r\n\r\n b \n")] == ["a", "b"]
    assert read_document("x.txt", "नमस्ते".encode("utf-8"))[0].text == "नमस्ते"
    for bad in (("x.docx", b"not a zip"), ("x.xyz", b"1")):
        try:
            read_document(*bad)
            assert False
        except ReaderError:
            pass
    assert validate_upload("a.exe", 10) and validate_upload("a.txt", 0) and not validate_upload("a.txt", 10)
    assert validate_text("  ") and not validate_text("hi")
    assert validate_pair("en", "en") and validate_pair("auto", "xx") and not validate_pair("auto", "hi")


def test_storage_recovery_and_history(tmp_path):
    p = tmp_path / "h.json"
    p.write_text("{broken")
    data, note = storage.load_json(p, [])
    assert data == [] and "unreadable" in note and list(tmp_path.glob("h.json.corrupt-*"))
    mem, gl = _ctx(tmp_path)
    job = translate_document([Paragraph("Hello")], "en", "hi", MockEngine(), mem, gl)
    rid = history.add_job(job, "a.txt", p)
    recs, _ = history.load_history(p)
    assert history.search_history(recs, "नमस्ते") and not history.search_history(recs, "zzz")
    assert history.record_to_job(recs[0]).paragraphs[0].translated == "नमस्ते"
    history.delete_job(rid, p)
    assert history.load_history(p)[0] == []


def test_seed(tmp_path, monkeypatch=None):
    import seed_data
    from core.history import HISTORY_PATH
    assert callable(seed_data.seed) and HISTORY_PATH
