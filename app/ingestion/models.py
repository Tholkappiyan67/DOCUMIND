from dataclasses import dataclass   # writes __init__ and friends for us


class DocumentError(Exception):
    """A problem with the user's file. The message is safe to show them."""


@dataclass(frozen=True)             # frozen: cannot be changed after creation
class Section:
    text: str                       # the extracted text
    location: str                   # used in citations: "page 5", "paragraph 2"
    page: int | None = None         # only PDFs have reliable page numbers


@dataclass(frozen=True)
class ExtractedDocument:
    filename: str
    file_type: str                  # "pdf", "docx" or "txt"
    sha256: str                     # fingerprint of the bytes, for duplicates
    size_bytes: int
    sections: list[Section]