# Science interface handover

Integrate the changed files against the corrected archive. The data owner supplies the final Option 3 membership and group map. The engine uses unsigned local hashes for consistency. A local producer can fabricate internally consistent inputs. No signing or external service is involved.

## Frozen inputs

Imports are available from conformaindic.science.

- ParallelItem(record_id: str, gold_label: str, duplicate_group: str)
- FrozenP0Plan(prompt_sha256: str, protocol_manifest_sha256: str, cal_a: tuple[ParallelItem, ...], cal_b: tuple[ParallelItem, ...], test: tuple[ParallelItem, ...], min_cal_b_accepted: int, min_test_accepted: int, dataset_version: str = "1.1", model_id: str = "sarvam-prism")
- P0Calibration(plan: FrozenP0Plan, cal_a, cal_b, screenings, joint_four: bool = False)

Use the original decimal MASSIVE ID without language prefixes or leading zeroes. Supply a stable group ID for each connected component, including singletons. Sort item tuples by parallel ID before freezing. The plan validates 500/500/1000, disjoint IDs and groups, and count feasibility. Its digest is SHA-256 of compact, sorted-key JSON from the dataclass. The exact tuple order is bound. A reviewed release must pin this digest in science/p0_evidence.py as APPROVED_PLAN_SHA256 only after owner approval. A caller cannot enable the gate by passing a flag. Keep the current None until approval.

Each partition maps all four locales to sequences of canonical 60-option ProbabilityRecord instances with correct partition tags, native unscaled output, dataset gold labels and unique request IDs. Use held_out_eval provenance, provider sarvam-ai, model sarvam-prism, and the frozen prompt hash. Set extra_metadata keys dataset_version, protocol_manifest_sha256 and p0_plan_sha256. The last is plan.digest(). Align all masks to the row order in each locale. The engine sorts by parallel ID before inference.

## Claim and decision calls

The new optional keywords on evaluate_p0_claim_bar are cal_a_records_by_lang, frozen_plan and error_masks_by_lang. The existing cal_b_records_by_lang is now mandatory for claims. The supported call is

    evaluate_p0_claim_bar(
        test_by_locale, method_a_masks, fixed_90_masks,
        evidence_tag=EvidenceTag.HELD_OUT_EVAL,
        screening_by_lang=indic_screens,
        cal_a_records_by_lang=cal_a,
        cal_b_records_by_lang=cal_b,
        frozen_plan=plan,
        error_masks_by_lang=winner_error_masks,
    )

Use screens for exactly kn-IN, ta-IN and hi-IN at .05/3. Include English in all row and mask mappings. Derive the English Method A mask from its cal-A threshold. Error masks, if supplied, cover every row and mark wrong winners before selection. Cal-A IDs alone cannot substitute for records. Missing evidence blocks qualification. Explicit malformed masks and contradictory inputs may raise ValueError. Failed replay returns EVIDENCE_REPLAY_FAILED with an empty per-language mapping. Check claim_supported before publishing and evidence_blocker for the reason. diagnostic_pass is a preliminary gate only. ci_lower_pp and ci_upper_pp are adjusted endpoints in fractional units. descriptive_ci_95 contains the ordinary interval.

replay_p0_evidence(plan, cal_a, cal_b, test, screenings, *, joint_four=False) validates inputs and returns recomputed screens. It is a calculation, independent of approval. joint_screening_supported(calibration) requires joint_four=True, all four screens at .0125, the pinned plan and accepted-count policy. A summary alone cannot certify P0 through format_selective_risk_claim.

decide(record, contract, *, now_utc=None, expected_taxonomy_sha256=None, expected_prompt_sha256=None, expected_protocol_manifest_sha256=None, allow_translated_accept=False, p0_calibration=None) now requires P0Calibration for a certified canonical decision. Pass the same keyword to evaluate_frozen_test_once. Recompute the contract policy from the calibration rows and bind the record to the approved plan. The canonical decision path replays calibration on each call. For large batches, plan a reviewed immutable cache before bulk execution. Bundle verification currently has no calibration injection interface. A stored certified P0 verdict cannot be independently verified from summaries alone. Integrate full replay before using such bundles.

Both conformal baselines accept keyword-only alpha=.10, method="aps", secondary=None. Explicit LAC selects the labelled secondary comparator for existing dashboard callers. Explicit secondary=False enforces APS/.10. Other alpha values require secondary=True. MondrianConformalCalibrator.fit accepts secondary=False for canonical P0 records. Generic mathematical helpers remain configurable. Use the strict JSON parser for wire inputs to detect duplicate keys before dict conversion.

The existing app and data code require separate owner integration. No changes to those files are included.
