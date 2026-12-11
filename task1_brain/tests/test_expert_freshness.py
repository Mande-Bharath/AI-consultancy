from fastapi.testclient import TestClient

from src.main import app, store
from src.store import ArticleStore


def test_expert_answer_becomes_retrievable():
    with store.connection() as connection:
        connection.execute("DELETE FROM expert_notes")
        connection.execute("DELETE FROM expert_tasks")
    client = TestClient(app)

    unknown = client.post("/ask", json={"query":"What is the zeta refund exception?","limit":5})
    assert unknown.status_code == 200
    assert unknown.json()["answer"] == "I don't know."
    task_id = unknown.json()["expert_task"]["id"]

    answered = client.post(
        f"/tasks/{task_id}/answer",
        json={"answer":"Annual plans refund within 30 days.","author":"Bharath"},
    )
    assert answered.status_code == 200

    search = client.post("/search", json={"query":"zeta refund exception","limit":5})
    assert search.status_code == 200
    assert search.json()["expert_notes"]


def test_freshness_and_feedback_endpoints():
    client = TestClient(app)

    feedback = client.post("/feedback", json={"question":"Billing","rating":-1,"comment":"Wrong cancellation steps"})
    assert feedback.status_code == 200
    assert feedback.json()["rating"] == -1

    freshness = client.get("/freshness")
    assert freshness.status_code == 200
    assert "runs" in freshness.json()


def test_expert_task_queue_and_answer_author():
    client = TestClient(app)
    task = client.get("/tasks")
    assert task.status_code == 200
    assert "tasks" in task.json()


def test_ui_routes_use_server_side_access_with_api_key(monkeypatch):
    monkeypatch.setenv("TASK1_API_KEY", "local-test-key")
    client = TestClient(app)

    protected = client.post("/ask", json={"query": "unique ui route probe 1947"})
    assert protected.status_code == 401

    ui_response = client.post("/ui/ask", json={"query": "unique ui route probe 1947"})
    assert ui_response.status_code == 200
    assert client.get("/ui/tasks").status_code == 200


def test_removed_article_stays_tombstoned(tmp_path):
    store = ArticleStore(str(tmp_path / "tombstone.sqlite"))
    store.upsert_article(
        url="https://example.com/old",
        title="Old article",
        clean_text="Outdated cancellation policy",
        category=None,
        folder=None,
        last_modified="2025-01-01",
    )

    assert store.tombstone_missing(set()) == 1
    assert store.get_article(1) is None
