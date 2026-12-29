# Viveka AI V2 — Security & Privacy Review

## Controls Verified

1. **Zero live credentials or API calls:** `web_adapter.py` strips `SARVAM_API_KEY` and enforces `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1` on dispatch/server start. Zero live calls occur from any `/api/v2/*` endpoint.
2. **CSP & HTTP hardening:** `Content-Security-Policy` restricts scripts/connect/img to `'self'` (`data:` for images/media), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`. External Google Fonts `<link>` was removed so the built app makes **0 external requests**.
3. **Input validation & error masking:** Duplicate JSON keys, invalid UTF-8, non-finite numbers, negative/non-finite temperatures, unknown locales, and oversized payloads are rejected with opaque error envelopes (zero raw stack traces or paths leaked).
4. **No private evidence exposure:** Static directory serves only `frontend/dist`. Private local stores (`<private-state-dir>/`, raw audio, private receipts) are never imported by `viveka_v2_api.py` or copied into `frontend/public/`.
5. **Microphone & external action privacy:** Voice screen is strictly a gated offline preview (`no audio recorded or uploaded`). All decision branches enforce `external_action_taken = False` and `human_reviewer_contacted = False`.
6. **Redaction scan:** Automated test in `tests/test_viveka_v2_api.py` asserts zero local home directory paths, API keys, balances, internal agent-dir paths, or temporary Figma MCP URLs in `frontend/src`, `frontend/index.html`, and `src/conformaindic/viveka_v2_api.py`.
7. **Worker digests preserved:** All 4 exact SHA-256 worker digests verified unchanged.
8. **Operational restrictions honored:** Zero pushes, deployments, paid API calls, purchases, or portal submissions occurred.
