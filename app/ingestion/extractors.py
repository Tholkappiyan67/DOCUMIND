import io                                   # treat bytes like a file
import re

import pymupdf                              # PyMuPDF: reads PDFs
from docx import Document                   # python-docx: reads Word files
from docx.table import Table

from app.ingestion.cleaner import clean_text
from app.ingestion.models import DocumentError, Section


def extract_pdf(data: bytes) -> list[Section]:
    if b"%PDF" not in data[:1024]:
        raise DocumentError("This file is not a valid PDF.")
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except Exception as error:
        raise DocumentError("The PDF is corrupted.") from error
    with pdf:
        if pdf.needs_pass:
            raise DocumentError("The PDF is password protected.")
        sections = []
        for number, page in enumerate(pdf, start=1):
            text = clean_text(page.get_text("text"))
            if text:                        # skip blank pages
                sections.append(Section(text, f"page {number}", number))
        return sections


def extract_docx(data: bytes) -> list[Section]:
    try:
        document = Document(io.BytesIO(data))
    except Exception as error:
        raise DocumentError("The Word file is corrupted or not a .docx.") from error

    sections = []
    heading = ""                            # most recent heading seen
    paragraph_no = 0
    table_no = 0
    for block in document.iter_inner_content():   # paragraphs AND tables, in order
        if isinstance(block, Table):
            table_no += 1
            rows = [" | ".join(cell.text for cell in row.cells) for row in block.rows]
            text = clean_text("\n".join(rows))
            location = f"table {table_no}"
        else:
            text = clean_text(block.text)
            if not text:
                continue                    # ignore empty paragraphs
            paragraph_no += 1
            if block.style.name.startswith("Heading"):
                heading = text              # remember it for later citations
            location = f"paragraph {paragraph_no}"
        if heading:
            location = f"section '{heading}', {location}"
        if text.strip(" |\n"):              # skip completely empty tables
            sections.append(Section(text, location))
    return sections


def extract_txt(data: bytes) -> list[Section]:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):   # UTF-16 marker
        encodings = ["utf-16"]
    elif b"\x00" in data:                   # plain text has no null bytes
        raise DocumentError("This looks like a binary file, not text.")
    else:
        encodings = ["utf-8-sig", "cp1252"]  # UTF-8 first, then old Windows
    for encoding in encodings:
        try:
            text = data.decode(encoding)    # bytes -> str
            break                           # success, stop trying
        except UnicodeDecodeError:
            continue                        # try the next encoding
    else:                                   # runs only if no "break" happened
        raise DocumentError("Could not read the text encoding.")

    paragraphs = re.split(r"\n\s*\n", clean_text(text))   # split at blank lines
    return [Section(p, f"paragraph {i}")
            for i, p in enumerate(paragraphs, start=1) if p]