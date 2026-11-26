"""Aufgabenbauer: Handbeispiel, Matrizen, Dienstpläne (gültig, wiederholbar, unmögliche Einstellungen), Zufallsaufgaben."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

import vfh_aufgaben as T
import vfh_constants as C
from vfh_instanzen import (RosterSpec, handbeispiel, make_roster, matrix_problem, muster, plan_moeglich, zufallsaufgabe)
from vfh_modell import pruefe_belegung

ROOT = Path(__file__).resolve().parent.parent


def test_handbeispiel_shape():
    h = handbeispiel()
    assert h.items == ("A", "B", "C", "Mo", "Di", "Mi") and h.n_options == 7
    assert h.options[4] == (2, 3) and h.options[6] == (2, 5)
    assert h.bounds[4] == (2, 3) and h.entries == 14


def test_matrix_problem():
    p = matrix_problem(3, 2)
    assert p.n_options == 9 and p.items[:4] == ("Z1", "Z2", "Z3", "S1") and p.bounds == ((2, 2),) * 6


def test_patterns_with_and_without_rest():
    assert len(muster(5, 3, False)) == 10
    assert muster(5, 3, True) == ((0, 2, 4),)
    assert muster(3, 2, True) == ((0, 2),)


@pytest.mark.parametrize("spec, possible", [
    (RosterSpec(5, 5, 3, 2, 4, 80), True),
    (RosterSpec(2, 7, 1, 1, 1, 80), False),          # 2 Dienste für 7 Tage zu je einem
    (RosterSpec(2, 3, 3, 0, 1, 80), False),          # beide an allen Tagen: je Tag 2 > v
    (RosterSpec(3, 3, 2, 2, 2, 80, True), False),    # nur Mo+Mi erlaubt, Di bliebe leer
    (RosterSpec(3, 3, 3, 0, 6, 80, True), False),    # 3 Tage in Folge sind mit Ruheregel nicht möglich
    (RosterSpec(3, 3, 2, 0, 6, 80, True), True),
    (RosterSpec(2, 4, 1, 1, 0, 80), False),          # u > v
])
def test_feasibility(spec, possible):
    assert plan_moeglich(spec) is possible


def test_impossible_settings_raise():
    with pytest.raises(ValueError, match="keinen Dienstplan"):
        make_roster(RosterSpec(2, 7, 1, 1, 1, 80), 1)
    with pytest.raises(ValueError, match="zu viele"):
        make_roster(RosterSpec(9, 5, 3, 2, 4, 80), 1)


@pytest.mark.parametrize("key", list(C.FAMILIES))
def test_roster_planted_plan_is_a_solution(key):
    spec = C.FAMILIES[key]
    for seed in C.SERIES_SEEDS:
        roster = make_roster(spec, seed)
        assert all(set(roster.planted[p]) <= set(roster.free[p]) for p in range(spec.people))
        index = {(o[0], o[1] - spec.people): n for n, o in enumerate(roster.problem.options)}
        chosen = tuple(index[(p, d)] for p in range(spec.people) for d in roster.planted[p])
        assert pruefe_belegung(roster.problem, chosen), (key, seed)


def test_rest_rule_adds_secondary_items():
    roster = make_roster(C.FAMILIES["d57r"], 1)
    problem = roster.problem
    assert problem.n_primary == 12 and problem.n_items == 12 + 5 * 6
    assert any(len(o) == 4 for o in problem.options)            # ein Tag in der Mitte: zwei Paar-Items


def test_availability_follows_probability_roughly():
    spec = RosterSpec(6, 7, 3, 2, 3, 50)
    free = sum(len(f) for s in range(1, 41) for f in make_roster(spec, s).free)
    assert 0.5 < free / (40 * 42) < 0.8                       # 50 % Zufall plus die drei gesicherten Tage


def test_random_problems_have_the_stated_shape():
    for seed in range(1, 200):
        p = zufallsaufgabe(seed)
        assert 2 <= p.n_primary <= 4 and 3 <= p.n_options <= 11 and p.n_items - p.n_primary <= 1
        q = zufallsaufgabe(seed, k0_family=True)
        u, v = q.bounds[0]
        assert u == v >= 1 and all(0 in o for o in q.options) and q.n_options <= 9


def test_same_seed_same_instance_in_other_process():
    code = ("import sys; sys.path.insert(0, r'%s')\n"
            "from vfh_instanzen import RosterSpec, make_roster, zufallsaufgabe\n"
            "print(make_roster(RosterSpec(5,7,3,2,3,60), 3).problem.options, zufallsaufgabe(17).options)") % ROOT
    outputs = set()
    for hashseed in ("1", "2"):
        env = {**os.environ, "PYTHONHASHSEED": hashseed}
        outputs.add(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True,
                                   stdin=subprocess.DEVNULL).stdout)
    assert len(outputs) == 1


def test_task_problem_and_matching_family():
    assert T.task_problem("hand").n_options == 7
    assert T.task_problem("m43").bounds[0] == (3, 3)
    assert T.task_problem("d44", 5) == make_roster(C.FAMILIES["d44"], 5).problem
    assert T.matching_family(C.FAMILIES["d57"]) == "d57"
    assert T.matching_family(RosterSpec(5, 7, 3, 2, 3, 70)) is None


def test_labels_name_the_settings():
    assert C.family_label("d67r") == "6 Personen × 7 Tage, je 3 Dienste, je Tag 2 bis 3, 80 % verfügbar, keine zwei Tage in Folge"
    assert C.short_label("d57") == "5×7, 2 bis 3, 60 %"
    assert C.short_label("m42") == "Matrix 4×4, Summe 2"
    assert C.short_label("d55g") == "5×5, genau 3"
