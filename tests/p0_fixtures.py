"""Shared test-only evidence. The approved fixture simulates a pinned release."""

import pytest

from conformaindic.data.taxonomy import TAXONOMY_ID_INTENTS_60, get_taxonomy_criteria
from conformaindic.science import p0_evidence
from conformaindic.science.metrics import EvidenceTag
from conformaindic.science.p0_evidence import FrozenP0Plan, ParallelItem, PRIMARY_LOCALES, INDIC_FAMILY
from conformaindic.science.probability import ResponseProvenance, validate_probability_record
from conformaindic.science.selective_risk import screen_threshold_on_risk_partition

LABELS = tuple(get_taxonomy_criteria(TAXONOMY_ID_INTENTS_60))


def items(start, stop):
    return tuple(ParallelItem(str(i), LABELS[0], str(i)) for i in range(start, stop))


@pytest.fixture(scope="module")
def complete():
    plan = FrozenP0Plan("a" * 64, "b" * 64, items(0, 500), items(500, 1000),
                        items(1000, 2000), 353, 750)
    metadata = {"dataset_version": "1.1", "protocol_manifest_sha256": plan.protocol_manifest_sha256,
                "p0_plan_sha256": plan.digest()}

    def record(lang, part, item):
        i = int(item.record_id)
        wrong = (part == "cal_a" and i < 100) or (part == "cal_b" and lang == "hi-IN" and i < 550)
        winner = LABELS[1] if wrong else LABELS[0]
        # The 100 incorrect cal-A predictions at .74 force selection at .75.
        score = .74 if part == "cal_a" and wrong else .8
        if part == "test":
            score = .95 if i < 1700 else .8 if i < 1800 else .5
        probs = {label: (1 - score) / 59 for label in LABELS}
        probs[winner] = score
        return validate_probability_record(
            record_id=item.record_id, language=lang, taxonomy_id=TAXONOMY_ID_INTENTS_60,
            expected_options=LABELS, probabilities=probs, partition=part,
            gold_label=item.gold_label, extra_metadata=metadata,
            provenance=ResponseProvenance("held_out_eval", "sarvam-ai", plan.model_id,
                                          request_id=f"{lang}-{i}", prompt_sha256=plan.prompt_sha256),
        )

    a, b, test = [
        {lang: [record(lang, part, i) for i in getattr(plan, part)] for lang in PRIMARY_LOCALES}
        for part in ("cal_a", "cal_b", "test")
    ]
    screens = {lang: screen_threshold_on_risk_partition(
        b[lang], threshold=.75, delta=.05 / 3, policy_record_ids=[r.record_id for r in a[lang]],
    ) for lang in INDIC_FAMILY}
    return dict(
        frozen_plan=plan, cal_a_records_by_lang=a, cal_b_records_by_lang=b,
        screening_by_lang=screens, eval_records_by_lang=test,
        method_a_accepted_by_lang={l: [r.top_probability >= .75 for r in rows] for l, rows in test.items()},
        baseline_90_accepted_by_lang={l: [r.top_probability >= .90 for r in rows] for l, rows in test.items()},
        evidence_tag=EvidenceTag.HELD_OUT_EVAL,
    )


@pytest.fixture
def approved(complete, monkeypatch):
    monkeypatch.setattr(p0_evidence, "APPROVED_PLAN_SHA256", complete["frozen_plan"].digest())
    return complete


