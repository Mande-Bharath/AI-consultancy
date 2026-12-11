# AI Tech Consultant Capstone

You are my pair-programmer for this 4-day capstone. Keep code simple, small, and easy to explain in a live review.

## Goal

Build one configurable system for software and service businesses:

1. Answer product questions from an external help center.
2. Draft and learn from customer inbox replies.
3. Convert client meetings into approved scopes of work.

## Repository boundaries

- `task1_brain/`: Python, async, FastAPI knowledge brain. It owns crawling, storage, retrieval, feedback, and human expert tasks.
- `task2_inbox/`: strict TypeScript on Node.js, with Next.js only for UI. It calls Task 1 through a generated HTTP client only.
- `task3_scope/`: Python multi-agent meeting team. It calls Task 1 through a generated HTTP client only.

Never import code from another task.

## Cross-cutting rules

- Claude is the center. Keep model names in `config/models.yaml`.
- Use typed handoffs: Pydantic in Python and Zod in TypeScript.
- Store prompts as versioned files under each task's `prompts/` directory.
- Log prompt version, cost, latency, and outcome with model calls.
- Provide 20–30 realistic eval cases per model choice.
- Keep one command for the whole system: `docker compose up` or `make up`.
- Never commit secrets. Copy `.env.example` to `.env` locally.
- Run focused tests, lint, and type checks before each phase commit.
- Commit small changes with clear messages.

## Working style

Before each phase, show a short plan and wait for approval. After each phase, run tests, state what works and what does not, and suggest a commit message. Ask only when blocked.
