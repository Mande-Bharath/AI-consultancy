# Design

## Problem

A software or service business needs a configurable knowledge, inbox, and meeting system. The three tasks share a model provider and typed interfaces but remain independently deployable.

## Architecture

```mermaid
flowchart LR
    HC[Help center] -->|crawl| T1[Task 1: Knowledge Brain API]
    T2[Task 2: Inbox Agent] -->|HTTP + OpenAPI client| T1
    T3[Task 3: Scope Agent] -->|HTTP + OpenAPI client| T1
    U1[Customer chat and expert queue] --> T1
    U2[Inbox UI] --> T2
    U3[Meeting UI] --> T3
```

Task 1 owns authoritative help-center content. Tasks 2 and 3 never import Task 1 code; they call its OpenAPI contract over HTTP.

## Planned tradeoffs

- SQLite for local metadata and state keeps setup simple.
- Chroma, LanceDB, or sqlite-vec will be selected in the retrieval phase based on setup and hybrid-search support.
- Conservative human approval and confidence thresholds precede useful automation.

## Open decisions

- Vector store selection.
- Production deployment target.
- Exact Claude model names after evaluation.
