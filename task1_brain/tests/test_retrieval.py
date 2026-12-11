from fastapi.testclient import TestClient

from src.main import app
from src.retrieval import HybridRetriever, chunk_text, embed_text


def test_chunk_and_embedding_are_deterministic():
    text = " ".join([f"word{i}" for i in range(80)])
    chunks = chunk_text(text, size=30, overlap=5)

    assert len(chunks) > 1
    assert embed_text("billing invoice") == embed_text("billing invoice")


def test_hybrid_search_and_tombstone(tmp_path):
    from src.store import ArticleStore

    local_store = ArticleStore(str(tmp_path / "retrieval.sqlite"))
    local_store.upsert_article(
        url="https://example.com/billing",
        title="Billing help",
        clean_text="Open Billing to cancel or download an invoice.",
        category="Account",
        folder="Billing",
        last_modified=None,
    )
    article_id = local_store.get_article_id("https://example.com/billing")
    local_store.replace_chunks(article_id, [("Open Billing to cancel or download an invoice.", embed_text("Open Billing to cancel or download an invoice."))])

    results = HybridRetriever(local_store).search("billing invoice", limit=5)

    assert results
    assert results[0]["title"] == "Billing help"
    assert results[0]["keyword_score"] > 0


def test_removed_article_not_in_search(tmp_path):
    from src.store import ArticleStore

    local_store = ArticleStore(str(tmp_path / "removed.sqlite"))
    local_store.upsert_article(
        url="https://example.com/remove",
        title="Removed help",
        clean_text="A removed secret setting.",
        category=None,
        folder=None,
        last_modified=None,
    )
    article_id = local_store.get_article_id("https://example.com/remove")
    local_store.replace_chunks(article_id, [("A removed secret setting.", embed_text("A removed secret setting."))])
    local_store.tombstone_missing(set())

    assert HybridRetriever(local_store).search("secret setting") == []


def test_ask_unknown_for_no_match():
    client = TestClient(app)
    response = client.post("/ask", json={"query": "unrelated quantum pineapple 83291", "limit": 5})

    assert response.status_code == 200
    assert response.json()["answer"] == "I don't know."


def test_health_and_chat_ui():
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert "Knowledge Brain" in client.get("/chat").text
