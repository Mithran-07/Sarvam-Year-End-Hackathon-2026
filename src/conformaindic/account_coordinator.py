"""Offline coordinator for synthetic account roots. No credentials or network transport."""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import fcntl
import hashlib
import os
from pathlib import Path
import re
import sqlite3
import stat
from typing import Callable, Iterator, Mapping

RUNNERS = ("pilot", "exploratory", "content_studio", "voice_agents")
FILES = ("account.lock", "attempts.sqlite3", "journal.seal")
SCHEMA = """CREATE TABLE attempts (
    sequence INTEGER PRIMARY KEY, runner TEXT NOT NULL, operation TEXT UNIQUE NOT NULL,
    manifest TEXT NOT NULL, request_hash TEXT NOT NULL, state TEXT NOT NULL,
    evidence TEXT, CHECK(state IN ('uncertain','confirmed','reviewed_consumed'))
)"""


class CoordinationBlocked(RuntimeError):
    """Stop the entire account. Never resubmit an uncertain operation."""


def _check(valid: bool) -> None:
    if not valid:
        raise CoordinationBlocked("Synthetic account coordination blocked")


def _digest(value: str) -> None:
    _check(type(value) is str and bool(re.fullmatch("[a-f0-9]{64}", value)))


@dataclass(frozen=True, slots=True)
class NativeState:
    """Trusted normalized native ledger reading, including historical usage."""
    consumed: int
    ceiling: int
    unresolved: bool = False


@dataclass(frozen=True, slots=True)
class Binding:
    root: Path
    account: str
    identities: tuple[tuple[int, int], ...]
    baseline: tuple[NativeState, ...]


@dataclass(frozen=True, slots=True)
class Operation:
    account: str
    runner: str
    operation: str
    manifest: str
    request_hash: str


def _identity(fd: int, directory: bool = False) -> tuple[int, int]:
    info = os.fstat(fd)
    _check(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == (0o700 if directory else 0o600))
    _check(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return info.st_dev, info.st_ino


def _root(path: Path) -> int:
    _check(path.is_absolute() and path.resolve(strict=True) == path)
    return os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY | os.O_CLOEXEC)


def _open(directory: int, name: str, create: bool = False) -> int:
    flags = os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW
    if create:
        flags |= os.O_CREAT | os.O_EXCL
    return os.open(name, flags, 0o600, dir_fd=directory)


def _snapshot(states: Mapping[str, NativeState]) -> tuple[NativeState, ...]:
    _check(set(states) == set(RUNNERS))
    result = tuple(states[name] for name in RUNNERS)
    for state in result:
        _check(type(state) is NativeState and state.unresolved is False)
        _check(type(state.consumed) is int and type(state.ceiling) is int)
        _check(0 <= state.consumed <= state.ceiling and state.ceiling > 0)
    return result


def _seal(fd: int, value: bytes) -> None:
    os.ftruncate(fd, 0)
    _check(os.pwrite(fd, value, 0) == len(value))
    os.fsync(fd)


def _hash(fd: int) -> bytes:
    digest = hashlib.sha256()
    offset = 0
    while chunk := os.pread(fd, 65536, offset):
        digest.update(chunk)
        offset += len(chunk)
    return digest.hexdigest().encode("ascii")


def _connect(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=0)
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA fullfsync=ON")
    _check(db.execute("PRAGMA journal_mode").fetchone() == ("delete",))
    return db


def provision_fixture(root: Path, account: str, states: Mapping[str, NativeState]) -> Binding:
    """Initialize an empty, disposable root exactly once. Never called by dispatch."""
    _digest(account)
    baseline = _snapshot(states)
    with ExitStack() as stack:
        directory = _root(root)
        stack.callback(os.close, directory)
        identities = [_identity(directory, True)]
        _check(not os.listdir(directory))
        fds = []
        for name in FILES:
            fd = _open(directory, name, create=True)
            stack.callback(os.close, fd)
            identities.append(_identity(fd))
            fds.append(fd)
        binding = Binding(root, account, tuple(identities), baseline)
        db = _connect(root / FILES[1])
        stack.callback(db.close)
        with db:
            db.execute("CREATE TABLE binding (account TEXT PRIMARY KEY, baseline TEXT NOT NULL)")
            db.execute("INSERT INTO binding VALUES (?, ?)", (account, repr(baseline)))
            db.execute(SCHEMA)
        _seal(fds[2], _hash(fds[1]))
        os.fsync(directory)
        return binding


def _verify_files(binding: Binding, directory: int, fds: list[int]) -> None:
    _check(set(os.listdir(directory)) == set(FILES))
    _check(_identity(directory, True) == binding.identities[0])
    _check(os.path.samestat(binding.root.stat(follow_symlinks=False), os.fstat(directory)))
    for name, fd, pin in zip(FILES, fds, binding.identities[1:], strict=True):
        _check(_identity(fd) == pin)
        _check(os.path.samestat(os.stat(name, dir_fd=directory, follow_symlinks=False), os.fstat(fd)))


@contextmanager
def _locked(binding: Binding) -> Iterator[tuple[sqlite3.Connection, int, list[int]]]:
    try:
        with ExitStack() as stack:
            _check(type(binding) is Binding and len(binding.identities) == 4)
            _digest(binding.account)
            directory = _root(binding.root)
            stack.callback(os.close, directory)
            fds = []
            for name in FILES:
                fd = _open(directory, name)
                stack.callback(os.close, fd)
                fds.append(fd)
            fcntl.flock(fds[0], fcntl.LOCK_EX | fcntl.LOCK_NB)
            _verify_files(binding, directory, fds)
            _check(os.pread(fds[2], 65, 0) == _hash(fds[1]))
            db = _connect(binding.root / FILES[1])
            stack.callback(db.close)
            _check(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)])
            _check(db.execute("SELECT * FROM binding").fetchall() == [(binding.account, repr(binding.baseline))])
            _check(db.execute("SELECT sql FROM sqlite_schema WHERE name='attempts'").fetchone() == (SCHEMA,))
            yield db, directory, fds
        return
    except Exception:
        # Provider-like exceptions, paths and raw payloads must never enter the journal.
        pass
    raise CoordinationBlocked("Coordination failed. Stop and review the account.")


def _commit(binding: Binding, session: tuple, sql: str, values: tuple) -> None:
    db, directory, fds = session
    _verify_files(binding, directory, fds)
    _check(os.pread(fds[2], 65, 0) == _hash(fds[1]))
    # A failed transaction, uncertain commit or interrupted seal update poisons the journal.
    _seal(fds[2], b"DIRTY")
    with db:
        db.execute("BEGIN IMMEDIATE")
        _check(db.execute(sql, values).rowcount == 1)
    _verify_files(binding, directory, fds)
    os.fsync(directory)
    _seal(fds[2], _hash(fds[1]))


def _check_native(binding: Binding, db: sqlite3.Connection, read_native: Callable) -> tuple[NativeState, ...]:
    states = _snapshot(read_native())
    counts = dict(db.execute("SELECT runner, count(*) FROM attempts GROUP BY runner"))
    _check(set(counts) <= set(RUNNERS))
    for name, initial, current in zip(RUNNERS, binding.baseline, states, strict=True):
        _check(current.ceiling == initial.ceiling)
        _check(current.consumed == initial.consumed + counts.get(name, 0))
    return states


def execute_fixture(binding: Binding, op: Operation, read_native: Callable[[], Mapping[str, NativeState]],
                    send: Callable[[], str]) -> None:
    """One synthetic attempt. The callback maintains its native ledger and returns a receipt digest."""
    with _locked(binding) as session:
        db, directory, fds = session
        _check(type(op) is Operation and op.account == binding.account and op.runner in RUNNERS)
        for value in (op.operation, op.manifest, op.request_hash):
            _digest(value)
        _check(not db.execute("SELECT 1 FROM attempts WHERE state='uncertain' OR operation=?",
                              (op.operation,)).fetchone())
        states = _check_native(binding, db, read_native)
        state = states[RUNNERS.index(op.runner)]
        _check(state.consumed < state.ceiling)
        _commit(binding, session,
                "INSERT INTO attempts VALUES (NULL, ?, ?, ?, ?, 'uncertain', NULL)",
                (op.runner, op.operation, op.manifest, op.request_hash))
        _verify_files(binding, directory, fds)
        _check(os.pread(fds[2], 65, 0) == _hash(fds[1]))
        receipt = send()
        _digest(receipt)
        _check_native(binding, db, read_native)
        _commit(binding, session,
                "UPDATE attempts SET state='confirmed', evidence=? WHERE operation=? AND state='uncertain'",
                (receipt, op.operation))


def reconcile_fixture(binding: Binding, operation: str, review_digest: str,
                      read_native: Callable[[], Mapping[str, NativeState]]) -> None:
    """Explicit synthetic review only. Never infer delivery, refund an attempt or permit replay."""
    with _locked(binding) as session:
        _digest(operation)
        _digest(review_digest)
        _check_native(binding, session[0], read_native)
        _commit(binding, session,
                "UPDATE attempts SET state='reviewed_consumed', evidence=? "
                "WHERE operation=? AND state='uncertain'", (review_digest, operation))
