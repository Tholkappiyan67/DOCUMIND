import sys
from pathlib import Path

from app.ingestion.chunker import chunk_document
from app.ingestion.loader import load_document
from app.retrieval.vector_store import VectorStore

if len(sys.argv) != 3:
    sys.exit('Usage: python -m scripts.search <file> "your question"')

path = Path(sys.argv[1])
document = load_document(path.name, path.read_bytes())

store = VectorStore()
store.add(document.sha256, chunk_document(document))

for hit in store.search(sys.argv[2], document.sha256):
    print(f"\n{hit['source']}, {hit['location']} (score {hit['score']:.2f})")
    print(hit["text"][:300])