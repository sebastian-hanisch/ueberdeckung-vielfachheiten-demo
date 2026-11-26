"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Regler stehen bei den Experimenten; jeder steht in SETTING_SPECS, sonst bliebe ein Preset trotz Änderung markiert."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import vfh_constants as C
import vfh_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
KINDS = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
# je Regler ein gültiger anderer Wert als in den ersten Einstellungen
OTHER = {"e1_step": 3, "e2": "m43", "e2_seed": 5, "e2_opp": "K0", "e3_p": 4, "e3_d": 6, "e3_k": 2, "e3_low": 1,
         "e3_high": 5, "e3_free": 90, "e3_rest": True, "e3_seed": 7, "e4_rule": "laenge", "e4_unit": "zweige",
         "e4_family": "m32"}


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _types(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _widget(at, key):
    for kind in KINDS:
        try:
            return getattr(at.main, kind)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} nicht gefunden")


def test_presets_stand_in_the_sidebar_only():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_title_is_in_the_fixed_head():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value.startswith("🧩 Vielfachheiten")


def test_first_preset_is_highlighted_at_start():
    assert [n for n, t in _types(_app()).items() if t == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_clicked_preset_is_highlighted_and_stays(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, t in _types(at).items() if t == "primary"] == [name]
    at.run()
    assert [n for n, t in _types(at).items() if t == "primary"] == [name]


def test_every_widget_is_in_setting_specs():
    at = _app()
    keys = {w.key for kind in KINDS for w in getattr(at.main, kind) if w.key}
    assert keys == set(P.SETTING_SPECS), keys ^ set(P.SETTING_SPECS)
    assert set(OTHER) == set(P.SETTING_SPECS)


@pytest.mark.parametrize("key", list(P.SETTING_SPECS))
def test_every_change_removes_the_highlight(key):
    at = _app()
    if key == "e2_seed":                       # beim Handbeispiel ist der Zufalls-Seed ausgeschaltet
        at.main.selectbox(key="e2").set_value("d44").run()
        assert "primary" not in _types(at).values()
    widget = _widget(at, key)
    assert widget.value != OTHER[key]
    widget.set_value(OTHER[key]).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "primary" not in _types(at).values()
    name = next(iter(C.PRESETS))
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _types(at)[name] == "primary"


def test_seed_is_disabled_for_matrices():
    at = _app()
    assert at.main.number_input(key="e2_seed").disabled
    at.main.selectbox(key="e2").set_value("d57").run()
    assert not at.main.number_input(key="e2_seed").disabled


def test_expander_order():
    labels = [e.label for e in _app().expander]
    assert labels[0] == "So funktioniert Algorithmus M" and labels[-1] == "📐 Mathematische Formulierung"
