import pytest
from fastapi.testclient import TestClient

from app.database import Database
from app.main import app, get_db, get_llm, get_store


class FakeStore:
    def add(self, document_id, chunks):
        self.chunks = chunks

    def delete(self, document_id):
        self.chunks = []

    def search(self, question, document_id, top_k):
        return [{"text": c.text, "location": c.location} for c in self.chunks]


@pytest.fixture                       # setup shared by the tests
def client(tmp_path):
    db, store = Database(str(tmp_path / "test.db")), FakeStore()
    app.dependency_overrides = {get_db: lambda: db,
                                get_store: lambda: store,
                                get_llm: lambda: lambda s, u: "An answer."}
    yield TestClient(app)
    app.dependency_overrides = {}


def upload(client):
    return client.post("/documents/upload",
                       files={"file": ("a.txt", b"Traffic data.")})


def test_upload_chat_history_delete(client):
    doc_id = upload(client).json()["id"]
    reply = client.post("/chat", json={"document_ids": [doc_id], "question": "Hi?"})
    assert reply.json()["answer"] == "An answer."
    assert len(client.get("/chat/history").json()) == 1
    assert client.delete(f"/documents/{doc_id}").status_code == 204
    assert client.get("/documents").json() == []


def test_errors(client):
    assert upload(client).status_code == 201
    assert upload(client).status_code == 409                 # duplicate
    bad = client.post("/documents/upload", files={"file": ("a.exe", b"x")})
    assert bad.status_code == 400
    assert client.get("/documents/unknown").status_code == 404
