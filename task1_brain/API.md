# Knowledge Brain API

## Authentication

Set `TASK1_API_KEY`. Send it in the `X-API-Key` header for protected endpoints. `GET /health`, `/chat`, `/expert-ui`, and `/docs` do not require it.

## Core endpoints

- `GET /health` — service status.
- `POST /search` — keyword/vector article search plus matching expert notes.
- `POST /ask` — cited answer or `I don't know` plus a human expert task.
- `GET /articles/{id}` — live, non-tombstoned article metadata.
- `POST /crawl` — run sitemap ingestion and freshness diff.
- `GET /freshness` — recent crawl-run logs.
- `GET /tasks` — human expert task queue.
- `POST /tasks/{id}/answer` — answer a task and create a marked expert memory item.
- `POST /feedback` — store a rating and comment.

## Example

```bash
curl -X POST http://localhost:8000/ask \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: replace-me-for-local-development' \
  -d '{"query":"How do I cancel billing?","limit":5}'
```

## Response rules

- Removed articles are tombstoned and excluded from search and article reads.
- Expert notes include author and answer date and override stale article text for matching questions.
- Low-confidence answers say `I don't know.` and create an expert task.
