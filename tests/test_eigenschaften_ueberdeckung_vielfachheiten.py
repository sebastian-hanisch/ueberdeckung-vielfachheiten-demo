"""Eigenschaftstests (metamorph), die aus der Definition folgen, je an Zufallsaufgaben."""

import pytest

import vfh_suche as S
from vfh_instanzen import zufallsaufgabe
from vfh_modell import MProblem

SEEDS = range(500, 560)


def solutions(problem, rule="grad"):
    return set(S.solve(problem, rule, store_limit=None).found)


def with_bounds(problem, bounds):
    return MProblem(problem.items, problem.n_primary, tuple(bounds), problem.options)


@pytest.mark.parametrize("seed", SEEDS)
def test_widening_an_interval_never_loses_a_solution(seed):
    problem = zufallsaufgabe(seed)
    before = solutions(problem)
    for i, (u, v) in enumerate(problem.bounds):
        wider = list(problem.bounds)
        wider[i] = (max(0, u - 1), v + 1)
        assert before <= solutions(with_bounds(problem, wider))


@pytest.mark.parametrize("seed", SEEDS)
def test_renumbering_options_keeps_the_solutions(seed):
    problem = zufallsaufgabe(seed)
    n = problem.n_options
    order = [(7 * i + 3) % n for i in range(n)] if n % 7 else list(range(n))[::-1]
    assert sorted(order) == list(range(n))
    renumbered = MProblem(problem.items, problem.n_primary, problem.bounds, tuple(problem.options[o] for o in order))
    back = {tuple(sorted(order[o] for o in s)) for s in solutions(renumbered)}
    assert back == solutions(problem)


@pytest.mark.parametrize("seed", SEEDS)
def test_all_rules_find_the_same_solutions(seed):
    problem = zufallsaufgabe(seed)
    base = solutions(problem)
    assert all(solutions(problem, rule) == base for rule in S.RULES)


@pytest.mark.parametrize("seed", SEEDS)
def test_extra_option_never_removes_a_solution(seed):
    problem = zufallsaufgabe(seed)
    extended = MProblem(problem.items, problem.n_primary, problem.bounds, problem.options + ((0,),))
    assert solutions(problem) <= solutions(extended)


@pytest.mark.parametrize("seed", SEEDS)
def test_impossible_lower_bound_gives_no_solution(seed):
    problem = zufallsaufgabe(seed)
    count = sum(0 in o for o in problem.options)
    bounds = list(problem.bounds)
    bounds[0] = (count + 1, count + 1)
    assert S.solve(with_bounds(problem, bounds)).solutions == 0
