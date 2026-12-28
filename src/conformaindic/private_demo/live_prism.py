"""Private operator CLI. Inspect or show is read-only. Run requires a pinned owner record."""
import argparse
from pathlib import Path
import sys

from .prism_handoff import MAX_PACKET_BYTES, import_request
from .prism_receipt import read_receipt
from .prism_runner import execute_private


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("inspect", "run", "show"))
    parser.add_argument("draft", type=Path)
    args = parser.parse_args()
    try:
        with args.draft.open("rb") as stream:
            manifest = import_request(stream.read(MAX_PACKET_BYTES + 1))
        if args.mode == "inspect":
            print("Unapproved manifest SHA-256", manifest.digest)
            print(manifest.request.language, manifest.request.text)
            return 0
        if args.mode == "run":
            execute_private(manifest)
        view, provenance = read_receipt(manifest)
        print("Private Prism result · live_api ·", view.request.language, view.request.text)
        print("Manifest", manifest.digest, "Response", view.receipt.response_sha256)
        print("Input tokens", provenance.input_tokens, "Latency (s)", provenance.latency_s)
        print(view.decision.outcome, *view.decision.reason_codes)
        print("Certification disabled · External execution disabled")
        for item in view.probabilities:
            print(f"{item.intent_id:30} {item.probability:.6%}")
        if view.clarification:
            print(view.clarification.question)
            for option in view.clarification.options:
                print(option.key, option.label)
        return 0
    except Exception:
        print("Blocked or incomplete. No result displayed. Review the private journal before any further action.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
