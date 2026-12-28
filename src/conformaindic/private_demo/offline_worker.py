"""Explicit offline operator handoff. No live command, credentials or injected response."""
import argparse
import os
from pathlib import Path
import sys

from conformaindic.governance.integrity import canonical_json_bytes

from .journal import provision_fixture
from .prism_handoff import MAX_PACKET_BYTES, export_result, fixture_manifest, import_request, import_result
from .prism_preview import EXAMPLES, fixture
from .prism_runner import _attempt


def replay_example(packet: bytes, root: Path) -> Path:
    """Use a fresh, empty owner-only test directory. Never reinitialize a previous session."""
    manifest = import_request(packet)
    name = next((key for key in EXAMPLES if manifest == fixture_manifest(key)), None)
    if name is None:
        raise ValueError("Only a fixed synthetic walkthrough can be replayed.")
    binding = provision_fixture(root, manifest)
    _, response = fixture(name)
    result = _attempt(manifest, binding, mock_response=canonical_json_bytes(response))
    evidence = export_result(result)
    import_result(name, evidence)
    path = root / "synthetic-result.json"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(evidence)
        stream.flush()
        os.fsync(stream.fileno())
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="CP32-R1 offline operator handoff")
    parser.add_argument("mode", choices=("inspect", "synthetic"))
    parser.add_argument("packet", type=Path)
    parser.add_argument("--root", type=Path, help="Empty private temporary directory for synthetic mode")
    args = parser.parse_args()
    try:
        with args.packet.open("rb") as stream:
            packet = stream.read(MAX_PACKET_BYTES + 1)
        if args.mode == "inspect" and args.root is None:
            manifest = import_request(packet)
            print("Unapproved draft verified. No dispatch.", manifest.digest)
        elif args.mode == "synthetic" and args.root is not None:
            replay_example(packet, args.root)
            print("Offline fixture replay complete. Import synthetic-result.json from the test directory.")
        else:
            raise ValueError("Invalid operation.")
    except Exception:
        print("Handoff blocked. Check the draft and journal. Do not resubmit an uncertain operation.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
