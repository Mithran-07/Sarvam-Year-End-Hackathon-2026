"""Offline public-demo entrypoint for Streamlit Community Cloud (CP20-R).

Configures strict offline public-demo isolation without requiring `PYTHONPATH=src`:
- Prepends `<repo_root>/src` to `sys.path`.
- Strips `SARVAM_API_KEY` from the process environment so no live credential can be used.
- Sets `CONFORMAINDIC_PUBLIC_OFFLINE_ONLY=1` so the deployment remains fixture-only.
- Private pilot evidence (`results/pilot_attempts.jsonl`) is excluded from public repos,
  so the cached exploratory pilot panel fails closed with zero private metrics.

Zero live Sarvam API calls are executed by this entrypoint.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent
_SRC_DIR = str(_REPO_ROOT / "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

# Enforce strict offline public-demo boundary: never expose or consume live credentials.
os.environ.pop("SARVAM_API_KEY", None)
os.environ["CONFORMAINDIC_PUBLIC_OFFLINE_ONLY"] = "1"

from conformaindic.app import main  # noqa: E402

if __name__ == "__main__":
    main()
