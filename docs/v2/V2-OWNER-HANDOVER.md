# Viveka AI V2 — Owner Handover & Progress Journal

- **Local URL (offline single-origin server):** `http://127.0.0.1:8787`
- **Worktree:** `<isolated-worktree>`
- **Branch:** `feature/viveka-ai-v2-frontend`
- **Base Commit:** `c3db65ed39351c004becc80863105bc679a83cae` (`cp35r-public-release`)

## Preserved Milestones & Holds

- Primary repo (`main` @ `f450442`), `origin/main` (`7aa5192`), `cp35r-public-release` (`c3db65e`), `cp35r-day5-dec29-candidate` (`0710522`), `cp34-release-candidate` (`df30dec`), `feat/figma-frontend` (`b7125c9`), and `cp33-l-closure` (`0a29f88`) are all untouched.
- Streamlit fallback (`streamlit_app.py`) remains preserved.
- All 4 worker digests verified unchanged; `APPROVED_PLAN_SHA256 = None`; `HARD_MAX_CALLS = 48`; `can_execute_external_action = False`; root `LICENSE` withheld (`OD-6`).
- Zero pushes, deployments, paid API calls, purchases, or portal submissions occurred.

## Recommended Next Owner Steps

1. Review the V2 screenshots in `docs/v2/screenshots/` and launch locally to test all 10 routes interactively.
2. When ready, run the separate product film editing pass using `docs/v2/V2-17-DEMO-CAPTURE-PLAN.md` and plug the final MP4/WebVTT into `frontend/src/data/mediaConfig.ts`.
3. Approve whether to push `cp35r-public-release` (`c3db65e`) / `cp35r-day5-dec29-candidate` (`0710522`) / `feature/viveka-ai-v2-frontend` and choose public hosting (single container or Vercel + containerized offline API).
4. Resolve `OD-6` (root `LICENSE`) and native-speaker review for Tamil/Hindi/Kannada copy prior to public redistribution.
5. For `/learn`: review the proposed `learning_proposal.md` artifact before any rule/skill config file is edited.
