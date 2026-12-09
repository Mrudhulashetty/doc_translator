"""read -> protect glossary -> chunk -> (memory | engine) -> restore -> quality checks."""
from .chunker import split_text
from .detector import detect_language
from .engines.base import EngineError
from .models import JobResult, ParaResult
from .quality import check_paragraph, job_quality
from .validation import validate_pair


def translate_paragraph(text, src, tgt, engine, memory, glossary):
    protected, mapping = glossary.protect(text)
    parts = split_text(protected, engine.max_chars)
    out, hits, failed, err = [], 0, False, ""
    for part in parts:
        cached = memory.get(engine.name, src, tgt, part)
        if cached is not None:
            out.append(cached)
            hits += 1
            continue
        try:
            res = engine.translate(part, src, tgt)
        except EngineError as e:
            failed, err = True, str(e)
            out.append(part)  # keep source text so nothing is lost
            continue
        memory.put(engine.name, src, tgt, part, res)
        out.append(res)
    return glossary.restore(" ".join(out), mapping, tgt), len(parts), hits, failed, err


def _finish(job: JobResult, tgt: str) -> JobResult:
    for p in job.paragraphs:
        p.flags = check_paragraph(p.original, p.translated, tgt, p.failed, p.error)
    job.failures = sum(p.failed for p in job.paragraphs)
    job.quality = job_quality(job.paragraphs, tgt)
    return job


def translate_document(paragraphs, src, tgt, engine, memory, glossary, progress=None) -> JobResult:
    errs = validate_pair(src, tgt)
    if src == "auto":
        src = detect_language(" ".join(p.text for p in paragraphs))[0]
        errs = validate_pair(src, tgt)
    if errs:
        raise ValueError(" ".join(errs))
    job = JobResult(src=src, tgt=tgt, engine=engine.name, paragraphs=[])
    for i, p in enumerate(paragraphs):
        t, segs, hits, failed, err = translate_paragraph(p.text, src, tgt, engine, memory, glossary)
        job.paragraphs.append(ParaResult(p.text, t, p.style, failed, err))
        job.segments += segs
        job.memory_hits += hits
        job.words += len(p.text.split())
        if progress:
            progress(i + 1, len(paragraphs))
    memory.save()
    return _finish(job, tgt)


def retry_failed(job: JobResult, engine, memory, glossary, progress=None) -> JobResult:
    todo = [p for p in job.paragraphs if p.failed]
    for i, p in enumerate(todo):
        p.translated, _, hits, p.failed, p.error = translate_paragraph(p.original, job.src, job.tgt, engine, memory, glossary)
        job.memory_hits += hits
        if progress:
            progress(i + 1, len(todo))
    job.engine = engine.name
    memory.save()
    return _finish(job, job.tgt)
