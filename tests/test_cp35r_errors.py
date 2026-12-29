from streamlit.testing.v1 import AppTest

from conformaindic.ui import workbench_views, workspace_home


def fail(**kwargs):
    raise ValueError("SYNTHETIC_AUDIT_SENTINEL")


def test_advanced_errors_are_safe(monkeypatch):
    app = AppTest.from_file("streamlit_app.py", default_timeout=30).run()
    app.button(key="nav_advanced").click().run()
    monkeypatch.setattr(workbench_views, "run_workbench", fail)
    app.run()
    assert not app.exception
    assert app.error
    assert "SYNTHETIC_AUDIT_SENTINEL" not in " ".join(str(x.value) for x in (*app.error, *app.markdown))


def test_home_clears_failed_active_state(monkeypatch):
    app = AppTest.from_file("streamlit_app.py", default_timeout=30).run()
    app.button(key="cp30_ex_ambiguous").click().run()
    app.button(key="cp30_confirm_clar_btn").click().run()
    assert app.json
    monkeypatch.setattr(workspace_home, "run_workbench", fail)
    app.run()
    assert not app.exception and not app.json
    assert app.session_state["cp30_ui_state"] == "ERROR"
    assert not app.session_state["cp30_human_confirmed"]
    assert app.session_state["cp30_active_outcome_kind"] is None
    assert app.session_state["cp30_committed_clarification_key"] is None
    assert "SYNTHETIC_AUDIT_SENTINEL" not in " ".join(str(x.value) for x in (*app.error, *app.markdown))
    app.run()
    assert not app.json
