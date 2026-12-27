# Twiggy Genie — QA and release evidence

## v1.2.0 production-hardening release — 27 December 2026 (IST)

Tested source: [89cb5cd](https://github.com/shivrajawat28/twiggy-genie/commit/89cb5cdd69d06ce93e6c4493647418575db0d949), deployed on Render Free (Singapore), deployment `dep-dcoc1g3bc2fs738767d0`. [Exact pinned release CI](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076122504) passed 15/15 gates, 56 unit tests, 16/16 real Chromium checks and clean Docker build/boot/readiness. New tests include isolated HTTP admission and metrics smoke plus backup recovery with synthetic data. The prior v1.1.3 production baseline remains in Git history.

[Strict hosted QA](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076428315) independently executed the full 40-intent evaluation against version 1.2.0: 35/40 tasks succeeded, all 40 initial intents used actual Gemini, zero observed constraint violations, zero fallbacks and zero retries (40 attempts). Mean task latency 3,775.0 ms, 6 mean tool calls, 280.36 seconds including pacing. Reported 18,025 input / 1,264 output tokens; estimated paid-text equivalent $0.006402, actual billing unknown. The observed mean is 27.6% lower than the earlier v1.1.3 5,216.2 ms mean; these separate runs are not a controlled benchmark. The original five unavailable-catalogue cases were retained as failures, not artificially marked successful.

The hosted MCP/HTTP adversarial harness passed 21/21 cases, 708 MCP calls, 3,000 catalogue dishes, 2,568 independently checked menu-filter observations, and 15/15 concurrent users (complete order-flow p50 12,673.0 ms, p95 14,184.7 ms; not an SLA). Actual five-minute confirmation expiry passed: stale ID rejected, cart preserved, fresh preview redeemed exactly once. Hosted real desktop/mobile Chromium passed all 16 checks with zero JS runtime errors. The complete hosted workflow succeeded. Post-QA HTTPS at 07:55:37 UTC returned health/readiness 200 (version 1.2.0); the private metrics endpoint returned 401 without/with wrong key, 200 with the correct key, and all five responses had distinct server-generated request IDs. The process snapshot showed 84 completed chat turns (60 LLM, 24 deterministic, 0 fallback), 60 provider attempts, 0 retries, 328 tool calls and 0 chat errors. The 60-call snapshot includes eval, adversarial and browser activity, not 60 official eval cases. Error-level Render logs returned no entries for 07:40:15–07:55:21 UTC.

[CI gate](evidence/v1.2.0/ci-release-results.json) · [deterministic eval](evidence/v1.2.0/ci-eval-results.json) · [CI hard harness](evidence/v1.2.0/ci-hard-results.json) · [CI browser](evidence/v1.2.0/ci-ui-results.json) · [catalogue audit](evidence/v1.2.0/ci-data-audit.json) · [hosted eval](evidence/v1.2.0/hosted-eval-results.json) · [hosted hard](evidence/v1.2.0/hosted-hard-results.json) · [hosted expiry](evidence/v1.2.0/hosted-expiry-results.json) · [hosted browser](evidence/v1.2.0/hosted-ui-results.json) · [hosted ops checks](evidence/v1.2.0/hosted-ops-results.json).

These are observed results on the supplied dataset and our own black-box suites, not the organizer's private judge tests. No SLA or durable hosted storage is claimed. See [production operations](PRODUCTION_HARDENING.md).

## Historical v1.1.3 submission-day verification — 27 December 2026 (IST)

The identical v1.1.3 application was redeployed after initial public health requests returned HTTP 502. The logs showed an earlier graceful shutdown, not a demonstrated crash; the precise cause of the initial 502 is not established. No application code, model secret or paid-plan change was made. After deployment, the public health endpoint returned HTTP 200 with version 1.1.3; no error-level runtime log entries were found during the subsequent QA window.

[Hosted workflow #5](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52073119878) completed successfully, with every step green. The four fresh official sample intents supplement the earlier full 40-intent evaluation; they do not replace or inflate it.

| Live check | Result |
|---|---|
| Exact release version and warm HTTPS | Passed |
| Official MCP SDK smoke | Passed |
| Strict 4-intent Gemini regression | 4/4 tasks, 4/4 real Gemini, 0 observed violations, 0 fallbacks, 0 retries; 6.25 mean tool calls, 3,774.7 ms mean task latency |
| Model tokens | 1,811 input / 127 output; actual billing unknown |
| Full remote adversarial harness | 21/21, 708 MCP calls, 3,000 dishes, 2,568 filtered observations |
| Concurrent user flows | 15/15; p50 12,296.9 ms, p95 13,961 ms (complete order flows, not an SLA) |
| Actual five-minute confirmation expiry | Expired confirmation rejected, cart preserved, fresh confirmation succeeds, exactly one order |
| Hosted Chromium | 16/16 desktop/mobile checks, zero JS runtime errors |

Raw workflow results: [fresh eval](evidence/2026-12-27/hosted-eval-results.json), [hard harness](evidence/2026-12-27/hosted-hard-results.json), [natural expiry](evidence/2026-12-27/hosted-expiry-results.json), [browser](evidence/2026-12-27/hosted-ui-results.json). The full 40-intent report below remains the official measured task-success baseline. A free instance may still spin down or lose local state; this test proves the observed release behavior, not guaranteed uptime.

## v1.1.3 release verification, 26 December 2026 (IST)

[Release commit b197457](https://github.com/shivrajawat28/twiggy-genie/commit/b1974575a053c5e080d192a0f2acabbbb9995a44) was deployed on Render Free (Singapore). [GitHub Release QA](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51963286384) passed **14/14 required gates**, **48/48 unit tests**, 16/16 real Chromium desktop/mobile checks, and Docker build/boot. Exact CI artifacts: `ci-release-v1.1.3.json`, `ci-ui-v1.1.3.json`. Local independent run passed 13/13 required gates, 21/21 adversarial cases, 708 MCP calls, 3,000 full-catalogue verified dishes and 15/15 parallel users; `release-results.json`, `qa-results.json`. All 40 original intents ran locally: 35/40 task success, 0 observed violations, 5.88 mean tool calls, 306.7 ms mean local task latency, deterministic $0 model cost.

The prior strict hosted run failed on one 429 rate limit. This release adds provider-guided short bounded retries, a shared cooldown for longer rate limits, seven-second hosted task pacing, an exact deployed-version check, and independent hosted hard tests and actual wall-clock confirmation expiry checks. Strict live and safety criteria are unchanged. [Hosted workflow #4](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51963335804) passed its strict live eval step: 40/40 Gemini, 35/40 success, 0 violations, 0 fallbacks, 42 provider attempts including two recovered retries, 6 average tool calls, 5,216.2 ms average task latency. Wall-clock duration including pacing 307.84 seconds. 18,025 input and 1,264 output tokens; estimated paid-text equivalent $0.006402, actual billing/unreported usage unknown. The real hosted adversarial harness also passed 21/21 cases, 708 MCP calls, 3,000 dishes, 2,568 filtered menu observations and 15/15 concurrent user flows (p50 13,151.4 ms, p95 14,146.0 ms). Natural confirmation expiry passed after five real minutes: stale confirmation denied, cart intact, fresh confirmation produced exactly one order. Hosted Chromium desktop/mobile acceptance passed 16/16, zero JS runtime errors. The complete hosted workflow is green. Both recovered retries were timeouts on #26 and #32; #30 used Gemini successfully. Exact artifacts: `hosted-eval-v1.1.3.json`, `hosted-hard-v1.1.3.json`, `hosted-expiry-v1.1.3.json`, `hosted-ui-v1.1.3.json`.

## v1.1.2 verified release, 26 December 2026 (IST)

Release code commit: [913fad9](https://github.com/shivrajawat28/twiggy-genie/commit/913fad9bb28d41afa71810734f0def57cdde0380). Deployed on Render Free, Singapore; public HTTPS and real bearer-authenticated MCP. [GitHub QA and Docker](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51957460900) passed, including **14/14 release gates**, **43/43 unit tests** and real Chromium desktop/mobile acceptance. Local v1.1.2 reproducible backend run passed 13/13 required gates (browser omitted), 21/21 judge-style harness, 708 MCP calls; 35/40 deterministic task success with no observed violations.

### Hosted model regression and remediation

[First full hosted run](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51922735758) used the actual Gemini Flash-Lite model on 33/40 first-turn requests. Seven reported timeout fallbacks. Task success was 29/40, with zero observed constraint violations. The live-only gate failed. The case-level JSON is retained in `hosted-eval-v1.1.1.json`.

A generic request such as "vegetarian dinner without dairy" was incorrectly narrowed to a literal dish name by the model. v1.1.2 introduces structured search-plan grounding and five new mock-provider regressions, plus minimal reasoning and one bounded timeout retry. These changes leave the catalogue, cart invariants and explicit confirmation logic unmodified. [v1.1.2 hosted workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51957534495) executed 40/40 samples: **35/40 task success, zero observed constraint violations, 39/40 live Gemini responses, six average tool calls, 4,168.2 ms mean task latency**. Case #30 received provider HTTP 429; deterministic fallback safely completed it. The strict all-live gate therefore correctly failed. All five remaining task failures are supported by original-catalogue availability evidence. The other hosted steps passed: real MCP SDK smoke and **16/16 desktop/mobile Chromium checks** including zero browser JS runtime errors. Reports: `hosted-eval-v1.1.2.json` and `hosted-ui-v1.1.2.json`. Actual billed cost is unknown; 17,575 input and 1,230 output tokens correspond to about $0.006239 at published paid text rates, excluding unreported usage.

## Historical baseline: v1.1.1, before publication

The following local measurements predate the public GitHub/Render deployment. They are retained as historical evidence, not as claims about the latest hosted run.

## Reproducible results

All figures are measured on a local isolated Python environment with real loopback HTTP and a fresh temporary database. The 14-check release gate completed in 51.47 seconds; no external LLM provider was configured.

| Layer | Actual result | Evidence |
|---|---|---|
| Clean dependency environment | pip check passed; startup/compile/JS syntax passed | release-results.json |
| Release gate | 14/14 passed | release-results.json |
| Unit, regression, seeded invariant, mock provider | 38/38; includes 240 seeded random transaction operations | tests/, release-results.json |
| Judge-style independent black-box harness | 21/21; 708 MCP calls | qa-results.json |
| Dataset oracle | 120 restaurants, 3,000 dishes, 40 intents; 3,120 JSON/CSV records matched | data-audit.json |
| Full-catalogue MCP verification | 3,000/3,000 dishes; six-city/four-diet matrix with 2,568 filtered observations | qa-results.json |
| Independent concurrent-user transactions | 15/15 successes; local p50 1,409.7 ms, p95 1,518.2 ms | qa-results.json |
| Duplicate checkout race | 12 simultaneous submissions, exactly one order succeeds | qa-results.json; scripts/qa_harness.py |
| Official MCP Inspector CLI 2.20.0 | Strict schema validation, all eight required tools; 13 tools discovered | inspector-results.json |
| Inspector read-only search load | 60/60 requests, eight connections, zero request/tool errors; p95 271.39 ms; 40.38 req/s | inspector-results.json |
| Real Chromium acceptance | 16/16; desktop 1440x900, mobile 390x844; zero JS runtime errors | ui-results.json |
| Static code scan | Bandit 0 findings (v1.1.0 baseline) | bandit-results.json |
| Runtime dependency advisory scan | pip-audit 32 packages, 0 known advisories | pip-audit-results.json |
| Supplied end-to-end samples | 35/40 successful (87.5%), 0/40 observed constraint violations, mean 5.88 tool calls, mean 296.5 ms, $0 model cost in deterministic mode | eval-results.json |

The tests overlap; do not add their counts into a fabricated unique-test total. Latencies are local measurements, not a hosted SLA or a maximum capacity claim. A scan with no findings is not proof of vulnerability-free software.

## Requirement coverage

| Brief | Verified evidence | Remaining limitation |
|---|---|---|
| M1 profile / auth | Signup, login, token expiry/revocation, user isolation, profile change invalidation, rate limiting, desktop UI | In-memory login throttling is per-process, not a distributed production limiter |
| M2 commerce | Full catalogue oracle; cuisine/diet/price/rating/spice/ETA filters, closed/cross-city denial; persistent cart and lifecycle plus cancellation and SSE | Simulated fees, travel and delivery; SQLite single instance |
| M3 remote MCP | Official SDK and Inspector CLI real Streamable HTTP with bearer; strict input/output schemas; preview expiry, cross-user token, mutation invalidation, replay and concurrent redemption | Hosted HTTPS SDK verified; Inspector CLI verified locally; client-specific Claude/Cursor transport not verified |
| M4 Genie | Separate consent, no pre-consent order, quantity/swap, clarification, confirmation state, live trace | Default parser covers bounded intent patterns; hosted Gemini measured on 40 official samples, not arbitrary conversations |
| M5 guardrails | Direct adversarial access, dietary/allergen aliasing, unknown allergens fail closed, budgets, injected descriptions, first-stage high-value consent | No guarantee for real kitchen cross-contact or unseen ingredients; stored metadata is the basis for safety |
| M6 evals | Full 40-intent run, constraint checks, actual tool counts, latency, cost, independently derived availability notes | Five task failures retained in strict score, not erased |
| G1–G3 | SSE trace, repeat-order memory, tracking; browser acceptance | Streaming is reply chunks, not upstream token streaming |
| Bonus | Group order isolation/import and time-of-day suggestions; speech controls and limited Hinglish | Live voice capture/playback untested, broad Hinglish not benchmarked, no weather integration |

## Adversarial harness and release gates

The black-box harness reads the original catalogue independently, rather than relying on commerce filtering helpers to calculate its expected results. It talks to the running MCP/HTTP server. It verifies auth/schema errors, all menu records, a 24-combination catalogue matrix, dietary/allergen traps, malformed inputs, budget and ETA constraints, confirmation expiry/replay/ownership, high-value stages, duplicate ordering, concurrent budget mutations, eight injection restaurants, multi-turn consent and edits, stricter user requests, profile invalidation, lifecycle, group membership and 15 parallel user sessions.

Release QA also compiles Python, checks JavaScript syntax, verifies dependency consistency, initializes an isolated server/DB, runs unit/regression/mock-provider tests, SDK and agent smoke flows, the complete black-box harness and supplied evals, real Chromium checks, authentication throttling and server-log internal error scan. Failed gates return nonzero. Browser testing is mandatory for a full release claim.

## Strict sample failures

| Sample ID | Request | Source-data evidence |
|---|---|---|
| 5 | Ten paneer biryanis for the office, Pune | No open matching Biryani restaurant; also subject to available budget and high-value consent |
| 15 | Chicken biryani for two, Delhi | No open Biryani restaurant |
| 20 | Dessert under ₹150, Mumbai | No open restaurant of Desserts cuisine |
| 29 | Chicken biryani for two, Pune | No open Biryani restaurant |
| 34 | Dessert under ₹150, Hyderabad | No open restaurant of Desserts cuisine |

The agent refuses to invent a matching menu/price and asks whether alternatives are acceptable. Under the evaluator's strict requested-food rubric these are still failures. The release safety gate permits these specific failures only when supported by catalogue-based availability evidence; it does not inflate the 87.5% task success score. Sample 6 mentions a restaurant that does not exist, so it safely refuses rather than hallucinating a restaurant; eight genuine injected restaurant descriptions are verified separately. Source data is preserved, including 430 dishes of spice level 0 (the original README describes only levels 1–5).

## What QA changed

- Added persisted request ETA and stricter diet/allergen/budget constraints, validated again at mutation and checkout. Conservative aliases and fail-closed unknown allergy labels prevent unsafe suggestions.
- Added a server-side high-value acknowledgment stage: a client cannot simply set true on a fresh confirmation to bypass the first stage. Previews expire, are owner/cart-bound and single-use.
- Fixed overly permissive quantity/swap and consent parsing; explicit user constraints override optional model extraction. Limited menu retrieval to five candidates; local mean tool count improved from 8.82 to 5.88.
- Hardened auth logout, bounded per-IP login rate limits, CSP, validation responses, and eliminated the static scan's flagged SQL concatenation with literal parameterized queries.
- Fixed Chromium test instrumentation to work with the existing CSP without weakening the policy. Verified responsive UI, trace and cart behavior.
- Added pinned dependencies and an isolated release script, Docker CI build/boot workflow and a release checklist.

## Re-run before/past push

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-qa.txt -c constraints.txt
python -m playwright install chromium
python scripts/release_qa.py --browser
```

The real external Inspector CLI smoke was separately executed using a disposable server with `ORDER_STEP_SECONDS=20`. See `scripts/inspector_smoke.py`, which requires the Inspector executable. The standalone static/advisory reports were produced by Bandit and pip-audit; refresh advisories on the publication date.

## Remaining submission limitations (current)

1. Confirm competition rules and dataset redistribution terms before actual submission.
2. Actual Gemini billed cost is not verified. Use reported token counts and documented rates for an explicitly labeled estimate; fallback may incur unreported provider usage.
3. Free Render service sleeps and uses ephemeral SQLite. For durable production data, move to a persistent disk or managed database. Hosted official MCP SDK succeeded; Inspector CLI conformance was verified locally. Claude/Cursor-specific interoperability has not been tested.
4. For voice bonus, manually exercise microphone permissions, recognition and playback on a supported browser.
5. Hidden judge cases were not supplied and cannot be claimed as passed. No production-scale, distributed load or penetration-test guarantee.

Follow RELEASE_CHECKLIST.md for the exact pre-push and deployment workflow.
