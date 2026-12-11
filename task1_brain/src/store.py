import hashlib
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    clean_text TEXT NOT NULL,
    category TEXT,
    folder TEXT,
    last_modified TEXT,
    content_hash TEXT NOT NULL,
    tombstone INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS crawl_checkpoint (
    url TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS freshness_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    added INTEGER NOT NULL DEFAULT 0,
    updated INTEGER NOT NULL DEFAULT 0,
    removed INTEGER NOT NULL DEFAULT 0,
    failed INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    embedding TEXT NOT NULL,
    FOREIGN KEY(article_id) REFERENCES articles(id)
);
CREATE INDEX IF NOT EXISTS idx_chunks_article ON chunks(article_id);
CREATE TABLE IF NOT EXISTS images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id INTEGER NOT NULL,
    source_url TEXT NOT NULL,
    image_hash TEXT NOT NULL,
    position INTEGER NOT NULL,
    description TEXT,
    UNIQUE(article_id, source_url),
    FOREIGN KEY(article_id) REFERENCES articles(id)
);
CREATE INDEX IF NOT EXISTS idx_images_hash ON images(image_hash);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(text, content='chunks', content_rowid='id');
CREATE TABLE IF NOT EXISTS expert_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    answer TEXT,
    author TEXT,
    answered_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS expert_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    author TEXT NOT NULL,
    answered_at TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    rating INTEGER NOT NULL,
    comment TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


class ArticleStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db_path) as connection:
            connection.executescript(SCHEMA)

    def connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def upsert_article(
        self,
        *,
        url: str,
        title: str,
        clean_text: str,
        category: str | None,
        folder: str | None,
        last_modified: str | None,
    ) -> str:
        content_hash = hashlib.sha256(clean_text.encode("utf-8")).hexdigest()
        with self.connection() as connection:
            row = connection.execute(
                "SELECT content_hash, tombstone FROM articles WHERE url = ?", (url,)
            ).fetchone()
            if row and row["content_hash"] == content_hash and not row["tombstone"]:
                return "unchanged"
            change_type = "updated" if row else "added"
            connection.execute(
                """
                INSERT INTO articles
                    (url, title, clean_text, category, folder, last_modified, content_hash, tombstone)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0)
                ON CONFLICT(url) DO UPDATE SET
                    title=excluded.title,
                    clean_text=excluded.clean_text,
                    category=excluded.category,
                    folder=excluded.folder,
                    last_modified=excluded.last_modified,
                    content_hash=excluded.content_hash,
                    tombstone=0,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (url, title, clean_text, category, folder, last_modified, content_hash),
            )
        return change_type

    def set_checkpoint(self, url: str, status: str, attempts: int = 0, error: str | None = None) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                INSERT INTO crawl_checkpoint (url, status, attempts, last_error)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    status=excluded.status,
                    attempts=excluded.attempts,
                    last_error=excluded.last_error,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (url, status, attempts, error),
            )

    def checkpoint_status(self, url: str) -> str | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT status FROM crawl_checkpoint WHERE url = ?", (url,)
            ).fetchone()
        return None if row is None else str(row["status"])

    def get_article_id(self, url: str) -> int:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT id FROM articles WHERE url = ?", (url,)
            ).fetchone()
        if row is None:
            raise KeyError(url)
        return int(row["id"])

    def replace_chunks(self, article_id: int, chunks: list[tuple[str, list[float]]]) -> None:
        with self.connection() as connection:
            connection.execute("DELETE FROM chunks WHERE article_id = ?", (article_id,))
            for index, (text, embedding) in enumerate(chunks):
                import json

                cursor = connection.execute(
                    "INSERT INTO chunks (article_id, chunk_index, text, embedding) VALUES (?, ?, ?, ?)",
                    (article_id, index, text, json.dumps(embedding)),
                )
                connection.execute(
                    "INSERT INTO chunks_fts(rowid, text) VALUES (?, ?)",
                    (cursor.lastrowid, text),
                )

    def cache_image_description(
        self,
        *,
        article_id: int,
        source_url: str,
        image_hash: str,
        position: int,
        description: str,
    ) -> bool:
        """Return True when this is a new description, False for a cache hit."""
        with self.connection() as connection:
            existing = connection.execute(
                "SELECT id, description FROM images WHERE image_hash = ? LIMIT 1",
                (image_hash,),
            ).fetchone()
            if existing and existing["description"]:
                description = str(existing["description"])
                cached = True
            else:
                cached = False
            connection.execute(
                """
                INSERT INTO images
                    (article_id, source_url, image_hash, position, description)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(article_id, source_url) DO UPDATE SET
                    image_hash=excluded.image_hash,
                    position=excluded.position,
                    description=excluded.description
                """,
                (article_id, source_url, image_hash, position, description),
            )
        return not cached

    def create_expert_task(self, question: str) -> dict[str, object]:
        with self.connection() as connection:
            cursor = connection.execute(
                "INSERT INTO expert_tasks (question) VALUES (?)", (question,)
            )
            if cursor.lastrowid is None:
                raise RuntimeError("SQLite did not return an expert task id")
            task_id = int(cursor.lastrowid)
        return {"id": task_id, "question": question, "status": "open"}

    def list_expert_tasks(self) -> list[dict[str, object]]:
        with self.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM expert_tasks ORDER BY created_at DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def answer_expert_task(self, task_id: int, answer: str, author: str) -> dict[str, object]:
        with self.connection() as connection:
            task = connection.execute(
                "SELECT question FROM expert_tasks WHERE id = ?", (task_id,)
            ).fetchone()
            if task is None:
                raise KeyError(task_id)
            connection.execute(
                """
                UPDATE expert_tasks
                SET status='answered', answer=?, author=?, answered_at=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (answer, author, task_id),
            )
            connection.execute(
                "INSERT INTO expert_notes (question, answer, author, answered_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
                (str(task["question"]), answer, author),
            )
            row = connection.execute("SELECT * FROM expert_tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row)

    def search_expert_notes(self, query: str) -> list[dict[str, object]]:
        stopwords = {"a", "an", "and", "for", "how", "is", "of", "the", "to", "what", "where", "why"}
        query_terms = {
            term.strip("?!.,")
            for term in query.lower().split()
            if term.strip("?!.,") not in stopwords and len(term.strip("?!.,")) > 2
        }
        with self.connection() as connection:
            rows = connection.execute("SELECT * FROM expert_notes").fetchall()
        results: list[dict[str, object]] = []
        for row in rows:
            note_terms = {
                term.strip("?!.,")
                for term in str(row["question"]).lower().split()
                if term.strip("?!.,") not in stopwords and len(term.strip("?!.,")) > 2
            }
            union = query_terms | note_terms
            score = len(query_terms & note_terms) / max(len(union), 1)
            if score >= 0.6:
                results.append({"type": "expert_note", "score": round(score, 4), **dict(row)})
        results.sort(key=lambda item: float(str(item["score"])), reverse=True)
        return results

    def add_feedback(self, question: str, rating: int, comment: str | None) -> dict[str, object]:
        with self.connection() as connection:
            cursor = connection.execute(
                "INSERT INTO feedback (question, rating, comment) VALUES (?, ?, ?)",
                (question, rating, comment),
            )
            if cursor.lastrowid is None:
                raise RuntimeError("SQLite did not return a feedback id")
            row = connection.execute("SELECT * FROM feedback WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)

    def start_freshness_run(self) -> int:
        with self.connection() as connection:
            cursor = connection.execute(
                "INSERT INTO freshness_runs (started_at, status) VALUES (CURRENT_TIMESTAMP, 'running')"
            )
            if cursor.lastrowid is None:
                raise RuntimeError("SQLite did not return a freshness run id")
            return int(cursor.lastrowid)

    def finish_freshness_run(self, run_id: int, *, added: int, updated: int, removed: int, failed: int, status: str) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                UPDATE freshness_runs SET finished_at=CURRENT_TIMESTAMP,
                added=?, updated=?, removed=?, failed=?, status=? WHERE id=?
                """,
                (added, updated, removed, failed, status, run_id),
            )

    def freshness(self) -> list[dict[str, object]]:
        with self.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM freshness_runs ORDER BY id DESC LIMIT 100"
            ).fetchall()
        return [dict(row) for row in rows]

    def get_article(self, article_id: int) -> dict[str, object] | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT * FROM articles WHERE id = ? AND tombstone = 0", (article_id,)
            ).fetchone()
        return dict(row) if row else None

    def tombstone_missing(self, active_urls: set[str]) -> int:
        with self.connection() as connection:
            rows = connection.execute("SELECT url FROM articles WHERE tombstone = 0").fetchall()
            removed = [row["url"] for row in rows if row["url"] not in active_urls]
            connection.executemany(
                "UPDATE articles SET tombstone = 1, updated_at = CURRENT_TIMESTAMP WHERE url = ?",
                [(url,) for url in removed],
            )
        return len(removed)
