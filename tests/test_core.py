"""Einheiten der Suche mit Vielfachheiten, des Prüfers und der kopierten Suche (Algorithmus X), an Handrechnungen."""

import pytest

import vfh_core as X
import vfh_suche as S
from vfh_instanzen import matrix_problem, zufallsaufgabe
from vfh_modell import MProblem, item_counts, pruefe_belegung

A, B, C_, MO, DI, MI = range(6)


def one_based(selection):
    return tuple(o + 1 for o in selection)


def test_pruefe_belegung_hand(hand):
    assert pruefe_belegung(hand, (0, 1, 2, 3, 4, 5))                 # {1..6}
    assert not pruefe_belegung(hand, (0, 1, 2, 4))                   # {1,2,3,5}: B nur einmal
    assert not pruefe_belegung(hand, (0, 0, 1, 2, 3, 4, 5))          # Option doppelt
    assert not pruefe_belegung(hand, (99,))
    assert item_counts(hand, (0, 1, 2, 3, 4, 5)) == [2, 2, 2, 2, 3, 1]


def test_pruefe_belegung_secondary_at_most_once():
    problem = MProblem(("a", "b", "x"), 2, ((1, 1), (1, 1)), ((0, 2), (1, 2), (1,)))
    assert pruefe_belegung(problem, (0, 2))
    assert not pruefe_belegung(problem, (0, 1))                      # sekundäres x doppelt


@pytest.mark.parametrize("bounds", [((2, 1),), ((-1, 1),)])
def test_bad_interval_is_an_input_error(bounds):
    with pytest.raises(ValueError, match="0 <= u <= v"):
        MProblem(("a",), 1, bounds, ((0,),))


@pytest.mark.parametrize("kwargs", [
    dict(items=("a", "a"), n_primary=2, bounds=((0, 1), (0, 1)), options=()),
    dict(items=("a",), n_primary=2, bounds=((0, 1), (0, 1)), options=()),
    dict(items=("a",), n_primary=1, bounds=(), options=()),
    dict(items=("a",), n_primary=1, bounds=((0, 1),), options=((0, 0),)),
    dict(items=("a",), n_primary=1, bounds=((0, 1),), options=((3,),)),
    dict(items=("a", "b"), n_primary=1, bounds=((0, 1),), options=((1,),)),
])
def test_other_input_errors(kwargs):
    with pytest.raises(ValueError):
        MProblem(**kwargs)


def test_branching_degree_by_hand():
    assert S.verzweigungsgrad(2, 2) == 1
    assert S.verzweigungsgrad(2, 1) == 2
    assert S.verzweigungsgrad(0, 0) == 1
    assert S.verzweigungsgrad(3, -1) == 5                            # mehr als u gewählt: Grad größer als L + 1
    assert S.verzweigungsgrad(1, 5) == 0                             # abgeschnitten bei 0


def status(item, length, need, slack):
    return S.ItemStatus(item, length, need, slack)


def test_degree_rule_breaks_ties_in_three_steps():
    base = status(3, 2, 2, 0)                                        # Grad 1
    assert S.besser_grad(status(9, 3, 3, 1), status(3, 3, 2, 0))     # 1. kleinerer Grad schlägt alles
    assert S.besser_grad(base, status(1, 2, 2, 1))                   # 2. kleinerer Spielraum
    assert S.besser_grad(status(9, 3, 3, 0), base)                   # 3. längere Liste (Grad 1, Spielraum 0)
    assert S.besser_grad(status(2, 2, 2, 0), base)                   # 4. kleinste Nummer
    assert S.besser_grad_kurz(base, status(1, 3, 3, 0))              # andere Fassung: kürzere Liste
    assert S.besser_laenge(status(9, 1, 0, 5), base)


def test_fraction_rule_uses_integer_cross_comparison():
    assert S.besser_bruch(status(1, 3, 2, 0), status(0, 5, 3, 0))    # 2/3 > 3/5
    assert not S.besser_bruch(status(0, 5, 3, 0), status(1, 3, 2, 0))
    assert S.besser_bruch(status(1, 2, 1, 0), status(0, 4, 2, 0))    # gleich 1/2: kürzere Liste
    assert S.besser_bruch(status(0, 2, 1, 0), status(1, 2, 1, 0))    # dann kleinste Nummer
    assert S.besser_bruch(status(1, 4, 1, 0), status(0, 0, 0, 0))    # leere Liste zählt als Anteil 0
    assert S.besser_bruch(status(0, 0, 0, 0), status(1, 2, -1, 0))   # beide Anteil 0: kürzere Liste


def test_first_choice_is_person_a(hand):
    masks = S.build_masks(hand)
    active, still_open = S.root_state(hand, masks)
    counts = [0] * 6
    statuses = {i: S.item_status(masks, active, counts, i) for i in range(6)}
    degrees = {hand.items[i]: S.verzweigungsgrad(s.length, s.need) for i, s in statuses.items()}
    assert degrees == {"A": 1, "B": 1, "C": 2, "Mo": 1, "Di": 2, "Mi": 2}
    assert S.waehle_item(masks, active, still_open, counts, S.besser_grad).item == A


def test_choose_item_reports_dead_end_and_refuses_solutions(hand):
    masks = S.build_masks(hand)
    active, still_open = S.root_state(hand, masks)
    # ohne die Optionen von A hat A zu wenig
    assert S.waehle_item(masks, active & ~masks.lists[A], still_open, [0] * 6, S.besser_grad) is None
    with pytest.raises(ValueError):
        S.waehle_item(masks, active, 0, [0] * 6, S.besser_grad)


def test_five_options_three_needed_give_three_branches_each_triple_once():
    from itertools import combinations
    firsts = S.erste_optionen((0, 1, 2, 3, 4), 3)
    assert firsts == (0, 1, 2)
    for triple in combinations(range(5), 3):
        assert sum(1 for f in firsts if min(triple) == f) == 1


def test_first_options_edges():
    assert S.erste_optionen((4, 7), 0) == (4, 7)                     # Untergrenze erfüllt: jede
    assert S.erste_optionen((4, 7), -3) == (4, 7)
    assert S.erste_optionen((4, 7), 2) == (4,)                       # genau passend: ein Zweig
    assert S.erste_optionen((4,), 3) == ()
    assert S.erste_optionen((), 0) == ()


def test_take_and_undo_restore_counts_and_upper_bound_deletes_options(hand):
    masks = S.build_masks(hand)
    active, still_open = S.root_state(hand, masks)
    counts = [0] * 6
    after, open_after = S.nimm_option(hand, masks, active, still_open, counts, 0)     # A Mo
    assert counts == [1, 0, 0, 1, 0, 0] and open_after == still_open
    assert not (after >> 0) & 1
    after2, open2 = S.nimm_option(hand, masks, after, open_after, counts, 4)        # C Mo: Mo hat v = 2
    assert counts == [1, 0, 1, 2, 0, 0]
    assert not open2 & (1 << MO)
    assert not after2 & masks.lists[MO]                                              # Optionen mit Mo gestrichen
    S.zurueck(hand, counts, 4)
    S.zurueck(hand, counts, 0)
    assert counts == [0] * 6


def test_secondary_item_removes_its_options():
    problem = MProblem(("a", "b", "x"), 2, ((1, 2), (1, 2)), ((0, 2), (1, 2), (1,)))
    masks = S.build_masks(problem)
    active, still_open = S.root_state(problem, masks)
    after, _ = S.nimm_option(problem, masks, active, still_open, [0, 0], 0)
    assert S.bits(after) == (2,)


def test_closing_only_after_lower_bound(hand):
    masks = S.build_masks(hand)
    active, still_open = S.root_state(hand, masks)
    with pytest.raises(ValueError):
        S.abschluss(masks, active, still_open, [0] * 6, MI)
    counts = [0, 0, 0, 0, 0, 1]
    after, open_after = S.abschluss(masks, active, still_open, counts, MI)
    assert not after & masks.lists[MI] and not open_after & (1 << MI)
    assert bin(after).count("1") == 5                                # keine Option gesetzt, nur gestrichen


def test_upper_bound_zero_closes_item_at_the_start():
    problem = MProblem(("a", "z"), 2, ((1, 1), (0, 0)), ((0,), (0, 1), (1,)))
    masks = S.build_masks(problem)
    active, still_open = S.root_state(problem, masks)
    assert S.bits(active) == (0,) and still_open == 1
    assert S.solve(problem, store_limit=None).found == ((0,),)


# ------------------------------------------------------------------------------------------------ das Handbeispiel

def test_hand_search(hand):
    r = S.solve(hand, store_limit=None)
    assert (r.nodes, r.closings, r.branches, r.solutions, r.dead_ends) == (7, 2, 9, 2, 0)
    assert [one_based(s) for s in sorted(r.found)] == [(1, 2, 3, 4, 5, 6), (1, 2, 3, 4, 5, 7)]


def test_hand_trace_is_the_hand_calculation(hand):
    record = S.trace(hand)
    assert len(record.frames) == 10 and not record.truncated
    took = [(hand.items[record.frames[f.parent - 1].item], f.via + 1) for f in record.frames if f.via is not None]
    assert took == [("A", 1), ("B", 3), ("A", 2), ("B", 4), ("Mo", 5), ("C", 6), ("C", 7)]
    assert [hand.items[f.closed] for f in record.frames if f.closed is not None] == ["Mi", "Di"]
    assert len(record.frames[0].options) == 1                          # A: Liste 2, Bedarf 2 -> ein Zweig
    assert [f.kind for f in record.frames].count(S.SOLUTION) == 2


def test_trace_matches_solve_on_random_instances():
    for seed in range(1, 41):
        problem = zufallsaufgabe(seed)
        for rule in S.RULES:
            r = S.solve(problem, rule)
            record = S.trace(problem, rule, max_frames=100_000)
            assert sum(f.via is not None for f in record.frames) == r.nodes
            assert sum(f.closed is not None for f in record.frames) == r.closings
            assert sum(f.kind == S.SOLUTION for f in record.frames) == r.solutions
            assert sum(f.kind == S.DEAD for f in record.frames) == r.dead_ends


def test_trace_truncates(hand):
    record = S.trace(hand, max_frames=3)
    assert record.truncated and len(record.frames) == 3


def test_branch_budget_is_a_lower_bound_and_inclusive(hand):
    assert S.solve(hand, branch_budget=9).aborted is False
    r = S.solve(hand, branch_budget=8)
    assert r.aborted and r.branches == 8
    assert S.solve(hand, branch_budget=0).branches == 0


def test_on_solution_gets_the_counts(hand):
    seen = []
    S.solve(hand, on_solution=lambda counts: seen.append(tuple(counts)))
    assert sorted(seen) == [(2, 2, 2, 2, 2, 2), (2, 2, 2, 2, 3, 1)]


@pytest.mark.parametrize("rule", ["grad_kurz", "laenge", "bruch"])
def test_every_rule_branches_differently_somewhere(rule):
    problem = matrix_problem(4, 2) if rule != "bruch" else None
    if rule == "bruch":
        problem = matrix_problem(5, 3)
    base, other = S.solve(problem, "grad"), S.solve(problem, rule)
    assert (other.nodes, other.closings) != (base.nodes, base.closings)
    assert other.solutions == base.solutions


# ------------------------------------------------------------------------------------------------ kopierte Suche (X)

def test_copied_search_on_a_tiny_exact_cover():
    problem = X.make_problem(["a", "b", "c"], options=[["a", "b"], ["c"], ["a"], ["b", "c"]])
    r = X.solve(problem, store_limit=None)
    assert sorted(r.found) == [(0, 1), (2, 3)]
    assert X.is_exact_cover(problem, (0, 1)) and not X.is_exact_cover(problem, (0, 3))
