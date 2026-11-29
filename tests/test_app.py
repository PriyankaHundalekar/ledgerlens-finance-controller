from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_dashboard_renders_synthetic_batch_without_exception():
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=30)

    assert not app.exception
    assert any("Spot invoice exceptions faster." in item.value for item in app.title)
    assert any(item.value == "4" for item in app.metric)
