import math
import re

import chromadb
from chromadb.config import Settings

from app.config import CHROMA_DIR
from app.ingestion.chunker import Chunk
from app.retrieval.embedder import embed

# common words that say nothing about the topic
STOPWORDS = set("a an the is are was of in on to and or what which who how does "
                "this that it name mentioned file document paper".split())


def keyword_rank(question: str, texts: list[str]) -> list[int]:
    """Positions of texts that share words with the question, best first."""
    words = set(re.findall(r"\w+", question.lower())) - STOPWORDS
    docs = [set(re.findall(r"\w+", text.lower())) for text in texts]
    # rare words are worth more than words found in every chunk
    weight = {w: math.log(1 + len(docs) / (1 + sum(w in d for d in docs)))
              for w in words}
    scores = [sum(weight[w] for w in words & d) for d in docs]
    ranked = sorted(range(len(texts)), key=lambda i: -scores[i])
    return [i for i in ranked if scores[i] > 0]


class VectorStore:
    def __init__(self, path: str = CHROMA_DIR, embed_function=embed):
        self.embed = embed_function
        client = chromadb.PersistentClient(
            path=path, settings=Settings(anonymized_telemetry=False))
        self.collection = client.get_or_create_collection(
            "chunks", embedding_function=None,
            metadata={"hnsw:space": "cosine"})

    def add(self, document_id: str, chunks: list[Chunk]) -> None:
        self.delete(document_id)
        texts = [c.text for c in chunks]
        self.collection.add(
            ids=[f"{document_id}:{c.index}" for c in chunks],
            documents=texts,
            embeddings=self.embed(texts),
            metadatas=[{"document_id": document_id, "source": c.source,
                        "location": c.location} for c in chunks])

    def delete(self, document_id: str) -> None:
        self.collection.delete(where={"document_id": document_id})

    def search(self, question: str, document_id: str, top_k: int = 3):
        # 1. search by meaning
        result = self.collection.query(
            query_embeddings=self.embed([question]),
            n_results=top_k, where={"document_id": document_id})
        by_meaning = [{"text": text, **meta, "score": 1 - distance}
                      for text, meta, distance in zip(result["documents"][0],
                                                      result["metadatas"][0],
                                                      result["distances"][0])]
        # 2. search by exact words
        stored = self.collection.get(where={"document_id": document_id})
        best = keyword_rank(question, stored["documents"])[:2]
        by_words = [{"text": stored["documents"][i], **stored["metadatas"][i],
                     "score": 0.0} for i in best]     # 0.0 = keyword match
        # 3. combine, dropping repeats
        hits = {}
        for hit in by_words + by_meaning:
            hits.setdefault(hit["text"], hit)
        return list(hits.values())[:top_k]

    def get_all(self, document_id: str) -> list[str]:
        result = self.collection.get(where={"document_id": document_id})
        pairs = zip(result["ids"], result["documents"])
        ordered = sorted(pairs, key=lambda p: int(p[0].split(":")[1]))
        return [text for _, text in ordered]
