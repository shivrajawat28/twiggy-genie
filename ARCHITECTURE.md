# Twiggy Genie — architecture & walkthrough

## System diagram

```mermaid
flowchart LR
    Browser[Genie Web UI] -->|Auth + SSE chat| FastAPI
    External[Cursor / MCP Inspector] -->|Bearer /mcp| MCP[Official FastMCP server]
    FastAPI --> Admission[Bounded chat admission]
    Admission --> Agent[Genie intent + workflow]
    Agent -->|typed intent extraction| LLM[Gemini 3.1 Flash-Lite]
    Agent -->|real ClientSession HTTP| MCP
    FastAPI --> Commerce[Commerce services]
    MCP --> Commerce
    Commerce --> DB[(SQLite WAL)]
    Commerce --> Simulator[Timestamp status simulator]
    FastAPI --> Ops[Private operational metrics / readiness]
    DB --> Snapshot[Verified online SQLite snapshot]
    Browser -->|SSE live tracking| FastAPI
```

FastAPI and FastMCP share one process/port and storage; they are logically separate layers. MCP server never trusts the caller to supply user identity. Browser talks to HTTP REST for authentication and cart display; all Genie ordering actions go through the actual MCP transport.

## Module guide

| Module | Responsibility |
|---|---|
| twiggy/models.py | Pydantic typed profile, menu, cart, preview, order models |
| twiggy/db.py | schema migration/seed, transactions, credential hashing, session and chat state |
| twiggy/commerce.py | exact filters, constraints, atomic mutation, confirmation, order simulator |
| twiggy/mcp_server.py | official MCP SDK tool definitions, typed schemas |
| twiggy/client.py | asynchronous official HTTP MCP client |
| twiggy/agent.py | optional LLM structured intent + deterministic router, consent state |
| twiggy/groups.py | invite-scoped group order suggestions and owner-only import |
| twiggy/main.py | REST, middleware, readiness, chat stream, static web app, live order events |
| twiggy/ops.py | Server-generated request correlation IDs, bounded aggregate telemetry, admission/overload protection |
| scripts/backup_db.py | Online SQLite backup, integrity verification, exclusive private snapshot creation |
| static/ | responsive HTML, CSS and vanilla JavaScript; no frontend build |
| scripts/ | measured eval, real MCP smoke, multi-turn smoke and optional browser QA |
| tests/ | safety, auth, isolation, transaction and simulation unit tests |

## Data model

```mermaid
erDiagram
 USERS ||--o{ TOKENS : owns
 USERS ||--o{ CART_ITEMS : owns
 USERS ||--o{ CONFIRMATIONS : previews
 USERS ||--o{ ORDERS : owns
 USERS ||--o| CHAT_STATE : stores
 USERS ||--o| CART_CONSTRAINTS : applies
 RESTAURANTS ||--o{ DISHES : serves
 DISHES ||--o{ CART_ITEMS : selected
 USERS ||--o{ GROUP_ORDERS : hosts
 GROUP_ORDERS ||--o{ GROUP_ITEMS : contains
 USERS ||--o{ GROUP_ITEMS : contributes
```

Stable restaurant/dish identifiers use the supplied dataset. Raw records stored as JSON with indexed restaurant city and dish restaurant_id; app exposes validated typed projections. Orders store immutable price/item/address snapshot. User profile stored as validated JSON. All bearer and invite secrets stored hashed (except temporary chat pending confirmation, held only in private database session state). Group members cannot access personal carts or orders. No shared account token.

## Confirmation state machine

```mermaid
stateDiagram-v2
 [*] --> Explore
 Explore --> Cart: matching dish and valid constraints
 Cart --> Preview: preview_order
 Preview --> Cart: change quantity or swap
 Preview --> Explore: decline / clear
 Preview --> Placed: separate yes; valid token and total <= 2000
 Preview --> ExtraConsent: separate yes; server registers high-value stage
 ExtraConsent --> Placed: second yes; token still valid
 Preview --> Rejected: expired stale foreign or replayed token
 ExtraConsent --> Rejected: expired stale foreign or replayed token
 Placed --> [*]
```

Confirmation: generate opaque random token in server; persist SHA-256 digest, user ID, cart version, serialized cart SHA-256, expiry and consumed bit. Begin immediate write transaction; validate token, current cart, profile/diet/allergen, budget and availability, extra confirmation (server-recorded first-stage acknowledgement, then explicit second flag); insert exact order snapshot, consume confirmation, reset cart and increment version atomically. No client-side mutation can bypass server revalidation. Two concurrent requests get serialized; only one can consume a token. A cart version change after preview invalidates even otherwise correctly formed token.

External MCP clients are responsible for human consent (a tool call cannot prove human confirmation). Genie additionally gates placement in application state; an LLM never gets a direct opportunity to place an order. In production, a separate human-controlled signed confirmation channel would further strengthen this limitation.

## Agent ask vs act

- Explicit narrow constraints → search accessible restaurants → inspect typed menus → rank matching dishes → validated mutation → preview → wait.
- Ambiguous request (e.g. something nice) or missing context (make it two on empty cart) → ask one targeted question.
- Unavailable requested dish → report no match, ask before substitution.
- Allergens/diet conflict → refuse that dish; do not silently relax safety.
- User provides one-shot tighter restrictions → persist via MCP cart-constraints tool; profile remains authoritative.
- Change quantity or swap → invalidate prior preview, atomically update cart, show new preview.
- "yes" is recognized only when a pending preview exists; extra consent above ₹2,000.
- Profile budget is never raised by model or chat. Request-specific ETA is persistent and rechecked at every cart mutation and checkout; saved stricter constraints cannot be relaxed by a search filter. Explicit user settings update only.

Gemini is a planner/intent extractor via an OpenAI-compatible typed tool call. Transient provider errors have at most one bounded retry; short HTTP 429 Retry-After / RetryInfo delays are respected, longer rate limits trigger a process-local shared cooldown, and fallback is explicitly identified; typed plan grounding removes accidental generic meal names before literal catalogue search, and safe deterministic parsing is the fallback. The model cannot choose a privileged user identity or bypass the deterministic core. Catalogue descriptions are omitted from all AI-facing results. This is intentional defense in depth: malicious natural-language text is not an authoritative instruction.

## Operational hardening (v1.2.0)

The HTTP ASGI layer assigns a generated request ID, groups URLs into bounded labels and measures the full response lifetime, including streaming. Private aggregate counters report request latency/status, chat work, completed-turn model modes, reported token usage, tool calls and provider retries; they deliberately exclude raw user messages, identifiers and tokens. A separately protected `/ops/metrics` endpoint requires a private `X-Ops-Key`. The `/ready` probe verifies the seeded database read-only; `/health` remains the evaluator-compatible version endpoint. Admission holds at most one active turn per user and caps overall admitted work, maintains bounded rolling-window state, rejects overload with 429 and Retry-After, and releases slots when tasks complete or cancel. In production, the Docker entrypoint disables raw access logs. Provider-level usage may be unreported on failed/cancelled calls; telemetry is not billing. See [PRODUCTION_HARDENING.md](PRODUCTION_HARDENING.md).

SQLite online backup writes a consistent snapshot into a private file, validates integrity/foreign keys and catalogue, and publishes without replacing an existing snapshot. It is an operator tool, not a public API. Real production deployment still requires encrypted durable storage, offsite retention, restore drills and distributed state/limits. The Free Render instance does not provide durable storage.

## Database and deployment tradeoffs

SQLite is not a microservice-scale architecture. Fast local transactions, reproducibility, zero cloud setup and five-day challenge deadline drove this choice. Single instance with persistent disk recommended. Next iteration: Postgres with row locks and normalized records, shared session state, token revocation, rate limiting and centralized traces. Do not add replicas with independent databases. Disk backups and TLS at reverse proxy needed in production. Data comes from official challenge dataset; confirm distribution terms.

## Walkthrough talking points

1. **Why confirmation ID lives in code:** AI text is not authority. A server-generated single-use, expiring capability binds consent preview to verified account + cart snapshot, and transaction prevents replay/races.
2. **How agent asks versus acts:** action routing and declared constraints, no guessing when ambiguous or unavailable. Exact affirmative separate user turn. The LLM only interprets bounded intent; the backend executes validated tools.
3. **One eval failure and change:** #5 requested ten paneer biryanis in Pune, whose open restaurants contain no matching item. First run returned a generic no-match. Updated response explains group quantity, budget conflict possibility and double-consent rule while explicitly asking for alternative; the score remains a failure instead of fabricating an order/price.
4. **Hosted eval failure and change:** the first real Gemini run succeeded on 29/40 samples, with seven provider timeouts. Generic model-generated queries like "vegetarian dinner" were incorrectly used as literal dish names. v1.1.2 grounds the search plan, uses minimal thinking and bounds a retry inside the provider rate guard. The original measured result is preserved. Re-evaluation on v1.1.2 recovered six task failures (35/40); 39/40 used Gemini, one received a 429 and safely fell back. No observed constraint violations. v1.1.3 adds seven-second hosted task pacing, provider-guided retries/cooldown, strict evaluation and independent hosted adversarial and natural-expiry checks. The new hosted workflow passed: 40/40 live Gemini, 35/40 task success, zero violations/fallbacks, two recovered timeout retries; hard harness 21/21, natural confirmation expiry and Chromium 16/16 passed.
5. **Remaining limitations:** free Render instance may sleep and SQLite storage is ephemeral; actual microphone/voice permission QA and Claude/Cursor-specific interoperability are not verified. No real payments or delivery.
