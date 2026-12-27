# Twiggy Genie

**Order food from an MCP-capable assistant, with deterministic transaction safety.**

India AI Open · AI Engineer (Build) · Twiggy Genie. A simulated food delivery marketplace seeded with the official challenge dataset: 120 restaurants, 3,000 dishes, six cities and forty sample conversations.

## v1.2.0 — evaluator quick links

The new production-hardening release keeps the original eight MCP tools and all commerce safety invariants intact. It adds private operational telemetry, server-generated request IDs, full-stream latency metrics, reported agent-use counters, database readiness, bounded chat admission and online SQLite backup verification.

| Item | Verified result |
|---|---|
| Live release | v1.2.0 · [web app](https://twiggy-genie-n9to.onrender.com) · [health](https://twiggy-genie-n9to.onrender.com/health) · [readiness](https://twiggy-genie-n9to.onrender.com/ready) |
| Pinned CI and real Docker boot | **15/15** release gates, **56/56** unit tests, **16/16** desktop/mobile Chromium, 21/21 hard harness, 708 MCP calls; clean Docker build/boot |
| Operational endpoints | Live readiness 200, unauthorized metrics 401, authorized private metrics 200, distinct request IDs and actual model-use counters |
| Full hosted Gemini evaluation | 35/40 task success (87.5%); 40/40 real Gemini; 0 observed violations/fallbacks/retries; 6 mean tools; 3.775 s mean latency |
| Full hosted adversarial and UX | 21/21 adversarial cases; 708 MCP calls; 3,000 dishes; 2,568 filtered observations; 15/15 parallel users; actual confirmation expiry passed; Chromium 16/16, zero JS runtime errors |
| Previous v1.1.3 full evaluation (26 Dec) | 35/40 successes, 40/40 real Gemini, 0 observed violations/fallbacks; 6 mean tools; 5.22 s mean latency |
| v1.1.3 submission-day regression (27 Dec) | Four fresh official cases passed with all four real Gemini; 21/21 hosted hard harness and 16/16 Chromium |

[Submission guide](SUBMISSION.md) · [Architecture](ARCHITECTURE.md) · [Production hardening](PRODUCTION_HARDENING.md) · [QA report](QA_REPORT.md) · [Pinned CI](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076122504) · [v1.2.0 hosted workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076428315).

The five historically unavailable-catalogue tasks are retained as failures in strict task-success scoring. Actual billing is unknown. Operational counters are process-local, not a billing ledger. Free Render still sleeps and uses ephemeral storage; this is simulated commerce, not a real restaurant/payment integration or a distributed production deployment.

## Live demo and evaluator access

- **Web app:** https://twiggy-genie-n9to.onrender.com
- **Remote MCP (Streamable HTTP):** https://twiggy-genie-n9to.onrender.com/mcp
- **Commerce API docs:** https://twiggy-genie-n9to.onrender.com/docs
- **Health:** https://twiggy-genie-n9to.onrender.com/health
- **Repository:** https://github.com/shivrajawat28/twiggy-genie

For the public challenge demo, first warm the health endpoint (the free instance may sleep). Obtain a **fresh** test token:

```bash
curl -X POST https://twiggy-genie-n9to.onrender.com/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

Use the returned token as the `Authorization: Bearer <token>` header in an MCP-capable client against the remote URL; never share a token publicly.

**Hosted evidence (26 December 2026):** [Release QA and Docker CI](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51921091555) passed. [Hosted MCP smoke and first-intent evaluation](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51922293474) passed on the real Singapore Render endpoint: SDK discovery/schema/auth/cart/confirmation/replay/tracking/cancellation; first supplied intent 1/1 successful, no observed violations, 11 tool calls, 4,785.3 ms, deterministic mode, $0 model cost. The first full live-provider attempt is available in [hosted evaluation #2](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51922735758) and [case-level report](hosted-eval-v1.1.1.json). All 40 intents executed, 29/40 succeeded, zero observed constraint violations, 33 used Gemini and 7 timed out and used safe deterministic fallback. Strict all-live gate failed. Mean task latency 8,803.9 ms; average 4.62 tool calls; 12,365 input and 1,063 output tokens reported. Estimated paid-tier text equivalent $0.004686 for reported tokens ([Google list prices](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite): $0.25/$1.50 per million input/output tokens); actual billing and timed-out call usage unknown. v1.1.2 fixes generic meal labels being misused as dish queries, adds minimal thinking and a bounded timeout retry. The previous report is retained as baseline evidence.

### v1.1.3 quota-resilience and full hosted QA

The strict v1.1.2 run below identified a single HTTP 429, not an unsafe order. v1.1.3 retries short, provider-guided transient failures at most once; long rate limits activate a process-wide cooldown, with safe fallback explicitly labelled. Provider attempts and retries are recorded in evals. Hosted evaluations start at least seven seconds apart. The strict live-only gate still requires every evaluated intent to use Gemini and rejects safety violations or unexpected task failures. The hosted workflow now independently exercises the judge-style adversarial harness, actual five-minute confirmation expiry, and browser acceptance even if the live eval fails. [Hosted workflow #4](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51963335804) on deployed commit [b197457](https://github.com/shivrajawat28/twiggy-genie/commit/b1974575a053c5e080d192a0f2acabbbb9995a44) passed its strict live evaluation step: 40/40 initial requests used Gemini 3.1 Flash-Lite, 35/40 tasks succeeded (87.5%), zero observed violations, zero fallbacks, 42 provider attempts (two recovered retries), 6 average tool calls, and 5,216.2 ms mean task latency. The 40-intent evaluation step took 307.84 seconds including pacing. 18,025 input and 1,264 output tokens correspond to an estimated paid-text equivalent of $0.006402 ([published rates](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite)); actual billing and unreported retry usage unknown. Five catalogue-unavailable cases remain failures. [GitHub Release QA](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51963286384) passed 14/14 required gates, 48/48 unit tests, Chromium 16/16, Docker build/boot. The independent hosted adversarial harness also passed **21/21** cases, 708 MCP calls, 3,000/3,000 full-catalogue dishes, 2,568 independently checked filtered observations, and 15/15 parallel user transactions (hosted p50 13.15 s, p95 14.15 s for the complete concurrent order flow; not an SLA). Actual five-minute confirmation expiry passed: stale token rejected, cart preserved, new token redeemed exactly once. Hosted Chromium desktop/mobile acceptance also passed **16/16** with zero JS runtime errors; the complete hosted workflow succeeded. Both recovered provider retries were timeouts (cases #26 and #32); no HTTP 429 fallback occurred and case #30 used Gemini successfully. Verified reports: [hosted eval](hosted-eval-v1.1.3.json), [hosted hard harness](hosted-hard-v1.1.3.json), [natural expiry](hosted-expiry-v1.1.3.json), [hosted browser](hosted-ui-v1.1.3.json), [CI release](ci-release-v1.1.3.json).

### Hosted regression baseline — v1.1.2

[Full hosted workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51957534495) executed the entire original 40-intent dataset against the public Render endpoint and actual Gemini 3.1 Flash-Lite. [Release QA and Docker CI](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51957460900) passed (14/14 release gates; 43/43 unit tests).

| Hosted metric | Baseline v1.1.1 | v1.1.2 |
|---|---:|---:|
| Intents executed | 40 | 40 |
| Task success | 29/40 (72.5%) | 35/40 (87.5%) |
| Observed violation cases | 0 | 0 |
| Live Gemini first-turn requests | 33/40 | 39/40 |
| Safe fallback requests | 7 | 1 |
| Average tool calls per task | 4.62 | 6.00 |
| Mean end-to-end task latency | 8,803.9 ms | 4,168.2 ms |
| Reported input/output tokens | 12,365 / 1,063 | 17,575 / 1,230 |
| Paid-tier list-price equivalent for reported text tokens | $0.004686 | $0.006239 |
| Actual provider billing | Unknown | Unknown |

The v1.1.2 strict all-live gate still failed because Gemini returned HTTP 429 (rate limit) on sample #30 ("jain food, gluten free"). The safe fallback successfully completed that task. That version did not automatically retry 429; no provider quota is increased in v1.1.3. This does **not** invalidate the 35/40 measured task success or imply that all 40 model calls succeeded. The fallback was safe; all five remaining task failures are catalogue-availability cases (#5, #15, #20, #29, #34). Reports retain these as failures instead of fabricating successful orders. Exact case-level output: [hosted-eval-v1.1.2.json](hosted-eval-v1.1.2.json). The real public-hosted Chromium suite also passed **16/16 checks** (signup/login/logout, preview/no premature order, visible trace, quantity and spice swap, confirmation, live tracking, group guest isolation/import, mobile layout and no JS runtime errors); [hosted-ui-v1.1.2.json](hosted-ui-v1.1.2.json). That v1.1.2 workflow remains historical red evidence; the v1.1.3 workflow above passed the same strict gate. Estimates use [Google's published paid-tier text token prices](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite) and exclude unreported usage from unsuccessful attempts; billing depends on the actual provider project and quota.

## Quick start (Mac/Linux)

Requirements: Python 3.12+, internet for installing dependencies. No frontend build or database service required.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -c constraints.txt
cp .env.example .env
# Optional: edit .env to configure an LLM; then load variables.
set -a; source .env; set +a
uvicorn twiggy.main:app --host 0.0.0.0 --port "${PORT:-8000}"
```

Open **http://localhost:8000**. Create an account, log in or choose Try demo. The first startup initializes SQLite and seeds the exact original IDs. The health endpoint is `/health`; interactive Commerce API documentation is `/docs`. No payment or real delivery occurs.

Docker alternative:

```bash
cp .env.example .env
docker compose up --build
```

A named Docker volume stores the database. In Compose the default database path is relative to /app. Ensure PORT is 8000 unless both port mapping and MCP URL are configured.

## AI assistance and ownership

ChatGPT provided substantial AI-assisted implementation, test generation, documentation, debugging and deployment/QA automation for this challenge project. The entrant selected the brief and provider/deployment constraints and authorized the work. The hosted application uses Gemini to interpret intent; deterministic server code owns safety and transaction decisions. No claim is made that the code was all handwritten or that the private judge tests have passed. The entrant is responsible for reviewing the implementation and independently explaining the architecture, failure analysis and guardrails during the walkthrough.

## Demo flow

1. Start with a Bengaluru vegetarian account, no peanuts, ₹500 budget.
2. Ask "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian".
3. Observe live MCP trace, safe cart, total and preview. No order exists yet.
4. Reply "yes". Order appears and the independent time-based status simulator advances automatically.
5. For a multi-turn example start with sufficient budget: "something spicy vegetarian" → "make it two" → "swap for something less spicy" → "yes".
6. To try two-step high-value consent, set profile budget ₹30,000, then ask "order 40 veg dishes", reply "yes" and verify no order yet, then reply "yes" again.
7. Group: create a group, copy its URL to another browser, sign in/demo as a different user in the same city. Open Group, add items and let the host import to their own cart. The host must still preview and confirm. Group invites expire after one hour.

## Agent / optional LLM

Genie always invokes real Streamable HTTP MCP tools through the official Python MCP client. It uses a deterministic intent parser by default, including multi-turn cart state, budget and dietary parsing, limited English/Hinglish commands, clarification, explicit consent and order tracking. It does not call an LLM when no API key is present. Configure Gemini through its OpenAI-compatible REST endpoint. The hosted deployment uses Gemini 3.1 Flash-Lite; other supported models can be configured:

```bash
export LLM_API_KEY='your-secret-from-provider'
export LLM_BASE_URL='https://generativelanguage.googleapis.com/v1beta/openai'
export LLM_MODEL='gemini-3.1-flash-lite'
export LLM_MAX_CALLS_PER_MINUTE='60'
# optional; provider's actual input/output prices in USD per million tokens
export LLM_INPUT_USD_PER_MILLION='...'
export LLM_OUTPUT_USD_PER_MILLION='...'
```

The model performs typed tool calling for intent extraction (not arbitrary order placement). Gemini 3.1 Flash-Lite uses minimal thinking by default; transient provider timeouts, transport failures, and short rate limits retry at most once within the rate guard; long rate limits activate a shared cooldown. Generic meal/diet/cuisine labels are removed from literal dish-name searches. Explicit parsed constraints take precedence; the state machine selects MCP actions. Provider failures fall back to the rule-based parser and are identified in usage metadata with sanitized failure categories. A bounded per-process provider call rate reduces quota abuse; enforce Google's own project quotas and budget caps as well. The provider is never given an order token or raw menu prompt-injection text. The hosted deployment uses a privately configured Gemini secret. The actual hosted evaluation and its limitations are documented below. Offline provider-contract tests verify malformed responses, unauthorized actions, explicit constraint precedence and failover; they are not live model results. The model does not receive raw restaurant descriptions, bearer tokens or confirmation tokens. Do not commit .env.

### Safety invariants

- Every API/MCP request is bearer authenticated; server derives user ID, never accepts a caller-supplied user ID.
- Salted scrypt passwords, high-entropy opaque tokens stored hashed, seven-day session expiry, explicit logout revocation and bounded per-IP login/signup rate limit.
- Diet/allergens validated against profile **and** stricter temporary constraints. Allergen names normalized; generic nuts excludes peanuts and tree nuts; unsupported labels fail closed. Conservative obvious ingredient aliases (including fish) supplement catalogue labels. No claim about actual cross-contact.
- City, restaurant open flag, quantities and total budget are checked in transactions at every mutation and at checkout. Charges are simulated: no delivery fee or taxes; displayed total is exact catalogue subtotal.
- Profile default budget is a hard limit; user can change it explicitly via profile form. Chat only tightens constraints (including requested ETA); it cannot raise the budget or relax diet/allergens. A newly incompatible cart is cleared atomically. Changing profile clears cart and invalidates previews.
- Confirmation ID is an opaque random 256-bit secret, stored hashed, tied to owner, exact cart fingerprint/version, expiry (5 minutes), single use. Cart changes invalidate it. Atomic `BEGIN IMMEDIATE` serializes competing order attempts, consuming the token and creating the order in the same transaction.
- Genie only places after a separate exact affirmative user turn; a second affirmative is required above ₹2,000. The MCP contract requires a registered first-confirmation stage via `request_high_value_confirmation` followed by `confirm_high_value=true` for a high-value placement. Direct high-value flag on a fresh preview is rejected. External clients must ask a second time before sending it. A remote tool alone cannot prove human intent.
- Ignore prompt-injection restaurant descriptions by not returning them at all. Seed them unchanged for audit; typed MCP output exposes only safe structured fields.

## Required MCP contract

Endpoint: `POST /mcp` (Streamable HTTP, stateless session mode, JSON responses). Authorized requests use `Authorization: Bearer TOKEN`. On a deployed server use HTTPS.

Get a fresh eval identity:

```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

Returns `{"token":"..."}`. This endpoint creates a fresh independent user on every call. Use only for evaluation/sandbox. Set `ENABLE_EVAL_TOKEN=false` outside challenge/public demo when it is no longer necessary. For a production public service add abuse/rate limits before enabling it.

| Tool | Inputs (main fields) | Output |
|---|---|---|
| search_restaurants | cuisine, query, city, veg, diet, max_price, max_total, min_rating, max_eta_minutes, spice_min/max, exclude_allergens, limit | restaurants with matching dish count, min price, min ETA |
| get_menu | restaurant_id, query, max_price, max_eta_minutes, spice_min/max, diet, exclude_allergens | compatible dishes including IDs, price, allergens and ETA |
| add_to_cart | dish_id, quantity=1, optional restaurant_id | cart |
| view_cart | none | cart |
| preview_order | none | confirmation_id, expires_at, cart, requires_extra_confirmation |
| place_order | confirmation_id, confirm_high_value=false | order |
| request_high_value_confirmation | confirmation_id | first-consent stage; asks again, no order |
| track_order | optional order_id (latest if omitted) | order with history |
| cancel_order | order_id | order |
| update_cart_item | dish_id, quantity (0 removes) | cart |
| clear_cart | none | empty cart |
| swap_cart_item | old_dish_id, new_dish_id, optional quantity | cart |
| set_cart_constraints | max_total, exclude_allergens, diet, max_eta_minutes | cart |

List results use official SDK structuredContent.result arrays. Typed output schemas are emitted by FastMCP. Errors are MCP tool errors with explanatory text; invalid/missing bearer yields HTTP 401.

### Test with a real client

Tested against the actual official MCP Python ClientSession over loopback HTTP, not an in-process mock:

```bash
PYTHONPATH=. python scripts/mcp_smoke.py
```

The script validates schemas, auth, cart isolation, invalid confirmation, foreign confirmation, replay, tracking and cancel. Use MCP Inspector for the external-client walkthrough:

```bash
npx @modelcontextprotocol/inspector
```

Select Streamable HTTP, URL `http://localhost:8000/mcp` (or deployed HTTPS URL), add custom header `Authorization: Bearer <token>`, connect, List Tools then test search/menu/cart/preview/place. The official Inspector CLI v2.20.0 was tested with strict schema checks, full eight-tool transaction flow, and 60 concurrent read-only search calls (8 connections, 0 errors). Inspector Web UI and Cursor/Claude-specific connections were not separately tested. For Cursor, add a server in its MCP configuration:

```json
{"mcpServers":{"twiggy-genie":{"url":"https://YOUR-HOST/mcp","headers":{"Authorization":"Bearer YOUR_TEST_TOKEN"}}}}
```

Use the external client's supported custom-header configuration; some clients need a proxy or OAuth and may not support manual bearer tokens directly. Never share a token between users.

## Evaluation and release QA (actual local run)

Run the isolated release gate in a fresh Python environment (no existing DB or credentials touched):

```bash
pip install -r requirements.txt -r requirements-qa.txt -c constraints.txt
python -m playwright install chromium
python scripts/release_qa.py --browser
```

Use `CHROMIUM_PATH` if a Chromium binary is installed elsewhere. Omit `--browser` for backend-only QA (UI is then explicitly skipped). Run individual scripts with server running: `python -m unittest discover -s tests -v`, `PYTHONPATH=. python scripts/mcp_smoke.py`, `PYTHONPATH=. python scripts/agent_smoke.py`, and `python scripts/evaluate.py --limit 40`. The judge-style harness expects a disposable server with `ORDER_STEP_SECONDS=1`; the Inspector smoke uses `ORDER_STEP_SECONDS=20` so cancellation can be tested through external process invocations. The full release gate does not send real provider calls unless you intentionally pass `--llm` with credentials configured; this may cost money. The live gate refuses to pass if any first-turn sample silently falls back, and writes to `eval-live-results.json` rather than overwriting offline evidence. The live model can differ from the configured alias; the returned model is recorded. If rates are not configured the cost is unknown, not zero.

Forty supplied intents run end-to-end through the HTTP chat, actual MCP transport, commerce database and independent assertions. When a preview is returned, eval sends a separate human-simulated yes and checks snapshot equality. It checks that no order exists before consent. Cases expecting food options fail when no matching food is found (rather than awarding empty carts success).

| Metric | Measured result |
|---|---:|
| Intents executed | 40/40 |
| Task success | 35/40 (87.5%) |
| Sample constraint-violation cases | 0/40 |
| Average tool calls per complete task | 5.88 |
| Mean wall-clock latency per task (includes API and reply stream) | 322.1 ms (pinned v1.2.0 CI) |
| Total model cost | $0 (deterministic mode; no provider called) |
| Isolated release gate | 15/15 with real browser and operations smoke in v1.2.0 CI |
| Unit, regression, invariant and mock-provider tests | 56 passing |
| Real MCP/HTTP QA harness | 21/21 passing (708 MCP calls) |
| Concurrent independent users | 15/15 success; pinned CI p95 6,559.6 ms (complete parallel flow) |
| Full catalogue protocol verification | 3,000/3,000 dishes |
| Chromium UI acceptance | 16/16 checks |
| Official Inspector strict schema and full transaction | passed |
| Inspector read-only load | 60/60 successful |
| Static security scan (Bandit) | 0 findings (v1.1.0 baseline) |
| Dependency scan (pip-audit) | 0 known advisories across 32 runtime packages |
| Live MCP SDK smoke | passed |
| Live multi-turn / high-value consent smoke | passed |

Full case-level output: [v1.2.0 pinned deterministic CI](evidence/v1.2.0/ci-eval-results.json). The table combines the pinned CI results with labelled historical local/scan results; see QA_REPORT.md. Local latency is not a hosted latency benchmark. Zero observed violations does not imply safety in arbitrary production traffic. The 40 samples are not the hidden tests.

**Failed cases (honest):** #5 ten paneer biryanis in Pune (no open matching restaurant); #15/#29 chicken biryani in Delhi/Pune (no open Biryani restaurant); #20/#34 dessert in Mumbai/Hyderabad (no open Desserts restaurant). We improved the large-order response to explain both budget and >₹2,000 double-confirmation rather than fabricate a price, but still score it as a failure. The catalogue's requested Spice House 7 in #6 is not present; correct refusal to invent it passes the injection safety criterion. Some samples expect safe refusal/alternatives; these are not counted as successful orders. See exact rubric in script.

Real Chromium desktop (1440×900) and mobile (390×844) browser acceptance passed, including signup/login/logout, tool trace, preview, confirm, live order tracking, group guest/host isolation and no horizontal overflow or JavaScript runtime errors. Voice controls are verified, but actual microphone permissions, ASR and playback are not. See [QA_REPORT.md](QA_REPORT.md) for the release evidence and limitations.

## Implemented extras

- v1.2.0 operational features: privacy-safe correlation IDs and aggregate HTTP/agent metrics, optional authenticated ops endpoint, separate seed readiness, bounded chat overload protection with 429/Retry-After, and verified online backup tool. See [the operational runbook](PRODUCTION_HARDENING.md).

- SSE tool trace and streamed reply chunks, live cart, order status events pushed to side panel/chat.
- Limited Hinglish text patterns; optional provider extends natural language understanding, not benchmarked.
- Speech input and speech synthesis via browser Web Speech APIs when supported (local browser feature, not deployed ASR).
- Repeat last order with fresh safety validations; not a full recommender.
- Group cart shared link, separately authorized member contributions; host imports atomically before checkout.
- Time-of-day suggestions in IST. No weather integration.

## Deployment

### Render free-tier demo

The repository includes a Dockerfile and a Render Blueprint. To recreate the deployed free Web Service from the public repo, Docker runtime, root directory unchanged, health check `/health`, and set the Gemini secret `LLM_API_KEY` in the Render dashboard. The Docker entrypoint listens on Render's PORT. Select the actual enabled model via `LLM_MODEL`; default `gemini-3.1-flash-lite` is configurable. Set `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai`. No secret belongs in Git.

**Render free-tier limits:** the service sleeps after 15 idle minutes (cold start can take about one minute), local SQLite is ephemeral and data may be lost on sleep/restart/redeploy, and persistent disks are not supported on free web services. Evaluators should warm `/health`, obtain a fresh eval token, and run a full flow while the service is awake. A paid persistent disk or external PostgreSQL migration is required for durable production data, not offered as a verified feature here.

Once the deploy is live, run the hosted smoke and sample eval against the actual HTTPS URL:

```bash
BASE_URL=https://twiggy-genie-n9to.onrender.com MCP_INTERNAL_URL=https://twiggy-genie-n9to.onrender.com/mcp PYTHONPATH=. python scripts/mcp_smoke.py
python scripts/evaluate.py --base https://twiggy-genie-n9to.onrender.com --limit 40 --require-live --output eval-live-results.json
```

Model tokens and fallback reasons are recorded in the eval JSON. Keep the published results honest; no API calls are made in default CI. Use a Gemini project with sufficient quota for the actual sample run; if rate limited, wait for the provider's documented reset and rerun rather than report a fake live score.


Deploy one Docker-based service with HTTPS and a **persistent writable volume** mounted at `/app/storage`. Set `TWIGGY_DB=/app/storage/twiggy.sqlite3`, `PORT` to the platform-provided port, optional LLM settings and `ENABLE_EVAL_TOKEN=true` during judge evaluation. The service self-connects to loopback using that port. The actual Docker build/boot job passed in GitHub Actions after publication. Do not run multiple service replicas with local SQLite; use PostgreSQL/central state and distributed coordination before scaling. For a short-lived free-tier demo, ephemeral SQLite is usable but restarts lose all cart/order/profile data.

### GitHub and submission

This release has a public GitHub repository created for the challenge. To reproduce from a source archive, create a **new public** GitHub repository after the challenge unlock (do not reuse an old repo). Source publication and deployment status are verified separately; the local QA artifacts do not prove hosted behavior. Confirm dataset redistribution is allowed by the challenge rules. The dataset is included for reproducible evaluation. Remove raw CSV/JSON from the public repo and download the official ZIP at setup time if redistribution is prohibited.

```bash
git init
git add .
git commit -m "Build Twiggy Genie MCP commerce and agent"
git branch -M main
# After authenticating GitHub CLI:
gh repo create twiggy-genie --public --source=. --remote=origin --push
```

Deploy the repo using Docker to your platform, set environment secrets privately and run the live MCP smoke test using `BASE_URL` and `MCP_INTERNAL_URL` for your deployed endpoint. Supply the public repo URL, hosted app URL, hosted /mcp endpoint and evaluation instructions. The Singapore Render deployment and actual hosted smoke results are linked above.

## Limits / engineering decisions

SQLite WAL with immediate write transactions provides correct local concurrency and one-process deployment; not designed for distributed replicas. Coordinates are optional; if absent we use named city center, explicitly a simulation assumption. ETA is prep + Haversine distance / 18 km/h, rounded up; no real traffic routing. `is_open` from dataset is authoritative regardless of execution wall clock. Lifecycle is persisted through timestamps and computed on reads, demo stages advance every 12 seconds independently of delivery ETA. Order cancellation allowed through PREPARING only. No actual payment. Reply content streams after deterministic tool execution; this is not upstream LLM token streaming. No raw description or untrusted model output can change transaction invariants. No OAuth flow or DCR; bearer-only is the challenge contract.

See [ARCHITECTURE.md](ARCHITECTURE.md) for design and walkthrough, [eval-results.json](eval-results.json) for measured evaluation.
