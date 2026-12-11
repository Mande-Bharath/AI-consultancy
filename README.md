# AI Tech Consultant

A configurable system for three workflows:

1. A Knowledge Brain answers product questions from a help center.
2. An Inbox Agent drafts and learns from customer email replies.
3. A Scope Agent turns meeting transcripts into approved scopes of work.

## Quick start

```bash
cp .env.example .env
make up
```

## Repository

- `task1_brain/`: Knowledge Brain API and UI
- `task2_inbox/`: Inbox Agent API and UI
- `task3_scope/`: Meeting-to-Scope Agent and UI
- `shared/`: cross-task contracts and examples
- `docs/`: architecture and operating notes

See `DESIGN.md` for the architecture and tradeoffs.
