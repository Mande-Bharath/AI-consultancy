from src.parser import parse_article
from src.store import ArticleStore


def test_store_tracks_added_updated_unchanged(tmp_path):
    store = ArticleStore(str(tmp_path / "brain.sqlite"))
    args = {
        "url": "https://example.com/article",
        "title": "Test article",
        "clean_text": "Setting: enabled",
        "category": "Settings",
        "folder": "Basics",
        "last_modified": "2025-01-01T00:00:00Z",
    }

    assert store.upsert_article(**args) == "added"
    assert store.upsert_article(**args) == "unchanged"

    args["clean_text"] = "Setting: disabled"
    assert store.upsert_article(**args) == "updated"


def test_tombstones_removed_articles(tmp_path):
    store = ArticleStore(str(tmp_path / "brain.sqlite"))
    store.upsert_article(
        url="https://example.com/keep",
        title="Keep",
        clean_text="Keep this",
        category=None,
        folder=None,
        last_modified=None,
    )
    store.upsert_article(
        url="https://example.com/remove",
        title="Remove",
        clean_text="Remove this",
        category=None,
        folder=None,
        last_modified=None,
    )

    assert store.tombstone_missing({"https://example.com/keep"}) == 1
    removed = store.connection().execute(
        "SELECT tombstone FROM articles WHERE url = ?",
        ("https://example.com/remove",),
    ).fetchone()
    assert removed is not None and removed["tombstone"] == 1


def test_parser_clean_text_and_breadcrumbs():
    html = """
    <html>
      <head><title>Page title</title><meta property='article:modified_time' content='2025-01-02T10:30:00Z'></head>
      <body>
        <nav aria-label='Breadcrumb'><a>Docs</a><a>Settings</a><a>Basics</a></nav>
        <main><h1>Enable widgets</h1><p>Choose <b>Enabled</b> from the menu.</p></main>
        <script>alert('noise')</script>
      </body>
    </html>
    """

    title, category, folder, text, modified = parse_article(html, "https://example.com/widget")

    assert title == "Enable widgets"
    assert category == "Settings"
    assert folder == "Basics"
    assert "Choose Enabled" in text
    assert "alert" not in text
    assert modified == "2025-01-02T10:30:00Z"
