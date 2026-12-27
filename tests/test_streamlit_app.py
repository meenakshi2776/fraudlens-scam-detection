import pytest

pytest.importorskip("streamlit")
import views
from streamlit.testing.v1 import AppTest

from app.config import ROOT
from app.routes.pages import DISCLAIMER

SCAM = "You have won a lottery. Pay the processing fee to 9876543210 now."


def page(name: str) -> AppTest:
    app = AppTest.from_string(f"import views\nviews.{name}()", default_timeout=30).run()
    assert not app.exception
    return app


def shown(app: AppTest) -> str:
    elements = [*app.get("html"), *app.markdown, *app.subheader, *app.info, *app.error]
    return " ".join(str(getattr(e, "value", None) or e.proto.body) for e in elements)


def test_entry_point_starts():
    app = AppTest.from_file(str(ROOT / "streamlit_app" / "main.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "Message Checker"
    assert any("Meenakshi Singanamala" in c.value for c in app.caption)


@pytest.mark.parametrize("name", ["how_it_works_page", "about_page", "history_page"])
def test_static_pages_render(name):
    assert page(name).title


def test_message_check_matches_the_shared_engine(engine):
    app = page("message_page")
    app.text_area(key="message_input").input(SCAM)
    app.button(key="message_check").click().run()
    assert not app.exception
    expected = engine.messages.analyse(SCAM)
    assert expected.category in shown(app)
    assert f"<strong>{expected.score}</strong>" in shown(app)
    assert app.session_state["scans"][0]["excerpt"] is None


def test_url_example():
    app = page("url_page")
    app.button(key="example_Phishing link").click().run()
    assert "Critical Risk" in shown(app)


def test_invalid_input_and_clear():
    app = page("url_page")
    app.text_input(key="url_input").input("not a url")
    app.button(key="url_check").click().run()
    assert "cannot contain spaces" in app.error[0].value
    app.button(key="url_clear").click().run()
    assert not app.error


def test_consent_history_and_deletion():
    app = page("message_page")
    app.checkbox(key="message_consent").check()
    app.text_area(key="message_input").input(SCAM)
    app.button(key="message_check").click().run()
    app.button(key="message_check").click().run()
    scans = app.session_state["scans"]
    assert len(scans) == 2 and "9876543210" not in scans[0]["excerpt"]

    history = AppTest.from_string("import views\nviews.history_page()")
    history.session_state["scans"] = scans
    history.run()
    assert not history.exception
    history.button(key=f"delete_{scans[0]['id']}").click().run()
    assert len(history.session_state["scans"]) == 1
    history.button(key="clear_all").click().run()
    assert "No scans yet" in history.info[0].value


def test_filters():
    scan = {
        "category": "Low Risk",
        "kind": "url",
        "excerpt": None,
        "indicators": ["Bait"],
        "actions": [],
    }
    assert views.filter_scans([scan], "bait", "Any", "URL") == [scan]
    assert views.filter_scans([scan], "", "High Risk", "Any") == []
    assert views.filter_scans([scan], "", "Any", "Message") == []


def test_highlight_escapes_user_text():
    result = views.highlight("<script>x</script> pay now", ["pay now"])
    assert "<script>" not in result
    assert "pay now</mark>" in result


def test_disclaimer_matches_the_main_app():
    assert views.DISCLAIMER == DISCLAIMER
