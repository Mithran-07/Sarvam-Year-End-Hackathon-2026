"""Read-only CP9/CP11 verification tests: leakage union-find, .gitignore hygiene, and pilot dry-run."""

from __future__ import annotations

import re
import subprocess
import sys
import unicodedata
import urllib.request
from collections import defaultdict
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
LOCAL_MASSIVE_DIR = REPO_ROOT / "data" / "massive-1.1" / "1.1"


def _normalize_strict(text: str) -> str:
    """Reference strict normalizer: NFKC -> casefold -> drop P*/Cf -> collapse whitespace."""
    s = unicodedata.normalize("NFKC", text).casefold()
    s = "".join(
        ch
        for ch in s
        if not (unicodedata.category(ch).startswith("P") or unicodedata.category(ch) == "Cf")
    )
    return re.sub(r"\s+", " ", s).strip()


def _union_find_option3_exclude(
    rows_by_locale: dict[str, dict[str, dict[str, str]]],
) -> tuple[list[list[str]], set[str], set[str], set[str], set[str], list[list[str]]]:
    """Reference Option 3 cross-boundary symmetric exclusion across dev U test."""
    ref_locale = next(iter(rows_by_locale))
    dev_ids = {iid for iid, r in rows_by_locale[ref_locale].items() if r["partition"] == "dev"}
    test_ids = {iid for iid, r in rows_by_locale[ref_locale].items() if r["partition"] == "test"}
    all_dt = sorted(dev_ids | test_ids)

    parent = {iid: iid for iid in all_dt}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for loc_map in rows_by_locale.values():
        seen: dict[str, str] = {}
        for iid in all_dt:
            key = _normalize_strict(loc_map[iid]["utt"])
            if key in seen:
                union(iid, seen[key])
            else:
                seen[key] = iid

    groups: dict[str, list[str]] = defaultdict(list)
    for iid in all_dt:
        groups[find(iid)].append(iid)

    cross: list[list[str]] = []
    dev_only_multi: list[list[str]] = []
    for g in groups.values():
        if len(g) < 2:
            continue
        has_dev = any(i in dev_ids for i in g)
        has_test = any(i in test_ids for i in g)
        if has_dev and has_test:
            cross.append(sorted(g))
        elif has_dev:
            dev_only_multi.append(sorted(g))

    excl_dev = {i for g in cross for i in g if i in dev_ids}
    excl_test = {i for g in cross for i in g if i in test_ids}
    rem_dev = dev_ids - excl_dev
    rem_test = test_ids - excl_test
    return cross, excl_dev, excl_test, rem_dev, rem_test, dev_only_multi


def test_strict_normalizer_handles_punctuation_danda_and_format_chars() -> None:
    assert _normalize_strict("What's the week’s forecast?") == _normalize_strict("whats the weeks forecast")
    assert _normalize_strict("आज मौसम कैसा है।") == _normalize_strict("आज मौसम कैसा है")
    assert _normalize_strict("ಹವಾಮಾ\u200cನ.") == _normalize_strict("ಹವಾಮಾನ")
    assert _normalize_strict("ＡＢＣ  --  def") == "abc def"


def test_option3_union_find_synthetic_fixture_zero_overlap() -> None:
    # Construct synthetic aligned dataset with:
    # - (d1, t1): apostrophe-only match in en-US
    # - (d2, d3, t2): transitive chain (d2~d3 in kn-IN via ZWNJ, d3~t2 in hi-IN via danda)
    # - (d4, d5): within-dev duplicate only (must NOT be excluded)
    # - (d6, t3): clean unique items (must remain)
    # - (tr1): train item (must remain disjoint from dev/test)
    rows_by_locale = {
        "kn-IN": {
            "tr1": {"partition": "train", "utt": "ತರಬೇತಿ ವಾಕ್ಯ"},
            "d1": {"partition": "dev", "utt": "ಕನ್ನಡ-1"},
            "t1": {"partition": "test", "utt": "ಕನ್ನಡ-2"},
            "d2": {"partition": "dev", "utt": "ಹವಾಮಾ\u200cನ ಹೇಗಿದೆ"},
            "d3": {"partition": "dev", "utt": "ಹವಾಮಾನ ಹೇಗಿದೆ."},
            "t2": {"partition": "test", "utt": "ಬೇರೆ ವಾಕ್ಯ"},
            "d4": {"partition": "dev", "utt": "ಸಮಯ ಎಷ್ಟು"},
            "d5": {"partition": "dev", "utt": "ಸಮಯ ಎಷ್ಟು?"},
            "d6": {"partition": "dev", "utt": "ಅಲಾರಾಂ ಇಡು"},
            "t3": {"partition": "test", "utt": "ಸಂಗೀತ ಹಾಕು"},
        },
        "hi-IN": {
            "tr1": {"partition": "train", "utt": "प्रशिक्षण वाक्य"},
            "d1": {"partition": "dev", "utt": "हिंदी एक"},
            "t1": {"partition": "test", "utt": "हिंदी दो"},
            "d2": {"partition": "dev", "utt": "अलग वाक्य"},
            "d3": {"partition": "dev", "utt": "आज का मौसम कैसा है।"},
            "t2": {"partition": "test", "utt": "आज का मौसम कैसा है"},
            "d4": {"partition": "dev", "utt": "समय बताओ"},
            "d5": {"partition": "dev", "utt": "कोई और"},
            "d6": {"partition": "dev", "utt": "अलार्म लगाओ"},
            "t3": {"partition": "test", "utt": "गाना चलाओ"},
        },
        "en-US": {
            "tr1": {"partition": "train", "utt": "training sentence"},
            "d1": {"partition": "dev", "utt": "What's the week's forecast?"},
            "t1": {"partition": "test", "utt": "whats the weeks forecast"},
            "d2": {"partition": "dev", "utt": "weather check alpha"},
            "d3": {"partition": "dev", "utt": "weather check beta"},
            "t2": {"partition": "test", "utt": "weather check gamma"},
            "d4": {"partition": "dev", "utt": "tell me the time"},
            "d5": {"partition": "dev", "utt": "what time is it"},
            "d6": {"partition": "dev", "utt": "set an alarm"},
            "t3": {"partition": "test", "utt": "play music"},
        },
    }

    cross, excl_dev, excl_test, rem_dev, rem_test, dev_only_multi = _union_find_option3_exclude(
        rows_by_locale
    )

    assert len(cross) == 2
    assert excl_dev == {"d1", "d2", "d3"}
    assert excl_test == {"t1", "t2"}
    assert rem_dev == {"d4", "d5", "d6"}
    assert rem_test == {"t3"}
    assert dev_only_multi == [["d4", "d5"]]

    for loc, lm in rows_by_locale.items():
        d_norms = {_normalize_strict(lm[i]["utt"]) for i in rem_dev}
        t_norms = {_normalize_strict(lm[i]["utt"]) for i in rem_test}
        assert d_norms.isdisjoint(t_norms), f"Normalized overlap remained in {loc}"


@pytest.mark.skipif(not (REPO_ROOT / ".git").exists(), reason="Requires git working tree")
def test_gitignore_hygiene_tracks_package_data_and_ignores_raw_and_env() -> None:
    src_data = subprocess.run(
        ["git", "check-ignore", "-v", "src/conformaindic/data/massive.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert src_data.returncode == 1, f"src/conformaindic/data/massive.py must NOT be ignored: {src_data.stdout}"

    raw_data = subprocess.run(
        ["git", "check-ignore", "-v", "data/massive-1.1/amazon-massive-dataset-1.1.tar.gz"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert raw_data.returncode == 0, "Top-level raw data/ archive MUST be ignored"
    assert "/data/" in raw_data.stdout

    env_file = subprocess.run(
        ["git", "check-ignore", "-v", ".env"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert env_file.returncode == 0, ".env MUST be ignored"


def test_pilot_dry_run_exits_zero_with_no_outbound_calls(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def _forbid_network(*args, **kwargs):
        raise AssertionError("Outbound network call attempted during pilot --dry-run!")

    monkeypatch.setattr(urllib.request, "urlopen", _forbid_network)
    monkeypatch.setenv("SARVAM_API_KEY", "")

    sys.path.insert(0, str(REPO_ROOT / "src"))
    try:
        import pilot

        monkeypatch.setattr(sys, "argv", ["pilot.py", "--balance-before", "100", "--dry-run"])
        pilot.main()
    finally:
        sys.path.remove(str(REPO_ROOT / "src"))

    out = capsys.readouterr().out
    assert "Dry run: no calls made." in out
    assert "cap 48" in out

    # Also verify subprocess invocation exits 0 cleanly.
    proc = subprocess.run(
        [sys.executable, "src/pilot.py", "--balance-before", "100", "--dry-run"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "Dry run: no calls made." in proc.stdout


def test_cp9_proposal_docs_exist_and_marked_proposal_only() -> None:
    leakage_doc = REPO_ROOT / "docs" / "CP9_LEAKAGE_RECOUNT_AND_MULTIPLICITY.md"
    pilot_doc = REPO_ROOT / "docs" / "CP9_PILOT_HARDENING_EXECUTION_PLAN.md"
    assert leakage_doc.is_file()
    assert "PROPOSAL_ONLY" in leakage_doc.read_text(encoding="utf-8")
    if pilot_doc.is_file():
        assert "PROPOSAL_ONLY" in pilot_doc.read_text(encoding="utf-8")
    elif (REPO_ROOT / ".git").exists():
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", "docs/CP9_PILOT_HARDENING_EXECUTION_PLAN.md"],
            cwd=REPO_ROOT,
            check=False,
        )
        assert ignored.returncode == 0, "docs/CP9_PILOT_HARDENING_EXECUTION_PLAN.md must be gitignored when absent"
    else:
        gitignore_text = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        assert "docs/CP9_PILOT_HARDENING_EXECUTION_PLAN.md" in gitignore_text


@pytest.mark.skipif(not LOCAL_MASSIVE_DIR.is_dir(), reason="Local raw MASSIVE 1.1 directory not present")
def test_local_massive_option3_counts_match_cp9_recount() -> None:
    from conformaindic.data.massive import _load_locale_records

    locales = ("kn-IN", "ta-IN", "hi-IN", "en-US")
    rows_by_locale = {
        loc: {r["id"]: r for r in _load_locale_records(LOCAL_MASSIVE_DIR / "data" / f"{loc}.jsonl")}
        for loc in locales
    }
    cross, excl_dev, excl_test, rem_dev, rem_test, dev_only_multi = _union_find_option3_exclude(
        rows_by_locale
    )
    assert len(cross) == 57
    assert len(excl_dev) == 78
    assert len(excl_test) == 83
    assert len(rem_dev) == 1955
    assert len(rem_test) == 2891
    assert len(dev_only_multi) == 19

    for loc, lm in rows_by_locale.items():
        d_norms = {_normalize_strict(lm[i]["utt"]) for i in rem_dev}
        t_norms = {_normalize_strict(lm[i]["utt"]) for i in rem_test}
        assert d_norms.isdisjoint(t_norms), f"Post-exclusion overlap found in {loc}"
