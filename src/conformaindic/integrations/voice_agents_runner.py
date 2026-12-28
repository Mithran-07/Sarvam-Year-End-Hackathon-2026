"""Bounded Tests protocol. The private hosted command owns authorization and transport."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import fcntl
import os
from pathlib import Path
import sqlite3
import stat
import time
from typing import Iterator

import httpx

from .common import LiveCallBlockedError, SarvamIntegrationError, sha256_bytes
from .voice_agents import (
    Evidence, Target, canonical, decode, exact, fields, identifier, request, require,
    run_status, suite_ids, verify_result,
)
from .voice_agents_fixtures import TARGET
from .voice_agents_scenarios import CASES, OPTION_INTENTS
from conformaindic.private_demo import approval

APPROVED_VOICE_MANIFEST_SHA256 = None
MAX_ATTEMPTS = 10
POLL_SECONDS = (30, 60, 120, 240)


@dataclass(frozen=True, slots=True)
class Manifest:
    target: Target

    def __post_init__(self):
        require(type(self.target) is Target)

    def payload(self) -> dict:
        return {
            "approval": "UNAPPROVED", "target": asdict(self.target), "suite": self.target.suite_body(),
            "scenario_sha256": sha256_bytes(canonical([asdict(case) for case in CASES])),
            "option_intents": OPTION_INTENTS,
            "run": self.target.run_body(), "base": self.target.base,
            "operations": ["POST base", "GET /{suite}", "POST /{suite}/runs",
                           "GET /{suite}/runs/{run}", "GET /{suite}/runs/{run}/test-cases/{case}"],
            "poll_seconds_from_queue": POLL_SECONDS, "max_attempts": MAX_ATTEMPTS,
            "suites": 1, "conversations": len(CASES), "retries": 0, "telephone_calls": 0,
            "estimated_inr_before_tax": 6, "proposed_ceiling_inr_before_tax": 10,
            "agent_configuration_sha256": None, "account_coordination_approved": False,
            "external_activity_checked": False,
        }

    @property
    def digest(self) -> str:
        return sha256_bytes(canonical(self.payload()))


def run_live(manifest: Manifest, expected_sha256: str) -> None:
    """No dispatch path. A matching caller-supplied digest is never authorization."""
    if (type(manifest) is not Manifest or APPROVED_VOICE_MANIFEST_SHA256 is None
            or manifest.digest != expected_sha256 or manifest.digest != APPROVED_VOICE_MANIFEST_SHA256):
        raise LiveCallBlockedError("Voice Agents manifest is unapproved")
    raise LiveCallBlockedError("Live transport and account coordination are disabled")


@contextmanager
def account_lock(root: Path) -> Iterator[None]:
    """Synthetic prototype. The host must provision and pin the shared root and inode."""
    require(root.is_absolute() and root.resolve(strict=True) == root)
    info = root.stat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and
            stat.S_IMODE(info.st_mode) == 0o700)
    path = root / "account.lock"
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        locked = os.fstat(fd)
        require(stat.S_ISREG(locked.st_mode) and locked.st_nlink == 1 and
                locked.st_uid == os.getuid() and stat.S_IMODE(locked.st_mode) == 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(os.path.samestat(locked, path.stat(follow_symlinks=False)))
        yield
    finally:
        os.close(fd)


class IncompleteRun(SarvamIntegrationError):
    """Polling exhausted. A real queued run could still be billable."""


class Ledger:
    """One durable, non-resumable session per provisioned account root."""

    def __init__(self, db: sqlite3.Connection, manifest: Manifest):
        self.db = db
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA fullfsync=ON")
        with db:
            db.execute("CREATE TABLE session (slot INTEGER PRIMARY KEY, digest TEXT, state TEXT)")
            db.execute("CREATE TABLE attempts (number INTEGER PRIMARY KEY, step TEXT, state TEXT, "
                       "reference TEXT)")
            db.execute("INSERT INTO session VALUES (1, ?, 'incomplete')", (manifest.digest,))

    def reserve(self, step: str) -> int:
        with self.db:
            count, pending = self.db.execute(
                "SELECT count(*), count(*) FILTER (WHERE state='uncertain') FROM attempts"
            ).fetchone()
            require(count < MAX_ATTEMPTS and not pending)
            self.db.execute("INSERT INTO attempts VALUES (?, ?, 'uncertain', NULL)", (count + 1, step))
        return count + 1

    def receipt(self, number: int, reference: str) -> None:
        with self.db:
            result = self.db.execute(
                "UPDATE attempts SET state='validated', reference=? WHERE number=? AND state='uncertain'",
                (identifier(reference), number),
            )
            require(result.rowcount == 1)

    def finish(self, state: str) -> None:
        with self.db:
            self.db.execute("UPDATE session SET state=?", (state,))


def _exercise(client: httpx.Client, ledger: Ledger, *, target: Target = TARGET,
              session: approval.Session | None = None) -> tuple[Evidence, ...]:
    hosted = session is not None

    def send(step: str, status: int, *ids: str) -> tuple[int, dict]:
        wire = request(target, step, *ids)
        if hosted:
            session.verify()
            require(session.operation == "voice" and target != TARGET)
            wire.headers["X-API-Key"] = session.key
        attempt = ledger.reserve(step)
        response = client.send(wire, follow_redirects=False)
        data = decode(response, status)
        if hosted:
            require(session.key.encode("ascii") not in response.content)
            approval.save(session.state / f"{attempt:02d}-{step}.json", response.content)
        return attempt, data

    attempt, created = send("create", 201)
    fields(created, "test_suite_id")
    suite = identifier(created["test_suite_id"])
    ledger.receipt(attempt, suite)
    attempt, body = send("suite", 200, suite)
    ids = suite_ids(body, target, suite)
    ledger.receipt(attempt, suite)
    attempt, queued = send("start", 202, suite)
    fields(queued, "run_id test_suite_id scope status")
    exact(queued["scope"], "suite")
    exact(queued["test_suite_id"], suite)
    require(queued["status"] in ("created", "running"))
    run = identifier(queued["run_id"])
    ledger.receipt(attempt, run)

    previous = 0
    previous_counts = (0,) * len(CASES)
    started = time.monotonic()
    for offset in POLL_SECONDS:
        if hosted:
            time.sleep(max(0, started + offset - time.monotonic()))
        attempt, poll = send("poll", 200, suite, run)
        status, done, counts = run_status(poll, target, suite, run, ids)
        require(done >= previous and status != "failed")
        require(all(current >= prior for current, prior in zip(counts, previous_counts)))
        ledger.receipt(attempt, run)
        previous = done
        previous_counts = counts
        if status == "completed":
            break
    else:
        ledger.finish("poll_exhausted_potentially_billable")
        raise IncompleteRun("Incomplete run. A queued provider run could still be billable.")

    evidence = []
    seen = set()
    for case, case_id, passed in zip(CASES, ids, counts):
        attempt, body = send("result", 200, suite, run, case_id)
        result = verify_result(body, suite, run, case_id, case, passed, hosted=hosted)
        require(result.interaction_id not in seen)
        seen.add(result.interaction_id)
        ledger.receipt(attempt, case_id)
        evidence.append(result)
    ledger.finish("hosted_complete" if hosted else "fixture_complete")
    return tuple(evidence)


def run_offline(root: Path, transport: httpx.MockTransport) -> tuple[Evidence, ...]:
    """Only local fixtures. The root must already contain an owner-only account.lock."""
    require(type(transport) is httpx.MockTransport)
    require(getattr(transport.handle_request, "__func__", None) is httpx.MockTransport.handle_request)
    try:
        with account_lock(root):
            path = root / "offline.sqlite3"
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            os.close(fd)
            db = sqlite3.connect(path)
            try:
                ledger = Ledger(db, Manifest(TARGET))
                with httpx.Client(transport=transport, trust_env=False, follow_redirects=False,
                                  timeout=httpx.Timeout(10, connect=3)) as client:
                    return _exercise(client, ledger)
            finally:
                db.close()
    except IncompleteRun:
        raise
    except Exception:
        # Never propagate transport errors, headers, raw payloads or credential-bearing URLs.
        pass
    raise SarvamIntegrationError("Offline replay blocked or incomplete. Do not resubmit.")
