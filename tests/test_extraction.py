import io

import pymupdf
import pytest
from docx import Document

from app.ingestion.loader import load_document
from app.ingestion.models import DocumentError


def test_txt_splits_paragraphs():
    doc = load_document("a.txt", b"First.\n\nSecond.")
    assert [s.location for s in doc.sections] == ["paragraph 1", "paragraph 2"]


def test_pdf_keeps_page_number():
    pdf = pymupdf.open()                         # new blank PDF in memory
    pdf.new_page()                               # page 1 stays blank
    pdf.new_page().insert_text((72, 72), "Hello")
    doc = load_document("a.pdf", pdf.tobytes())
    assert doc.sections[0].page == 2


def test_docx_uses_heading_in_location():
    word = Document()
    word.add_heading("Results", level=1)
    word.add_paragraph("Traffic fell.")
    buffer = io.BytesIO()
    word.save(buffer)
    doc = load_document("a.docx", buffer.getvalue())
    assert doc.sections[1].location == "section 'Results', paragraph 2"


@pytest.mark.parametrize("name, data", [     # one test, five inputs
    ("a.exe", b"x"),                # wrong type
    ("a.txt", b""),                 # empty
    ("a.txt", b"   \n  "),          # only whitespace
    ("a.pdf", b"not a pdf"),        # fake PDF
    ("a.docx", b"broken"),          # corrupted Word file
])
def test_bad_files_are_rejected(name, data):
    with pytest.raises(DocumentError):       # passes only if this error is raised
        load_document(name, data)


def test_path_is_stripped_from_filename():
    assert load_document("..\\..\\evil.txt", b"hi").filename == "evil.txt"


def test_md_is_supported():
    doc = load_document("a.md", b"# Title\n\nBody text.")
    assert doc.file_type == "md"
    assert [s.text for s in doc.sections] == ["# Title", "Body text."]