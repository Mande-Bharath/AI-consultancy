# AI Log

| Phase | Useful prompt or decision | Result |
|---|---|---|
| B1 scaffold | Use the master prompt as project context and keep tasks strictly separated. | Created the initial structure and architecture stub. |
| B2 crawler | Implement async sitemap crawling with retries, a checkpoint table, clean article parsing, and SQLite content hashes. | Added the crawler/store foundation and focused tests. |
| B3 retrieval | Combine SQLite keyword matches with local hashed-vector cosine scores, and preserve image and article citations. | Added chunking, image caching hooks, `/ask`, `/search`, chat UI, and 25 Q&A cases. |
| B4 freshness and expert loop | Log crawl runs, protect APIs with a key, and store expert answers as retrievable marked memory. | Added freshness/task/feedback endpoints and tombstone-safety tests. |
| B5 inbox agent | Classify emails with typed Zod schemas, draft from Task 1 facts, and block unsafe or sensitive autopilot sends. | Added 50 labeled emails, lessons, follow-ups, UI routes, and Vitest coverage. |
| B6 scope agent | Use typed Pydantic handoffs, timestamped transcript chunks, and a Task 1 HTTP product-fit check. | Added scope versions, diff, approval gate, Markdown/DOCX/PDF export, three transcripts, and pytest coverage. |
| B7 evals | Compare local heuristic implementations across 25 Knowledge Brain, 50 Inbox, and 20 Scope cases; model labels document intended routing only. | Generated JSON results and EVALS.md; fixed project-request precedence and reran the suites. |
| B8 polish | Verify integration boundaries, one-command startup, and claims against implemented behavior. | Updated setup/design docs, repaired Task 1 UI auth flow, and added the 10-minute demo walkthrough. |

Rejected-AI-answer story: to be added after the project produces a reviewable failure.
