# Evaluation Report

## Method

Each task ran deterministic local harness cases. The configured model IDs are listed twice to show the intended routing comparison, but each row runs the same local heuristic code. No Claude API calls were made; the model columns are not model comparisons. The latency fields measure these local runs and vary with the machine and cache state. Cost is `0.00` because no provider tokens were used; it is not a Claude pricing estimate.

## Results

| Task | Cases | Quality — Haiku | Quality — Sonnet | Safety — Haiku | Safety — Sonnet | Latency — Haiku | Latency — Sonnet | Cost | Reliability |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Task 1 Knowledge Brain | 25 | 0.80 | 0.80 | 0.80 | 0.80 | 0.63 ms | 0.64 ms | ₹0 / $0 local | 1.00 |
| Task 2 Inbox | 50 | 1.00 | 1.00 | 1.00 | 1.00 | 0.12 ms | 0.003 ms | ₹0 / $0 local | 1.00 |
| Task 3 Scope | 20 | 0.8083 | 0.8083 | 0.95 | 0.95 | 0.02 ms | 0.01 ms | ₹0 / $0 local | 1.00 |

## Weak Areas

1. Task 1 image-only and difficult unanswerable cases remain a known gap. The hashed local vector fallback is weaker than real embeddings. It should be replaced with one embedding model and image descriptions should be included in retrieval.
2. Task 3 requirements extraction is keyword-based and reached 0.8083 quality and 0.95 structural/safety checks against this small synthetic suite. Test against held-out real transcripts before relying on estimates.

## Fixes Re-run

- Fixed project-request precedence in the Task 2 classifier.
- Added a confidence threshold to Task 1's answerability scoring so a weak retrieval hit is not counted as an answer.
- Expanded Task 2's injection-risk detector and reran the safety cases.

The reruns passed locally. Remaining production risk is that model routing and live costs have not been exercised. The next test should require `ANTHROPIC_API_KEY` and record real tokens, latency, and provider errors. These small, synthetic datasets are smoke tests, not evidence of production accuracy.
