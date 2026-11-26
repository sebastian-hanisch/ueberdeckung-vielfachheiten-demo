"""Die Läufe, die App, Tabellenwerkzeug und Tests gemeinsam benutzen: eine Aufgabe, Algorithmus M gegen die Item-Kopien."""

from __future__ import annotations

from dataclasses import dataclass

import vfh_constants as C
import vfh_kopien as K
import vfh_suche as S
from vfh_instanzen import RosterSpec, handbeispiel, make_roster, matrix_problem
from vfh_modell import MProblem


def task_problem(key: str, seed: int = C.DEFAULT_SEED) -> MProblem:
    """Aufgabe aus Experiment 2 bzw. 4: "hand", eine Matrix oder eine Dienstplan-Familie mit Zufalls-Seed."""
    if key == "hand":
        return handbeispiel()
    if key in C.MATRICES:
        return matrix_problem(*C.MATRICES[key])
    return make_roster(C.FAMILIES[key], seed).problem


@dataclass(frozen=True)
class MRun:
    """Algorithmus M mit einer Wahlregel; `k0_count` = so viele Lösungen würden die ungebrochenen Kopien zählen."""

    nodes: int
    closings: int
    solutions: int
    aborted: bool
    k0_count: int
    first: tuple[int, ...] | None  # die erste gefundene Lösung (für das Brett)

    @property
    def branches(self) -> int:
        return self.nodes + self.closings


def run_m(problem: MProblem, rule: str = "grad", budget: int | None = None) -> MRun:
    total = 0
    weight: dict[tuple[int, ...], int] = {}

    def add(counts):
        nonlocal total
        key = tuple(counts)
        value = weight.get(key)
        if value is None:
            value = weight[key] = K.vielfachheit_aus_zaehlstaenden(problem, key)
        total += value

    r = S.solve(problem, rule, branch_budget=budget, store_limit=1, on_solution=add)
    return MRun(r.nodes, r.closings, r.solutions, r.aborted, total, r.found[0] if r.found else None)


@dataclass(frozen=True)
class CopyRun:
    kind: str
    numbering: str
    nodes: int
    empty_nodes: int
    solutions: int
    aborted: bool
    items: int
    options: int
    entries: int

    @property
    def real_nodes(self) -> int:
        return self.nodes - self.empty_nodes


def run_copies(problem: MProblem, kind: str, numbering: str = K.NUMBERING_COPY, budget: int | None = None,
               first_copy_only: bool = False) -> CopyRun:
    """`first_copy_only`: Vorzugsregel „nur die erste offene Kopie je Item“ (Gegenabstimmung)."""
    copies = K.build(problem, kind, numbering)
    rule = K.regel_erste_kopie(copies) if first_copy_only else "smallest"
    r = K.solve_kopien(copies, rule, node_budget=budget)
    return CopyRun(kind, numbering, r.nodes, r.empty_nodes, r.solutions, r.aborted, copies.problem.n_items,
                   copies.problem.n_options, copies.entries)


def model_sizes(problem: MProblem, kind: str, numbering: str = K.NUMBERING_COPY) -> tuple[int, int, int]:
    """(Items, Optionen, Matrixeinträge) einer Kodierung, ohne zu suchen."""
    copies = K.build(problem, kind, numbering)
    return copies.problem.n_items, copies.problem.n_options, copies.entries


def custom_spec(people: int, days: int, shifts: int, low: int, high: int, p_free: int, rest: bool) -> RosterSpec:
    return RosterSpec(int(people), int(days), int(shifts), int(low), int(high), int(p_free), bool(rest))


def matching_family(spec: RosterSpec) -> str | None:
    """Die vorgerechnete Familie mit denselben Einstellungen, sonst None."""
    return next((key for key, s in C.FAMILIES.items() if s == spec), None)


@dataclass(frozen=True)
class Single:
    """Eine Instanz: M gegen K2 (abgestimmt) und K2 nach Item nummeriert. K2 läuft nur, wenn M fertig wurde, die zweite
    Nummerierung nur, wenn K2 fertig wurde."""

    m: MRun
    k2: CopyRun | None
    k2_item: CopyRun | None


def single_comparison(problem: MProblem, m_budget: int = C.M_BRANCH_BUDGET, copy_budget: int = C.COPY_NODE_BUDGET) -> Single:
    m = run_m(problem, "grad", m_budget)
    if m.aborted:
        return Single(m, None, None)
    k2 = run_copies(problem, "K2", K.NUMBERING_COPY, copy_budget)
    k2_item = None if k2.aborted else run_copies(problem, "K2", K.NUMBERING_ITEM, copy_budget)
    return Single(m, k2, k2_item)


# --------------------------------------------------------------------------------------------- Zeilen der vorgerechneten Reihen

def _m_row(problem: MProblem) -> dict:
    out = {}
    for rule in S.RULES:
        r = run_m(problem, rule)
        out[rule] = {"nodes": r.nodes, "closings": r.closings, "solutions": r.solutions}
        if rule == "grad":
            out["k0_count"] = r.k0_count
    return out


def _copy_row(run: CopyRun) -> dict:
    return {"nodes": run.nodes, "empty": run.empty_nodes, "solutions": run.solutions, "aborted": run.aborted,
            "items": run.items, "options": run.options, "entries": run.entries}


def measure_row(problem: MProblem, with_k0: bool, limit: int = C.SERIES_NODE_LIMIT) -> dict:
    """Alle Fassungen auf einer Instanz: M mit vier Regeln, K1, K2 in beiden Nummerierungen, K2 mit Vorzugsregel, K2
    schlank und auf Wunsch K0."""
    row = {"options": problem.n_options, "entries": problem.entries, "m": _m_row(problem),
           "k1": _copy_row(run_copies(problem, "K1", budget=limit)),
           "k2": _copy_row(run_copies(problem, "K2", budget=limit)),
           "k2_item": _copy_row(run_copies(problem, "K2", K.NUMBERING_ITEM, budget=limit)),
           "k2_first": _copy_row(run_copies(problem, "K2", budget=limit, first_copy_only=True)),
           "k2_slim": _copy_row(run_copies(problem, "K2s", budget=limit))}
    if with_k0:
        row["k0"] = _copy_row(run_copies(problem, "K0", budget=limit))
    return row
