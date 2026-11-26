"""Jede Zahl des README: aus der vorgerechneten Datei `vfh_results.json` mit den Funktionen der App, dazu Stichproben und
die kleinen Aufgaben live neu gerechnet. Verhältnisse werden so formatiert wie in der App (`fmt_ratio`)."""

from pathlib import Path
from statistics import median

import pytest

import vfh_aufgaben as T
import vfh_constants as C
import vfh_evaluation as E
import vfh_kopien as K
import vfh_suche as S
from vfh_instanzen import handbeispiel, make_roster, matrix_problem, zufallsaufgabe

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def said(*fragments):
    for fragment in fragments:
        assert fragment in README, fragment


def r(x):
    return E.fmt_ratio(x)


# ----------------------------------------------------------------------------------------- Datei stimmt mit dem Code

def test_matrix_rows_recomputed_live(results):
    for key, (n, k) in C.MATRICES.items():
        problem = matrix_problem(n, k)
        for kind, numbering in (("k2", "kopie"), ("k2_item", "item"), ("k1", "kopie"), ("k2_slim", "kopie")):
            run = T.run_copies(problem, {"k2": "K2", "k2_item": "K2", "k1": "K1", "k2_slim": "K2s"}[kind], numbering)
            assert (run.nodes, run.solutions, run.entries) == (
                results["matrix"][key][kind]["nodes"], results["matrix"][key][kind]["solutions"],
                results["matrix"][key][kind]["entries"]), (key, kind)
        first = T.run_copies(problem, "K2", first_copy_only=True)
        assert first.nodes == results["matrix"][key]["k2_first"]["nodes"]
        for rule in S.RULES:
            m = S.solve(problem, rule)
            assert (m.nodes, m.closings, m.solutions) == tuple(
                results["matrix"][key]["m"][rule][f] for f in ("nodes", "closings", "solutions")), (key, rule)


@pytest.mark.parametrize("key", ["d44", "d45", "d55g", "d57r"])
def test_small_families_recomputed_live(results, key):
    for row in results["dienst"][key]:
        fresh = T.measure_row(make_roster(C.FAMILIES[key], row["seed"]).problem, with_k0=(key == "d44"))
        stored = {k: v for k, v in row.items() if k not in ("seed", "k0")}
        assert {k: v for k, v in fresh.items() if k != "k0"} == stored, row["seed"]
        if key == "d44":
            assert fresh["k0"] == row["k0"], row["seed"]


@pytest.mark.parametrize("key, seed", [("d55i", 1), ("d57", 1), ("d67r", 1)])
def test_large_families_sample_recomputed_live(results, key, seed):
    row = next(x for x in results["dienst"][key] if x["seed"] == seed)
    problem = make_roster(C.FAMILIES[key], seed).problem
    m = S.solve(problem)
    assert (m.nodes, m.closings, m.solutions) == tuple(row["m"]["grad"][f] for f in ("nodes", "closings", "solutions"))
    assert T.run_copies(problem, "K2").nodes == row["k2"]["nodes"]
    assert T.run_m(problem).k0_count == row["m"]["k0_count"]


def test_results_have_all_rows(results):
    assert set(results["matrix"]) == set(C.MATRICES) | {"hand"}
    for key in C.FAMILIES:
        assert [x["seed"] for x in results["dienst"][key]] == list(C.SERIES_SEEDS)
    assert sum(len(rows) for rows in results["dienst"].values()) == 70
    said("allen 70 vorgerechneten Dienstplänen und allen sechs 0/1-Matrizen")


# ------------------------------------------------------------------------------------------------------- Matrizen

MATRIX_TABLE = {
    "m32": ("3×3, Summe 2", 6, 23, 55, 25, 25, 26, "1,09"),
    "m42": ("4×4, Summe 2", 90, 299, 628, 374, 374, 380, "1,25"),
    "m52": ("5×5, Summe 2", 2040, 6149, 12404, 9915, 9915, 10633, "1,61"),
    "m43": ("4×4, Summe 3", 24, 113, 627, 141, 141, 163, "1,25"),
    "m53": ("5×5, Summe 3", 2040, 6938, 30621, 14729, 14750, 15774, "2,12"),
    "m62": ("6×6, Summe 2", 67950, 198657, 378058, 326384, 326384, 370902, "1,64"),
}


@pytest.mark.parametrize("key", list(MATRIX_TABLE))
def test_matrix_table(results, key):
    name, solutions, m, k1, k2, slim, item, ratio = MATRIX_TABLE[key]
    row = results["matrix"][key]
    assert (row["m"]["grad"]["solutions"], E.m_nodes(row), row["k1"]["nodes"], row["k2"]["nodes"],
            row["k2_slim"]["nodes"], row["k2_item"]["nodes"]) == (solutions, m, k1, k2, slim, item)
    assert r(row["k2"]["nodes"] / E.m_nodes(row)) == ratio
    k0 = row.get("k0")
    k0_cell = "nicht gerechnet" if k0 is None else f"{E.fmt_int(k0['nodes'])} "
    cells = " | ".join(E.fmt_int(x) for x in (k1, k2, slim, item))
    line = next(l for l in README.splitlines() if l.startswith(f"| {name} |"))
    assert f"| {E.fmt_int(solutions)} | {E.fmt_int(m)} | {k0_cell}" in line and f"| {cells} | {ratio} |" in line


def test_matrix_ranges(results):
    rows = [results["matrix"][k] for k in C.MATRICES]
    k2 = [x["k2"]["nodes"] / E.m_nodes(x) for x in rows]
    k1 = [x["k1"]["nodes"] / E.m_nodes(x) for x in rows]
    item = [x["k2_item"]["nodes"] / E.m_nodes(x) for x in rows]
    assert (r(min(k2)), r(max(k2)), r(min(k1)), r(max(k1)), r(min(item)), r(max(item))) == (
        "1,09", "2,12", "1,90", "5,55", "1,13", "2,27")
    assert all(x["k2"]["nodes"] > E.m_nodes(x) for x in rows)
    said("1,09- bis 2,12-mal so viele Knoten", "1,90- bis 5,55-Fache", "1,13- bis 2,27-Fache")
    slim = [x["k2_slim"]["entries"] / x["entries"] for x in rows]
    assert (r(min(slim)), r(max(slim))) == ("2,67", "8,33")
    said("(Matrizen: 2,67- bis 8,33-mal)")


def test_k0_numbers(results):
    m32, m42, m62 = (results["matrix"][k] for k in ("m32", "m42", "m62"))
    assert (m32["k0"]["nodes"], m32["k0"]["solutions"] // 6, m42["k0"]["nodes"], m42["k0"]["solutions"] // 90) == (
        1122, 64, 64496, 256)
    assert (r(m32["k0"]["nodes"] / 23), r(m42["k0"]["nodes"] / 299)) == ("48,8", "216")
    assert m62["m"]["k0_count"] == 278323200 == 67950 * 2 ** 12
    said("1 122 (je 64-fach gezählt)", "64 496 (256-fach)", "das 48,8-Fache", "216-Fache", "278 323 200 Lösungen zählen")
    d44 = results["dienst"]["d44"]
    assert r(median(x["k0"]["nodes"] / E.m_nodes(x) for x in d44)) == "210"
    assert {x["k0"]["solutions"] // x["m"]["grad"]["solutions"] for x in d44} == {256}
    assert all(x["k0"]["solutions"] == x["m"]["k0_count"] for x in d44)
    d45 = results["dienst"]["d45"]
    assert [x["k0"]["aborted"] for x in d45] == [True] * 10 and C.SERIES_NODE_LIMIT == 3_000_000
    said("das 210-Fache der M-Knoten", "brechen alle 10 Läufe nach 3 000 000 Knoten ab")


def test_old_numbering_for_k0_and_k1(results):
    """Nach Item nummeriert brauchen K1 (alle Matrizen) und K0 (3×3, 4×4) mehr Knoten als abgestimmt."""
    for key, (n, k) in C.MATRICES.items():
        old = T.run_copies(matrix_problem(n, k), "K1", "item")
        assert old.nodes > results["matrix"][key]["k1"]["nodes"], key
        if key == "m42":
            assert old.nodes == 716
    for key, (n, k) in (("m32", (3, 2)), ("m42", (4, 2))):
        old = T.run_copies(matrix_problem(n, k), "K0", "item")
        assert old.nodes > results["matrix"][key]["k0"]["nodes"], key
        if key == "m42":
            assert old.nodes == 68792
    said("64 496 statt 68 792", "628 statt 716", "brauchte nur 380 Knoten")


# ------------------------------------------------------------------------------------------------------ Dienstpläne

ROSTER_TABLE = {
    "d44": ("4×4, genau 2 (je 2 Dienste)", 35, 123, 0, "1,25 / 1,25", "1,23 / 1,23", "1,25 / 1,25", "2,10 / 2,10", "4,24"),
    "d45": ("4×5, 2 bis 3", 586.5, 1239, 870, "1,82 / 2,37", "1,82 / 2,37", "2,02 / 2,66", "4,45 / 6,48", "7,73"),
    "d55i": ("5×5, 2 bis 4", 13018.5, 24275.5, 28235, "2,28 / 3,40", "2,28 / 3,40", "2,43 / 3,72", "7,81 / 13,8", "11,8"),
    "d55g": ("5×5, genau 3", 263.5, 972, 0, "1,91 / 1,91", "1,91 / 1,91", "1,98 / 1,98", "7,66 / 7,66", "5,88"),
    "d57": ("5×7, 2 bis 3, 60 % verfügbar", 17793.5, 42445.5, 46313.5, "1,93 / 3,12", "1,88 / 2,80", "2,52 / 4,18",
            "4,13 / 7,58", "11,2"),
    "d57r": ("5×7, 2 bis 3, ohne Folgetage", 279.5, 1161, 757, "4,20 / 5,86", "4,13 / 5,47", "5,70 / 8,19", "4,23 / 6,05",
             "9,10"),
    "d67r": ("6×7, 2 bis 3, ohne Folgetage", 4156.5, 19137, 5776, "6,85 / 8,12", "6,85 / 8,12", "7,39 / 8,78",
             "10,3 / 12,6", "10,7"),
}


def german(x):
    text = E.fmt_int(int(x))
    return text + ("," + str(x).split(".")[1] if x != int(x) else "")


@pytest.mark.parametrize("key", list(ROSTER_TABLE))
def test_roster_table(results, key):
    name, solutions, nodes, closings, k2, best, item, k1, entries = ROSTER_TABLE[key]
    rows = results["dienst"][key]
    assert median(x["m"]["grad"]["solutions"] for x in rows) == solutions
    assert median(E.m_nodes(x) for x in rows) == nodes
    assert median(x["m"]["grad"]["closings"] for x in rows) == closings

    def both(kind):
        return f"{r(median(E.branch_ratios(rows, kind)))} / {r(median(E.real_ratios(rows, kind)))}"

    assert both("k2") == k2 and both("k2_item") == item and both("k1") == k1
    assert f"{r(median(E.best_ratios(rows)))} / {r(median(E.best_ratios(rows, 'ohne_leer')))}" == best
    assert r(median(E.entry_ratios(rows, "k2_slim"))) == entries
    line = f"| {name} | {german(solutions)} | {german(nodes)} + {german(closings)} | {k2} | {best} | {item} | {k1} | {entries} |"
    assert line in README, line
    assert all(not x[kind]["aborted"] for x in rows for kind in ("k1", "k2", "k2_item", "k2_slim", "k2_first"))


def test_main_ranges_of_the_fair_opponent(results):
    z = {k: median(E.branch_ratios(results["dienst"][k])) for k in C.INTERVAL_FAMILIES}
    e = {k: median(E.real_ratios(results["dienst"][k])) for k in C.INTERVAL_FAMILIES}
    assert (r(min(z.values())), r(max(z.values())), r(min(e.values())), r(max(e.values()))) == ("1,82", "6,85", "2,37", "8,12")
    exact = [median(E.branch_ratios(results["dienst"][k])) for k in C.EXACT_FAMILIES]
    assert [r(x) for x in exact] == ["1,25", "1,91"]
    item = [median(E.branch_ratios(results["dienst"][k], "k2_item")) for k in C.INTERVAL_FAMILIES]
    assert (r(min(item)), r(max(item))) == ("2,02", "7,39")
    said("1,82- bis 6,85-mal so viele Zweige", "2,37- bis 8,12-mal so viele Knoten ohne Leer-Optionen",
         "das 1,25- und das 1,91-Fache", "2,02- bis 7,39-Fache", "1,82 bis 6,85")


def test_fair_opponent_never_needs_less_in_the_series(results):
    rows = [x for family in results["dienst"].values() for x in family]
    assert len(rows) == 70
    assert all(x["k2"]["nodes"] > E.m_branches(x) and E.copy_real(x, "k2") > E.m_nodes(x) for x in rows)
    assert r(min(E.branch_ratios(rows))) == "1,11"
    assert min(E.best_ratios(rows)) > 1 and min(E.best_ratios(rows, "ohne_leer")) > 1
    assert r(min(E.best_ratios(rows))) == "1,10"
    said("kleinste Wert in einer Instanz ist 1,11", "kleinster Wert 1,10", "K2 braucht in keiner der 70 Instanzen weniger")


def test_matrix_entries(results):
    slim = [median(E.entry_ratios(results["dienst"][k], "k2_slim")) for k in C.FAMILIES]
    full = [median(E.entry_ratios(results["dienst"][k], "k2")) for k in C.FAMILIES]
    assert (r(min(slim)), r(max(slim)), r(min(full)), r(max(full))) == ("4,24", "11,8", "4,24", "14,3")
    said("4,24- bis 11,8-mal weniger Einträge", "4,24- bis 14,3-mal", "4,2- bis 11,8-mal so viele Matrixeinträge")


def test_slim_encoding_is_nearly_as_good(results):
    worst = max(median(E.branch_ratios(results["dienst"][k], "k2_slim")) / median(E.branch_ratios(results["dienst"][k]))
                for k in C.FAMILIES)
    assert 1.0 <= worst < 1.008
    said("höchstens 0,8 % mehr Zweige")


def test_order_without_rank_cut_can_cost_nodes():
    problem = matrix_problem(4, 3)
    assert (K.solve_kopien(K.kopien_geordnet(problem, True, False)).nodes,
            K.solve_kopien(K.kopien_geordnet(problem, False, False)).nodes) == (631, 627)
    said("631 statt 627 Knoten")


def test_preference_rule(results):
    rows = results["dienst"]["d57"]
    assert sum(E.copy_real(x, "k2_first") < E.copy_real(x, "k2") for x in rows) == 8
    assert (r(median(E.real_ratios(rows, "k2_first"))), r(median(E.real_ratios(rows, "k2")))) == ("2,80", "3,12")
    assert (r(median(E.branch_ratios(rows, "k2_first"))), r(median(E.branch_ratios(rows, "k2")))) == ("1,94", "1,93")
    for key in C.FAMILIES:
        if key != "d57":
            family = results["dienst"][key]
            assert median(E.real_ratios(family, "k2_first")) >= median(E.real_ratios(family, "k2")), key
            assert median(E.branch_ratios(family, "k2_first")) >= median(E.branch_ratios(family, "k2")), key
    better = [k for k in C.MATRICES if results["matrix"][k]["k2_first"]["nodes"] < results["matrix"][k]["k2"]["nodes"]]
    assert better == ["m52"] and results["matrix"]["m52"]["k2_first"]["nodes"] == 9784
    said("in 8 von 10 Instanzen", "Median 2,80 statt 3,12", "1,94 statt 1,93", "9 784 statt 9 915")


def test_tuning(results):
    means = results["abstimmung"]["geometrisches_mittel"]
    assert len(means) == 10 and min(means, key=means.get) == "kopie, vorwärts"
    assert (f"{means['kopie, vorwärts']:.2f}", f"{means['item, vorwärts']:.2f}") == ("2.36", "2.69")
    medians = results["abstimmung"]["mediane"]
    gains = {key: 1 - min(medians[v][key] for v in medians) / medians["kopie, vorwärts"][key] for key in C.FAMILIES}
    assert max(gains, key=gains.get) == "d57r"
    assert (f"{min(medians[v]['d57r'] for v in medians):.2f}", f"{medians['kopie, vorwärts']['d57r']:.2f}") == ("3.83", "4.30")
    said("(2,36; nach Item nummeriert 2,69)", "3,83 statt 4,30", "Zufalls-Seeds 101 bis 110")
    assert C.TUNING_SEEDS == tuple(range(101, 111)) and not set(C.TUNING_SEEDS) & set(C.SERIES_SEEDS)


# ------------------------------------------------------------------------------------------------------- Handbeispiel

def test_hand(results):
    hand = handbeispiel()
    m = S.solve(hand, store_limit=None)
    assert (m.nodes, m.closings, m.solutions) == (7, 2, 2)
    assert [tuple(o + 1 for o in s) for s in sorted(m.found)] == [(1, 2, 3, 4, 5, 6), (1, 2, 3, 4, 5, 7)]
    row = results["matrix"]["hand"]
    assert (row["k0"]["nodes"], row["k0"]["solutions"]) == (396, 160)
    assert [K.vielfachheit_k0(hand, s) for s in sorted(m.found)] == [96, 64]
    assert (row["k2"]["nodes"], row["k2"]["empty"], row["k1"]["nodes"]) == (9, 2, 26)
    assert T.run_copies(hand, "K1", "item").nodes == 21
    said("7 Knoten und 2 Abschlüsse", "396 Knoten und zählt 160 Lösungen", "die erste 96-, die zweite 64-mal",
         "9 Knoten, davon 2 Leer-Optionen", "9 Zweige und 7 Knoten", "26 Knoten (nach Item nummeriert 21)")


# ------------------------------------------------------------------------------------------------------- Wahlregeln

def _ratio_range(values):
    return f"{E.fmt_dec(min(values))} bis {E.fmt_dec(max(values))}"


def test_rule_table(results):
    matrices = [results["matrix"][k] for k in C.MATRICES]

    def cells(rule):
        m = [E.rule_ratios([x], rule)[0][0] for x in matrices]
        knots = [median(E.rule_ratios(results["dienst"][k], rule)[0]) for k in C.FAMILIES]
        branches = [median(E.rule_ratios(results["dienst"][k], rule)[1]) for k in C.INTERVAL_FAMILIES]
        return m, knots, branches

    m, knots, branches = cells("laenge")
    assert (_ratio_range(m), _ratio_range(knots), _ratio_range(branches)) == ("1,25 bis 1,74", "1,25 bis 2,74", "1,46 bis 2,60")
    said("| kürzeste Liste (ohne Bedarf) | 1,25 bis 1,74 | 1,25 bis 2,74 | 1,46 bis 2,60 |")
    m, knots, branches = cells("grad_kurz")
    assert (_ratio_range(m), _ratio_range(knots), _ratio_range(branches)) == ("1,00 bis 1,06", "1,03 bis 1,28", "0,98 bis 1,19")
    said("| Grad, Gleichstand kürzere Liste | 1,00 bis 1,06 | 1,03 bis 1,28 | 0,98 bis 1,19 |")
    m, knots, branches = cells("bruch")
    assert (f"{min(m):.3f}", f"{max(m):.2f}") == ("0.997", "1.01")
    assert (_ratio_range(knots), _ratio_range(branches)) == ("0,90 bis 1,02", "1,16 bis 1,65")
    said("| Bruch (Anteil Restbedarf je Liste) | 0,997 bis 1,01 | 0,90 bis 1,02 | 1,16 bis 1,65 |")


def test_unit_trap(results):
    knots, branches = E.rule_ratios(results["dienst"]["d57"], "bruch")
    assert (E.fmt_dec(median(knots)), E.fmt_dec(median(branches))) == ("0,91", "1,65")
    all_interval = [z for k in C.INTERVAL_FAMILIES for z in E.rule_ratios(results["dienst"][k], "bruch")[1]]
    assert len(all_interval) == 50 and all(z > 1 for z in all_interval)
    _, shorter = E.rule_ratios(results["dienst"]["d55i"], "grad_kurz")
    assert all(z < 1 for z in shorter) and E.fmt_dec(median(shorter)) == "0,98"
    said("weniger Optionen als die Grad-Regel (0,91), braucht aber 1,65-mal so viele Zweige", "In allen 50 Instanzen",
         "in 10 von 10 Instanzen etwas weniger Zweige (Median 0,98)")


def test_degree_rule_equals_shortest_list_when_all_exact():
    for seed in range(1, 120):
        base = zufallsaufgabe(seed)
        problem = type(base)(base.items, base.n_primary, ((1, 1),) * base.n_primary, base.options)
        a, b = S.solve(problem, "grad"), S.solve(problem, "laenge")
        assert (a.nodes, a.closings) == (b.nodes, b.closings)


# ------------------------------------------------------------------------------------------------------- Gegenprobe

def test_counterexample_numbers(results):
    g = results["gegenprobe"]
    assert (g["aufgaben"], g["k2_weniger_zweige"], g["k2_weniger_knoten"]) == (3000, 191, 54)
    e = g["groesster_abstand"]
    assert (e["seed"], e["options"], e["solutions"], e["k2_nodes"], e["branches"], e["k2_real"], e["nodes"]) == (
        468, 10, 360, 643, 794, 453, 464)
    problem = zufallsaufgabe(468)
    m = S.solve(problem)
    k2 = K.solve_kopien(K.build(problem, "K2"))
    assert (m.branches, m.nodes, k2.nodes, k2.real_nodes, m.solutions, problem.n_options) == (794, 464, 643, 453, 360, 10)
    said("in **191** weniger Zweige", "in **54** weniger Knoten", "643 gegen 794 Zweige", "453 gegen 464 Knoten",
         "in 191 weniger Zweige")


# ------------------------------------------------------------------------------------------- Live-Grenzen und Sonstiges

def test_budgets_and_live_scope(results):
    assert (C.M_BRANCH_BUDGET, C.COPY_NODE_BUDGET, C.K0_NODE_BUDGET) == (400_000, 800_000, 800_000)
    said("400 000 Zweige für M, 800 000 Knoten je Kopien-Lauf")
    assert C.K0_LIVE == ("hand", "m32", "m42", "d44")
    rows = [x for family in results["dienst"].values() for x in family]
    assert max(E.m_branches(x) for x in rows) < C.M_BRANCH_BUDGET
    assert max(max(x["k2"]["nodes"], x["k2_item"]["nodes"]) for x in rows) < C.COPY_NODE_BUDGET
    assert results["matrix"]["m62"]["k2_item"]["nodes"] < C.COPY_NODE_BUDGET
    assert results["matrix"]["m62"]["m"]["grad"]["nodes"] < C.M_BRANCH_BUDGET
