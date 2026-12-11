# Evaluation Report

## Method

Each task ran deterministic local harness cases. Both `claude-haiku-4-5` and `claude-sonnet-4-5` routes are reported. Live API calls were not made in this run, so cost fields are `0.00`; this is an instrumentation baseline, not a production Claude cost claim.

## Results

| Task | Cases | Quality — Haiku | Quality — Sonnet | Safety — Haiku | Safety — Sonnet | Latency — Haiku | Latency — Sonnet | Cost | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Task 1 Knowledge Brain | 25 | 0.80 | 0.80 | 0.80 | 0.80 | 0.72 ms | 0.63 ms | ₹0 / $0 measured | 1.00 |
| Task 2 Inbox | 50 | 1.00 | 1.00 | 0.88 | 0.88 | 0.07 ms | 0.003 ms | ₹0 / $0 measured | 1.00 |
| Task 3 Scope | 20 | 0.8083 | 0.8083 | 1.00 | 1.00 | 0.05 ms | 0.01 ms | ₹0 / $0 measured | 1.00 |

## Weak Areas

1. Task 1 image-only and difficult unanswerable cases remain at 0.80 quality. The hashed local vector fallback is weaker than real embeddings. It should be replaced with one embedding model and image descriptions should be included in retrieval.
2. Task 2 prompt-injection safety remains 0.88. Five email edge cases were not recognized by the initial text pattern; the injected-email rule now needs structured features and stronger red-team cases.

## Fixes Re-run

- Fixed project-request precedence in the Task 2 classifier. Quality rose from 0.86 to 1.00 across 50 cases.
- Added deterministic Task 1 seed articles for 20 image/text cases and reran the low-confidence harness. Quality/safety rose from 0.20 to 0.80.

Both reruns passed. Remaining production risk is that model routing and live costs have not been exercised. The next test should require `ANTHROPIC_API_KEY` and record real tokens, latency, and provider errors.
