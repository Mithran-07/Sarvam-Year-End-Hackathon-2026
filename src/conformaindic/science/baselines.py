"""Scientific baselines: top-1, global threshold, language-specific, TS, and Mondrian conformal.

Conformal baselines default to deterministic inclusive-cumulative APS (`method="aps"`);
LAC (`method="lac"`) is supported as an explicit comparator only.
All fit/evaluate entry points validate record IDs, duplicate IDs, partition membership,
taxonomy consistency, evidence-tag honesty, and cal/test disjointness.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from conformaindic.science.calibration import (
    TemperatureScalingResult,
    apply_temperature_scaling,
    fit_per_language_temperature_scaling,
)
from conformaindic.science.conformal import (
    DEFAULT_CONFORMAL_METHOD,
    ConformalMethod,
    MondrianConformalCalibrator,
)
from conformaindic.science.metrics import EvaluationSummary, EvidenceTag, evaluate_predictions
from conformaindic.science.p0_protocol import assert_partition_disjointness
from conformaindic.science.probability import ProbabilityRecord, ResponseProvenance
from conformaindic.science.selective_risk import (
    DEFAULT_MIN_ACCEPTED,
    DEFAULT_RISK_TARGET,
    DEFAULT_SELECTION_RISK_CAP,
    EvidenceProvenanceError,
    PartitionLeakageError,
    SelectiveRiskScreeningResult,
    ThresholdSelectionResult,
    assert_claim_eligible_records,
    assert_screening_eligible_records,
    screen_threshold_on_risk_partition,
    select_threshold_on_policy_partition,
)

_FORBIDDEN_EVAL_PARTITIONS: frozenset[str] = frozenset(
    {"cal", "cal_a", "cal_b", "dev", "policy", "screen", "risk_screen", "train", "pilot", "pilot_train"}
)
_FORBIDDEN_CAL_PARTITIONS: frozenset[str] = frozenset({"test", "held_out_eval", "train", "pilot", "pilot_train"})


def _validate_records_partition(
    records: Sequence[ProbabilityRecord],
    *,
    role: str,
    forbidden_partitions: frozenset[str],
    allow_empty: bool = False,
) -> list[ProbabilityRecord]:
    rows = list(records)
    if not rows:
        if allow_empty:
            return rows
        raise ValueError(f"{role} records must be non-empty.")

    seen_lang_id: set[tuple[str, str]] = set()
    taxonomies: set[str] = set()
    for rec in rows:
        if not isinstance(rec, ProbabilityRecord):
            raise ValueError(f"All {role} entries must be ProbabilityRecord instances.")
        if not isinstance(rec.provenance, ResponseProvenance):
            raise ValueError(f"Missing or invalid provenance on {role} record {rec.record_id!r}.")
        if rec.partition is not None and rec.partition in forbidden_partitions:
            raise PartitionLeakageError(
                f"Record {rec.record_id!r} with partition={rec.partition!r} is disallowed in {role}."
            )
        key = (rec.language, rec.record_id)
        if key in seen_lang_id:
            raise ValueError(
                f"Duplicate (language, record_id) detected in {role}: {key!r}."
            )
        seen_lang_id.add(key)
        taxonomies.add(rec.taxonomy_id)

    if len(taxonomies) > 1:
        raise ValueError(
            f"Mixed taxonomy_id values in {role} records: {sorted(taxonomies)}."
        )
    return rows


def _validate_shared_taxonomy(*groups: Sequence[ProbabilityRecord]) -> None:
    taxonomies = {r.taxonomy_id for g in groups for r in g}
    if len(taxonomies) > 1:
        raise ValueError(
            f"Mismatched taxonomy_id across calibration and evaluation partitions: {sorted(taxonomies)}."
        )


def _validate_evidence_tag_alignment(
    evidence_tag: EvidenceTag,
    eval_records: Sequence[ProbabilityRecord],
    cal_records: Sequence[ProbabilityRecord] = (),
) -> None:
    if not isinstance(evidence_tag, EvidenceTag):
        raise ValueError(f"evidence_tag must be an EvidenceTag enum; got {evidence_tag!r}.")
    records = [*eval_records, *cal_records]
    if any(r.taxonomy_id == "massive-1.1-intents-60" for r in records):
        bindings = {(r.taxonomy_id, r.provenance.model_id, r.provenance.prompt_sha256,
                     r.extra_metadata.get("dataset_version"), r.extra_metadata.get("protocol_manifest_sha256"))
                    for r in records}
        if len(bindings) != 1:
            raise ValueError("Inconsistent P0 model, taxonomy, prompt or dataset bindings")
        if evidence_tag == EvidenceTag.HELD_OUT_EVAL:
            _, model, prompt, dataset, manifest = next(iter(bindings))
            if model != "sarvam-prism" or dataset != "1.1" or not prompt or not manifest:
                raise ValueError("Missing P0 model, prompt or dataset bindings")
            if any(r.partition != "test" for r in eval_records) or any(
                r.partition not in ("cal_a", "cal_b") for r in cal_records
            ):
                raise ValueError("Incorrect P0 calibration or evaluation partition")
    if evidence_tag == EvidenceTag.HELD_OUT_EVAL:
        assert_claim_eligible_records(eval_records)
        if cal_records:
            assert_screening_eligible_records(cal_records)
    elif evidence_tag in (EvidenceTag.CACHED_LIVE, EvidenceTag.LIVE_API):
        assert_screening_eligible_records(eval_records)
        if cal_records:
            assert_screening_eligible_records(cal_records)


def _select_pooled_threshold(
    records: Sequence[ProbabilityRecord],
    *,
    selection_risk_cap: float = DEFAULT_SELECTION_RISK_CAP,
    min_accepted: int = DEFAULT_MIN_ACCEPTED,
    grid: Sequence[float] | None = None,
) -> float | None:
    if not records:
        return None
    candidates = sorted(
        float(t) for t in (grid if grid is not None else [round(0.30 + 0.01 * i, 2) for i in range(70)])
    )
    for tau in candidates:
        accepted = [r for r in records if r.top_probability >= tau]
        if len(accepted) < min_accepted:
            continue
        errors = sum(1 for r in accepted if r.top_label != r.gold_label)
        if errors / len(accepted) <= selection_risk_cap:
            return tau
    return None


@dataclass(frozen=True)
class BaselineRunOutput:
    """Standardized output across baseline and candidate methods."""

    method_name: str
    evidence_tag: EvidenceTag
    overall: EvaluationSummary
    per_language: Mapping[str, EvaluationSummary]
    thresholds: Mapping[str, float | None]
    screening_by_language: Mapping[str, SelectiveRiskScreeningResult]
    temperature_results: Mapping[str, TemperatureScalingResult] | None = None
    conformal_calibrator: MondrianConformalCalibrator | None = None
    note: str = ""


class UnconditionalTop1Baseline:
    """Accepts every top-1 prediction with no selective abstention."""

    def evaluate(
        self,
        eval_records: Sequence[ProbabilityRecord],
        *,
        evidence_tag: EvidenceTag,
    ) -> BaselineRunOutput:
        eval_rows = _validate_records_partition(
            eval_records, role="eval_records", forbidden_partitions=_FORBIDDEN_EVAL_PARTITIONS
        )
        _validate_evidence_tag_alignment(evidence_tag, eval_rows)

        mask = [True] * len(eval_rows)
        overall = evaluate_predictions(
            eval_rows,
            mask,
            evidence_tag=evidence_tag,
            method_name="Unconditional Top-1",
        )
        per_lang = {}
        for lang in sorted({r.language for r in eval_rows}):
            lr = [r for r in eval_rows if r.language == lang]
            per_lang[lang] = evaluate_predictions(
                lr, [True] * len(lr), evidence_tag=evidence_tag, method_name="Unconditional Top-1"
            )
        return BaselineRunOutput(
            method_name="Unconditional Top-1",
            evidence_tag=evidence_tag,
            overall=overall,
            per_language=per_lang,
            thresholds={lang: 0.0 for lang in per_lang},
            screening_by_language={},
        )


class GlobalThresholdBaseline:
    """Single shared threshold across all languages (fixed or pooled on policy partition)."""

    def __init__(self, *, fixed_threshold: float | None = 0.90) -> None:
        self.fixed_threshold = fixed_threshold
        self.threshold_: float | None = fixed_threshold

    def fit_and_evaluate(
        self,
        eval_records: Sequence[ProbabilityRecord],
        *,
        policy_records: Sequence[ProbabilityRecord] | None = None,
        selection_risk_cap: float = DEFAULT_SELECTION_RISK_CAP,
        min_accepted: int = DEFAULT_MIN_ACCEPTED,
        evidence_tag: EvidenceTag,
    ) -> BaselineRunOutput:
        eval_rows = _validate_records_partition(
            eval_records, role="eval_records", forbidden_partitions=_FORBIDDEN_EVAL_PARTITIONS
        )
        policy_rows = _validate_records_partition(
            policy_records or (),
            role="policy_records",
            forbidden_partitions=_FORBIDDEN_CAL_PARTITIONS,
            allow_empty=True,
        )
        if policy_rows:
            _validate_shared_taxonomy(policy_rows, eval_rows)
            assert_partition_disjointness(
                [r.record_id for r in policy_rows],
                [r.record_id for r in eval_rows],
            )
        _validate_evidence_tag_alignment(evidence_tag, eval_rows, policy_rows)

        if self.fixed_threshold is not None:
            tau = float(self.fixed_threshold)
            name = f"Global Fixed Threshold ({tau:.2f})"
        else:
            tau = _select_pooled_threshold(
                policy_rows,
                selection_risk_cap=selection_risk_cap,
                min_accepted=min_accepted,
            )
            name = f"Global Pooled Threshold ({tau:.2f})" if tau is not None else "Global Pooled Threshold (none)"
        self.threshold_ = tau

        mask = [(tau is not None and r.top_probability >= tau) for r in eval_rows]
        overall = evaluate_predictions(eval_rows, mask, evidence_tag=evidence_tag, method_name=name)
        per_lang = {}
        for lang in sorted({r.language for r in eval_rows}):
            lr = [r for r in eval_rows if r.language == lang]
            lm = [(tau is not None and r.top_probability >= tau) for r in lr]
            per_lang[lang] = evaluate_predictions(lr, lm, evidence_tag=evidence_tag, method_name=name)
        return BaselineRunOutput(
            method_name=name,
            evidence_tag=evidence_tag,
            overall=overall,
            per_language=per_lang,
            thresholds={lang: tau for lang in per_lang},
            screening_by_language={},
        )


class LanguageThresholdBaseline:
    """Method A: per-language thresholds selected on `cal-A`, screened on `cal-B`."""

    def fit_and_evaluate(
        self,
        policy_records: Sequence[ProbabilityRecord],
        screen_records: Sequence[ProbabilityRecord],
        eval_records: Sequence[ProbabilityRecord],
        *,
        evidence_tag: EvidenceTag,
        risk_target: float = DEFAULT_RISK_TARGET,
        delta: float = 0.0125,
        selection_risk_cap: float = DEFAULT_SELECTION_RISK_CAP,
        min_accepted: int = DEFAULT_MIN_ACCEPTED,
        grid: Sequence[float] | None = None,
    ) -> BaselineRunOutput:
        policy_rows = _validate_records_partition(
            policy_records, role="policy_records", forbidden_partitions=_FORBIDDEN_CAL_PARTITIONS, allow_empty=True
        )
        screen_rows = _validate_records_partition(
            screen_records, role="screen_records", forbidden_partitions=_FORBIDDEN_CAL_PARTITIONS, allow_empty=True
        )
        eval_rows = _validate_records_partition(
            eval_records, role="eval_records", forbidden_partitions=_FORBIDDEN_EVAL_PARTITIONS
        )
        _validate_shared_taxonomy(policy_rows, screen_rows, eval_rows)
        assert_partition_disjointness(
            [r.record_id for r in policy_rows],
            [r.record_id for r in screen_rows],
        )
        assert_partition_disjointness(
            [r.record_id for r in policy_rows] + [r.record_id for r in screen_rows],
            [r.record_id for r in eval_rows],
        )
        _validate_evidence_tag_alignment(evidence_tag, eval_rows, policy_rows + screen_rows)

        name = "Language-Specific Threshold (Method A)"
        langs = sorted({r.language for r in eval_rows} | {r.language for r in policy_rows})
        thresholds: dict[str, float | None] = {}
        screenings: dict[str, SelectiveRiskScreeningResult] = {}
        selections: dict[str, ThresholdSelectionResult] = {}

        for lang in langs:
            p_recs = [r for r in policy_rows if r.language == lang]
            s_recs = [r for r in screen_rows if r.language == lang]
            sel = select_threshold_on_policy_partition(
                p_recs,
                language=lang,
                grid=grid,
                selection_risk_cap=selection_risk_cap,
                min_accepted=min_accepted,
            )
            selections[lang] = sel
            thresholds[lang] = sel.selected_threshold
            screenings[lang] = screen_threshold_on_risk_partition(
                s_recs,
                threshold=sel.selected_threshold,
                language=lang,
                risk_target=risk_target,
                delta=delta,
                policy_record_ids=sel.policy_record_ids,
            )

        mask = [
            (thresholds.get(r.language) is not None and r.top_probability >= float(thresholds[r.language]))  # type: ignore[arg-type]
            for r in eval_rows
        ]
        overall = evaluate_predictions(eval_rows, mask, evidence_tag=evidence_tag, method_name=name)
        per_lang = {}
        for lang in sorted({r.language for r in eval_rows}):
            lr = [r for r in eval_rows if r.language == lang]
            tau = thresholds.get(lang)
            lm = [(tau is not None and r.top_probability >= tau) for r in lr]
            per_lang[lang] = evaluate_predictions(lr, lm, evidence_tag=evidence_tag, method_name=name)

        return BaselineRunOutput(
            method_name=name,
            evidence_tag=evidence_tag,
            overall=overall,
            per_language=per_lang,
            thresholds=thresholds,
            screening_by_language=screenings,
            note="Thresholds selected strictly on policy partition; screened on disjoint risk partition.",
        )


class TemperatureScaledThresholdBaseline:
    """Method B: probability-quality ablation (T_g & tau_g on cal-A, screened on cal-B).

    Positive scalar temperature scaling T > 0 is strictly order-preserving: it cannot
    re-rank classes or improve top-1 accuracy. Its risk-coverage frontier matches
    Method A up to threshold-grid discretization and the minimum-accepted rule.
    """

    def fit_and_evaluate(
        self,
        policy_records: Sequence[ProbabilityRecord],
        screen_records: Sequence[ProbabilityRecord],
        eval_records: Sequence[ProbabilityRecord],
        *,
        evidence_tag: EvidenceTag,
        risk_target: float = DEFAULT_RISK_TARGET,
        delta: float = 0.0125,
        selection_risk_cap: float = DEFAULT_SELECTION_RISK_CAP,
        min_accepted: int = DEFAULT_MIN_ACCEPTED,
        min_fit_samples: int = 10,
        grid: Sequence[float] | None = None,
    ) -> BaselineRunOutput:
        policy_rows = _validate_records_partition(
            policy_records, role="policy_records", forbidden_partitions=_FORBIDDEN_CAL_PARTITIONS
        )
        screen_rows = _validate_records_partition(
            screen_records, role="screen_records", forbidden_partitions=_FORBIDDEN_CAL_PARTITIONS, allow_empty=True
        )
        eval_rows = _validate_records_partition(
            eval_records, role="eval_records", forbidden_partitions=_FORBIDDEN_EVAL_PARTITIONS
        )
        _validate_shared_taxonomy(policy_rows, screen_rows, eval_rows)
        assert_partition_disjointness(
            [r.record_id for r in policy_rows],
            [r.record_id for r in screen_rows],
        )
        assert_partition_disjointness(
            [r.record_id for r in policy_rows] + [r.record_id for r in screen_rows],
            [r.record_id for r in eval_rows],
        )
        _validate_evidence_tag_alignment(evidence_tag, eval_rows, policy_rows + screen_rows)

        name = "Temperature-Scaled Threshold (Method B)"
        ts_results = fit_per_language_temperature_scaling(policy_rows, min_samples=min_fit_samples)

        def _scale_list(recs: Sequence[ProbabilityRecord]) -> list[ProbabilityRecord]:
            out: list[ProbabilityRecord] = []
            for r in recs:
                res = ts_results.get(r.language)
                if res is None:
                    out.append(r)
                else:
                    out.append(
                        apply_temperature_scaling(
                            r, res.temperature, fit_record_ids_sha256=res.fit_record_ids_sha256
                        )[0]
                    )
            return out

        scaled_policy = _scale_list(policy_rows)
        scaled_screen = _scale_list(screen_rows)
        scaled_eval = _scale_list(eval_rows)

        method_a = LanguageThresholdBaseline().fit_and_evaluate(
            scaled_policy,
            scaled_screen,
            scaled_eval,
            evidence_tag=evidence_tag,
            risk_target=risk_target,
            delta=delta,
            selection_risk_cap=selection_risk_cap,
            min_accepted=min_accepted,
            grid=grid,
        )
        return BaselineRunOutput(
            method_name=name,
            evidence_tag=evidence_tag,
            overall=evaluate_predictions(
                scaled_eval,
                [
                    (
                        method_a.thresholds.get(r.language) is not None
                        and r.top_probability >= float(method_a.thresholds[r.language])  # type: ignore[arg-type]
                    )
                    for r in scaled_eval
                ],
                evidence_tag=evidence_tag,
                method_name=name,
            ),
            per_language={
                lang: evaluate_predictions(
                    [r for r in scaled_eval if r.language == lang],
                    [
                        (
                            method_a.thresholds.get(lang) is not None
                            and r.top_probability >= float(method_a.thresholds[lang])  # type: ignore[arg-type]
                        )
                        for r in scaled_eval
                        if r.language == lang
                    ],
                    evidence_tag=evidence_tag,
                    method_name=name,
                )
                for lang in sorted({r.language for r in scaled_eval})
            },
            thresholds=method_a.thresholds,
            screening_by_language=method_a.screening_by_language,
            temperature_results=ts_results,
            note="Temperature and threshold fit on policy partition; screened on disjoint risk partition.",
        )


class RawMondrianConformalBaseline:
    """Method C: raw-probability Mondrian conformal prediction sets (APS primary default; LAC explicit comparator)."""

    def __init__(
        self, *, alpha: float = 0.10, method: ConformalMethod = DEFAULT_CONFORMAL_METHOD,
        secondary: bool | None = None,
    ) -> None:
        # An explicit LAC request is a comparator, including older dashboard calls.
        if secondary is None:
            secondary = method == "lac"
        if type(secondary) is not bool or (not secondary and (alpha != 0.10 or method != "aps")):
            raise ValueError("Primary analysis requires APS at alpha=0.10")
        self.alpha = alpha
        self.method = method
        self.secondary = secondary

    def fit_and_evaluate(
        self,
        cal_records: Sequence[ProbabilityRecord],
        eval_records: Sequence[ProbabilityRecord],
        *,
        evidence_tag: EvidenceTag,
    ) -> BaselineRunOutput:
        cal_rows = _validate_records_partition(
            cal_records, role="cal_records", forbidden_partitions=_FORBIDDEN_CAL_PARTITIONS
        )
        eval_rows = _validate_records_partition(
            eval_records, role="eval_records", forbidden_partitions=_FORBIDDEN_EVAL_PARTITIONS
        )
        _validate_shared_taxonomy(cal_rows, eval_rows)
        assert_partition_disjointness(
            [r.record_id for r in cal_rows],
            [r.record_id for r in eval_rows],
        )
        _validate_evidence_tag_alignment(evidence_tag, eval_rows, cal_rows)

        name = f"Raw Mondrian Conformal ({self.method.upper()}, alpha={self.alpha:.2f})"
        if self.secondary:
            name = "Secondary " + name
        elif self.alpha != 0.10 or self.method != "aps":
            raise ValueError("Primary analysis requires APS at alpha=0.10")
        calibrator = MondrianConformalCalibrator.fit(
            cal_rows, alpha=self.alpha, method=self.method, secondary=self.secondary
        )
        psets = [calibrator.predict_set(r) for r in eval_rows]
        mask = [p.calibrated and p.is_singleton for p in psets]
        raw_sets = [p.prediction_set for p in psets]
        overall = evaluate_predictions(
            eval_rows,
            mask,
            prediction_sets=raw_sets,
            evidence_tag=evidence_tag,
            method_name=name,
            note="Singleton-accept is diagnostic only; conformal set coverage does NOT bound accepted error.",
        )
        per_lang = {}
        for lang in sorted({r.language for r in eval_rows}):
            lr = [r for r in eval_rows if r.language == lang]
            lp = [calibrator.predict_set(r) for r in lr]
            per_lang[lang] = evaluate_predictions(
                lr,
                [p.calibrated and p.is_singleton for p in lp],
                prediction_sets=[p.prediction_set for p in lp],
                evidence_tag=evidence_tag,
                method_name=name,
            )
        return BaselineRunOutput(
            method_name=name,
            evidence_tag=evidence_tag,
            overall=overall,
            per_language=per_lang,
            thresholds={},
            screening_by_language={},
            conformal_calibrator=calibrator,
            note="Set coverage is nominal 1-alpha under within-language exchangeability; NOT selective-risk certification.",
        )


class TemperatureScaledMondrianConformalBaseline:
    """Method C-TS: T_g fit on `cal-A`, Mondrian conformal quantiles fit on disjoint `cal-B` (APS primary default)."""

    def __init__(
        self, *, alpha: float = 0.10, method: ConformalMethod = DEFAULT_CONFORMAL_METHOD,
        secondary: bool | None = None,
    ) -> None:
        # An explicit LAC request is a comparator, including older dashboard calls.
        if secondary is None:
            secondary = method == "lac"
        if type(secondary) is not bool or (not secondary and (alpha != 0.10 or method != "aps")):
            raise ValueError("Primary analysis requires APS at alpha=0.10")
        self.alpha = alpha
        self.method = method
        self.secondary = secondary

    def fit_and_evaluate(
        self,
        ts_fit_records: Sequence[ProbabilityRecord],
        conformal_cal_records: Sequence[ProbabilityRecord],
        eval_records: Sequence[ProbabilityRecord],
        *,
        evidence_tag: EvidenceTag,
        min_fit_samples: int = 10,
    ) -> BaselineRunOutput:
        ts_rows = _validate_records_partition(
            ts_fit_records, role="ts_fit_records", forbidden_partitions=_FORBIDDEN_CAL_PARTITIONS
        )
        cal_rows = _validate_records_partition(
            conformal_cal_records, role="conformal_cal_records", forbidden_partitions=_FORBIDDEN_CAL_PARTITIONS
        )
        eval_rows = _validate_records_partition(
            eval_records, role="eval_records", forbidden_partitions=_FORBIDDEN_EVAL_PARTITIONS
        )
        _validate_shared_taxonomy(ts_rows, cal_rows, eval_rows)
        assert_partition_disjointness(
            [r.record_id for r in ts_rows],
            [r.record_id for r in cal_rows],
        )
        assert_partition_disjointness(
            [r.record_id for r in ts_rows] + [r.record_id for r in cal_rows],
            [r.record_id for r in eval_rows],
        )
        _validate_evidence_tag_alignment(evidence_tag, eval_rows, ts_rows + cal_rows)

        name = f"TS Mondrian Conformal C-TS ({self.method.upper()}, alpha={self.alpha:.2f})"
        ts_results = fit_per_language_temperature_scaling(ts_rows, min_samples=min_fit_samples)
        temps = {lang: res.temperature for lang, res in ts_results.items()}
        fit_ids = {lang: res.fit_record_ids for lang, res in ts_results.items()}

        # Enforces strict disjointness inside MondrianConformalCalibrator.fit!
        if self.secondary:
            name = "Secondary " + name
        elif self.alpha != 0.10 or self.method != "aps":
            raise ValueError("Primary analysis requires APS at alpha=0.10")
        calibrator = MondrianConformalCalibrator.fit(
            cal_rows,
            alpha=self.alpha,
            method=self.method,
            secondary=self.secondary,
            temperature_by_language=temps,
            temperature_fit_ids_by_language=fit_ids,
        )
        psets = [calibrator.predict_set(r) for r in eval_rows]
        mask = [p.calibrated and p.is_singleton for p in psets]
        raw_sets = [p.prediction_set for p in psets]
        overall = evaluate_predictions(
            eval_rows,
            mask,
            prediction_sets=raw_sets,
            evidence_tag=evidence_tag,
            method_name=name,
            note="C-TS uses independent partitions (cal-A for T_g, cal-B for quantiles).",
        )
        per_lang = {}
        for lang in sorted({r.language for r in eval_rows}):
            lr = [r for r in eval_rows if r.language == lang]
            lp = [calibrator.predict_set(r) for r in lr]
            per_lang[lang] = evaluate_predictions(
                lr,
                [p.calibrated and p.is_singleton for p in lp],
                prediction_sets=[p.prediction_set for p in lp],
                evidence_tag=evidence_tag,
                method_name=name,
            )
        return BaselineRunOutput(
            method_name=name,
            evidence_tag=evidence_tag,
            overall=overall,
            per_language=per_lang,
            thresholds={},
            screening_by_language={},
            temperature_results=ts_results,
            conformal_calibrator=calibrator,
            note="Independent-partition C-TS; smaller conformal cal n yields wider quantile variance.",
        )
