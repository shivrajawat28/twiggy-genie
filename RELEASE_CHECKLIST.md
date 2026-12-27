# Twiggy Genie — 27 December 2026 submission checklist

The source is already public and the tested v1.2.0 application code is deployed. Submission to the challenge portal is a separate action.

## Published and verified

- [x] Public repository: https://github.com/shivrajawat28/twiggy-genie
- [x] Render Free web service, Singapore region, Docker, HTTPS, health path `/health`.
- [x] Public web app: https://twiggy-genie-n9to.onrender.com
- [x] MCP endpoint: https://twiggy-genie-n9to.onrender.com/mcp
- [x] Public test token route: `POST /api/eval/token`; README includes the exact sample request.
- [x] Gemini key set privately in Render; live Gemini function call observed.
- [x] v1.2.0 exact pinned-dependency release gate 15/15, 56 unit tests, 21/21 adversarial cases and all 40 deterministic sample intents.
- [x] Public hosted official MCP SDK safety smoke passed.
- [x] v1.2.0 real Chromium 16/16, clean Docker build/boot and readiness, real HTTP operational smoke: [exact CI](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076122504).
- [x] No unexpected credential, database or private key files in tracked files; pattern scan found no apparent secrets.
- [x] Previous v1.1.2 hosted evaluation executed all 40; 35/40 task success and zero observed violations. 39/40 real Gemini; case #30 had HTTP 429 and safe successful fallback. The prior v1.1.2 strict gate was red (retained as historical evidence). [Evidence](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51957534495).
- [x] Previous v1.1.2 hosted real desktop/mobile Chromium acceptance 16/16.
- [x] Historical v1.1.3 strict hosted 40-intent evaluation (40/40 Gemini, 35/40 task success, zero violations/fallbacks), full hosted adversarial harness 21/21, actual natural confirmation expiry, and hosted Chromium 16/16: [workflow #4](https://github.com/shivrajawat28/twiggy-genie/actions/runs/51963335804).

## Submission day

- [x] Reviewed public competition rules: solo challenge, AI tools allowed with honest explanation; fresh repo and live link required. Latest organizer reminder confirms 27 Dec 11:59 PM IST.
- [ ] Confirm permissions to redistribute the original catalogue (dataset README has no explicit redistribution licence).
- [x] Submission-day hosted workflow #5: all steps succeeded, including strict fresh Gemini (4/4), 21/21 full remote hard harness, natural expiry and 16/16 Chromium; [evidence](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52073119878).
- [x] Earlier v1.1.3 post-QA public health 200 and no observed error-level Render logs in that QA window.
- [x] v1.2.0 deployed on the same URL; health and readiness 200, unique request IDs, private ops authentication 401/401/200 verified.
- [x] Final v1.2.0 strict 40-intent live evaluation, 21/21 hosted hard harness, natural expiry and hosted browser 16/16 passed: [workflow](https://github.com/shivrajawat28/twiggy-genie/actions/runs/52076428315).
- [x] Final post-QA public health and readiness HTTP 200, v1.2.0; protected ops 401/401/200 with distinct request IDs, no error-level Render logs in observed deployment/QA window.
- [x] Evaluator quick links and evidence indexed in [SUBMISSION.md](SUBMISSION.md).
- [ ] Keep hosted link available through 31 January, as required by public competition rules; free-tier sleep and ephemeral storage still apply.
- [ ] Warm the service by opening https://twiggy-genie-n9to.onrender.com/health and wait for `status: ok` and version `1.2.0`.
- [ ] Open the app in a fresh private window and try the demo with vegetarian diet, peanut allergy, Bengaluru, budget ₹500.
- [ ] Send: "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian". Inspect tool trace and cart preview before confirming.
- [ ] Say "yes" only after preview; verify simulated order tracking.
- [ ] Optional: record a 2–3 minute practice demo: architecture, why confirmation ID is server-side, ask vs act, actual hosted baseline failure and the fix.
- [ ] If claiming voice bonus, exercise real microphone and speech playback in Chrome. Automated UI checks verify controls, not audio capture/playback.
- [ ] Submit public repo URL and hosted app URL plus the short project description; include MCP/README/eval links where the portal allows.
- [ ] Complete the actual 20-minute AI walkthrough independently within 48 hours of receiving its link (organizer reminder: link delivered 1–24 hours after submission).

No actual payment, real delivery, or competition submission is performed by the demo. Render Free may spin down and SQLite state may be reset; use a fresh eval user after a restart. Do not submit API keys or bearer tokens.
