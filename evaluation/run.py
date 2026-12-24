import csv
import json
import sys
import time
from pathlib import Path

from app.ingestion.chunker import chunk_document
from app.ingestion.loader import load_document
from app.llm import generate
from app.rag import answer
from app.retrieval.vector_store import VectorStore


def retrieval_scores(store, doc_id, items, k):
    recalls, precisions = [], []
    for item in items:
        hits = store.search(item["question"], doc_id, top_k=k)
        found = [item["evidence"].lower() in h["text"].lower() for h in hits]
        recalls.append(any(found))                  # was the evidence found?
        precisions.append(sum(found) / len(found))  # how many hits had it?
    return sum(recalls) / len(items), sum(precisions) / len(items)


def main(path, store=None, llm=generate):
    document = load_document(path.name, path.read_bytes())
    items = json.loads(Path("evaluation/questions.json").read_text("utf-8"))
    answerable = [i for i in items if i["evidence"]]
    store = store or VectorStore("data/eval_chroma")   # separate from the app

    print("size overlap  k  recall  precision")
    for size, overlap in [(100, 20), (150, 30), (220, 40)]:
        doc_id = f"{document.sha256}-{size}"
        store.add(doc_id, chunk_document(document, size, overlap))
        for k in (3, 6):
            recall, precision = retrieval_scores(store, doc_id, answerable, k)
            print(f"{size:4} {overlap:7} {k:2}  {recall:6.2f}  {precision:9.2f}")

    rows = []
    for item in items:                               # full answers, 150/30
        start = time.perf_counter()
        reply = answer(item["question"], f"{document.sha256}-150", store, llm)
        seconds = time.perf_counter() - start
        text = reply["answer"].lower()
        if item["expected"]:
            correct = any(word in text for word in item["expected"])
        else:                                        # should refuse
            correct = "sufficient information" in text
        rows.append([item["question"], reply["answer"], int(correct),
                     round(seconds, 1), ""])
        print(f"{'PASS' if correct else 'FAIL'} {seconds:6.1f}s {item['question']}")

    print(f"\nCorrect: {sum(r[2] for r in rows)}/{len(rows)}")
    print(f"Average seconds: {sum(r[3] for r in rows) / len(rows):.1f}")
    with open("evaluation/answers.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["question", "answer", "correct", "seconds",
                         "faithful (fill in: 1 or 0)"])
        writer.writerows(rows)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
