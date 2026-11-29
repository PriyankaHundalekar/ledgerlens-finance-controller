from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_dashboard_renders_synthetic_batch_without_exception():
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=30)

    assert not app.exception
    assert any("Catch invoice mismatches before payment." in item.value for item in app.markdown)
    assert any(item.value == "4" for item in app.metric)
    assert any(item.value == "Invoice value awaiting review" for item in app.subheader)
    assert any(
        item.label == "Download exception report (CSV)"
        for item in app.get("download_button")
    )


def test_dashboard_does_not_show_optional_ai_features():
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=30)

    visible_expanders = [item.label for item in app.expander]
    assert "Ask AI to explain these rule codes" not in visible_expanders
    assert "Optional invoice extractor" not in visible_expanders


def test_upload_mode_has_explicit_run_button_and_waits_for_submission():
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=30)
    app.radio[0].set_value("Upload four CSVs").run(timeout=30)

    assert not app.exception
    run_buttons = [button for button in app.button if button.label == "Submit files and run reconciliation"]
    assert len(run_buttons) == 1
    assert not run_buttons[0].disabled
    assert not app.metric

    run_buttons[0].click().run(timeout=30)
    assert not app.exception
    assert any("Choose all four CSV files" in item.value for item in app.info)
