"""Orakel (anderer Rechenweg):

1. Suche mit Vielfachheiten (vier Wahlregeln) und Item-Kopien K1, K2 (beide Nummerierungen, beide Schalter, Vorzugsregel)
   gegen die Aufzählung **aller Teilmengen** der Optionen auf 200 Zufallsaufgaben mit Intervallen.
2. K0 gegen dieselbe Aufzählung plus Zählformel auf 100 Aufgaben mit der K0-Voraussetzung.
3. Knoten und Abschlüsse gegen eine zweite Fassung der Suche auf Python-Mengen.
4. Dienstpläne ohne Ruheregel gegen eine Zählung per dynamischer Programmierung, 0/1-Matrizen gegen eigene Zeilenaufzählung.
5. Zählwert-Gegenprobe: für u = v = 1 dieselben Lösungen wie Algorithmus X (der kopierte Kern)."""

import pytest

import vfh_core as X
import vfh_kopien as K
import vfh_suche as S
from conftest import all_subsets, matrix_count, roster_dp, set_search
from vfh_constants import EXACT_FAMILIES, FAMILIES, MATRICES, SERIES_SEEDS
from vfh_instanzen import make_roster, matrix_problem, zufallsaufgabe
from vfh_modell import MProblem

SEEDS = range(1, 201)


def test_oracle_sees_something():
    counts = [len(all_subsets(zufallsaufgabe(s))) for s in SEEDS]
    assert sum(c > 0 for c in counts) > 100 and any(c > 5 for c in counts)
    assert sum(any(u < v for u, v in zufallsaufgabe(s).bounds) for s in SEEDS) > 100


def test_search_matches_all_subsets():
    for seed in SEEDS:
        problem = zufallsaufgabe(seed)
        expected = all_subsets(problem)
        for rule in S.RULES:
            r = S.solve(problem, rule, store_limit=None)
            assert set(r.found) == expected and r.solutions == len(expected), (seed, rule)


def test_broken_copies_count_every_solution_exactly_once():
    for seed in SEEDS:
        problem = zufallsaufgabe(seed)
        expected = sorted(all_subsets(problem))
        for kind in ("K1", "K2", "K2s"):
            for numbering in K.NUMBERINGS:
                copies = K.build(problem, kind, numbering)
                r = K.solve_kopien(copies, store_limit=None)
                assert sorted(r.found) == expected, (seed, kind, numbering)
        for flags in ((True, False), (False, True)):
            r = K.solve_kopien(K.kopien_geordnet(problem, *flags), store_limit=None)
            assert sorted(r.found) == expected, (seed, flags)
        copies = K.build(problem, "K2")
        r = K.solve_kopien(copies, K.regel_erste_kopie(copies), store_limit=None)
        assert sorted(r.found) == expected, (seed, "Vorzugsregel")


@pytest.mark.parametrize("numbering", K.NUMBERINGS)
def test_unbroken_copies_count_with_the_formula(numbering):
    for seed in range(100001, 100101):
        problem = zufallsaufgabe(seed, k0_family=True)
        expected = all_subsets(problem)
        r = K.solve_kopien(K.build(problem, "K0", numbering), store_limit=None)
        assert set(r.found) == expected, seed
        assert r.solutions == sum(K.vielfachheit_k0(problem, s) for s in expected), seed


@pytest.mark.parametrize("rule", list(S.RULES))
def test_node_counts_match_the_set_version(rule):
    for seed in SEEDS:
        problem = zufallsaufgabe(seed)
        r = S.solve(problem, rule)
        nodes, closings, found = set_search(problem, rule)
        assert (r.nodes, r.closings, r.solutions) == (nodes, closings, len(found)), (seed, rule)


@pytest.mark.parametrize("key", [k for k, s in FAMILIES.items() if not s.rest and k not in ("d57", "d55i")])
def test_roster_counts_match_dynamic_programming(key):
    spec = FAMILIES[key]
    for seed in SERIES_SEEDS:
        roster = make_roster(spec, seed)
        expected = roster_dp(spec.people, spec.days, spec.shifts, spec.day_low, spec.day_high, roster.free)
        assert S.solve(roster.problem).solutions == expected, seed


@pytest.mark.parametrize("key, seeds", [("d57", (1, 2, 3)), ("d55i", (1, 2))])
def test_large_roster_counts_match_dynamic_programming(key, seeds):
    spec = FAMILIES[key]
    for seed in seeds:
        roster = make_roster(spec, seed)
        expected = roster_dp(spec.people, spec.days, spec.shifts, spec.day_low, spec.day_high, roster.free)
        assert S.solve(roster.problem).solutions == expected, seed


def test_roster_counts_of_all_stored_rows_without_rest(results):
    """Die Lösungszahlen der Datei (alle fünf Familien ohne Ruheregel, 10 Zufalls-Seeds) gegen die DP."""
    for key, spec in FAMILIES.items():
        if spec.rest:
            continue
        for row in results["dienst"][key]:
            roster = make_roster(spec, row["seed"])
            expected = roster_dp(spec.people, spec.days, spec.shifts, spec.day_low, spec.day_high, roster.free)
            assert row["m"]["grad"]["solutions"] == expected, (key, row["seed"])


@pytest.mark.parametrize("key", list(MATRICES))
def test_matrix_counts_match_row_enumeration(key):
    n, k = MATRICES[key]
    if n == 6:
        pytest.skip("6×6 über Zeilenaufzählung zu groß; OEIS-Wert 67 950 im Claims-Test über die Suche")
    assert S.solve(matrix_problem(n, k)).solutions == matrix_count(n, k)


def test_matrix_counts_known_values():
    assert (matrix_count(3, 2), matrix_count(4, 2), matrix_count(4, 3), matrix_count(5, 2)) == (6, 90, 24, 2040)


def test_exact_cover_gives_the_same_solutions_as_algorithm_x():
    """u = v = 1: die Suche mit Vielfachheiten und Algorithmus X (kopierter Kern) finden dieselben Mengen."""
    checked = 0
    for seed in range(1, 301):
        base = zufallsaufgabe(seed)
        problem = MProblem(base.items, base.n_primary, ((1, 1),) * base.n_primary, base.options)
        exact = X.Problem(problem.items, problem.n_primary, problem.options)
        assert set(S.solve(problem, store_limit=None).found) == set(X.solve(exact, store_limit=None).found), seed
        checked += bool(X.solve(exact).solutions)
    assert checked > 20
