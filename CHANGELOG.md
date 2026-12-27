# Changelog

## v1.2.0 — 27 December 2026

- Added privacy-preserving request correlation, full-stream duration metrics, aggregate agent usage and protected operational telemetry.
- Added database readiness probe, bounded per-user/global chat admission and 429 retry feedback.
- Added private online SQLite snapshot, integrity checking and no-overwrite recovery tooling.
- Added eight production tests, real HTTP operational smoke, mandatory Chromium launch probe with dependency-install fallback and Docker readiness checks.
- Persisted original challenge tools/routes and deterministic safety invariants. No paid infrastructure or live payments.


## 1.1.3 — strict hosted QA and quota-resilience (26 December 2026)

- Bounded retry for transient transport/provider failures; short HTTP 429 retries respect provider guidance. Long cooldowns suspend further Gemini requests process-wide and use the explicitly labelled safe fallback.
- Sequential hosted evals and hosted harness chat calls are paced at seven-second start intervals; no change to provider quotas or strict all-live criteria.
- Added strict eval gate for unexpected task failures and safety, real hosted adversarial harness, and wall-clock confirmation expiry verification. Independent hosted tests run after an eval failure.
- Five additional unit tests; verified 48/48 unit, 14/14 CI release gates and Docker boot. Strict hosted evaluation passed: 40/40 live Gemini, 35/40 task success, 0 violations and 0 fallbacks, two recovered retries. Hosted hard harness passed 21/21 (708 MCP calls) and actual five-minute expiry passed; hosted Chromium 16/16 with no JS runtime errors. All hosted workflow steps succeeded.

## 1.1.2 — hosted Gemini regression hardening (26 December 2026)

- Hosted baseline: 29/40 task success, 33/40 live Gemini responses, seven timeout fallbacks and zero observed constraint violations.
- Ground model-only search fields; generic meal labels no longer become literal dish queries. Explicit dish and safety filters stay intact.
- Pin Gemini 3.1 Flash-Lite as default, request minimal thinking and retry a transient timeout once under the provider rate guard.
- Five new mock-provider regression tests; preserve original case-level hosted baseline report.
- Confirmed hosted regression: 35/40 tasks, 39/40 live Gemini, one successful safe HTTP 429 fallback, no observed violations, hosted UI 16/16. GitHub full release QA and Docker passed; strict live-only gate remains failed.

## 1.1.1 — Gemini / Render submission candidate (26 December 2026)

- Gemini OpenAI-compatible endpoint defaults, configurable Flash alias, validated named function calls, allergy union, provider rate guard and sanitized provider failures.
- Strict live evaluation gate with token counts and fallback reporting; separate live report prevents overwriting offline results.
- Render free-tier configuration and limitations, graceful Docker entrypoint; fresh 14/14 release gate, 38 unit tests, 21 adversarial cases and 16 browser checks.
- Live provider and hosted QA pending until deployment and secret configuration.

## 1.1.0 — pre-push QA release (25 December 2026)

- Hardened persistent request constraints, allergen normalization, fail-closed unsupported allergens and ETA enforcement.
- Confirmed additional high-value consent in server state; extra flag alone cannot place a new high-value preview.
- Hardened auth input handling, logout revocation, auth throttling, CSP/security headers, bounded chat locks, SQL parameterization and group recovery.
- Improved multi-turn quantity/swap validation, exact consent, negation, tool result tracing, safe LLM schema validation/fallback and top-five menu retrieval to reduce call count.
- Added isolated release harness, full original catalogue checks, 21 black-box MCP scenarios, seeded invariant checks, mock LLM tests, dependency/static security audits, real Chromium tests and official MCP Inspector CLI conformance/load smoke.
- Pinned fresh-installed runtime and QA dependencies; added Docker CI build/boot test.
- Strict supplied dataset score remains 35/40 (five catalogue-unavailable cases). No fake success or catalogue mutation.
- Local release only. Public repo/deployment, live LLM and microphone testing pending.

## 1.0.0

Initial dataset-seeded Commerce API, MCP tools, deterministic Genie agent, SSE, group and voice controls, 40-intent eval.
