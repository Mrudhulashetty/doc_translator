"""Document Translator for Indian Languages — Streamlit app.  Run: streamlit run app.py"""
from datetime import date

import pandas as pd
import streamlit as st

import seed_data
from core import charts, history
from core.detector import detect_language
from core.engines import ENGINE_LABELS, get_engine
from core.glossary import Glossary
from core.languages import LANGUAGES, label
from core.memory import TranslationMemory
from core.models import Paragraph
from core.pipeline import retry_failed, translate_document
from core.readers import ReaderError, paragraphs_from_text, read_document
from core.storage import DATA_DIR
from core.validation import validate_pair, validate_text, validate_upload
from core.writers import to_docx, to_html, to_txt

st.set_page_config(page_title="Indian Language Document Translator", page_icon="🌐", layout="wide")
ss = st.session_state
ss.setdefault("engine_key", "mock")
ss.setdefault("api_key", "")
ss.setdefault("offline_only", False)
ss.setdefault("results", [])

PAGE = st.sidebar.radio("Navigate", ["Home", "Translate", "Glossary", "History & Search", "Dashboard", "Settings"])
effective_engine = "mock" if ss.offline_only else ss.engine_key
st.sidebar.caption(f"Engine: **{ENGINE_LABELS[effective_engine]}**")
engine = get_engine(effective_engine, ss.api_key)
memory, glossary = TranslationMemory(), Glossary()
for n in (memory.notice, glossary.notice):
    if n:
        st.sidebar.warning(n)
records, h_notice = history.load_history()
if h_notice:
    st.sidebar.warning(h_notice)


def engine_banner():
    if effective_engine == "mock":
        st.info("**Mock demo engine.** It swaps known words using a small built-in dictionary (no grammar, no reordering) "
                "and leaves other words unchanged. Pick a real engine in *Settings* for real translations.")


def render_job(job, rid, filename):
    """Metrics, flags, editable side-by-side table and downloads for one translation job."""
    c = st.columns(5)
    c[0].metric("Quality (script coverage)", f"{job.quality}%")
    c[1].metric("Words", job.words)
    c[2].metric("Memory hits", f"{job.memory_hits}/{job.segments}")
    c[3].metric("Failed paragraphs", job.failures)
    c[4].metric("Engine", job.engine)
    st.caption(f"{label(job.src)} → {label(job.tgt)}")
    flagged = [(i + 1, f) for i, p in enumerate(job.paragraphs) for f in p.flags]
    if flagged:
        with st.expander(f"⚠️ {len(flagged)} quality flag(s)"):
            for i, f in flagged:
                st.warning(f"Paragraph {i}: {f}")
    if job.failures and st.button("Retry failed paragraphs", key=f"retry_{rid}"):
        retry_failed(job, engine, memory, glossary)
        history.update_job(rid, job)
        st.rerun()
    df = pd.DataFrame({"Original": [p.original for p in job.paragraphs],
                       "Translation": [p.translated for p in job.paragraphs],
                       "Status": ["❌ failed" if p.failed else ("⚠️ check" if p.flags else "✅ ok") for p in job.paragraphs]})
    edited = st.data_editor(df, disabled=["Original", "Status"], hide_index=True, key=f"ed_{rid}")
    out = [Paragraph(t, p.style) for t, p in zip(edited["Translation"], job.paragraphs)]
    stem = filename.rsplit(".", 1)[0]
    d = st.columns(4)
    d[0].download_button("⬇ TXT", to_txt(out), f"{stem}_{job.tgt}.txt", key=f"txt_{rid}")
    d[1].download_button("⬇ DOCX", to_docx(out), f"{stem}_{job.tgt}.docx", key=f"docx_{rid}")
    d[2].download_button("⬇ HTML (print → PDF)", to_html(out, stem, job.tgt), f"{stem}_{job.tgt}.html", key=f"html_{rid}")
    if d[3].button("💾 Save edits", key=f"save_{rid}"):
        for p, t in zip(job.paragraphs, edited["Translation"]):
            p.translated = t
        history.update_job(rid, job)
        st.success("Edits saved to history.")


# ---------------------------------------------------------------- Home
if PAGE == "Home":
    st.title("🌐 Document Translator for Indian Languages")
    st.caption("Upload or paste a document, translate it, review side by side, and export. "
               "Everything is stored locally; a translation memory makes repeated text instant.")
    a, b, c, d = st.columns(4)
    a.metric("Jobs", len(records))
    b.metric("Words translated", sum(r.get("words", 0) for r in records))
    c.metric("Memory entries", len(memory))
    d.metric("Glossary terms", len(glossary.terms))
    st.write("**Supported languages:** " + " · ".join(label(c) for c in LANGUAGES))
    engine_banner()
    if not records and st.button("Load demo data"):
        seed_data.seed()
        st.rerun()
    if records:
        st.subheader("Recent jobs")
        rows = [{"When": r["created_at"][:16].replace("T", " "), "File": r["filename"], "Pair": f"{r['src']} → {r['tgt']}",
                 "Words": r["words"], "Quality %": r["quality"], "Failed": r["failures"]}
                for r in sorted(records, key=lambda r: r["created_at"], reverse=True)[:6]]
        st.dataframe(pd.DataFrame(rows), hide_index=True)

# ---------------------------------------------------------------- Translate
elif PAGE == "Translate":
    st.title("Translate")
    engine_banner()
    mode = st.radio("Input", ["Upload file", "Paste text", "Sample document"], horizontal=True)
    paras, filename, errs = None, "pasted text", []
    if mode == "Upload file":
        up = st.file_uploader("Document (TXT, DOCX, PDF · max 5 MB)", type=["txt", "docx", "pdf"])
        if up:
            filename, errs = up.name, validate_upload(up.name, up.size)
            if not errs:
                try:
                    paras = read_document(up.name, up.getvalue())
                except ReaderError as e:
                    errs = [str(e)]
    elif mode == "Paste text":
        text = st.text_area("Text", height=200)
        if text:
            errs = validate_text(text)
            paras = None if errs else paragraphs_from_text(text)
    else:
        files = sorted(p.name for p in (DATA_DIR / "samples").glob("sample_*")) if (DATA_DIR / "samples").exists() else []
        if not files:
            st.info("No samples yet. Run `python seed_data.py` or use *Load demo data* on Home.")
        else:
            filename = st.selectbox("Sample", files)
            paras = read_document(filename, (DATA_DIR / "samples" / filename).read_bytes())
    for e in errs:
        st.error(e)
    if paras:
        joined = " ".join(p.text for p in paras)
        det, conf = detect_language(joined)
        st.caption(f"{len(paras)} paragraph(s), {len(joined.split())} words · detected: **{LANGUAGES[det]}** ({conf:.0%})")
        with st.expander("Preview extracted text"):
            st.text("\n\n".join(p.text for p in paras)[:3000])
        c1, c2 = st.columns(2)
        src = c1.selectbox("Source language", ["auto"] + list(LANGUAGES),
                           format_func=lambda c: "Auto-detect" if c == "auto" else label(c))
        tgts = c2.multiselect("Target language(s)", list(LANGUAGES), default=["hi" if det != "hi" else "en"], format_func=label)
        if st.button("Translate", type="primary"):
            ss.results = []
            if not tgts:
                st.error("Choose at least one target language.")
            bar = st.progress(0.0)
            for k, t in enumerate(tgts):
                try:
                    job = translate_document(paras, src, t, engine, memory, glossary,
                                             progress=lambda i, n, k=k: bar.progress((k + i / n) / len(tgts)))
                except ValueError as e:
                    st.error(f"{label(t)}: {e}")
                    continue
                ss.results.append((history.add_job(job, filename), job, filename))
            bar.empty()
        if ss.results:
            tabs = st.tabs([label(j.tgt) for _, j, _ in ss.results])
            for tab, (rid, job, fn) in zip(tabs, ss.results):
                with tab:
                    render_job(job, rid, fn)

# ---------------------------------------------------------------- Glossary
elif PAGE == "Glossary":
    st.title("Glossary")
    st.caption("Protected terms are hidden from the engine and restored afterwards: kept as-is, or replaced per language.")
    if glossary.terms:
        st.dataframe(pd.DataFrame([{"Term": t["term"], "Mode": t["mode"],
                                    "Replacements": ", ".join(f"{k}: {v}" for k, v in t["replacements"].items())}
                                   for t in glossary.terms]), hide_index=True)
    with st.form("add_term", clear_on_submit=True):
        term = st.text_input("Term (e.g. Aadhaar, a brand or a person's name)")
        mode = st.radio("Mode", ["keep", "replace"], horizontal=True, help="keep = leave unchanged; replace = use the text below")
        rl = st.selectbox("Replacement language", [c for c in LANGUAGES if c != "en"], format_func=label)
        rv = st.text_input("Replacement text (replace mode only)")
        if st.form_submit_button("Add term"):
            if not term.strip():
                st.error("Enter a term.")
            elif mode == "replace" and not rv.strip():
                st.error("Replace mode needs replacement text.")
            else:
                glossary.add(term, mode, {rl: rv.strip()} if mode == "replace" else {})
                st.rerun()
    if glossary.terms:
        rm = st.selectbox("Remove term", [t["term"] for t in glossary.terms])
        if st.button("Remove"):
            glossary.remove(rm)
            st.rerun()

# ---------------------------------------------------------------- History
elif PAGE == "History & Search":
    st.title("History & Search")
    if not records:
        st.info("No jobs yet.")
    else:
        f1, f2, f3 = st.columns(3)
        kw = f1.text_input("Keyword (file name or text)")
        fs = f2.multiselect("Source", list(LANGUAGES), format_func=label)
        ft = f3.multiselect("Target", list(LANGUAGES), format_func=label)
        dmin = min(date.fromisoformat(r["created_at"][:10]) for r in records)
        rng = st.date_input("Created between", value=(dmin, date.today()), min_value=dmin, max_value=date.today())
        d1, d2 = (rng if isinstance(rng, (tuple, list)) and len(rng) == 2 else (None, None))
        found = history.search_history(records, kw, fs, ft, d1, d2)
        st.caption(f"{len(found)} of {len(records)} jobs match.")
        if found:
            size = st.selectbox("Rows per page", [10, 20, 50])
            pages = max(1, -(-len(found) // size))
            pg = st.number_input("Page", 1, pages, 1)
            view = found[(pg - 1) * size: pg * size]
            st.dataframe(pd.DataFrame([{"ID": r["id"], "When": r["created_at"][:16].replace("T", " "), "File": r["filename"],
                                        "Pair": f"{r['src']} → {r['tgt']}", "Engine": r["engine"], "Words": r["words"],
                                        "Quality %": r["quality"], "Failed": r["failures"]} for r in view]), hide_index=True)
            by_id = {r["id"]: r for r in found}
            sel = st.selectbox("Open job", list(by_id), format_func=lambda i: f"{i} · {by_id[i]['filename']} ({by_id[i]['src']}→{by_id[i]['tgt']})")
            st.divider()
            render_job(history.record_to_job(by_id[sel]), sel, by_id[sel]["filename"])
            if st.checkbox("Confirm delete") and st.button("Delete job"):
                history.delete_job(sel)
                st.rerun()

# ---------------------------------------------------------------- Dashboard
elif PAGE == "Dashboard":
    st.title("Dashboard")
    if not records:
        st.info("No data yet. Load demo data from Home.")
    else:
        hits, segs = sum(r["memory_hits"] for r in records), sum(r["segments"] for r in records)
        m = st.columns(5)
        m[0].metric("Jobs", len(records))
        m[1].metric("Words", sum(r["words"] for r in records))
        m[2].metric("Avg quality", f"{sum(r['quality'] for r in records) / len(records):.1f}%")
        m[3].metric("Memory hit rate", f"{100 * hits / segs:.0f}%" if segs else "–")
        m[4].metric("Jobs with failures", sum(r["failures"] > 0 for r in records))
        r1, r2 = st.columns(2)
        r1.pyplot(charts.jobs_per_day(records))
        r2.pyplot(charts.pair_usage(records))
        r3, r4 = st.columns(2)
        r3.pyplot(charts.words_by_target(records))
        r4.pyplot(charts.quality_trend(records))

# ---------------------------------------------------------------- Settings
else:
    st.title("Settings")
    st.selectbox("Translation engine", list(ENGINE_LABELS), key="engine_key", format_func=ENGINE_LABELS.get)
    st.text_input("Anthropic API key (Claude engine only)", type="password", key="api_key")
    st.toggle("Offline-only mode (always use the mock engine)", key="offline_only")
    st.divider()
    st.write(f"Translation memory: **{len(memory)}** segment(s).")
    if st.button("Clear translation memory"):
        memory.clear()
        st.rerun()
    if st.button("Reload demo data (replaces history)"):
        seed_data.seed()
        st.rerun()
