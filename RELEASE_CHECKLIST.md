# 27 December — pre-push / deployment checklist

The package is a **local QA release**, not a live submission. Do not publish before the intended date.

## Before publishing
- [ ] Review India AI Open / AccioJob competition rules for AI-assisted coding and dataset redistribution.
- [ ] Extract the v1.1.0 ZIP to a new directory. Do not overwrite an unrelated or old repo.
- [ ] Create fresh venv, install pinned requirements, run `python scripts/release_qa.py --browser`.
- [ ] Confirm required gate passes, 40 intents are executed and no constraint violations are observed.
- [ ] Ensure `.env`, bearer tokens, DB files, API keys, browser state, .venv and local caches are absent from the commit.
- [ ] Authenticate GitHub CLI (`gh auth login`) or create a new empty **public** repository after unlock. Do not reuse an old repo.
- [ ] Configure LLM provider through environment variables/secrets (never paste a secret into README or Git).
- [ ] If public hosting supports persistent disk, configure `TWIGGY_DB` and run a single instance; if using ephemeral free hosting, document restarts lose state.

## Publish (only on the chosen date)
```bash
git init
git add .
git status --short
git commit -m "Twiggy Genie v1.1.0: verified MCP commerce and AI agent"
git branch -M main
gh repo create twiggy-genie --public --source=. --remote=origin --push
```
Verify public visibility and that GitHub Actions release QA and Docker build/boot jobs pass.

## Hosted QA
- [ ] Deploy via Docker to a persistent-volume service with HTTPS, `ENABLE_EVAL_TOKEN=true`, correct loopback PORT/MCP_INTERNAL_URL.
- [ ] Test `GET /health`, `POST /api/eval/token` and actual hosted `/mcp` bearer header with Inspector.
- [ ] Execute real hosted MCP ordering smoke, second confirmation, replay denial, allergic/veg/Jain trap and 2-account isolation.
- [ ] Set `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, optional actual cost rates. Verify usage.mode is llm, not fallback. Run live 40-sample evaluation and retain measured JSON; cost may be incurred.
- [ ] Test real browser microphone permissions and speech playback (optional bonus).
- [ ] Verify demo order status pushes, group invite import and responsive UI.
- [ ] Record 2–3 min walkthrough: architecture, code-level confirmation, ask vs act, injection trap, unavailable sample failure.
- [ ] Submit only verified public URLs, README and actual metrics by the challenge deadline.
