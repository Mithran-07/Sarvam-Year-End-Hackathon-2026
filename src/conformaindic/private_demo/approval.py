"""Private single-operator gate, shared only by the three one-shot commands."""
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import fcntl
import hashlib
import os
from pathlib import Path
import re
import stat

from conformaindic.governance.integrity import canonical_json_bytes
from conformaindic.science.probability import loads_strict_unique_json
from . import approval_pins

OPS = ("prism", "voice", "dubbing")


class Blocked(RuntimeError):
    pass


def check(valid: bool) -> None:
    if not valid:
        raise Blocked("Private operation blocked.")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _identity(path: Path, directory: bool = False) -> list[int]:
    info = path.stat(follow_symlinks=False)
    check(path.is_absolute() and path.resolve(strict=True) == path and info.st_uid == os.getuid())
    check(stat.S_IMODE(info.st_mode) == (0o700 if directory else 0o600))
    check(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return [info.st_dev, info.st_ino]


def read_private(path: Path, limit: int) -> bytes:
    _identity(path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        check(os.path.samestat(os.fstat(stream.fileno()), path.stat(follow_symlinks=False)))
        data = stream.read(limit + 1)
    check(0 < len(data) <= limit)
    return data


def save(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def _record(operation: str, manifest: str, worker: str) -> tuple[Path, dict]:
    check(operation in OPS and os.environ.get("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY", "").strip() != "1")
    pin = getattr(approval_pins, operation.upper() + "_RECORD_SHA256")
    check(type(pin) is str and bool(re.fullmatch("[0-9a-f]{64}", pin)))
    root = Path.home() / ".conformaindic-cp33l"
    _identity(root, True)
    raw = read_private(root / (operation + ".approval.json"), 8192)
    check(digest(raw) == pin)
    record = loads_strict_unique_json(raw)
    check(raw == canonical_json_bytes(record))
    check(set(record) == {"operation", "manifest_sha256", "worker_sha256", "account_sha256",
                          "operator_sha256", "expires_utc", "root", "lock", "state", "key_sha256",
                          "owner_approval", "spending_exposure", "external_inactivity", "retention_approved"})
    check(record["operation"] == operation and record["manifest_sha256"] == manifest
          and record["worker_sha256"] == worker)
    for key in ("account_sha256", "operator_sha256", "key_sha256"):
        check(bool(re.fullmatch("[0-9a-f]{64}", record[key])))
    check(record["owner_approval"] is True and record["external_inactivity"] is True
          and record["retention_approved"] is True and bool(record["spending_exposure"].strip()))
    expiry = datetime.fromisoformat(record["expires_utc"])
    check(expiry.tzinfo == timezone.utc and datetime.now(timezone.utc) < expiry)
    check(record["root"] == _identity(root, True) and record["lock"] == _identity(root / "account.lock")
          and record["state"] == _identity(root / operation, True))
    return root, record


@dataclass(frozen=True, slots=True)
class Session:
    operation: str
    root: Path
    record: dict
    key: str = field(repr=False)

    @property
    def state(self) -> Path:
        return self.root / self.operation

    def verify(self) -> None:
        root, record = _record(self.operation, self.record["manifest_sha256"], self.record["worker_sha256"])
        check(root == self.root and record == self.record)
        check(digest(self.key.encode("ascii")) == record["key_sha256"])


@contextmanager
def approved_session(operation: str, manifest: str, worker: str):
    """Hold one local lock for the entire job. A crash or failure leaves a durable hold."""
    root, record = _record(operation, manifest, worker)
    lock = root / "account.lock"
    fd = os.open(lock, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check(os.path.samestat(os.fstat(fd), lock.stat(follow_symlinks=False)))
        check(not any(p.name.endswith(".pending") for p in root.iterdir()))
        check(not (root / (operation + ".completed")).exists())
        key = read_private(root / "provider.key", 1024)
        check(digest(key) == record["key_sha256"] and bool(re.fullmatch(rb"[!-~]+", key)))
        session = Session(operation, root, record, key.decode("ascii"))
        session.verify()
        pending = root / (operation + ".pending")
        save(pending, manifest.encode("ascii"))
        yield session
        session.verify()
        save(root / (operation + ".completed"), manifest.encode("ascii"))
        pending.unlink()
        os.fsync(fd)
    finally:
        os.close(fd)
