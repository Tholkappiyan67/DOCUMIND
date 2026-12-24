import sys
from pathlib import Path

from app.config import CHUNK_OVERLAP, CHUNK_SIZE
from app.ingestion.chunker import chunk_document
from app.ingestion.loader import load_document

path = Path(sys.argv[1])
size = int(sys.argv[2]) if len(sys.argv) > 2 else CHUNK_SIZE
overlap = int(sys.argv[3]) if len(sys.argv) > 3 else CHUNK_OVERLAP

document = load_document(path.name, path.read_bytes())
chunks = chunk_document(document, size, overlap)

print(f"Chunks: {len(chunks)}")
for chunk in chunks:
    print(f"\n[{chunk.index}] {chunk.location}")
    print(chunk.text)