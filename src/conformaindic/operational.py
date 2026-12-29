"""Explicitly authorized, local-only Safari service. No background provider calls."""
from __future__ import annotations

import argparse
import io
import json
import os
import secrets
import stat
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

from conformaindic.live_server import make_live_handler
from conformaindic.viveka_live import LiveSessionController

OWNER_LIMITS = dict(max_prism_calls=10, max_105b_calls=10, max_doc_ai_calls=3,
                    max_stt_calls=3, max_tts_calls=3, max_global_est_inr=10.0)
OWNER_WINDOW = 4 * 3600
OWNER_ORIGIN = "127.0.0.1:8795"
APPROVAL = "APPROVE OWNER 10/10/3/3/3 INR10 4H"


def valid_document(raw: bytes, content_type: str) -> bool:
    """Validate the submitted bytes before reserving a two-page job."""
    try:
        if content_type == "application/pdf":
            from pypdf import PdfReader
            if not raw.startswith(b"%PDF-"):
                return False
            reader = PdfReader(io.BytesIO(raw), strict=True)
            return not reader.is_encrypted and 1 <= len(reader.pages) <= 2
        from PIL import Image
        formats = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}
        with Image.open(io.BytesIO(raw), formats=[formats[content_type]]) as image:
            if image.width * image.height > 20_000_000 or getattr(image, "n_frames", 1) != 1:
                return False
            image.verify()
        return True
    except Exception:
        return False


def _protected(path: Path, *, directory: bool = False) -> os.stat_result:
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != (0o700 if directory else 0o600)
            or (not directory and info.st_nlink != 1)):
        raise ValueError("Unsafe private permissions.")
    return info


def _create(path: Path, value: str) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        file.write(value)
        file.flush()
        os.fsync(file.fileno())


def owner_controller(root: Path, *, activate: bool) -> LiveSessionController:
    """Provision once, then resume only the original, unexpired allowance."""
    _protected(root, directory=True)
    key_path = root / "provider.key"
    _protected(key_path)
    key = key_path.read_text(encoding="utf-8").strip()
    if not key or any(c.isspace() for c in key):
        raise ValueError("Invalid server credential.")
    state = root / "cp42-owner"
    ledger = state / "attempts.jsonl"
    record = state / "approval.json"
    code_path = state / "access-code"
    if activate:
        state.mkdir(mode=0o700)
        _create(ledger, "")
        info = _protected(ledger)
        _create(code_path, secrets.token_urlsafe(32))
        _create(record, json.dumps({
            "approval": APPROVAL, "expires_at": time.time() + OWNER_WINDOW,
            "ledger": [info.st_dev, info.st_ino],
        }))
    _protected(state, directory=True)
    _protected(record)
    _protected(code_path)
    info = _protected(ledger)
    data = json.loads(record.read_text(encoding="utf-8"))
    if data["approval"] != APPROVAL or data["ledger"] != [info.st_dev, info.st_ino]:
        raise ValueError("Invalid approval or ledger binding.")
    token = code_path.read_text(encoding="utf-8")
    if len(token) < 32:
        raise ValueError("Invalid access code.")
    return LiveSessionController(
        **OWNER_LIMITS, operational=True, expires_at=data["expires_at"],
        api_key_override=key, access_token_override=token, allow_live_override=True,
        ledger_path=ledger, max_concurrent_requests=1,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("activate", "resume"))
    parser.add_argument("--approval", default="")
    args = parser.parse_args()
    os.umask(0o077)
    if os.getenv("CONFORMAINDIC_PUBLIC_OFFLINE_ONLY") == "1":
        raise SystemExit("Public offline mode is active.")
    import pypdf  # noqa: F401
    from PIL import Image  # noqa: F401

    static = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if not (static / "index.html").is_file():
        raise SystemExit("Build the frontend before launching.")
    # Bind before creating a new allowance. An occupied port leaves all state unchanged.
    with ThreadingHTTPServer(("127.0.0.1", 8795), None) as server:
        activate = args.command == "activate"
        if activate and args.approval != APPROVAL:
            raise SystemExit("Authorization not granted.")
        root = Path.home() / ".conformaindic-cp33l"
        controller = owner_controller(root, activate=activate)
        server.RequestHandlerClass = make_live_handler(
            controller=controller, static_dir=static, allowed_origins=(OWNER_ORIGIN,),
        )
        print(f"Owner service ready at http://{OWNER_ORIGIN}/playground", flush=True)
        print("Use the private access code in cp42-owner/access-code locally.", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, ImportError):
        raise SystemExit("Startup blocked. Check the port, dependencies, private permissions and approval state.") from None
