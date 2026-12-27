# Production hardening — v1.2.0

The previously verified v1.1.3 baseline is preserved. v1.2.0 was promoted after exact locked-dependency CI passed (15/15); the tested source commit is now deployed on the same challenge URL. This is incremental production-oriented engineering, not a claim of full production readiness.

## Implemented operational capabilities

| Capability | Implementation | Why it matters |
|---|---|---|
| Request correlation & privacy | Pure ASGI middleware, server-generated `X-Request-ID`, structured log records with only bounded method/route group, duration and status | Diagnose failures without printing user identifiers, chat, token, confirmation IDs or raw URL; the full SSE stream is measured |
| Operational metrics | Optional `GET /ops/metrics` with a secret `X-Ops-Key` (at least 32 chars); disabled by default; aggregate HTTP status histogram, latency histogram, incomplete streams, requests in flight, chat outcomes, reported LLM/fallback modes, token/tool/attempt counters | Observe service health, overloaded requests and deferred/cancelled chats; fixed labels prevent unbounded metrics cardinality |
| Readiness check | `GET /ready` reads the database in read-only mode, verifies both seed counts, generic 503 if unavailable/incomplete; existing `/health` stays compatible | Distinguish a running process from a usable seeded commerce backend |
| Backpressure & chat overload protection | One outstanding turn per user, 16 global outstanding chats, 30 admitted turns/min/user (configurable); full bounded rate-state rejects new identities until entries expire; HTTP 429 + Retry-After; slot released on completion/cancellation | Limits queues, memory and provider spend; UI displays retry delay without silently retrying a potentially mutating request |
| Online backup & verified recovery | SQLite online backup API, exclusive atomic destination, 0600 temp/destination, integrity and foreign-key checks, verified catalogue, no overwrite | Consistent private snapshot despite WAL writes; supports explicit operator recovery without storing secrets in Git |

All metrics, chat admission and the pre-existing LLM rate guard are per-process. They reset when the process stops. A distributed deployment requires Redis/shared state. Reported aggregate agent counters cover completed chat turns, not actual monetary billing or usage during failed/cancelled attempts. Metrics endpoint is intentionally not public or a Prometheus server; an authenticated collector could translate the JSON. Public test-token issuance must be disabled for a genuine production deployment, not for the challenge.

## Local exercise

```bash
# Set a fresh random OPS_METRICS_KEY securely (do not type it into shared chat or source control).
export OPS_METRICS_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(40))')"
export CHAT_MAX_IN_FLIGHT=16 CHAT_REQUESTS_PER_MINUTE=30
# Real production only: ENABLE_EVAL_TOKEN=false (the challenge requires true)
uvicorn twiggy.main:app --host 127.0.0.1 --port 8000 --no-access-log
# In a second shell with the same secret set:
curl -fsS http://127.0.0.1:8000/ready
curl -fsS -H "X-Ops-Key: ${OPS_METRICS_KEY}" http://127.0.0.1:8000/ops/metrics
```

The structured operational middleware doesn't log raw URL or user data, but Uvicorn's default access logging can include URLs. This branch's Docker entrypoint disables raw access logs; also configure upstream proxy/collector redaction. Use HTTPS and private network/secret management for metrics, and avoid sending secrets through command history. Set ops key in deployment secrets; never commit it. The endpoint is off when missing/short. Metrics measure HTTP durations including response streaming, not model-only latency. Requests finishing after a disconnect are tracked as incomplete when no final response body was sent.

### Backup example (local or persistent disk only)

```bash
mkdir -p backups && chmod 700 backups
python scripts/backup_db.py snapshot storage/twiggy.sqlite3 backups/twiggy-2026-12-27.sqlite3
python scripts/backup_db.py verify backups/twiggy-2026-12-27.sqlite3
```

Backups contain **private account, sessions and order information**; 0600 permissions are not encryption. Store backups encrypted and access-controlled in durable separate storage, define retention/pruning, never expose or commit them. Verify a test recovery on a separate process/database path. Stop writers first, never overwrite a live database; restore to a fresh directory, set `TWIGGY_DB` to the verified copy, re-run readiness and safety tests before promoting. Render Free has ephemeral storage; local backups do not solve persistence if stored on the same free instance.

## Remaining infrastructure roadmap (not implemented)

1. **PostgreSQL:** schema migration with versioned migrations; transactions and row-level locks plus unique constraints for confirmation consumption; data reconciliation and backup/PITR. Test concurrent order redemption across multiple workers before switching.
2. **Redis or managed shared state:** distributed chat/session admission, provider quota/cooldown, TTL-based token/revocation state where appropriate. Database remains commerce authority.
3. **Production operations:** durable encrypted offsite backup rotation, restore drill, privacy-safe OpenTelemetry collector, alerting for 5xx, latency and fallback rate; dependency/advisory CI, staging/canary release and rollback.
4. **Stronger external consent:** introduce OAuth/DCR where supported, signed independent user confirmation channel; keep existing challenge bearer contract compatible.
5. **Scale and security:** load test with realistic request distributions, contention and failure injection; threat model and review. No throughput, SLA or global scalability claim is made.

## Verification

Run `python scripts/ops_smoke.py` for the private isolated real HTTP smoke and `python -m unittest discover -s tests -p test_production_hardening.py -v` and `CHROMIUM_PATH=/usr/bin/chromium python scripts/release_qa.py --browser` from an isolated checkout to avoid overwriting prior evidence. The new tests cover admission saturation/rate expiry and bounded user buckets, readiness failure on missing DB without creating it, missing/invalid ops credentials and privacy-safe metrics, concurrent chat rejection and retry, ASGI stream completion/cancellation, privacy-safe model counters, and actual backup/auth recovery. The tests use synthetic temporary data only.

For the walkthrough, distinguish the previous hosted baseline, the exact CI verification below, and the final hosted QA report in QA_REPORT.md.

### Preliminary development-branch QA — 27 December 2026

- 8/8 new feature tests, 56/56 total unit/regression tests.
- 13/14 required full release checks passed. The browser gate failed **before running UI tests**: the system Chromium launcher existed but its binary `/usr/lib/chromium/chromium` was absent. This is a blocked local browser check, not a verified UI pass. The full release gate remains FAIL.
- 21/21 independent MCP/HTTP adversarial cases (708 MCP calls; 3000 dishes; 2568 filtered observations; 15/15 concurrent order flows).
- 40/40 official intents executed in deterministic local mode, 35/40 successful, 0 observed violations, 5.88 mean tool calls. Real Gemini was not called in this branch verification.
- Real local HTTP smoke independently exercised readiness 200, protected ops unauthorized 401 and authorized 200, initial chat 200, second chat 429 with Retry-After under a one-turn/minute cap, distinct request IDs, correct agent and rejection counters and no raw chat/credential in metrics.
- The available environment uses Python 3.12.16 and installed dependency versions fastapi 0.141.1, uvicorn 0.52.1, mcp 1.29.0, pydantic 2.13.4, httpx 0.28.1, which differ from the pinned release. Repeat on the exact locked versions and installed Chromium in an isolated staging CI before promotion.

Exact reports: [release gate](evidence/production-hardening/release-results.json), [adversarial harness](evidence/production-hardening/qa-results.json), [local eval](evidence/production-hardening/eval-results.json). These are preliminary development-branch results only; they do not replace the later pinned-dependency CI or hosted verification.


### Verified pinned-dependency CI and live operational checks

[Release CI](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076122504) (tested source commit [89cb5cd](https://github.com/shivrajawat28/twiggy-genie/commit/89cb5cdd69d06ce93e6c4493647418575db0d949)) used the exact pinned versions, actual Chromium and clean Docker build/boot. All **15/15** release gates passed, 56/56 unit tests including 8 new feature tests, 21/21 hard harness, 708 MCP calls, 15/15 concurrent order flows, 35/40 deterministic sample task successes (zero observed violations), and 16/16 desktop/mobile UI checks with zero JS runtime errors. [CI report](evidence/v1.2.0/ci-release-results.json), [hard harness](evidence/v1.2.0/ci-hard-results.json), [eval](evidence/v1.2.0/ci-eval-results.json), [UI](evidence/v1.2.0/ci-ui-results.json).

The initial CI attempt was delayed by a slow Ubuntu package mirror; the browser install script now downloads pinned Chromium and actually launches a test page before falling back to installing OS packages when necessary. This preserved the mandatory real UI gate. Render deployment of the tested source was live; public `/health` and `/ready` both returned HTTP 200 and version 1.2.0. Independent HTTPS operational smoke verified distinct request IDs, unauthorized and invalid-key `/ops/metrics` HTTP 401, authorized private metric response HTTP 200 including aggregate mode and usage counters. The secret is set privately in Render; no key values are in Git. The local backup/restore checks use synthetic temporary databases only; live customer-state backup was not attempted. Full hosted ordering verification also passed independently: 40/40 live Gemini initial requests, 35/40 task successes, zero observed violations, fallbacks or retries; 21/21 adversarial cases, actual five-minute expiry, 16/16 Chromium checks. See [QA_REPORT.md](QA_REPORT.md) and the [hosted workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076428315).
