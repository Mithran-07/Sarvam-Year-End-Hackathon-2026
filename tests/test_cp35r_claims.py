from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_scoped_public_evidence():
    for name in ("README.md", "PRODUCT-EVIDENCE.md"):
        text = Path(name).read_text(encoding="utf-8")
        assert "15s" in text and "publication = blocked" in text
        assert "2/3" in text and "Kannada" in text
        assert "0 live calls" not in text or "2 offline-prepared" not in text
        assert "OFFLINE_PREPARED_NOT_LIVE_VERIFIED" not in text
    assert "remaining 4" not in Path("src/conformaindic/integrations/registry.py").read_text()


def test_readiness_labels_distinguish_reported_history():
    app = AppTest.from_file("streamlit_app.py", default_timeout=30).run()
    app.button(key="nav_advanced").click().run()
    text = " ".join(str(x.value) for x in (*app.markdown, *app.caption))
    assert "remaining 4" not in text
    assert "2/3" in text and "Kannada" in text
    assert "11/23" in text and "0.00" in text
    assert "fixture-only" in text.lower()
