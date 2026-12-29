# V2-17 — Demo Capture Plan (Recording Readiness)

> Ready for the separate product film production phase combining the owner's 6 Google Flow clips with authentic recordings of the working Viveka AI V2 application. No video editing or generation was executed in this phase.

- **Recommended viewport:** `1440×900` (HiDPI `2×` where supported) or `1920×1080`
- **Local startup (single-origin offline):**
  ```bash
  cd frontend && npm run build && cd ..
  env -u SARVAM_API_KEY CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1 CONFORMAINDIC_SERVE_STATIC=1 \
    CONFORMAINDIC_STATIC_DIR=frontend/dist PYTHONPATH=src \
    /opt/anaconda3/bin/python3 -m conformaindic.web_adapter
  ```
  URL: `http://127.0.0.1:8787`
- **Deterministic reset:** Reload `/` or click **Restart** on `/stories/transfer` or `/demo`. Clear `localStorage.viveka_theme` to start in default Light warm-ivory theme.

## Recommended Recording Sequence

| Window | Route | Action / State | Notes |
| --- | --- | --- | --- |
| `0:00–0:10` | `/` | Hero optical prism + headline (`act, ask, or escalate`) | Highlight `91%` synthetic scenario chip |
| `0:10–0:20` | `/playground` | Click **Analyze** on Tamil ₹10,000 scenario | Show ranked candidates + 3 independent policies |
| `0:20–0:35` | `/stories/transfer` | Scene 1 → Scene 3 → Scene 4 | Toggle English / தமிழ் captions |
| `0:35–0:55` | `/stories/transfer` | Scene 5 → choose **Clarify** → Scene 6 | Clear hypothetical outcome disclaimer visible |
| `0:55–1:15` | `/lab` | Threshold `80% → 90%`, Temperature `1.0 → 2.0`, Conformal `90%` | Show synthetic label & `risk: undefined` caveat |
| `1:15–1:30` | `/showcase` | Stage 1 Prism → Stage 4 Prediction set → Stage 5 Decisions | Toggle 2D fallback if recording device lacks GPU |
| `1:30–1:45` | `/languages` | Tamil → Hindi → Kannada → Compare all | Confirm native-script fonts crisp |
| `1:45–2:00` | `/research` & `/demo` | Show `APPROVED_PLAN_SHA256 = None` & honest limitations | Close on 4-facet Viveka AI V mark |

When the final MP4 and WebVTT captions are ready, update `frontend/src/data/mediaConfig.ts` (`available: true`, `videoUrl`, `captionsUrl`).
