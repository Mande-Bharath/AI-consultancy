import hashlib
import json
import math
import re

from .store import ArticleStore


def chunk_text(text: str, size: int = 700, overlap: int = 100) -> list[str]:
    words = text.split()
    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap
    return chunks


def embed_text(text: str, dimensions: int = 256) -> list[float]:
    vector = [0.0] * dimensions
    for token in re.findall(r"[a-z0-9]+", text.lower()):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % dimensions
        vector[index] += 1.0
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector] if norm else vector


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


class HybridRetriever:
    def __init__(self, store: ArticleStore) -> None:
        self.store = store

    def search(self, query: str, limit: int = 5) -> list[dict[str, object]]:
        query_vector = embed_text(query)
        terms = [term.lower() for term in re.findall(r"[a-z0-9]+", query)]
        with self.store.connection() as connection:
            rows = connection.execute(
                """
                SELECT c.id, c.article_id, c.text, c.embedding,
                       a.title, a.url, a.category, a.folder
                FROM chunks c
                JOIN articles a ON a.id = c.article_id
                WHERE a.tombstone = 0
                """
            ).fetchall()

        results: list[dict[str, object]] = []
        for row in rows:
            text_lower = str(row["text"]).lower()
            keyword_hits = sum(text_lower.count(term) for term in terms)
            keyword_score = min(keyword_hits / max(len(terms), 1), 1.0)
            vector = json.loads(str(row["embedding"]))
            vector_score = max(0.0, cosine(query_vector, vector))
            score = 0.55 * keyword_score + 0.45 * vector_score
            if score > 0:
                results.append(
                    {
                        "chunk_id": int(row["id"]),
                        "article_id": int(row["article_id"]),
                        "text": str(row["text"]),
                        "title": str(row["title"]),
                        "url": str(row["url"]),
                        "category": row["category"],
                        "folder": row["folder"],
                        "score": round(score, 4),
                        "keyword_score": round(keyword_score, 4),
                        "vector_score": round(vector_score, 4),
                    }
                )

        results.sort(key=lambda item: float(str(item["score"])), reverse=True)
        return results[:limit]
