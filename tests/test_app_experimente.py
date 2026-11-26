"""AppTest je Experiment: jedes Preset, jede Aufgabe mit beiden Gegnern, jeder Zustand, Eingabefehler, Budgetabbruch,
Permalink."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import vfh_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def app(**state) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def texts(at):
    return [el.value for kind in ("success", "info", "warning", "error") for el in getattr(at, kind)]


def verdict(at, start):
    return next(t for t in texts(at) if t.startswith(start))


PRESET_VERDICTS = {
    "Handbeispiel 3 Personen": [
        "7 gesetzte Optionen und 2 Abschlüsse; beide Lösungen genau einmal",
        "gleich viele Zweige (9) und gleich viele Knoten ohne Leer-Optionen (7): kein Vorsprung",
        "K2 braucht im Median 2,28-mal so viele Zweige", "Einheitenfalle, 5×7, 2 bis 3, 60 %"],
    "Matrix 4×4, Summe 2": [
        "gegen ungebrochene Kopien (K0) sind es 64 496 Knoten gegen 299 Knoten von M (216-mal so viele; K0 zählt jede Lösung 256-mal)",
        "(K2) sind es 374 gegen 299 Knoten (1,25-mal so viele wie M)", "4×4, genau 2", "Matrix 4×4, Summe 2"],
    "Dienstplan 5×5, genau 3": ["Dienstplan 5×5, genau 3", "5×5, genau 3:** K2 braucht im Median 1,91-mal so viele Knoten",
                                "Regel „kürzeste Liste“ braucht im Median über 10 Instanzen"],
    "Dienstplan 5×5, 2 bis 4": ["Diese Instanz (7 701 Lösungen)", "K2 braucht im Median 2,28-mal so viele Zweige",
                                "Regel „Bruch“"],
    "Dienstplan 6×7 ohne Folgetage": ["K2 braucht im Median 6,85-mal so viele Zweige",
                                      "Einheitenfalle, 6×7, 2 bis 3, ohne Folgetage"],
}


def test_every_preset_shows_its_expected_verdicts():
    assert set(PRESET_VERDICTS) == set(C.PRESETS)
    at = app()
    for name, expected in PRESET_VERDICTS.items():
        at.sidebar.button(key=f"preset_{name}").click().run()
        assert not at.exception, name
        joined = "\n".join(texts(at))
        for fragment in expected:
            assert fragment in joined, (name, fragment, joined)
        assert not [e for e in at.error], name


@pytest.mark.parametrize("task", C.E2_TASKS)
@pytest.mark.parametrize("opponent", list(C.OPPONENTS))
def test_every_task_with_both_opponents(task, opponent):
    at = app(e2=task, e2_opp=opponent)
    assert not [e for e in at.error]
    text = verdict(at, f"**{C.E2_LABELS[task]}:**")
    if opponent == "K0" and task not in C.K0_LIVE:
        assert "wird hier nicht gerechnet" in text
    labels = [m.label for m in at.metric]
    expected = "Gegner K0: Knoten" if opponent == "K0" and task not in C.K0_LIVE else f"Gegner {opponent}: Knoten ohne Leer"
    assert expected in labels


def test_primary_metric_follows_the_opponent():
    at = app(e2="m42", e2_opp="K0")
    values = {m.label: m.value for m in at.metric}
    assert values["Gegner K0: Knoten ohne Leer"] == "64 496" and values["K0 ÷ M (Knoten ohne Leer)"] == "216"
    at.radio(key="e2_opp").set_value("K2").run()
    values = {m.label: m.value for m in at.metric}
    assert values["Gegner K2: Knoten ohne Leer"] == "374" and values["K2 ÷ M (Knoten ohne Leer)"] == "1,25"


def test_comparison_table_lists_all_encodings():
    at = app(e2="m42")
    frame = next(d.value for d in at.dataframe if "Fassung" in d.value.columns)
    assert list(frame["Fassung"]) == ["Algorithmus M", "K2 (fair)", "K2 schlank (vorgerechnet)", "K2 nach Item nummeriert",
                                      "K1 (vorgerechnet)", "K0"]
    at = app(e2="d55i", e2_seed=77)
    frame = next(d.value for d in at.dataframe if "Fassung" in d.value.columns)
    assert list(frame["Knoten"])[2] == "nicht gerechnet" and list(frame["Knoten"])[4] == "nicht gerechnet"


@pytest.mark.parametrize("step", [1, 2, 6, 10])
def test_every_step_of_the_hand_example(step):
    at = app(e1_step=step)
    assert any(f"Zustand {step} von 10" in m.value for m in at.markdown)


def test_hand_item_table():
    at = app()
    frame = next(d.value for d in at.dataframe if "Grad" in d.value.columns)
    assert list(frame["Grad"]) == ["1", "1", "2", "1", "2", "2"]


def test_input_error_and_impossible_settings():
    at = app(e3_low=5, e3_high=2)
    assert any("Untergrenze u ist größer" in e.value for e in at.error)
    at = app(e3_p=2, e3_d=7, e3_k=1, e3_low=1, e3_high=1)
    assert any("keinen Dienstplan" in w.value and "zusammen 2" in w.value for w in at.warning)


def test_custom_settings_without_series():
    at = app(e3_free=90)
    assert any("keine vorgerechnete Reihe" in i.value for i in at.info)


def test_budget_abort_is_reported(monkeypatch):
    monkeypatch.setattr(C, "M_BRANCH_BUDGET", 500)
    at = app(e3_free=100, e3_seed=3)
    assert any("Kein Vergleich" in w.value and "500 Zweigen" in w.value for w in at.warning)
    assert {m.label: m.value for m in at.metric}["M: Knoten"].startswith("≥ ")


def test_copy_budget_abort_is_reported(monkeypatch):
    monkeypatch.setattr(C, "COPY_NODE_BUDGET", 900)
    at = app(e2="d55i", e3_free=80, e3_seed=2)
    assert any("K2 hat das Budget von 900 Knoten erreicht" in w.value for w in at.warning)
    assert any("K2 hat das Budget erreicht" in w.value for w in at.warning)


@pytest.mark.parametrize("family", C.E4_FAMILIES)
@pytest.mark.parametrize("rule", list(C.E4_RULES))
def test_rule_experiment_for_every_task_and_rule(family, rule):
    at = app(e4_family=family, e4_rule=rule, e4_unit="zweige")
    assert any(C.short_label(family) in t for t in texts(at))


def test_pdf_button_creates_a_pdf():
    at = app()
    assert not [b for b in at.get("download_button")]
    at.button(key="pdf_button").click().run()
    assert not at.exception and at.get("download_button")
    assert at.session_state["pdf"].startswith(b"%PDF")


def test_dice_buttons_change_the_seed():
    at = app(e2="d57")
    before = at.number_input(key="e2_seed").value
    for _ in range(3):
        at.button(key="e2_dice").click().run()
    assert at.number_input(key="e2_seed").value != before and not at.exception
    at.button(key="e3_dice").click().run()
    assert not at.exception


def test_permalink_sets_and_clamps():
    at = AppTest.from_file(APP, default_timeout=300)
    at.query_params["aufgabe"] = "m43"
    at.query_params["gegner"] = "K2"
    at.query_params["p"] = "99"
    at.query_params["ruhe"] = "True"
    at.query_params["k"] = "abc"
    at.run()
    assert not at.exception
    assert at.selectbox(key="e2").value == "m43" and at.slider(key="e3_p").value == C.P_MAX
    assert at.toggle(key="e3_rest").value is True and at.slider(key="e3_k").value == 3
