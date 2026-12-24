import sys
from pathlib import Path

from app.ingestion.chunker import chunk_document
from app.ingestion.loader import load_document
from app.llm import LLMError
from app.rag import answer
from app.retrieval.vector_store import VectorStore

if len(sys.argv) != 3:
    sys.exit('Usage: python -m scripts.ask <file> "your question"')

path = Path(sys.argv[1])
document = load_document(path.name, path.read_bytes())
store = VectorStore()
store.add(document.sha256, chunk_document(document))

try:
    result = answer(sys.argv[2], document.sha256, store)
except LLMError as error:
    sys.exit(str(error))

print(f"\nAnswer: {result['answer']}")
if result["sources"]:
    print("\nPassages given to the model:")
    for hit in result["sources"]:
        print(f"- {hit['source']}, {hit['location']}: {hit['text'][:100]}...")