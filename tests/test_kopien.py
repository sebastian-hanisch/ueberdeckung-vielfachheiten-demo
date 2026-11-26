"""Einheiten der Item-Kopien: Rangschnitt, Ordnungsbedingung, K0/K1/K2, Zählfaktor, Leer-Knoten; am Handbeispiel."""

from itertools import permutations

import pytest

import vfh_core as X
import vfh_kopien as K
from vfh_instanzen import matrix_problem
from vfh_modell import MProblem


def test_rank_cut_by_hand():
    # Liste der Länge 3, u = 2: Pflichtkopie 0 verträgt Rang 0 oder 1, Pflichtkopie 1 Rang 1 oder 2
    assert [K.rang_moeglich(r, 0, 2, 3) for r in range(3)] == [True, True, False]
    assert [K.rang_moeglich(r, 1, 2, 3) for r in range(3)] == [False, True, True]
    assert [K.rang_moeglich(r, 2, 2, 3) for r in range(3)] == [False, False, True]  # freie Kopie: nur rank >= copy


def test_copy_choices_and_order_pairs(hand):
    assert K.kopienwahlen(hand.options[0], hand) == [(0, 0), (0, 1), (1, 0), (1, 1)]
    assert K.kopienwahlen(hand.options[6], hand) == [(0, 0), (0, 1), (1, 0), (1, 1)]
    assert K.ordnungspaare(3, all_pairs=False) == [(0, 1), (1, 2)]
    assert K.ordnungspaare(3, all_pairs=True) == [(0, 1), (0, 2), (1, 2)]
    assert K.ordnungspaare(1, True) == []


def test_order_item_options():
    on_a, on_b = [(0, 10), (2, 12)], [(1, 20), (3, 21)]
    assert K.ordnungs_item_optionen(2, on_a, None, on_b) == [12, 20]
    assert K.ordnungs_item_optionen(2, on_a, 99, on_b) == [12, 99, 20]
    assert K.ordnungs_item_optionen(3, on_a, None, on_b) == []          # keine Nummer >= 3 auf Kopie a
    assert K.ordnungs_item_optionen(0, on_a, None, []) == []


def test_numbering_of_the_copy_items(hand):
    assert K.kopien_folge(hand, "item")[:3] == [(0, 0), (0, 1), (1, 0)]
    assert K.kopien_folge(hand, "kopie")[:7] == [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (0, 1)]
    with pytest.raises(ValueError):
        K.kopien_folge(hand, "zufall")


def test_k0_hand(hand):
    r = K.solve_kopien(K.build(hand, "K0"), store_limit=None)
    assert (r.nodes, r.empty_nodes, r.solutions) == (396, 0, 160)
    assert sorted(set(r.found)) == [(0, 1, 2, 3, 4, 5), (0, 1, 2, 3, 4, 6)]


def test_k0_multiplicity_by_hand(hand):
    # Lösung 1 (Besetzung 2/3/1): Personen 2!^3, Mo 2!, Di 3!, Mi 1 -> 96; Lösung 2 (2/2/2): 2!^6 = 64
    assert K.vielfachheit_k0(hand, (0, 1, 2, 3, 4, 5)) == 96
    assert K.vielfachheit_k0(hand, (0, 1, 2, 3, 4, 6)) == 64
    assert (K.k0_gewicht(2, 3, 2), K.k0_gewicht(2, 3, 3), K.k0_gewicht(1, 2, 1)) == (2, 6, 1)
    assert K.k0_gewicht(1, 2, 2) == 2


def test_k0_formula_against_counting_all_assignments(hand):
    """Zählt die Verteilungen der Optionen auf die Kopien selbst (Pflichtkopien besetzt)."""
    for selection in ((0, 1, 2, 3, 4, 5), (0, 1, 2, 3, 4, 6)):
        total = 1
        for i, (u, v) in enumerate(hand.bounds):
            k = sum(i in hand.options[o] for o in selection)
            total *= sum(1 for seats in permutations(range(v), k) if set(range(u)) <= set(seats))
        assert total == K.vielfachheit_k0(hand, selection)


def test_k0_needs_a_fixed_item_in_every_option():
    problem = MProblem(("a", "b"), 2, ((0, 2), (1, 2)), ((0, 1),))
    with pytest.raises(ValueError, match="u = v >= 1"):
        K.build(problem, "K0")


@pytest.mark.parametrize("numbering, k1, k2", [("kopie", (26, 3), (9, 2)), ("item", (21, 3), (9, 2))])
def test_broken_copies_hand(hand, numbering, k1, k2):
    for kind, (nodes, empty) in (("K1", k1), ("K2", k2)):
        r = K.solve_kopien(K.build(hand, kind, numbering), store_limit=None)
        assert (r.nodes, r.empty_nodes, r.solutions) == (nodes, empty, 2), kind
        assert r.real_nodes == nodes - empty
        assert sorted(r.found) == [(0, 1, 2, 3, 4, 5), (0, 1, 2, 3, 4, 6)]


def test_each_part_of_the_strong_breaking_has_an_effect():
    def counts(n, k):
        return {flags: K.solve_kopien(K.kopien_geordnet(matrix_problem(n, k), *flags)).nodes
                for flags in ((False, False), (True, False), (False, True), (True, True))}

    four_two = counts(4, 2)          # u = v = 2: nur Nachbarpaare möglich, allein der Rangschnitt wirkt
    assert four_two == {(False, False): 628, (True, False): 628, (False, True): 374, (True, True): 374}
    four_three = counts(4, 3)
    # alle Paare ohne Rangschnitt ändern die Knotenzahl, hier nach oben: das zusätzliche Streichen verschiebt die Wahl
    assert four_three == {(False, False): 627, (True, False): 631, (False, True): 141, (True, True): 141}
    five_three = counts(5, 3)
    assert five_three[(True, True)] < five_three[(False, True)] < five_three[(True, False)] < five_three[(False, False)]


def test_slim_encoding_is_rank_cut_with_neighbour_pairs(hand):
    slim = K.build(hand, "K2s")
    assert slim.problem == K.kopien_geordnet(hand, False, True).problem
    assert K.solve_kopien(slim, store_limit=None).solutions == 2
    problem = matrix_problem(5, 3)
    assert K.build(problem, "K2s").entries < K.build(problem, "K2").entries


def test_rank_cut_removes_options(hand):
    full = K.kopien_geordnet(hand, True, False)
    cut = K.kopien_geordnet(hand, True, True)
    assert cut.problem.n_options < full.problem.n_options
    assert cut.empty_options == full.empty_options == 2             # eine Leer-Option je freier Kopie (Di, Mi)


def test_model_sizes_by_hand(hand):
    k0 = K.build(hand, "K0")
    # Items: 6 + 3 Personen-Zweitkopien ... = 20 Kopien- und Zusatz-Items; Optionen 7 Optionen mal Kopienwahlen
    assert k0.problem.n_options == sum(len(K.kopienwahlen(o, hand)) for o in hand.options) == 34
    assert k0.problem.n_items == sum(v for _, v in hand.bounds) + 7
    assert (K.build(hand, "K2").problem.n_options, K.build(hand, "K2").entries) == (14, 38)


def test_preference_rule_picks_only_first_open_copy(hand):
    copies = K.build(hand, "K2")
    rule = K.regel_erste_kopie(copies)
    masks = X.build_masks(copies.problem)
    state = X.root_state(masks)
    item, _ = rule(masks, state, X.open_items(masks, state))
    assert item in {group[0] for group in copies.copy_groups if group}
    r = K.solve_kopien(copies, rule, store_limit=None)
    assert r.solutions == 2


def test_copy_search_counts_like_the_copied_core():
    for kind in ("K0", "K1", "K2"):
        for problem in (matrix_problem(3, 2), matrix_problem(4, 2)):
            copies = K.build(problem, kind)
            mine = K.solve_kopien(copies)
            core = X.solve(copies.problem)
            assert (mine.nodes, mine.solutions) == (core.nodes, core.solutions), kind


def test_node_budget(hand):
    copies = K.build(hand, "K0")
    assert not K.solve_kopien(copies, node_budget=396).aborted
    r = K.solve_kopien(copies, node_budget=395)
    assert r.aborted and r.nodes == 395


def test_unknown_encoding(hand):
    with pytest.raises(ValueError):
        K.build(hand, "K9")
