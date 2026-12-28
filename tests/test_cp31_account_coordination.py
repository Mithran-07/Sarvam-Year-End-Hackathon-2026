"""Only temporary account roots and synthetic operations. No network or credentials."""
from dataclasses import replace
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import pytest

from conformaindic import account_coordinator as ac
from conformaindic.account_coordinator import (
    CoordinationBlocked, NativeState, Operation, RUNNERS,
    execute_fixture, provision_fixture, reconcile_fixture,
)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def operation(runner="pilot", key="operation"):
    return Operation(digest("account"), runner, digest(key), digest("manifest"), digest("request"))


@pytest.fixture
def account(tmp_path):
    root = tmp_path.resolve() / "account"
    root.mkdir(mode=0o700)
    states = {name: NativeState(0, 3) for name in RUNNERS}
    return provision_fixture(root, digest("account"), states), states


def rows(binding):
    with sqlite3.connect(binding.root / ac.FILES[1]) as db:
        return db.execute("SELECT runner, operation, state, evidence FROM attempts").fetchall()


def perform(binding, states, op, observed):
    def send():
        observed.append(rows(binding))
        previous = states[op.runner]
        states[op.runner] = replace(previous, consumed=previous.consumed + 1)
        return digest("receipt")

    execute_fixture(binding, op, lambda: states, send)


@pytest.mark.parametrize("runner", RUNNERS)
def test_committed_before_send_and_no_duplicate(account, runner):
    binding, states = account
    received = []
    op = operation(runner)
    perform(binding, states, op, received)
    assert received == [[(runner, op.operation, "uncertain", None)]]
    assert rows(binding) == [(runner, op.operation, "confirmed", digest("receipt"))]
    for other in RUNNERS:
        with pytest.raises(CoordinationBlocked):
            perform(binding, states, replace(op, runner=other, manifest=digest("other")), received)
    assert len(received) == 1
    assert len(rows(binding)) == 1


@pytest.mark.parametrize("runner", RUNNERS)
def test_any_native_inconsistency_blocks_every_runner(account, runner):
    binding, states = account
    observed = []
    for bad in (NativeState(1, 3), NativeState(0, 2), NativeState(0, 3, True),
                NativeState(False, 3), NativeState(-1, 3)):
        states[runner] = bad
        with pytest.raises(CoordinationBlocked):
            perform(binding, states, operation(), observed)
    del states[runner]
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(), observed)
    assert not observed and not rows(binding)


def test_ceiling_and_historical_usage(tmp_path):
    states = {name: NativeState(0, 3) for name in RUNNERS}
    states["pilot"] = NativeState(47, 48)
    binding = provision_fixture(tmp_path.resolve(), digest("account"), states)
    observed = []
    perform(binding, states, operation(), observed)
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(key="other"), observed)
    assert len(observed) == 1


@pytest.mark.parametrize("name", ac.FILES)
@pytest.mark.parametrize("change", ["missing", "replaced", "symlink", "hardlink", "permissions"])
def test_file_identity_and_permissions(account, name, change):
    binding, states = account
    path = binding.root / name
    other = binding.root.parent / "other"
    if change == "hardlink":
        os.link(path, other)
    elif change == "permissions":
        path.chmod(0o644)
    else:
        path.rename(other)
        if change == "replaced":
            shutil.copyfile(other, path)
            path.chmod(0o600)
        elif change == "symlink":
            path.symlink_to(other)
    observed = []
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(), observed)
    assert not observed


def test_directory_account_and_ownership(account, monkeypatch):
    binding, states = account
    observed = []
    alias = binding.root.parent / "alias"
    alias.symlink_to(binding.root)
    for bad in (replace(binding, root=alias), replace(binding, root=Path(".")),
                replace(binding, account=digest("different"))):
        with pytest.raises(CoordinationBlocked):
            perform(bad, states, operation(), observed)
    binding.root.chmod(0o755)
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(), observed)
    binding.root.chmod(0o700)
    monkeypatch.setattr(os, "getuid", lambda: -1)
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(), observed)
    assert not observed


@pytest.mark.parametrize("target", ["journal", "seal", "sidecar"])
def test_corruption_is_not_repaired(account, target):
    binding, states = account
    path = binding.root / {"journal": ac.FILES[1], "seal": ac.FILES[2],
                           "sidecar": "attempts.sqlite3-journal"}[target]
    path.write_bytes(b"broken")
    observed = []
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(), observed)
    assert not observed and path.read_bytes() == b"broken"


def test_reject_wrong_account_and_untrusted_text(account):
    binding, states = account
    observed = []
    for op in (replace(operation(), account=digest("other")), operation("unknown"),
               replace(operation(), request_hash="synthetic-secret")):
        with pytest.raises(CoordinationBlocked) as error:
            perform(binding, states, op, observed)
        assert "synthetic-secret" not in str(error.value)
    assert not observed and not rows(binding)


@pytest.mark.parametrize("stage", ["reserve", "receipt"])
def test_transaction_failure_is_sticky(account, monkeypatch, stage):
    binding, states = account
    observed = []
    original = ac._connect

    def connect(path):
        db = original(path)
        blocked = sqlite3.SQLITE_INSERT if stage == "reserve" else sqlite3.SQLITE_UPDATE
        db.set_authorizer(lambda action, *args: sqlite3.SQLITE_DENY if action == blocked else sqlite3.SQLITE_OK)
        return db

    monkeypatch.setattr(ac, "_connect", connect)
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(), observed)
    assert len(observed) == int(stage == "receipt")
    assert (binding.root / ac.FILES[2]).read_bytes() == b"DIRTY"
    monkeypatch.setattr(ac, "_connect", original)
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(key="other"), observed)
    assert len(observed) == int(stage == "receipt")


@pytest.mark.parametrize("error_kind", [TimeoutError, CoordinationBlocked])
def test_uncertain_is_consumed_until_explicit_review(account, error_kind):
    binding, states = account
    op = operation()
    observed = []

    def uncertain():
        states["pilot"] = NativeState(1, 3)
        raise error_kind("synthetic-secret")

    with pytest.raises(CoordinationBlocked) as error:
        execute_fixture(binding, op, lambda: states, uncertain)
    assert "synthetic-secret" not in str(error.value)
    assert rows(binding) == [("pilot", op.operation, "uncertain", None)]
    for runner in RUNNERS:
        with pytest.raises(CoordinationBlocked):
            perform(binding, states, operation(runner, "other"), observed)
    assert not observed
    with pytest.raises(CoordinationBlocked):
        reconcile_fixture(binding, op.operation, "missing-evidence", lambda: states)
    reconcile_fixture(binding, op.operation, digest("owner review"), lambda: states)
    assert rows(binding)[0][2:] == ("reviewed_consumed", digest("owner review"))
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, op, observed)
    perform(binding, states, operation("voice_agents", "other"), observed)
    assert len(observed) == 1 and states["pilot"].consumed == 1


def test_replaced_lock_during_dispatch_leaves_uncertain(account):
    binding, states = account

    def send():
        states["pilot"] = NativeState(1, 3)
        path = binding.root / ac.FILES[0]
        path.rename(binding.root.parent / "old.lock")
        path.touch(mode=0o600)
        return digest("receipt")

    with pytest.raises(CoordinationBlocked):
        execute_fixture(binding, operation(), lambda: states, send)
    assert rows(binding)[0][2] == "uncertain"
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(key="another"), [])


def test_account_scopes_are_independent(tmp_path, account):
    binding, states = account
    other = tmp_path.resolve() / "other"
    other.mkdir(mode=0o700)
    other_states = dict(states)
    second = provision_fixture(other, digest("second"), other_states)
    observed = []

    def send():
        perform(second, other_states, replace(operation(), account=second.account), observed)
        states["pilot"] = NativeState(1, 3)
        return digest("receipt")

    execute_fixture(binding, operation(), lambda: states, send)
    assert len(observed) == 1 and rows(second) == rows(binding)


def test_native_receipt_missing_stays_uncertain(account):
    binding, states = account
    with pytest.raises(CoordinationBlocked):
        execute_fixture(binding, operation(), lambda: states, lambda: digest("receipt"))
    assert rows(binding)[0][2] == "uncertain"
    with pytest.raises(CoordinationBlocked):
        reconcile_fixture(binding, operation().operation, digest("review"), lambda: states)


def child(binding, mode):
    other = binding.root.parent / "second_checkout"
    package = other / "conformaindic"
    package.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ac.__file__, package / "account_coordinator.py")
    script = """import os
from pathlib import PosixPath
from conformaindic.account_coordinator import *
binding = BINDING
op = OPERATION
states = dict(zip(RUNNERS, binding.baseline))
def send():
    if MODE == 'after':
        (binding.root.parent / 'sent').write_text('synthetic')
    os._exit(23)
try:
    execute_fixture(binding, op, lambda: states, send)
except CoordinationBlocked:
    print('blocked')
"""
    script = script.replace("BINDING", repr(binding)).replace("OPERATION", repr(operation("voice_agents", "child")))
    script = script.replace("MODE", repr(mode))
    return subprocess.run([sys.executable, "-B", "-c", script], cwd=other,
                          env={**os.environ, "PYTHONPATH": str(other)}, capture_output=True,
                          text=True, timeout=20)


@pytest.mark.parametrize("runner", RUNNERS)
def test_cross_process_cross_checkout_contention(account, runner):
    binding, states = account

    def send():
        result = child(binding, "before")
        assert result.returncode == 0 and result.stdout.strip() == "blocked"
        states[runner] = NativeState(1, 3)
        return digest("receipt")

    execute_fixture(binding, operation(runner), lambda: states, send)
    assert len(rows(binding)) == 1


@pytest.mark.parametrize("mode", ["before", "after"])
def test_process_death_around_synthetic_dispatch(account, mode):
    binding, states = account
    result = child(binding, mode)
    assert result.returncode == 23, result.stderr
    assert (binding.root.parent / "sent").exists() == (mode == "after")
    assert rows(binding)[0][2] == "uncertain"
    observed = []
    with pytest.raises(CoordinationBlocked):
        perform(binding, states, operation(), observed)
    assert not observed


def test_existing_native_ledgers_in_one_synthetic_account(tmp_path):
    from conformaindic.content_studio_runner import ContentStudioDubbingLedger
    from conformaindic.exploratory_ledger import PHASE_2_NAME, PersistentExploratoryLedger
    from conformaindic.integrations.voice_agents_fixtures import TARGET
    from conformaindic.integrations.voice_agents_runner import Ledger, Manifest, MAX_ATTEMPTS
    from conformaindic.prism_client import PersistentBudgetLedger

    root = tmp_path.resolve() / "account"
    root.mkdir(mode=0o700)
    pilot = PersistentBudgetLedger(tmp_path / "pilot.json")
    exploratory = PersistentExploratoryLedger(tmp_path / "explore.json", log_path=tmp_path / "log.jsonl")
    studio = ContentStudioDubbingLedger(tmp_path / "studio.json", tmp_path / "studio.jsonl")
    pilot.initialize_ledger()
    exploratory.initialize_ledger()
    studio.initialize()
    with sqlite3.connect(tmp_path / "voice.sqlite3") as db:
        voice = Ledger(db, Manifest(TARGET))

        def read_native():
            p = pilot.read_state()
            phases = exploratory.load_state()["phases"].values()
            s = studio.load()
            count, pending = db.execute(
                "SELECT count(*), count(*) FILTER (WHERE state='uncertain') FROM attempts"
            ).fetchone()
            return {
                "pilot": NativeState(p["total_attempts"], p["hard_cap_calls"], bool(p["in_flight_requests"])),
                "exploratory": NativeState(
                    sum(x["http_requests_attempted"] for x in phases),
                    sum(x["max_http_requests"] for x in phases),
                    any(x["in_flight_requests"] or x["ambiguous_consumed_requests"] or
                        x["pending_checkpoint"] or x["halted_reason"] for x in phases),
                ),
                "content_studio": NativeState(s["http_requests_consumed"], s["max_http_requests"],
                                              bool(s["in_flight_step"])),
                "voice_agents": NativeState(count, MAX_ATTEMPTS, bool(pending)),
            }

        binding = provision_fixture(root, digest("account"), read_native())

        def pilot_send():
            pilot.reserve_attempt(attempt_id="synthetic-pilot", request_key="fixture-key")
            pilot.mark_attempt_finished("synthetic-pilot", status="completed")
            return digest("pilot receipt")

        def exploratory_send():
            attempt = exploratory.reserve_http_request(PHASE_2_NAME, "fixture", method="GET", endpoint="/fixture")
            exploratory.finalize_http_request(PHASE_2_NAME, attempt, outcome="ok", http_status=200)
            return digest("exploratory receipt")

        def studio_send():
            studio.reserve_http_request("fixture", "POST", "/fixture")
            studio.mark_http_completed("fixture")
            return digest("studio receipt")

        def voice_send():
            attempt = voice.reserve("fixture")
            voice.receipt(attempt, "fixture")
            return digest("voice receipt")

        for runner, send in zip(RUNNERS, (pilot_send, exploratory_send, studio_send, voice_send), strict=True):
            execute_fixture(binding, operation(runner, runner), read_native, send)
        assert [row[0] for row in rows(binding)] == list(RUNNERS)
        assert all(row[2] == "confirmed" for row in rows(binding))
        studio.reserve_http_request("interrupted", "POST", "/fixture")
        with pytest.raises(CoordinationBlocked):
            execute_fixture(binding, operation("pilot", "new"), read_native, pilot_send)
        assert len(rows(binding)) == 4
