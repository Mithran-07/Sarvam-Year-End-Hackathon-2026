"""Single-use private attempt journal. The binding must be held outside the checkout."""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import fcntl
import os
from pathlib import Path
import stat
from typing import Iterator

from conformaindic.governance.integrity import canonical_json_bytes

from .prism_request import Manifest, sha

LOCK = "account.lock"
JOURNAL = "cp32-attempts.jsonl"


class JournalBlocked(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class Binding:
    root: Path
    account_sha256: str
    operator_sha256: str
    identities: tuple[tuple[int, int], ...]


def _pin(fd: int, *, directory: bool = False) -> tuple[int, int]:
    info = os.fstat(fd)
    if (info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != (0o700 if directory else 0o600)
            or (not directory and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1))):
        raise JournalBlocked("Unsafe journal identity.")
    return info.st_dev, info.st_ino


def _open_files(stack: ExitStack, root: Path, *, create: bool = False) -> list[int]:
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise JournalBlocked("Invalid account root.")
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    stack.callback(os.close, directory)
    if create and os.listdir(directory):
        raise JournalBlocked("Refusing to initialize a nonempty root.")
    _pin(directory, directory=True)
    fds = [directory]
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
    if create:
        flags |= os.O_CREAT | os.O_EXCL
    for name in (LOCK, JOURNAL):
        fd = os.open(name, flags, 0o600, dir_fd=directory)
        stack.callback(os.close, fd)
        fds.append(fd)
    return fds


def _header(binding: Binding) -> bytes:
    return canonical_json_bytes({"schema": "cp32-single-attempt-v1", "account": binding.account_sha256,
                                 "operator": binding.operator_sha256, "pins": binding.identities}) + b"\n"


def _append(fd: int, data: bytes) -> None:
    offset = os.fstat(fd).st_size
    if os.pwrite(fd, data, offset) != len(data):
        raise JournalBlocked("Incomplete durable write.")
    os.fsync(fd)


def provision_fixture(root: Path, manifest: Manifest) -> Binding:
    """Test harness only. No initialization or recovery from the dispatch path."""
    return initialize_empty(root, manifest)


def initialize_empty(root: Path, manifest: Manifest) -> Binding:
    """Initialize an empty session only after the external one-shot hold is durable."""
    if not manifest.account_sha256 or not manifest.operator_sha256:
        raise JournalBlocked("Missing fixture identity.")
    with ExitStack() as stack:
        fds = _open_files(stack, root, create=True)
        pins = tuple(_pin(fd, directory=i == 0) for i, fd in enumerate(fds))
        binding = Binding(root, manifest.account_sha256, manifest.operator_sha256, pins)
        _append(fds[2], _header(binding))
        os.fsync(fds[0])
        return binding


def _check(binding: Binding, fds: list[int]) -> None:
    directory, lock, journal = fds
    if (tuple(_pin(fd, directory=i == 0) for i, fd in enumerate(fds)) != binding.identities
            or not os.path.samestat(binding.root.stat(follow_symlinks=False), os.fstat(directory))
            or set(os.listdir(directory)) != {LOCK, JOURNAL}):
        raise JournalBlocked("Account binding changed.")
    for name, fd in ((LOCK, lock), (JOURNAL, journal)):
        if not os.path.samestat(os.stat(name, dir_fd=directory, follow_symlinks=False), os.fstat(fd)):
            raise JournalBlocked("Account file replaced.")


@contextmanager
def reserve(binding: Binding, manifest: Manifest) -> Iterator[int]:
    """Commit the only attempt before yielding. Any previous bytes block replay."""
    with ExitStack() as stack:
        if (type(binding) is not Binding or manifest.account_sha256 != binding.account_sha256
                or manifest.operator_sha256 != binding.operator_sha256):
            raise JournalBlocked("Wrong account or operator.")
        fds = _open_files(stack, binding.root)
        fcntl.flock(fds[1], fcntl.LOCK_EX | fcntl.LOCK_NB)
        _check(binding, fds)
        header = _header(binding)
        if os.pread(fds[2], len(header) + 1, 0) != header:
            raise JournalBlocked("Attempt already consumed or journal damaged.")
        entry = canonical_json_bytes({"state": "uncertain", "attempt": 1, "manifest_sha256": manifest.digest,
                                      "operation": str(manifest.request.request_id), "prior": sha(header)}) + b"\n"
        _append(fds[2], entry)
        _check(binding, fds)
        if os.pread(fds[2], len(header) + len(entry) + 1, 0) != header + entry:
            raise JournalBlocked("Reservation mismatch.")
        yield fds[2]
        _check(binding, fds)


def finish(fd: int, state: str, evidence_sha256: str | None = None) -> None:
    if state not in ("completed", "failed") or (state == "completed" and not evidence_sha256):
        raise JournalBlocked("Invalid completion.")
    prior = os.pread(fd, 4096, 0)
    if os.fstat(fd).st_size != len(prior):
        raise JournalBlocked("Unexpected journal size.")
    _append(fd, canonical_json_bytes({"state": state, "prior": sha(prior),
                                      "evidence_sha256": evidence_sha256}) + b"\n")
