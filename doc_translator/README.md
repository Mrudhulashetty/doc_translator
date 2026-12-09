# Document Translator for Indian Languages

Streamlit app: upload/paste a document, auto-detect the language, translate to one or more Indian languages,
review side by side, edit, and export (TXT, DOCX, print-ready HTML).

## Run
```bash
python -m venv .venv && .venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python seed_data.py            # sample documents + ~25 demo history jobs
streamlit run app.py
python -m pytest tests         # optional
```

## Engines (Settings page)
- **Mock demo (default, offline):** small word/phrase dictionary (22 entries) for Hindi, Telugu, Tamil, Kannada,
  Malayalam, Bengali, Marathi, Gujarati and Punjabi. Not a real translator: no grammar, unknown words pass through.
  Odia, Urdu and Assamese deliberately fail so you can demo error handling and *Retry*.
- **Google (deep-translator):** `pip install deep-translator`, needs internet, no key.
- **Claude API:** `pip install anthropic`, paste a key in Settings.

## Features
Auto language detection (Unicode script + Marathi/Assamese heuristics) · TXT/DOCX/PDF input (PDF needs pypdf, no OCR)
· sentence-aware chunking · translation memory · glossary (keep / replace terms) · quality flags · editable side-by-side
review · history with search · dashboard charts · corrupted-file recovery.

## PDF output
Open the exported HTML file in a browser, press Ctrl+P and choose "Save as PDF". This gives correct Indic shaping
(libraries like reportlab do not shape Indic conjuncts correctly).

## Demo script
1. Home → stats. 2. Translate → Sample document → English notice → Hindi + Tamil → show side-by-side, flags, downloads.
3. Translate the same file again → 100% memory hits. 4. Glossary → add a term. 5. Translate to Odia → failure → Retry
(after switching engine). 6. History search (try a Hindi word) → Dashboard.
