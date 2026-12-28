"""Owner-gated, single hosted Tests suite. No agent creation, telephony or automatic retry."""
import argparse
from dataclasses import asdict, dataclass
from pathlib import Path
import re
import sqlite3
import sys

import httpx

from conformaindic.governance.integrity import canonical_json_bytes, sha256_canonical
from conformaindic.integrations.voice_agents import Target
from conformaindic.integrations.voice_agents_runner import Ledger, Manifest, _exercise
from conformaindic.private_demo import approval
from conformaindic.science.probability import loads_strict_unique_json


def worker_digest() -> str:
    root = Path(__file__).resolve().parent
    paths = ("live_voice.py", "integrations/voice_agents_runner.py", "integrations/voice_agents.py",
             "integrations/voice_agents_scenarios.py", "integrations/common.py", "private_demo/approval.py")
    return sha256_canonical({name: approval.digest((root / name).read_bytes()) for name in paths})


@dataclass(frozen=True, slots=True)
class HostedPlan:
    target: Target
    agent_configuration_sha256: str

    def __post_init__(self):
        approval.check(type(self.target) is Target)
        approval.check(all(not value.startswith("offline-") for value in (
            self.target.org_id, self.target.workspace_id, self.target.app_id)))
        approval.check(bool(re.fullmatch("[0-9a-f]{64}", self.agent_configuration_sha256)))

    def payload(self) -> dict:
        data = Manifest(self.target).payload()
        data.update(schema="cp33-l-voice-v1", agent_configuration_sha256=self.agent_configuration_sha256,
                    worker_sha256=worker_digest(), approval="EXTERNAL_RECORD_REQUIRED")
        return data

    @property
    def digest(self) -> str:
        return sha256_canonical(self.payload())


def run_hosted(plan: HostedPlan) -> tuple:
    approval.check(type(plan) is HostedPlan)
    with approval.approved_session("voice", plan.digest, worker_digest()) as session:
        approval.check(not list(session.state.iterdir()))
        path = session.state / "attempts.sqlite3"
        approval.save(path, b"")
        db = sqlite3.connect(path)
        try:
            ledger = Ledger(db, plan)
            with httpx.Client(transport=httpx.HTTPTransport(retries=0, trust_env=False),
                              trust_env=False, follow_redirects=False, timeout=httpx.Timeout(10, connect=3)) as client:
                evidence = _exercise(client, ledger, target=plan.target, session=session)
            approval.save(session.state / "hosted-review.json", canonical_json_bytes({
                "manifest_sha256": plan.digest, "source": "provider_hosted_simulation",
                "results": [asdict(item) for item in evidence],
                "linguistic_review": "pending", "human_consent": False, "external_execution": False,
            }))
            return evidence
        finally:
            db.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("prepare", "run"))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        raw = approval.read_private(args.path, 16384)
        data = loads_strict_unique_json(raw)
        plan = HostedPlan(Target(**data["target"]), data["agent_configuration_sha256"])
        if args.mode == "prepare":
            approval.check(set(data) == {"target", "agent_configuration_sha256"})
            sys.stdout.buffer.write(canonical_json_bytes(plan.payload()))
        else:
            approval.check(canonical_json_bytes(plan.payload()) == raw)
            results = run_hosted(plan)
            for item in results:
                print(item.case_name, item.judge_outcomes, "Scripted match", item.deterministic_match,
                      "Linguistic review pending")
        return 0
    except Exception:
        print("Voice handoff blocked or incomplete. Check the private journal. Do not create another run.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
