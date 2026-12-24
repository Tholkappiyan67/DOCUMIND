from dataclasses import dataclass
from itertools import groupby              # groups neighbouring items

from app.config import CHUNK_OVERLAP, CHUNK_SIZE
from app.ingestion.models import ExtractedDocument


@dataclass(frozen=True)
class Chunk:
    text: str           # the words in this piece
    source: str         # filename, for citations
    location: str       # "page 1" or "paragraph 1 to paragraph 4"
    index: int          # position in the document: 0, 1, 2...


def chunk_document(document: ExtractedDocument,
                   size: int = CHUNK_SIZE,
                   overlap: int = CHUNK_OVERLAP) -> list[Chunk]:
    if not 0 <= overlap < size:            # otherwise we never move forward
        raise ValueError("Overlap must be 0 or more and smaller than size.")

    chunks = []
    # PDF sections are grouped by page. Word/text files have page=None,
    # so all their small paragraphs fall into one group.
    for _, sections in groupby(document.sections, key=lambda s: s.page):
        # every word, remembering where it came from
        words = [(word, s.location) for s in sections for word in s.text.split()]

        for start in range(0, len(words), size - overlap):   # slide the window
            window = words[start:start + size]
            first, last = window[0][1], window[-1][1]
            location = first if first == last else f"{first} to {last}"
            text = " ".join(word for word, _ in window)
            chunks.append(Chunk(text, document.filename, location, len(chunks)))
            if start + size >= len(words):  # reached the end of this group
                break
    return chunks