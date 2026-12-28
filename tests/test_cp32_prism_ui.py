"""Private browser-facing contract checks without provider or credential access."""
from pathlib import Path
import socket

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from conformaindic.integrations.prism import PrismDecisionAdapter
from conformaindic.private_demo import prism_runner

APP = Path(__file__).resolve().parents[1] / "private_prism_app.py"


@pytest.fixture
def app(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("The frontend must never dispatch.")
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", deny)
    monkeypatch.setattr(PrismDecisionAdapter, "classify", deny)
    monkeypatch.setattr(prism_runner, "execute_private", deny)
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    return at


def test_unseen_text_and_draft_invalidation(app):
    text = "  What time does my next class start?  "
    app.text_area[0].set_value(text)
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["draft"].request.text == text
    digest = app.session_state["draft"].digest
    assert app.button[0].disabled and app.button[-1].disabled
    assert not app.table and "No model scores" in app.info[0].value
    app.run()
    assert app.session_state["draft"].digest == digest
    app.text_area[0].set_value(text + "x").run()
    assert "draft" not in app.session_state and not app.table
    app.button[0].click().run()
    app.selectbox[0].select("ta-IN").run()
    assert "draft" not in app.session_state
    assert not app.exception


def test_outside_scope_and_edit(app):
    app.text_area[0].set_value("Give me an investment guarantee.")
    app.checkbox[0].check().run()
    assert "Outside the supported" in app.warning[0].value
    assert not app.button and not app.table
    app.checkbox[0].uncheck().run()
    app.button[0].click().run()
    app.button[1].click().run()
    assert "draft" not in app.session_state and not app.exception


def test_fixture_isolation_and_selection(app):
    app.text_area[0].set_value("A previously unseen sentence")
    app.button[0].click().run()
    app.radio[0].set_value("Offline examples").run()
    assert "invented probabilities" in app.warning[0].value
    assert len(app.table[0].value) == 60
    assert not app.button and "REVIEW" in app.markdown[0].value
    app.radio[1].set_value("ambiguous").run()
    assert not app.exception and app.button[0].disabled
    app.radio[2].set_value("neither").run()
    app.button[0].click().run()
    assert "Original verdict: REVIEW" in app.success[0].value
    app.radio[0].set_value("New request").run()
    assert not app.table and not app.success and not app.exception


def test_empty_input(app):
    app.button[0].click().run()
    assert "nonblank" in app.error[0].value and not app.exception
    assert not app.table
