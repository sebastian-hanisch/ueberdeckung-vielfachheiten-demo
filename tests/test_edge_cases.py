"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12)."""

import vfh_kopien as K
import vfh_suche as S
from vfh_modell import MProblem, pruefe_belegung


def test_no_options_and_zero_lower_bound_has_the_empty_solution():
    problem = MProblem(("a",), 1, ((0, 2),), ())
    r = S.solve(problem, store_limit=None)
    assert r.found == ((),) and (r.nodes, r.closings) == (0, 1)
    assert pruefe_belegung(problem, ())
    assert K.solve_kopien(K.build(problem, "K2"), store_limit=None).found == ((),)


def test_item_without_options_and_positive_lower_bound_has_no_solution():
    problem = MProblem(("a", "b"), 2, ((1, 1), (1, 1)), ((0,),))
    r = S.solve(problem)
    assert (r.solutions, r.nodes, r.dead_ends) == (0, 0, 1)


def test_two_items_one_option_each_exactly_two():
    """n = 2 bei beiden: der kleinste Fall mit Intervallen, in dem sich die Zweige unterscheiden."""
    problem = MProblem(("a", "b"), 2, ((1, 2), (1, 2)), ((0, 1), (0, 1)))
    r = S.solve(problem, store_limit=None)
    assert sorted(r.found) == [(0,), (0, 1), (1,)]


def test_upper_bound_zero_everywhere():
    problem = MProblem(("a",), 1, ((0, 0),), ((0,),))
    r = S.solve(problem, store_limit=None)
    assert r.found == ((),) and r.branches == 0


def test_lower_bound_equals_list_length_forces_all():
    problem = MProblem(("a",), 1, ((3, 3),), ((0,), (0,), (0,)))
    r = S.solve(problem, store_limit=None)
    assert r.found == ((0, 1, 2),) and (r.nodes, r.closings) == (3, 0)


def test_identical_options_are_distinct_choices():
    problem = MProblem(("a",), 1, ((1, 1),), ((0,), (0,)))
    assert S.solve(problem, store_limit=None).found == ((0,), (1,))
    assert K.solve_kopien(K.build(problem, "K2"), store_limit=None).solutions == 2


def test_inclusive_upper_bound():
    problem = MProblem(("a",), 1, ((0, 2),), ((0,), (0,), (0,)))
    found = S.solve(problem, store_limit=None).found
    assert max(len(s) for s in found) == 2 and len(found) == 1 + 3 + 3
