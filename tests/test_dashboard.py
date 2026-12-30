"""The dashboard, in English and in French. Reads the loaded database, changes nothing."""

import re

from streamlit.testing.v1 import AppTest


def test_dashboard_in_both_languages():
    """Every tab opens without error, and no unexplained short form is left on the page."""
    tabs = {"en": ["Air quality", "Sensors", "Maintenance", "Citizens", "Vehicles",
                   "Live replay"],
            "fr": ["Qualité de l'air", "Capteurs", "Maintenance", "Citoyens", "Véhicules",
                   "Rejeu en direct"]}
    icons = ["air", "sensors", "build", "groups", "directions_bus", "play_circle"]
    for lang, names in tabs.items():
        for icon, name in zip(icons, names, strict=True):
            app = AppTest.from_file("../dashboard.py", default_timeout=30)
            app.query_params["lang"] = lang
            app.session_state["active_tab"] = f":material/{icon}: {name}"
            app.run()
            assert not app.exception
            assert app.session_state["lang"] == lang
            assert name in [tab.label.split(": ")[-1] for tab in app.tabs]
            shown = " ".join([c.value for c in app.caption] + [m.label for m in app.metric])
            assert not re.search(r"\b(WHO|OMS|SLA|TND|ETL|KPI|AI|IA|UK|IEA|GPS|UUID)\b", shown)


def test_replay_moves_three_hours_at_a_time():
    """The clock waits for Start, then moves three hours per step, and Pause stops it."""
    app = AppTest.from_file("../dashboard.py", default_timeout=30)
    app.session_state["active_tab"] = ":material/play_circle: Live replay"
    app.run()
    assert app.session_state["replay_step"] == 0
    app.button(key="replay_toggle").click().run()
    assert app.session_state["replay_step"] == 0  # 3 seconds have not passed yet
    for expected in (3, 6):
        app.session_state["replay_last"] = 0.0  # as if the 3 seconds had passed
        app.run()
        assert app.session_state["replay_step"] == expected
    app.button(key="replay_toggle").click().run()
    app.session_state["replay_last"] = 0.0
    app.run()
    assert app.session_state["replay_step"] == 6
    assert not app.exception
