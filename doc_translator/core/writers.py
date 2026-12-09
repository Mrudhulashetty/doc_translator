"""Export: TXT, DOCX (stdlib, Indic-ready fonts) and print-ready HTML (use the browser's Save as PDF)."""
import io
import zipfile
from datetime import datetime
from xml.sax.saxutils import escape

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
STYLES = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>'
          '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Nirmala UI" w:eastAsia="Calibri"/><w:sz w:val="24"/>'
          '<w:szCs w:val="24"/></w:rPr></w:rPrDefault></w:docDefaults>'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
          '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>'
          '<w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr><w:rPr><w:b/><w:bCs/><w:sz w:val="32"/>'
          '<w:szCs w:val="32"/></w:rPr></w:style></w:styles>')
CONTENT_TYPES = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                 '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                 '<Default Extension="xml" ContentType="application/xml"/>'
                 '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                 '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
ROOT_RELS = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
DOC_RELS = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')


def to_txt(paragraphs) -> str:
    return "\n\n".join(p.text for p in paragraphs)


def to_docx(paragraphs) -> bytes:
    body = []
    for p in paragraphs:
        ppr = '<w:pPr><w:pStyle w:val="Heading1"/></w:pPr>' if p.style == "heading" else ""
        body.append(f'<w:p>{ppr}<w:r><w:t xml:space="preserve">{escape(p.text)}</w:t></w:r></w:p>')
    doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{"".join(body)}</w:body></w:document>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", STYLES)
        z.writestr("word/_rels/document.xml.rels", DOC_RELS)
    return buf.getvalue()


def to_html(paragraphs, title="Translated document", lang="hi") -> str:
    items = "\n".join(f"<{'h2' if p.style == 'heading' else 'p'}>{escape(p.text)}</{'h2' if p.style == 'heading' else 'p'}>"
                      for p in paragraphs)
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{escape(title)}</title>
<style>body{{font-family:'Noto Sans','Nirmala UI','Mangal','Latha','Gautami',sans-serif;max-width:760px;margin:2rem auto;
line-height:1.8;padding:0 1rem}}h2{{margin-top:1.6rem}}footer{{color:#777;font-size:.8rem;margin-top:2rem}}
@media print{{footer{{display:none}}}}</style></head><body>{items}
<footer>Generated {datetime.now():%Y-%m-%d %H:%M}. Print this page (Ctrl+P) and choose "Save as PDF".</footer></body></html>"""
