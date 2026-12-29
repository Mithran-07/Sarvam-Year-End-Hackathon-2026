#!/usr/bin/env bash
set -euo pipefail
umask 077
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$ROOT/src"
if [[ -d "$ROOT/../pdfdeps/pypdf" ]]; then
  export PYTHONPATH="$PYTHONPATH:$ROOT/../pdfdeps"
fi
unset SARVAM_API_KEY LIVE_ACCESS_TOKEN
exec /opt/anaconda3/bin/python3 -B -m conformaindic.operational "$@"
