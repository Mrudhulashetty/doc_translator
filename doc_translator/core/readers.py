"""Extract paragraphs from TXT, DOCX (stdlib only) and PDF (needs pypdf)."""
import io
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from .models import Paragraph

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class ReaderError(Exception):
    pass


def paragraphs_from_text(text: str) -> list:
    return [Paragraph(l.strip()) for l in text.replace("\r\n", "\n").split("\n") if l.strip()]


def read_txt(data: bytes) -> list:
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            return paragraphs_from_text(data.decode(enc))
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ReaderError("Could not decode the text file (try saving it as UTF-8).")


def read_docx(data: bytes) -> list:
    try:
        root = ET.fromstring(zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError):
        raise ReaderError("Not a valid .docx file.")
    out = []
    for p in root.iter(W + "p"):
        text = "".join(t.text or "" for t in p.iter(W + "t")).strip()
        if not text:
            continue
        st = p.find(f"{W}pPr/{W}pStyle")
        style = (st.get(W + "val") or "").lower() if st is not None else ""
        out.append(Paragraph(text, "heading" if style.startswith(("heading", "title")) else "normal"))
    return out


def read_pdf(data: bytes) -> list:
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ReaderError("PDF support needs `pip install pypdf`.")
    try:
        text = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages)
    except Exception as e:
        raise ReaderError(f"Could not read the PDF ({type(e).__name__}).")
    if not text.strip():
        raise ReaderError("No extractable text found (scanned PDF? OCR is not supported).")
    blocks = re.split(r"\n\s*\n", text)
    return [Paragraph(" ".join(b.split())) for b in blocks if b.strip()]


def read_document(filename: str, data: bytes) -> list:
    ext = Path(filename).suffix.lower()
    paras = {".txt": read_txt, ".docx": read_docx, ".pdf": read_pdf}.get(ext, None)
    if paras is None:
        raise ReaderError(f"Unsupported file type: {ext or 'unknown'}")
    result = paras(data)
    if not result:
        raise ReaderError("The document contains no text.")
    return result
