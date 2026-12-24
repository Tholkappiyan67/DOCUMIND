from app.ingestion.chunker import Chunk
from app.retrieval.vector_store import VectorStore


def fake_embed(texts):               # tiny stand-in for the real model
    return [[t.lower().count("traffic") + 0.01,
             t.lower().count("college") + 0.01] for t in texts]


CHUNKS = [Chunk("College details", "a.txt", "paragraph 1", 0),
          Chunk("Traffic signals", "a.txt", "paragraph 2", 1)]


def test_search_returns_closest_chunk(tmp_path):
    store = VectorStore(str(tmp_path), fake_embed)
    store.add("doc1", CHUNKS)
    assert store.search("traffic", "doc1")[0]["location"] == "paragraph 2"


def test_add_twice_and_delete(tmp_path):
    store = VectorStore(str(tmp_path), fake_embed)
    store.add("doc1", CHUNKS)
    store.add("doc1", CHUNKS)
    assert store.collection.count() == 2
    store.delete("doc1")
    assert store.collection.count() == 0
