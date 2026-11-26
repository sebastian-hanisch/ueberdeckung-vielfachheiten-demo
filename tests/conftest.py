"""Gemeinsame Fixtures und unabhängige Referenzen (nur für die Tests).

Die Mini-Instanz ist das Handbeispiel (DEMO-PLAYBOOK §1b): Items A, B, C (je genau 2 Dienste), Mo (genau 2), Di (2 bis 3),
Mi (1 bis 2). Optionen ab 1 gezählt: 1 A Mo, 2 A Di, 3 B Di, 4 B Mi, 5 C Mo, 6 C Di, 7 C Mi; im Code ab 0."""

import json
import sys
from itertools import combinations, product
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vfh_instanzen import handbeispiel  # noqa: E402
from vfh_modell import MProblem  # noqa: E402


@pytest.fixture
def hand() -> MProblem:
    return handbeispiel()


@pytest.fixture(scope="session")
def results() -> dict:
    return json.loads((ROOT / "vfh_results.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------- unabhängige Referenzen

def all_subsets(problem: MProblem) -> set:
    """Alle Lösungen durch Prüfen sämtlicher Teilmengen der Optionen; zählt selbst, ohne den Prüfer des Modells."""
    solutions = set()
    for size in range(problem.n_options + 1):
        for selection in combinations(range(problem.n_options), size):
            count = [0] * problem.n_items
            for o in selection:
                for i in problem.options[o]:
                    count[i] += 1
            if (all(u <= count[i] <= v for i, (u, v) in enumerate(problem.bounds))
                    and all(c <= 1 for c in count[problem.n_primary:])):
                solutions.add(selection)
    return solutions


def set_search(problem: MProblem, rule: str = "grad"):
    """Zweite Fassung der Suche auf Python-Mengen: (Knoten, Abschlüsse, Lösungen als Menge). Gleiche Regeln, anderer Code."""
    nodes = closings = 0
    found = []

    def key(i, length, need):
        u, v = problem.bounds[i]
        if rule == "laenge":
            return (length, i)
        if rule == "grad_kurz":
            return (max(0, length + 1 - need), v - u, length, i)
        if rule == "bruch":
            from fractions import Fraction
            share = Fraction(max(0, need), length) if length else Fraction(0)
            return (-share, length, i)
        return (max(0, length + 1 - need), v - u, -length, i)

    def visit(allowed: frozenset, open_items: frozenset, chosen: tuple):
        nonlocal nodes, closings
        if not open_items:
            found.append(tuple(sorted(chosen)))
            return
        count = {i: sum(i in problem.options[o] for o in chosen) for i in range(problem.n_primary)}
        candidates = []
        for i in sorted(open_items):
            options = [o for o in sorted(allowed) if i in problem.options[o]]
            need = problem.bounds[i][0] - count[i]
            if len(options) < need:
                return
            candidates.append((key(i, len(options), need), i, options, need))
        _, item, options, need = min(candidates)
        for position, option in enumerate(options):
            if len(options) - position < max(need, 1):
                break
            nodes += 1
            rest = allowed - set(options[:position + 1])
            still_open = set(open_items)
            for j in problem.options[option]:
                if j >= problem.n_primary:
                    rest = frozenset(q for q in rest if j not in problem.options[q])
                elif count[j] + 1 == problem.bounds[j][1]:
                    still_open.discard(j)
                    rest = frozenset(q for q in rest if j not in problem.options[q])
            visit(frozenset(rest), frozenset(still_open), chosen + (option,))
        if need <= 0:
            closings += 1
            visit(frozenset(q for q in allowed if item not in problem.options[q]), open_items - {item}, chosen)

    start_open = frozenset(i for i in range(problem.n_primary) if problem.bounds[i][1] > 0)
    closed = {i for i in range(problem.n_primary) if problem.bounds[i][1] == 0}
    start = frozenset(o for o in range(problem.n_options) if not closed & set(problem.options[o]))
    visit(start, start_open, ())
    return nodes, closings, set(found)


def matrix_count(n: int, k: int) -> int:
    """0/1-Matrizen mit Zeilen- und Spaltensumme k durch Aufzählen der Zeilen."""
    rows = [r for r in product((0, 1), repeat=n) if sum(r) == k]
    return sum(1 for m in product(rows, repeat=n) if all(sum(r[c] for r in m) == k for c in range(n)))


def roster_dp(people: int, days: int, shifts: int, low: int, high: int, free) -> int:
    """Unabhängige Zählung ohne Ruheregel: Person für Person eine Teilmenge ihrer verfügbaren Tage, Zustand =
    Besetzung je Tag."""
    states = {(0,) * days: 1}
    for p in range(people):
        following: dict = {}
        for state, ways in states.items():
            for chosen in combinations(sorted(free[p]), shifts):
                counts = list(state)
                for d in chosen:
                    counts[d] += 1
                if max(counts) <= high:
                    key = tuple(counts)
                    following[key] = following.get(key, 0) + ways
        states = following
    return sum(ways for state, ways in states.items() if min(state) >= low)
