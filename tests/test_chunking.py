import pytest

from app.ingestion.chunker import chunk_document
from app.ingestion.loader import load_document


def test_neighbouring_chunks_overlap():
    doc = load_document("a.txt", b"one two three four five six seven")
    chunks = chunk_document(doc, size=4, overlap=1)
    assert [c.text for c in chunks] == ["one two three four",
                                        "four five six seven"]


def test_location_covers_joined_paragraphs():
    doc = load_document("a.txt", b"First part.\n\nSecond part.")
    chunks = chunk_document(doc, size=10, overlap=2)
    assert chunks[0].location == "paragraph 1 to paragraph 2"


def test_bad_overlap_is_rejected():
    doc = load_document("a.txt", b"hello")
    with pytest.raises(ValueError):
        chunk_document(doc, size=5, overlap=5)