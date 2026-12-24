from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, UploadFile

from app.config import LLM_MODEL, MAX_FILE_SIZE_BYTES
from app.database import Database
from app.ingestion.chunker import chunk_document
from app.ingestion.loader import load_document
from app.ingestion.models import DocumentError
from app.llm import LLMError, generate
from app.rag import answer
from app.retrieval.vector_store import VectorStore
from app.schemas import (ChatRequest, ChatResponse, CompareRequest,
                         SummarizeRequest)
from app.summarizer import compare, suggest_questions, summarize

app = FastAPI(title="DocuMind AI")


# Dependencies: created once on first use. Tests replace them with fakes.
@lru_cache
def get_db():
    return Database()


@lru_cache
def get_store():
    return VectorStore()


def get_llm():
    return generate


def find_document(document_id: str, db) -> dict:
    document = db.get_document(document_id)
    if not document:
        raise HTTPException(404, "Document not found.")
    return document


@app.get("/health")
def health():
    return {"status": "ok", "model": LLM_MODEL}


@app.post("/documents/upload", status_code=201)
def upload(file: UploadFile, db=Depends(get_db), store=Depends(get_store)):
    data = file.file.read(MAX_FILE_SIZE_BYTES + 1)   # never read a huge file
    try:
        document = load_document(file.filename, data)
    except DocumentError as error:
        raise HTTPException(400, str(error))
    if db.get_document(document.sha256):
        raise HTTPException(409, "This document was already uploaded.")
    chunks = chunk_document(document)
    store.add(document.sha256, chunks)               # vectors first
    db.add_document(document.sha256, document.filename, len(chunks))
    return db.get_document(document.sha256)


@app.get("/documents")
def list_documents(db=Depends(get_db)):
    return db.run("SELECT * FROM documents ORDER BY uploaded_at")


@app.get("/documents/{document_id}")
def get_document(document_id: str, db=Depends(get_db)):
    return find_document(document_id, db)


@app.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: str, db=Depends(get_db),
                    store=Depends(get_store)):
    find_document(document_id, db)
    store.delete(document_id)                        # remove the vectors too
    db.delete_document(document_id)


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db=Depends(get_db), store=Depends(get_store),
         llm=Depends(get_llm)):
    ids = sorted(set(request.document_ids))
    for document_id in ids:
        find_document(document_id, db)
    key = ",".join(ids)                               # names this conversation
    past = [m for m in db.history() if m["document_id"] == key
            and m["sources"]][-2:]                    # memory: last 2 answers
    try:
        result = answer(request.question, ids, store, llm, past)
    except LLMError as error:
        raise HTTPException(503, str(error))
    db.add_message(key, request.question, result)
    return result


@app.get("/chat/history")
def history(db=Depends(get_db)):
    return db.history()


@app.delete("/chat/history", status_code=204)
def clear_history(conversation: str | None = None, db=Depends(get_db)):
    if conversation:
        db.run("DELETE FROM messages WHERE document_id = ?", (conversation,))
    else:
        db.run("DELETE FROM messages")


def save(db, document_id: str, title: str, work):
    try:
        result = {"answer": work(), "sources": []}
    except LLMError as error:
        raise HTTPException(503, str(error))
    db.add_message(document_id, title, result)    # shows up in chat history
    return result


@app.post("/summarize")
def summarize_document(request: SummarizeRequest, db=Depends(get_db),
                       store=Depends(get_store), llm=Depends(get_llm)):
    find_document(request.document_id, db)
    texts = store.get_all(request.document_id)
    return save(db, request.document_id, request.style,
                lambda: summarize(texts, request.style, llm))


@app.post("/compare")
def compare_documents(request: CompareRequest, db=Depends(get_db),
                      store=Depends(get_store), llm=Depends(get_llm)):
    if request.document_id == request.other_id:
        raise HTTPException(400, "Choose two different documents.")
    find_document(request.document_id, db)
    other = find_document(request.other_id, db)
    first = store.get_all(request.document_id)
    second = store.get_all(request.other_id)
    return save(db, request.document_id, f"Compare with {other['filename']}",
                lambda: compare(first, second, llm))


@app.get("/documents/{document_id}/questions")
def questions(document_id: str, db=Depends(get_db), store=Depends(get_store),
              llm=Depends(get_llm)):
    find_document(document_id, db)
    try:
        return suggest_questions(store.get_all(document_id), llm)
    except LLMError as error:
        raise HTTPException(503, str(error))
