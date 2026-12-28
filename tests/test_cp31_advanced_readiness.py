"""UI and approval invariants for the combined offline candidate."""
from pathlib import Path
import socket

import httpx
from streamlit.testing.v1 import AppTest

from conformaindic.integrations.content_studio import APPROVED_DUBBING_MANIFEST_SHA256
from conformaindic.integrations.voice_agents_runner import APPROVED_VOICE_MANIFEST_SHA256
from conformaindic.integrations.voice_agents_scenarios import CASES, OPTION_INTENTS
from conformaindic.prism_client import HARD_MAX_CALLS
from conformaindic.science.p0_evidence import APPROVED_PLAN_SHA256


def test_readiness_only_in_advanced_workspace(monkeypatch):
    attempts = []

    def deny(*args, **kwargs):
        attempts.append("blocked")
        raise AssertionError("Network access")

    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)
    # Existing Dictate fixtures use httpx.MockTransport. Block the real transport.
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", deny)
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "streamlit_app.py"), default_timeout=30)
    at.run()
    assert not at.exception and not at.tabs
    assert all("Voice Agents · Offline fixture" not in value.value for value in at.markdown)
    at.button(key="nav_advanced").click().run()
    assert not at.exception and len(at.tabs) == 8
    at.button(key="sidebar_nav_product_readiness").click().run()
    assert not at.exception and len(at.tabs) == 8
    tab = at.tabs[7]
    text = "\n".join(value.value for value in (*tab.markdown, *tab.caption))
    for expected in (
        "Content Studio Accessibility", "OFFLINE_PREPARED_NOT_LIVE_VERIFIED",
        "Voice Agents · Offline fixture", "Provider-hosted simulations: not run",
        "Human voice interaction: unavailable", "Simulated selection", "No human consent",
        "External execution disabled", "APPROVED_VOICE_MANIFEST_SHA256 = None",
        CASES[0].opening, CASES[0].question, CASES[0].sample_reply,
    ):
        assert expected in text
    assert not attempts


def test_frozen_gates_and_clarification_taxonomy():
    assert APPROVED_PLAN_SHA256 is None
    assert APPROVED_VOICE_MANIFEST_SHA256 is None
    assert APPROVED_DUBBING_MANIFEST_SHA256 is None
    assert HARD_MAX_CALLS == 48
    assert OPTION_INTENTS[0] == ("calendar_set", "calendar_set", None)
    assert OPTION_INTENTS[1] == ("alarm_set", "alarm_query", None)
    assert OPTION_INTENTS[2] == ()
