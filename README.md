# AI Tech Consultant

A local capstone prototype for three software-business workflows: a help-center Knowledge Brain, an email drafting Inbox Agent, and a meeting-to-scope Proposal Agent.

## Run

Requires Docker Compose. Optional live vision calls need an Anthropic API key.

```bash
cp .env.example .env
docker compose up --build
```

Services:

- Knowledge Brain API: `http://localhost:8000/docs`; chat: `/chat`; expert queue: `/expert-ui`
- Inbox Agent: `http://localhost:3000`; process an email with `POST /api/process`
- Scope Agent: `http://localhost:8001/ui`; API docs: `/docs`

Task 1's API key defaults to a local-development value in `.env.example`. The inbox and scope services receive it to call Task 1 over HTTP. Change it before exposing this prototype outside your machine. Crawl Task 1 by sending `POST /crawl` with `X-API-Key`.

Run local checks (requires the project Python environment and Node dependencies):

```bash
make test
make lint
make typecheck
```

## Layout

- `task1_brain/`: async Python/FastAPI crawler, SQLite retrieval store, citations, feedback, and expert queue.
- `task2_inbox/`: strict TypeScript email classifier, Task 1 HTTP client, drafts, outcomes, and lessons.
- `task3_scope/`: Python transcript-to-scope pipeline, Task 1 product-fit lookup, approval, and exports.
- `config/models.yaml`: configured Claude model names and task routing.
- `docs/ROADMAP.md`: original four-day milestone outline.

See `DESIGN.md`, `EVALS.md`, and `docs/DEMO.md` for design choices, evaluation limitations, and the walkthrough.
