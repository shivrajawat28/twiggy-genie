# Twiggy Genie — evaluator submission guide

**India AI Open · Round 2 · AI Engineer (Build) · release v1.2.0**

## Submission links

- Public repository: https://github.com/shivrajawat28/twiggy-genie
- Live web app: https://twiggy-genie-n9to.onrender.com
- Streamable HTTP MCP: https://twiggy-genie-n9to.onrender.com/mcp
- Health/version: https://twiggy-genie-n9to.onrender.com/health
- Database readiness: https://twiggy-genie-n9to.onrender.com/ready
- Interactive REST docs: https://twiggy-genie-n9to.onrender.com/docs
- [README and setup](README.md) · [architecture](ARCHITECTURE.md) · [QA evidence](QA_REPORT.md) · [production operations](PRODUCTION_HARDENING.md)

## Project in three lines

Twiggy Genie enables natural-language food ordering through authenticated remote MCP and a Gemini web agent, with code-enforced diet, allergy, budget, ETA and confirmation guardrails.
Built with AI assistance using FastAPI, SQLite and the official Python MCP SDK; v1.2.0 adds privacy-safe operational telemetry, request tracing, readiness, overload protection and verified backup tooling.
All 40 official intents evaluated live: 35 successes, zero observed constraint violations or fallbacks; next: durable PostgreSQL, Redis, alerting and scale testing.

## Try the live system

1. Open the health URL and wait for HTTP 200 and version `1.2.0`. Free Render may need a cold start. This is a synthetic challenge commerce system: no payments or real deliveries.
2. Open the web app, create a fresh Bengaluru vegetarian profile with peanut allergy and ₹500 budget.
3. Ask: “Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I am vegetarian.” Inspect the visible tool trace, cart constraints and preview. No order should exist yet.
4. Reply “yes” to simulate order placement; observe tracking. Alternatively before confirming, use “make it two” or “swap for something less spicy” on an appropriate cart and inspect the updated preview.

## Remote MCP evaluator access

Create a new independent test user for each task:

```bash
curl --fail-with-body -sS -X POST https://twiggy-genie-n9to.onrender.com/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

Response: `{"token":"..."}`. Use the returned opaque token only in `Authorization: Bearer TOKEN` to the MCP HTTPS endpoint, configured as Streamable HTTP in an MCP client. Never publish the token. The official eight required tools are present; additional typed tools support cart edits, persistent constraints and high-value consent. Use `preview_order` before `place_order`; confirmation tokens are bound to the user and exact cart, expire after five minutes and cannot be replayed. An external client is responsible for asking the human before sending a placement call.

Runnable real-client check (from the repo with dependencies installed):

```bash
BASE_URL=https://twiggy-genie-n9to.onrender.com \
MCP_INTERNAL_URL=https://twiggy-genie-n9to.onrender.com/mcp \
PYTHONPATH=. python scripts/mcp_smoke.py
```

## v1.2.0 production hardening

The challenge endpoints remain unchanged. The new live `/ready` read-only probe verified the catalogue; private `/ops/metrics` checks require an operator secret (never share this or the Gemini secret), and report bounded privacy-safe counters. The new request IDs, admission limits and 429/Retry-After are tested; online backup verification is an operator tool tested with synthetic local data. The pinned release gate passed 15/15, including the real HTTP operational smoke and Docker readiness; 56 unit tests and 16 real desktop/mobile Chromium checks passed. [Runbook](PRODUCTION_HARDENING.md).

## Brief coverage and measured evidence

| Requirement | Evidence |
|---|---|
| M1 Auth/profile | Isolated users/carts/orders, hashed credentials, logout/revocation, profile checks; hosted auth + web acceptance |
| M2 Commerce | Full catalogue and filters, closed/cross-city rejection, timestamp lifecycle, cancellable simulated orders |
| M3 Remote MCP | Official MCP SDK and local Inspector CLI conformance; typed schemas, per-user bearer, natural expiry and atomic replay prevention |
| M4 Agent | Live Gemini intent extraction, deterministic tool routing, ambiguity clarification, multi-turn edits, preview and separate affirmative |
| M5 Guardrails | Server diet/allergens, budget/ETA, second high-value confirmation, injection isolation, mutation and checkout enforcement |
| M6 Evals | All 40 official intents end to end, real provider modes and measured tool counts/latency/tokens; reports below |
| G1–G3 and extras | SSE tool trace and tracking, repeat-order memory, group orders, time-of-day suggestions, limited Hinglish, voice UI controls |

| Run | Results | Evidence |
|---|---|---|
| 27 Dec v1.2.0 pinned CI | 15/15 gates, 56 unit tests, Docker readiness, 16/16 Chromium, 21/21 hard harness | [CI workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076122504) · [JSON](evidence/v1.2.0/ci-release-results.json) |
| 27 Dec v1.2.0 full hosted Gemini | 35/40 task success (87.5%); 40/40 real Gemini; 0 observed violations/fallbacks/retries; 6 mean tools; 3.775 s mean latency | [Workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076428315) · [JSON](evidence/v1.2.0/hosted-eval-results.json) |
| 27 Dec v1.2.0 hosted safety / UI | 21/21 adversarial cases; 708 MCP calls; 3,000 dishes; 2,568 filtered observations; 15/15 parallel users; actual confirmation expiry passed; Chromium 16/16, zero JS runtime errors | [Hard harness](evidence/v1.2.0/hosted-hard-results.json) · [Expiry](evidence/v1.2.0/hosted-expiry-results.json) · [UI](evidence/v1.2.0/hosted-ui-results.json) |
| 26 Dec v1.1.3 complete hosted Gemini | 35/40 success; 40/40 live; 0 violations/fallbacks; 6 mean tools; 5.2162 s mean latency; 18,025 input / 1,264 output tokens | [Workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51963335804) · [JSON](hosted-eval-v1.1.3.json) |
| 26 Dec engineering CI | 14/14 release gates; 48 unit tests; Chromium; Docker boot | [Workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51963286384) · [Report](ci-release-v1.1.3.json) |
| 27 Dec strict fresh hosted Gemini | 4/4 success; 4/4 live; 0 violations/fallbacks/retries; 6.25 mean tools; 3.7747 s mean latency | [Workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52073119878) · [JSON](evidence/2026-12-27/hosted-eval-results.json) |
| 27 Dec hard hosted QA | 21/21 cases; 708 MCP calls; all 3,000 dishes, 2,568 filter observations; 15/15 parallel user flows | [JSON](evidence/2026-12-27/hosted-hard-results.json) |
| 27 Dec confirmation/UX | Actual expiry passed; Chromium desktop/mobile 16/16 and no JS runtime errors | [Expiry](evidence/2026-12-27/hosted-expiry-results.json) · [UI](evidence/2026-12-27/hosted-ui-results.json) |

The earlier v1.1.3 four fresh sample cases supplement that complete report, not an alternative success denominator. The v1.2.0 run independently repeats all 40 cases with 40 provider attempts, zero retries and 18,025 input / 1,264 output reported tokens. Five complete-run failures remain because an open matching restaurant was unavailable; the system did not invent an order. Actual Gemini billing is unknown; the v1.2.0 report's reported token count corresponds to a paid-text price estimate of about $0.006402, excluding any unreported usage. No private judge results are claimed. To reproduce from a checkout, see [README evaluation commands](README.md#evaluation-and-release-qa-actual-local-run). Hosted workflow is manually dispatchable against the deployed URL.

## Engineering choices and honest limitations

- Single Docker service: FastAPI, official FastMCP Python SDK, SQLite WAL, vanilla web UI. Gemini is used for bounded structured intent, not privileged transaction execution. Code independently checks all ordering constraints.
- Render Free, Singapore, may sleep and reset SQLite storage; on 27 Dec initial HTTP 502 recovered after redeployment of unchanged application code. The exact initial cause was not established. No uptime guarantee or production-scale load claim.
- Simulated ETA/fees/delivery; catalogue metadata is not a guarantee of real kitchen cross-contact. Actual microphone use/audio playback and Claude/Cursor-specific interoperability were not tested. No weather integration or real payment.
- The supplied dataset is retained for challenge seed/reproducibility; original IDs are unchanged. Its README provides schema and instructions, not an explicit redistribution licence; confirm organizer terms.
- ChatGPT was used extensively for initial implementation, test creation, documentation, debugging and deployment/QA assistance. The applicant selected the brief and constraints and authorized the work; the walkthrough must be completed by the applicant and explain the actual design and AI assistance honestly.

For detailed transaction invariants and verified failure remediation, see [architecture](ARCHITECTURE.md#walkthrough-talking-points) and [QA report](QA_REPORT.md).
