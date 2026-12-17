from streamlit.testing.v1 import AppTest


def test_views():
    app = AppTest.from_file("../app.py",default_timeout=30).run()
    for name in ["Overview","Wallet","Analysis"]:
        app.radio[0].set_value(name).run()
        assert not app.exception
        assert len(app.get("plotly_chart")) >= 2
    app.text_input[0].set_value("invalid")
    app.button[0].click().run()
    assert app.error and not app.exception
