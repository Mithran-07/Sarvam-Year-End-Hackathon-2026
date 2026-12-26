"""Shared account-level local live execution lock for ConformaIndic.

Prevents concurrent local live API executions across separate runners
(e.g. `src/pilot.py` and `src/exploratory_smoke.py`) sharing the same Sarvam
account balance. Uses an OS-level exclusive non-blocking `fcntl.flock` lock on
POSIX (macOS/Linux) so lock ownership is released automatically if a process
terminates unexpectedly and explicitly on context exit / exceptions.
"""

from __future__ import annotations

import errno
import fcntl
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_ACCOUNT_LOCK_PATH = Path(__file__).resolve().parents[2] / "results" / ".sarvam_account_live.lock"

ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE = (
    "TRUST BOUNDARY: Local filesystem locking (`fcntl.flock`) prevents concurrent "
    "local executions of ConformaIndic runners on this host only. It CANNOT detect, "
    "coordinate, or prevent external account activity from other machines, browsers, "
    "notebooks, dashboards, or separate API keys sharing the same Sarvam account."
)


class AccountExecutionLockError(RuntimeError):
    """Raised fail-closed when the shared local account live execution lock cannot be acquired."""


class AccountExecutionLock:
    """Exclusive non-blocking inter-process lock spanning all local live Sarvam runners.

    Usage:
        with AccountExecutionLock(path=..., runner="pilot.py", metadata={...}) as lock:
            ...

    Raises:
        AccountExecutionLockError: If another local process already holds the lock
            (or if the lock file cannot be opened/locked).
    """

    def __init__(
        self,
        path: Path | str = DEFAULT_ACCOUNT_LOCK_PATH,
        *,
        runner: str = "unknown",
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.path = Path(path)
        self.runner = str(runner)
        self.metadata = dict(metadata) if metadata else {}
        self._fd: int | None = None
        self.acquired_utc: str | None = None
        self.holder_info: dict[str, Any] | None = None

    @property
    def is_locked(self) -> bool:
        return self._fd is not None

    def _read_existing_holder(self, fd: int) -> str:
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            raw = os.read(fd, 4096).decode("utf-8", errors="replace").strip()
            return raw or "unknown"
        except OSError:
            return "unknown"

    def _write_holder_metadata(self, fd: int) -> dict[str, Any]:
        info: dict[str, Any] = {
            "pid": os.getpid(),
            "ppid": os.getppid(),
            "runner": self.runner,
            "acquired_utc": datetime.now(timezone.utc).isoformat(),
            "trust_boundary_note": ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE,
        }
        if self.metadata:
            info["metadata"] = self.metadata
        payload = (json.dumps(info, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
        os.lseek(fd, 0, os.SEEK_SET)
        os.ftruncate(fd, 0)
        os.write(fd, payload)
        try:
            os.fsync(fd)
        except OSError:
            pass
        return info

    def acquire(self) -> "AccountExecutionLock":
        if self._fd is not None:
            return self
        self.path.parent.mkdir(parents=True, exist_ok=True)
        flags = os.O_CREAT | os.O_RDWR
        try:
            fd = os.open(str(self.path), flags, 0o600)
        except OSError as exc:
            raise AccountExecutionLockError(
                f"Failed to open shared account live execution lock {self.path}: {exc}"
            ) from None
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            holder = self._read_existing_holder(fd) if exc.errno in (errno.EACCES, errno.EAGAIN) else ""
            try:
                os.close(fd)
            except OSError:
                pass
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                raise AccountExecutionLockError(
                    f"Shared account live execution lock {self.path} is already held by another local "
                    f"process ({holder}). Refusing concurrent live execution. "
                    f"{ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE}"
                ) from None
            raise AccountExecutionLockError(
                f"Failed to acquire shared account live execution lock {self.path}: {exc}"
            ) from None

        try:
            info = self._write_holder_metadata(fd)
        except Exception as exc:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
            try:
                os.close(fd)
            except OSError:
                pass
            raise AccountExecutionLockError(
                f"Failed writing holder metadata to account lock {self.path}: {exc}"
            ) from None

        self._fd = fd
        self.acquired_utc = info["acquired_utc"]
        self.holder_info = info
        return self

    def release(self) -> None:
        fd = self._fd
        if fd is None:
            return
        self._fd = None
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            os.ftruncate(fd, 0)
            os.fsync(fd)
        except OSError:
            pass
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        try:
            os.close(fd)
        except OSError:
            pass

    def __enter__(self) -> "AccountExecutionLock":
        return self.acquire()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.release()


__all__ = [
    "ACCOUNT_LOCK_TRUST_BOUNDARY_NOTE",
    "DEFAULT_ACCOUNT_LOCK_PATH",
    "AccountExecutionLock",
    "AccountExecutionLockError",
]
