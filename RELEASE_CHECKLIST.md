# Twiggy Genie — 27 December 2026 submission checklist

The source is already public and the v1.1.3 code is deployed. Submission to the challenge portal is a separate action.

## Published and verified

- [x] Public repository: https://github.com/shivrajawat28/twiggy-genie
- [x] Render Free web service, Singapore region, Docker, HTTPS, health path `/health`.
- [x] Public web app: https://twiggy-genie-n9to.onrender.com
- [x] MCP endpoint: https://twiggy-genie-n9to.onrender.com/mcp
- [x] Public test token route: `POST /api/eval/token`; README includes the exact sample request.
- [x] Gemini key set privately in Render; live Gemini function call observed.
- [x] v1.1.3 backend isolated release gate 13/13, 48 unit tests, 21/21 adversarial cases and 40 deterministic sample intents.
- [x] Public hosted official MCP SDK safety smoke passed.
- [x] v1.1.3 full GitHub Release QA 14/14 including Chromium, and Docker build/boot CI passed.
- [x] No unexpected credential, database or private key files in tracked files; pattern scan found no apparent secrets.
- [x] Previous v1.1.2 hosted evaluation executed all 40; 35/40 task success and zero observed violations. 39/40 real Gemini; case #30 had HTTP 429 and safe successful fallback. The prior v1.1.2 strict gate was red (retained as historical evidence). [Evidence](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51957534495).
- [x] Previous v1.1.2 hosted real desktop/mobile Chromium acceptance 16/16.
- [x] v1.1.3 strict hosted 40-intent evaluation (40/40 Gemini, 35/40 task success, zero violations/fallbacks), full hosted adversarial harness 21/21, actual natural confirmation expiry, and hosted Chromium 16/16: [workflow #4](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51963335804).

## Submission day

- [ ] Check competition rules for AI-assistance disclosures and permission to redistribute the official catalogue.
- [ ] Warm the service by opening https://twiggy-genie-n9to.onrender.com/health and wait for `status: ok` and version `1.1.3`.
- [ ] Open the app in a fresh private window and try the demo with vegetarian diet, peanut allergy, Bengaluru, budget ₹500.
- [ ] Send: "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian". Inspect tool trace and cart preview before confirming.
- [ ] Say "yes" only after preview; verify simulated order tracking.
- [ ] Record a 2–3 minute walkthrough: architecture, why confirmation ID is server-side, ask vs act, actual hosted baseline failure and the fix.
- [ ] If claiming voice bonus, exercise real microphone and speech playback in Chrome. Automated UI checks verify controls, not audio capture/playback.
- [ ] Submit public repo URL, hosted app URL, remote MCP URL, README, and measured evaluation evidence.

No actual payment, real delivery, or competition submission is performed by the demo. Render Free may spin down and SQLite state may be reset; use a fresh eval user after a restart. Do not submit API keys or bearer tokens.
