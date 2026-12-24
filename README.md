# DocuMind AI

Ask questions about PDF, DOCX, TXT and MD files with a local LLM. No paid API.

## Features
- Upload, duplicate detection and deletion
- Hybrid retrieval (embeddings + keyword matching)
- Answers with the source passages and page or paragraph locations
- Summaries, key points, keywords, comparison and suggested questions
- FastAPI backend, Streamlit chat UI, SQLite history

## Architecture
```mermaid
flowchart LR
  UI[Streamlit] --> API[FastAPI]
  API --> X[Extract and chunk]
  X --> V[(ChromaDB)]
  API --> V
  API --> DB[(SQLite)]
  API --> LLM[Ollama]
```

## Run locally (Windows PowerShell, Python 3.11)
```powershell
ollama pull llama3.2:1b
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app
```
In a second window: `streamlit run frontend\app.py`

API documentation: http://127.0.0.1:8000/docs

## Tests and evaluation
`python -m pytest -q` runs the tests (no model needed).

`python -m evaluation.run <file>` measures retrieval and answers. Its questions are written for one sample paper.

## Known limitations
- Chat answers one document at a time, with no conversation memory
- No OCR for scanned pages, and no user accounts
- Summaries may sample only part of a long document
- Small local models can answer wrongly or refuse when the answer exists
- Sources are the passages given to the model, not proof of each sentence

## Future work
Conversation memory, multi-document chat, OCR, reranking, streaming.