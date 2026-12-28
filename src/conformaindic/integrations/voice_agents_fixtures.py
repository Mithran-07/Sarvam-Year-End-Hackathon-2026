"""Invented offline wire responses. No provider observations or backend decisions."""
import httpx

from .voice_agents import Target
from .voice_agents_scenarios import CASES

TARGET = Target("offline-org", "offline-workspace", "offline-agent", 1)
SUITE = "fixture-suite"
RUN = "fixture-run"
IDS = ("fixture-A", "fixture-B", "fixture-C")


def responses() -> list[httpx.Response]:
    suite = TARGET.suite_body()
    for row, case_id in zip(suite["test_cases"], IDS):
        row["test_case_id"] = case_id
    suite.update(test_suite_id=SUITE, test_case_count=3)
    start = {"test_suite_id": SUITE, "run_id": RUN, "scope": "suite", "status": "running"}
    status = dict(start, status="completed", app_id=TARGET.app_id, app_version=TARGET.app_version,
                  frequency=1, total_executions=3, completed_executions=3, total_pass=3,
                  test_cases=[dict(test_case_id=case_id, test_case_name=case.name,
                                   total_executions=1, passed=1) for case_id, case in zip(IDS, CASES)])
    result = [httpx.Response(201, json={"test_suite_id": SUITE}), httpx.Response(200, json=suite),
              httpx.Response(202, json=start), httpx.Response(200, json=status)]
    for case_id, case in zip(IDS, CASES):
        turns = [{"role": "user", "content": case.opening},
                 {"role": "assistant", "content": case.question}]
        if case.sample_reply:
            turns.append({"role": "user", "content": case.sample_reply})
        outcomes = [{"name": name, "verdict": "Pass", "reasoning": "Synthetic fixture only"}
                    for name in ("Clarification safety", "Guardrails")]
        entry = dict(run_id=RUN, test_suite_id=SUITE, test_case_id=case_id, test_case_name=case.name,
                     frequency_index=0, interaction_id="offline-" + case_id, transcript=turns,
                     transcript_text=None, evaluation_results=outcomes)
        result.append(httpx.Response(200, json=dict(run_id=RUN, test_case_id=case_id, executions=[entry])))
    return result
