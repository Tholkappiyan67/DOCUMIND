import hashlib                              # SHA-256 fingerprints
from pathlib import PurePosixPath           # path handling without disk access

from app.config import MAX_FILE_SIZE_BYTES
from app.ingestion.extractors import extract_docx, extract_pdf, extract_txt
from app.ingestion.models import DocumentError, ExtractedDocument

# Dictionary dispatch: file extension -> function that handles it
EXTRACTORS = {".pdf": extract_pdf, ".docx": extract_docx,
              ".txt": extract_txt, ".md": extract_txt}

def load_document(filename: str, data: bytes) -> ExtractedDocument:
    # Keep only the last path part, so "..\..\evil.txt" becomes "evil.txt"
    safe_name = PurePosixPath(filename.replace("\\", "/")).name
    suffix = PurePosixPath(safe_name).suffix.lower()    # ".PDF" -> ".pdf"

    if suffix not in EXTRACTORS:            # cheap checks come first
        raise DocumentError("Only PDF, DOCX, TXT and MD files are supported.")
    if not data:
        raise DocumentError("The file is empty.")
    if len(data) > MAX_FILE_SIZE_BYTES:
        raise DocumentError("The file is larger than the size limit.")

    sections = EXTRACTORS[suffix](data)     # call the matching extractor
    if not sections:
        raise DocumentError("No text found. A scanned PDF needs OCR.")

    return ExtractedDocument(
        filename=safe_name,
        file_type=suffix.lstrip("."),       # ".pdf" -> "pdf"
        sha256=hashlib.sha256(data).hexdigest(),
        size_bytes=len(data),
        sections=sections,
    )