# Design

## Problem and scope

Small software and service businesses repeatedly answer product questions, reply to support email, and turn discovery calls into estimates. This prototype puts those workflows behind three task-specific services. A new customer should be able to change service configuration without importing implementation code across task boundaries.

## Architecture

```mermaid
flowchart LR
    HC[Help center sitemap and pages] -->|polite crawl| T1[Task 1 Knowledge Brain]
    T2[Task 2 Inbox Agent] -->|HTTP OpenAPI endpoints| T1
    T3[Task 3 Scope Agent] -->|HTTP OpenAPI endpoints| T1
    T1 --> DB1[(SQLite articles, chunks, feedback, expert notes)]
    T2 --> DB2[(In-memory prototype state)]
    T3 --> DB3[(SQLite scopes and versions)]
    UI1[Chat and expert queue] --> T1
    UI2[Inbox UI] --> T2
    UI3[Meeting UI] --> T3
```

Task 1 owns knowledge ingestion and serves a FastAPI/OpenAPI contract. Task 2 uses a typed TypeScript HTTP client; Task 3 uses `httpx`. They do not import Task 1 source. SQLite stores Task 1 metadata and Task 3 scope versions. Task 2 outcome/lesson state is currently in memory and resets on restart.

## Features chosen and why

- **Polite crawl and checkpoints:** reduce load on the source help center and make crawl progress inspectable.
- **Chunk citations:** return a small relevant passage and its source article instead of presenting unsupported answers.
- **Human fallback:** low-confidence questions create expert tasks; expert answers are retained with author and date.
- **Schema-validated task boundaries:** Pydantic and Zod make malformed handoffs visible.
- **Conservative actions:** inbox drafts are not sent automatically by the current UI; the autopilot component has a separate sensitivity and confidence gate.
- **Versioned scope approval:** a proposal remains a draft until a named reviewer approves a specific version.

## Features dropped or simplified

- Embeddings use deterministic hashed token vectors, not a learned embedding model. This keeps local setup small but gives weaker semantic matching.
- Classification, extraction, estimating, and drafting are deterministic/local heuristics rather than live Claude calls. The model names are centrally configured, but B7's results do not measure those models.
- Task 2 uses in-memory state, a local JSON fixture, and a mock HTTP-ready design, not an IMAP connector or durable inbox database.
- Task 3 uses keyword-based extraction, a compact heuristic estimator, and simple file exports; it is not a production multi-agent runtime.
- The browser pages are intentionally minimal and lack production authentication, accessibility review, and visual design.

## Data and model choices

SQLite is used for local state. Task 1 combines keyword overlap with hashed-vector cosine scores. It is not a full-text/vector database deployment. Configured model IDs are `claude-haiku-4-5` for fast work and `claude-sonnet-4-5` for stronger reasoning. The current eval harnesses run local deterministic code under both labels; they are not model comparisons. No live token usage or provider pricing was measured.

## What breaks and next steps

- A failed or changing source site can block crawling; add alerting, an explicit crawl schedule, and richer robots/sitemap coverage.
- Image descriptions are cached, but Task 1 retrieval primarily indexes article text. Add image-description chunks and real image-only retrieval tests.
- Raise eval quality with held-out questions, injection variants, extraction accuracy, and human ratings.
- Replace heuristic behavior with versioned Claude calls and record prompt version, token usage, dollar/rupee cost, latency, and failures.
- Persist Task 2 outcomes and lessons; add actual inbox ingestion and human send/edit flows.
- Improve scope identity/diffing, exports, UI, authentication, and deployment hardening before external use.

## Security and operations

Task 1's API key is a local-development shared secret. Replace it before exposing services. Do not commit `.env`. The three containers are local demo services, not a hardened public deployment.
