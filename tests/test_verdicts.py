"""Verdikte als reine Funktionen an handgesetzten Zeilen: Schwellen, Zweige und jede Zahl im Text."""

import pytest

import vfh_evaluation as E
from vfh_aufgaben import CopyRun, MRun, Single


def m(nodes=100, closings=0, solutions=10, aborted=False, k0_count=640):
    return MRun(nodes, closings, solutions, aborted, k0_count, None)


def run(nodes, empty=0, solutions=10, aborted=False, kind="K2"):
    return CopyRun(kind, "kopie", nodes, empty, solutions, aborted, 1, 1, 1)


def test_formats():
    assert E.fmt_int(1234567) == "1 234 567"
    assert (E.fmt_ratio(1.095), E.fmt_ratio(9.994), E.fmt_ratio(9.996), E.fmt_ratio(48.83), E.fmt_ratio(215.7)) == (
        "1,09", "9,99", "10,0", "48,8", "216")
    assert E.times(125, 100) == "1,25"
    assert E.plural(1, "Lösung", "Lösungen") == "1 Lösung"


# ------------------------------------------------------------------------------------------------- Experiment 1

def test_verdict_hand():
    found = [(0, 1), (2,)]
    kind, text = E.verdict_hand(7, 2, found, {(0, 1), (2,)}, 128)
    assert kind == "success" and "7 gesetzte Optionen und 2 Abschlüsse; beide Lösungen genau einmal" in text and "128" in text
    assert E.verdict_hand(1, 1, [(0,), (0,)], {(0,)}, 8)[0] == "error"
    assert E.verdict_hand(1, 1, [(0,)], {(1,)}, 8)[0] == "error"
    assert E.verdict_hand(0, 0, [], set(), 8)[0] == "info"
    assert "die Lösung genau einmal" in E.verdict_hand(1, 0, [(0,)], {(0,)}, 2)[1]
    assert "alle 3 Lösungen" in E.verdict_hand(1, 0, [(0,), (1,), (2,)], {(0,), (1,), (2,)}, 8)[1]
    assert "1 gesetzte Option und 1 Abschluss;" in E.verdict_hand(1, 1, [(0,)], {(0,)}, 2)[1]


# ------------------------------------------------------------------------------------------------- Experiment 2

def test_verdict_copies_naive_opponent_names_both_numbers():
    k0 = run(25600, solutions=640, kind="K0")
    kind, text = E.verdict_copies("X", m(), "K0", k0, run(125))
    assert kind == "warning"
    assert "25 600 Knoten gegen 100 Knoten von M (256-mal so viele; K0 zählt jede Lösung 64-mal)" in text
    assert "(K2) sind es 125 gegen 100 Knoten (1,25-mal so viele wie M)" in text and "ungebrochenen Gegner" in text


def test_verdict_copies_with_intervals_names_both_units():
    kind, text = E.verdict_copies("X", m(100, 50), "K2", None, run(300, 60))
    assert kind == "success"
    assert "300 gegen 150 Zweige (2,00-mal so viele)" in text and "240 gegen 100 Knoten ohne Leer-Optionen (2,40-mal)" in text
    assert "K0, hier nicht gerechnet" in text and "640 Lösungen" in text


def test_verdict_copies_mean_when_counts_differ():
    k0 = run(2000, solutions=640, kind="K0")
    text = E.verdict_copies("X", m(100, 5, 8, k0_count=640), "K0", k0, run(125, 3, 8))[1]
    assert "jede Lösung im Mittel 80-mal" in text and "ohne Abschlüsse" in text


def test_verdict_copies_tie_and_loss_are_reported():
    kind, text = E.verdict_copies("X", m(), "K2", None, run(100))
    assert kind == "info" and "gleich viele Knoten (100): kein Vorsprung" in text
    kind, text = E.verdict_copies("X", m(100, 20), "K2", None, run(120, 20))
    assert kind == "info" and "gleich viele Zweige (120) und gleich viele Knoten ohne Leer-Optionen (100)" in text
    kind, text = E.verdict_copies("X", m(100, 20), "K2", None, run(90, 5))
    assert kind == "warning" and "weniger" in text and "90 gegen 120 Zweige (0,75-mal so viele)" in text


def test_verdict_copies_problems():
    assert "nicht möglich" in E.verdict_copies("X", m(aborted=True), "K2", None, None)[1]
    kind, text = E.verdict_copies("X", m(), "K2", None, run(800, aborted=True))
    assert kind == "warning" and "mindestens 800" in text
    assert E.verdict_copies("X", m(), "K2", None, run(125, solutions=9))[0] == "error"
    assert E.verdict_copies("X", m(), "K0", run(1, solutions=639, kind="K0"), run(125))[0] == "error"
    kind, text = E.verdict_copies("X", m(), "K0", None, run(125))
    assert kind == "warning" and "wird hier nicht gerechnet" in text and "640 Lösungen" in text
    text = E.verdict_copies("X", m(), "K0", run(800, aborted=True, solutions=0, kind="K0"), run(125))[1]
    assert "Budget nach 800 Knoten" in text


# ------------------------------------------------------------------------------------------------- Experiment 3

def test_verdict_instance():
    single = Single(m(100, 40), run(280, 50), None)
    kind, text = E.verdict_instance(single, 1000, 2000)
    assert kind == "success" and "280 gegen 140 Zweige (2,00-mal" in text and "230 gegen 100 Knoten" in text
    kind, text = E.verdict_instance(Single(m(aborted=True), None, None), 400000, 1)
    assert kind == "warning" and "400 000" in text and "Kein Vergleich" in text
    kind, text = E.verdict_instance(Single(m(100), run(800, aborted=True), None), 1000, 800)
    assert kind == "warning" and "mindestens das 8,00-Fache" in text
    assert E.verdict_instance(Single(m(100), run(125, solutions=1), None), 1, 1)[0] == "error"
    assert E.verdict_instance(Single(m(0, 0, 0), run(0, solutions=0), None), 1, 1)[0] == "info"
    assert "dieselbe Zahl" in E.verdict_instance(Single(m(100), run(125), None), 1, 1)[1]
    kind, text = E.verdict_instance(Single(m(100, 40), run(130, 10), None), 1, 1)
    assert kind == "warning" and "weniger als M" in text


def row(nodes, closings, k2_nodes, k2_empty, aborted=False):
    return {"m": {"grad": {"nodes": nodes, "closings": closings}},
            "k2": {"nodes": k2_nodes, "empty": k2_empty, "aborted": aborted}}


def test_verdict_series():
    rows = [row(10, 10, 40, 10), row(10, 10, 60, 10), row(10, 10, 80, 20)]
    kind, text = E.verdict_series("Y", rows)
    assert kind == "success" and "3,00-mal so viele Zweige" in text and "(2,00 bis 4,00)" in text
    assert "5,00-mal so viele Knoten ohne Leer-Optionen (3,00 bis 6,00)" in text and "3 von 3 Instanzen" in text
    kind, text = E.verdict_series("Y", [row(10, 0, 12, 0), row(10, 0, 10, 0)])
    assert kind == "info" and "gleich viele" in text and "dieselbe Zahl" in text
    kind, text = E.verdict_series("Y", [row(10, 10, 19, 10), row(10, 10, 40, 10)])
    assert kind == "warning" and "1 von 2 Instanzen weniger Zweige" in text and "1 von 2 weniger Knoten ohne Leer" in text
    kind, text = E.verdict_series("Y", [row(10, 0, 30, 0, aborted=True)])
    assert kind == "warning" and "1 von 1 K2-Läufen" in text


def test_count_helpers():
    rows = [row(10, 10, 19, 10), row(10, 10, 20, 10), row(10, 10, 30, 10)]
    assert E.count_fewer(rows) == {"zweige": {"weniger": 1, "gleich": 1, "mehr": 1},
                                   "ohne_leer": {"weniger": 1, "gleich": 1, "mehr": 1}}
    assert E.has_intervals(rows) and not E.has_intervals([row(10, 0, 12, 0)])
    assert E.branch_ratios(rows) == [0.95, 1.0, 1.5]
    assert E.real_ratios(rows) == [0.9, 1.0, 2.0]


def test_best_ratios_takes_the_smallest_per_instance():
    r_ = row(10, 10, 40, 10)
    r_["k2_item"] = {"nodes": 30, "empty": 0}
    r_["k2_slim"] = {"nodes": 36, "empty": 20}
    r_["k2_first"] = {"nodes": 50, "empty": 40}
    assert E.best_ratios([r_]) == [1.5]
    assert E.best_ratios([r_], "ohne_leer") == [1.0]


# ------------------------------------------------------------------------------------------------- Experiment 4

def rule_row(base, other, base_c=0, other_c=0):
    return {"m": {"grad": {"nodes": base, "closings": base_c}, "bruch": {"nodes": other, "closings": other_c}}}


def test_verdict_rule_unit_trap():
    rows = [rule_row(100, 90, 100, 240), rule_row(100, 92, 100, 238)]
    for unit in ("knoten", "zweige"):
        kind, text = E.verdict_rule("Z", "bruch", rows, unit)
        assert kind == "warning" and "Einheitenfalle" in text and "(0,91)" in text and "1,65-mal so viele Zweige" in text
    assert "(Knoten: besser in 2, schlechter in 0, gleich in 0 von 2)" in E.verdict_rule("Z", "bruch", rows, "knoten")[1]


def test_verdict_rule_order_follows_the_unit():
    rows = [rule_row(100, 150, 0, 0)]
    text = E.verdict_rule("Z", "bruch", rows, "knoten")[1]
    assert "1,50-mal so viele Knoten und 1,50-mal so viele Zweige" in text and "auf dieser einen Instanz" in text
    assert E.verdict_rule("Z", "bruch", rows, "zweige")[0] == "success"
    text = E.verdict_rule("Z", "bruch", [rule_row(100, 150, 100, 100)], "zweige")[1]
    assert text.index("1,25-mal so viele Zweige") < text.index("1,50-mal so viele Knoten")


def test_verdict_rule_no_effect_is_not_reported_as_effect():
    kind, text = E.verdict_rule("Z", "bruch", [rule_row(10, 10, 3, 3)] * 3, "knoten")
    assert kind == "info" and "genau so viele" in text
    kind, text = E.verdict_rule("Z", "bruch", [rule_row(1000, 1001)], "knoten")
    assert kind == "info" and "1,00" in text
    kind, text = E.verdict_rule("Z", "bruch", [rule_row(1000, 1001, 1000, 2000)], "knoten")
    assert kind == "info" and "gleich viele Knoten (1,00)" in text and "1,50-mal so viele Zweige" in text


def test_verdict_rule_better_rule_is_info():
    kind, _ = E.verdict_rule("Z", "bruch", [rule_row(100, 90, 100, 80)], "zweige")
    assert kind == "info"
