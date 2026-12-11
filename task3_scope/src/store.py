import sqlite3
from pathlib import Path

from .models import Scope, ScopeDiff

SCHEMA = """
CREATE TABLE IF NOT EXISTS scopes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scope_key TEXT NOT NULL,
    version INTEGER NOT NULL,
    client TEXT NOT NULL,
    scope_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    approved_by TEXT,
    approved_at TEXT,
    UNIQUE(scope_key, version)
);
CREATE TABLE IF NOT EXISTS scope_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scope_key TEXT NOT NULL,
    transcript TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


class ScopeStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db_path) as connection:
            connection.executescript(SCHEMA)

    def connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def save(self, scope_key: str, scope: Scope) -> tuple[int, dict[str, object]]:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT MAX(version) AS version FROM scopes WHERE scope_key = ?", (scope_key,)
            ).fetchone()
            version = int(row["version"] or 0) + 1
            cursor = connection.execute(
                """
                INSERT INTO scopes (scope_key, version, client, scope_json, status)
                VALUES (?, ?, ?, ?, 'draft')
                """,
                (scope_key, version, scope.client, scope.model_dump_json()),
            )
            return int(cursor.lastrowid or 0), {"id": cursor.lastrowid, "scope_key": scope_key, "version": version}

    def get_latest(self, scope_key: str) -> Scope | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT scope_json FROM scopes WHERE scope_key = ? ORDER BY version DESC LIMIT 1",
                (scope_key,),
            ).fetchone()
        return Scope.model_validate_json(str(row["scope_json"])) if row else None

    def get_version(self, scope_key: str, version: int) -> Scope | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT scope_json FROM scopes WHERE scope_key = ? AND version = ?",
                (scope_key, version),
            ).fetchone()
        return Scope.model_validate_json(str(row["scope_json"])) if row else None

    def approve(self, scope_key: str, version: int, approver: str) -> dict[str, object]:
        with self.connection() as connection:
            cursor = connection.execute(
                """
                UPDATE scopes SET status='ready_for_client', approved_by=?, approved_at=CURRENT_TIMESTAMP
                WHERE scope_key=? AND version=?
                """,
                (approver, scope_key, version),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"{scope_key} v{version}")
        return {"scope_key": scope_key, "version": version, "status": "ready_for_client", "approved_by": approver}


def diff_scopes(previous: Scope, current: Scope) -> ScopeDiff:
    previous_tasks = {task.id: task.name for task in previous.tasks}
    current_tasks = {task.id: task.name for task in current.tasks}

    changed = [
        task_id for task_id in previous_tasks.keys() & current_tasks.keys()
        if previous_tasks[task_id] != current_tasks[task_id]
    ]
    added = [task_id for task_id in current_tasks.keys() - previous_tasks.keys()]
    removed = [task_id for task_id in previous_tasks.keys() - current_tasks.keys()]

    out_of_scope = sorted(
        requirement.summary
        for requirement in current.requirements
        if requirement.scope_status == "out_of_scope"
    )
    return ScopeDiff(changed=changed, added=added, removed=removed, out_of_scope=out_of_scope)
