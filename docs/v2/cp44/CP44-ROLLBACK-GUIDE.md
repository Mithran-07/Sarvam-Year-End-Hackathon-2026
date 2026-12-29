# CP44 — Rollback & Incident Response Guide

> **Applies to:** Viveka AI V2 deployed on Render (primary) or Railway (fallback).

## 1. Immediate Live-Access Kill Switch (Keep Public Offline App Up)

Use when unexpected spending, suspicious auth probing, or provider errors occur:

1. In hosting dashboard → **Environment Variables**:
   - Set `VIVEKA_DEPLOY_MODE=offline`
   - Set `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1`
   - Set `CONFORMAINDIC_LIVE_MODE=0` (or delete it)
   - Remove `SARVAM_API_KEY` and `LIVE_ACCESS_TOKEN`
2. Trigger manual redeploy.
3. Verify:
   - `GET /readyz` → `"mode": "OFFLINE_FIXTURE_MODE"`, `"live_ready": false`
   - `POST /api/v2/live/playground/analyze` → `503 LIVE_MODE_DISABLED`
   - Public routes (`/`, `/playground`, `/stories`, `/lab`, `/showcase`, `/languages`, `/research`, `/demo`) stay accessible.
4. **Do NOT delete** `/var/lib/viveka/cp44_judge_ledger.jsonl` — retain it to reconcile against the Sarvam billing dashboard.

## 2. Code / Container Rollback

- **Render:** Dashboard → **Events / Deploys** → select previous healthy deploy → **Rollback to this deploy** (note: persistent disk data at `/var/lib/viveka` is preserved across rollbacks; never wipe or recreate the ledger).
- **Railway:** Deployments tab → previous healthy deployment → **Redeploy** (volume persists).
- **Local baseline recovery:** Primary `main` (`f450442`), `feature/viveka-ai-v2-frontend` (`b816ec1`), and `cp42-operational` (`851e8b8`) remain completely untouched and reachable in the primary repository.

## 3. Judge Token Compromise / Revocation

1. Rotate `LIVE_ACCESS_TOKEN` in Render Secret Environment Variables (`python3 -c "import secrets; print(secrets.token_urlsafe(32))"`).
2. Redeploy (old code immediately returns `401 UNAUTHORIZED`).
3. Distribute the new code exclusively through a private judge channel.

## 4. Provider Key Compromise

1. Revoke/rotate the key in the Sarvam AI dashboard immediately.
2. Execute Section 1 (Kill Switch) until a new key is approved and configured.
3. Inspect Sarvam dashboard usage logs for unauthorized activity.

## 5. Ledger Corruption / Startup Block

- `LiveSessionController` fails closed on malformed JSONL, negative estimates, or replaced ledger entries.
- If `/readyz` reports `reason: "LIVE_STATE_UNAVAILABLE"`, keep Mode A offline active, download/inspect the ledger privately, **do not reset counters**, and escalate to the owner before resuming Mode B.
