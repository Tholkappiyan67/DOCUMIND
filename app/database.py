import json
import sqlite3                      # built into Python
from contextlib import closing
from pathlib import Path

from app.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY, filename TEXT, chunk_count INTEGER,
    uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY, document_id TEXT, question TEXT,
    answer TEXT, sources TEXT);
"""


class Database:
    def __init__(self, path: str = DB_PATH):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db:
            db.executescript(SCHEMA)          # create tables if missing

    def run(self, sql: str, values: tuple = ()) -> list[dict]:
        with closing(sqlite3.connect(self.path)) as db:   # always close
            db.row_factory = sqlite3.Row      # rows behave like dictionaries
            with db:                          # commit, or undo on error
                # "?" placeholders prevent SQL injection
                return [dict(row) for row in db.execute(sql, values)]

    def get_document(self, document_id: str) -> dict | None:
        rows = self.run("SELECT * FROM documents WHERE id = ?", (document_id,))
        return rows[0] if rows else None

    def add_document(self, document_id: str, filename: str, chunk_count: int):
        self.run("INSERT INTO documents (id, filename, chunk_count) "
                 "VALUES (?, ?, ?)", (document_id, filename, chunk_count))

    def delete_document(self, document_id: str):
        self.run("DELETE FROM messages WHERE document_id LIKE ?", (f"%{document_id}%",))
        self.run("DELETE FROM documents WHERE id = ?", (document_id,))

    def add_message(self, document_id: str, question: str, result: dict):
        self.run("INSERT INTO messages (document_id, question, answer, sources) "
                 "VALUES (?, ?, ?, ?)", (document_id, question, result["answer"],
                                         json.dumps(result["sources"])))

    def history(self) -> list[dict]:
        rows = self.run("SELECT * FROM messages ORDER BY id")
        for row in rows:
            row["sources"] = json.loads(row["sources"])   # text -> list
        return rows
