"""Der Gegner: dieselbe Aufgabe als **reine exakte Überdeckung mit Item-Kopien**, gelöst mit Algorithmus X (`vfh_core`).

Drei Kodierungen, nach der Stärke der Symmetriebrechung:

* **K0, ungebrochen:** Item i mit [u..v] wird zu u primären und v - u sekundären Kopien; je Option eine Fassung pro
  Kopienwahl und, falls es mehr als eine Fassung gibt, ein sekundäres Item „Option benutzt“. **Voraussetzung:** jede Option
  enthält ein Item mit u = v >= 1 (sonst gäbe es Fassungen ohne primäres Item, die Algorithmus X nie wählt). Jede Lösung
  wird mehrfach gezählt (`vielfachheit_k0`).
* **K1, gebrochen (Nachbarkopien):** alle v Kopien primär; die Kopien über u dürfen eine **Leer-Option** nehmen. Die
  Optionsnummern der Kopien eines Items wachsen streng, Leer steht hinten; dafür je Item, Nachbarpaar und Schwelle ein
  sekundäres Ordnungs-Item. Jede Lösung genau einmal.
* **K2, stärker gebrochen (der faire Gegner dieser Demo):** dieselbe Ordnung für **alle** Kopienpaare, und unmögliche
  Ränge sind von vornherein gestrichen (`rang_moeglich`). Jede Lösung genau einmal.
* **K2 schlank:** Rangschnitt, Ordnung nur für Nachbarpaare. In den Reihen fast gleich viele Knoten wie K2 (Mediane
  höchstens 0,8 % mehr) und höchstens so viele Matrixeinträge (weniger kann es erst ab v >= 3 geben); für Aussagen über
  die Modellgröße ist es der faire Gegner. Jede Lösung genau einmal.

Ordnung und Rangschnitt sind einzeln abschaltbar (`kopien_geordnet`). Vom Unterschied zwischen K1 und K2 bringt in sechs
der sieben Dienstplan-Reihen der Rangschnitt den Hauptteil.
Eine noch stärkere Kodierung kann es geben.

**Nummerierung der Kopien.** Die Standardregel von Algorithmus X nimmt beim Gleichstand die kleinste Item-Nummer, die
Reihenfolge der Kopien-Items ist also eine Einstellung des Gegners. `NUMBERING_COPY` (Standard, abgestimmt auf getrennten
Zufalls-Seeds, siehe README): erst alle ersten Kopien (in Item-Folge), dann alle zweiten und so weiter. `NUMBERING_ITEM`:
erst alle Kopien des ersten Items, dann die des zweiten."""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from math import comb, factorial

import vfh_core as X
from vfh_modell import MProblem, item_counts

KINDS = ("K0", "K1", "K2")
NUMBERING_COPY, NUMBERING_ITEM = "kopie", "item"
NUMBERINGS = (NUMBERING_COPY, NUMBERING_ITEM)


@dataclass(frozen=True)
class Kopien:
    problem: X.Problem
    origin: tuple[int | None, ...]       # je XC-Option die ursprüngliche Option; None = Leer-Option
    copy_groups: tuple[tuple[int, ...], ...]  # je primärem Item der Ausgangsaufgabe die Nummern seiner primären Kopien

    @property
    def empty_options(self) -> int:
        return sum(o is None for o in self.origin)

    @property
    def entries(self) -> int:
        return sum(len(option) for option in self.problem.options)


def rang_moeglich(rank: int, copy: int, u: int, length: int) -> bool:
    """Darf die Option mit Rang `rank` (ab 0) in der Liste eines Items auf Kopie `copy` (ab 0)? Bei streng wachsenden
    Nummern liegen davor `copy` kleinere (also rank >= copy), und nach einer Pflichtkopie (copy < u) müssen noch
    u - copy - 1 spätere für die übrigen Pflichtkopien übrig sein."""
    return rank >= copy and not (copy < u and rank > length - u + copy)


def kopienwahlen(option: tuple[int, ...], problem: MProblem) -> list[tuple[int, ...]]:
    """Alle Wahlen je einer Kopie für jedes primäre Item der Option."""
    return list(itertools.product(*[range(problem.bounds[j][1]) for j in option if j < problem.n_primary]))


def ordnungspaare(v: int, all_pairs: bool) -> list[tuple[int, int]]:
    """Die Kopienpaare mit Ordnungsbedingung: nur Nachbarn oder alle a < b."""
    return [(a, b) for a in range(v) for b in range(a + 1, v) if all_pairs or b == a + 1]


def ordnungs_item_optionen(threshold: int, on_a: list[tuple[int, int]], empty_a: int | None,
                           on_b: list[tuple[int, int]]) -> list[int]:
    """Die XC-Optionen des Ordnungs-Items zu (Item, a, b, Schwelle t): auf Kopie a eine Nummer >= t oder Leer, auf Kopie b
    eine echte Nummer <= t. Zwei davon dürfen nicht zusammen gewählt werden; ohne eine der beiden Seiten ist das Item
    überflüssig (leere Liste). `on_a`/`on_b`: (ursprüngliche Nummer, XC-Nummer)."""
    left = [x for number, x in on_a if number >= threshold]
    if empty_a is not None:
        left.append(empty_a)
    right = [x for number, x in on_b if number <= threshold]
    return left + right if left and right else []


def kopien_folge(problem: MProblem, numbering: str) -> list[tuple[int, int]]:
    """Alle Kopien (Item, Kopie) in der Reihenfolge ihrer Item-Nummern."""
    if numbering not in NUMBERINGS:
        raise ValueError(f"unbekannte Nummerierung {numbering}")
    copies = [(i, a) for i in range(problem.n_primary) for a in range(problem.bounds[i][1])]
    return sorted(copies, key=lambda c: (c[1], c[0])) if numbering == NUMBERING_COPY else copies


def _primary_names(problem: MProblem, keep, numbering: str) -> tuple[list[str], dict[tuple[int, int], int]]:
    names, number = [], {}
    for i, a in kopien_folge(problem, numbering):
        if keep(i, a):
            number[(i, a)] = len(names)
            names.append(f"{problem.items[i]}#{a + 1}")
    return names, number


def kopien_k0(problem: MProblem, numbering: str = NUMBERING_COPY) -> Kopien:
    """Ungebrochene Kopien. ValueError, wenn eine Option kein Item mit u = v >= 1 enthält."""
    for o, option in enumerate(problem.options):
        if not any(j < problem.n_primary and problem.bounds[j][0] == problem.bounds[j][1] >= 1 for j in option):
            raise ValueError(f"K0 setzt voraus, dass jede Option ein Item mit u = v >= 1 enthält (Option {o + 1} nicht)")
    bounds = problem.bounds
    primary, number = _primary_names(problem, lambda i, a: a < bounds[i][0], numbering)
    optional, optional_number = _primary_names(problem, lambda i, a: a >= bounds[i][0], numbering)
    names = primary + optional
    number.update({key: len(primary) + n for key, n in optional_number.items()})
    secondary_of = {}
    for j in range(problem.n_primary, problem.n_items):
        secondary_of[j] = len(names)
        names.append(problem.items[j])
    options, origin = [], []
    for o, option in enumerate(problem.options):
        prim = [j for j in option if j < problem.n_primary]
        choices = kopienwahlen(option, problem)
        used = None
        if len(choices) > 1:
            used = len(names)
            names.append(f"benutzt O{o + 1}")
        for choice in choices:
            items = [number[(j, a)] for j, a in zip(prim, choice)]
            items += [secondary_of[j] for j in option if j >= problem.n_primary]
            if used is not None:
                items.append(used)
            options.append(tuple(items))
            origin.append(o)
    groups = tuple(tuple(number[(i, a)] for a in range(bounds[i][0])) for i in range(problem.n_primary))
    return Kopien(X.Problem(tuple(names), len(primary), tuple(options)), tuple(origin), groups)


def kopien_geordnet(problem: MProblem, all_pairs: bool, rank_cut: bool, numbering: str = NUMBERING_COPY) -> Kopien:
    """Kopien mit Ordnungsbedingung: alle Kopien primär, die Kopien über u mit Leer-Option. `all_pairs`: Ordnung für
    alle Kopienpaare statt nur für Nachbarn; `rank_cut`: unmögliche Ränge nicht erzeugen."""
    names, number = _primary_names(problem, lambda i, a: True, numbering)
    n_primary = len(names)
    secondary_of = {}
    for j in range(problem.n_primary, problem.n_items):
        secondary_of[j] = len(names)
        names.append(problem.items[j])
    lists = [[o for o, option in enumerate(problem.options) if i in option] for i in range(problem.n_primary)]
    rank = [{o: r for r, o in enumerate(lst)} for lst in lists]
    options: list[list[int]] = []
    origin: list[int | None] = []
    on_copy: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for o, option in enumerate(problem.options):
        prim = [j for j in option if j < problem.n_primary]
        for choice in kopienwahlen(option, problem):
            if rank_cut and not all(rang_moeglich(rank[j][o], a, problem.bounds[j][0], len(lists[j]))
                                    for j, a in zip(prim, choice)):
                continue
            for j, a in zip(prim, choice):
                on_copy.setdefault((j, a), []).append((o, len(options)))
            options.append([number[(j, a)] for j, a in zip(prim, choice)]
                           + [secondary_of[j] for j in option if j >= problem.n_primary])
            origin.append(o)
    for i, (u, v) in enumerate(problem.bounds):
        empty = {}
        for a in range(u, v):
            empty[a] = len(options)
            options.append([number[(i, a)]])
            origin.append(None)
        for a, b in ordnungspaare(v, all_pairs):
            for t in lists[i]:
                members = ordnungs_item_optionen(t, on_copy.get((i, a), []), empty.get(a), on_copy.get((i, b), []))
                if members:
                    for x in members:
                        options[x].append(len(names))
                    names.append(f"Ordnung {problem.items[i]} {a + 1}<{b + 1} bei O{t + 1}")
    groups = tuple(tuple(number[(i, a)] for a in range(problem.bounds[i][1])) for i in range(problem.n_primary))
    return Kopien(X.Problem(tuple(names), n_primary, tuple(tuple(x) for x in options)), tuple(origin), groups)


def build(problem: MProblem, kind: str, numbering: str = NUMBERING_COPY) -> Kopien:
    if kind == "K0":
        return kopien_k0(problem, numbering)
    if kind == "K1":
        return kopien_geordnet(problem, all_pairs=False, rank_cut=False, numbering=numbering)
    if kind == "K2":
        return kopien_geordnet(problem, all_pairs=True, rank_cut=True, numbering=numbering)
    if kind == "K2s":
        return kopien_geordnet(problem, all_pairs=False, rank_cut=True, numbering=numbering)
    raise ValueError(f"unbekannte Kodierung {kind}")


def k0_gewicht(u: int, v: int, k: int) -> int:
    """Belegungen der Kopien eines Items mit k gewählten Optionen bei K0: die u Pflichtkopien müssen belegt sein, die
    k - u weiteren suchen sich aus den v - u freien ihre Plätze, die k Optionen verteilen sich beliebig: C(v-u, k-u) · k!."""
    return comb(v - u, k - u) * factorial(k)


def vielfachheit_aus_zaehlstaenden(problem: MProblem, counts) -> int:
    """So oft zählt K0 eine Lösung mit diesen Zählständen der primären Items."""
    total = 1
    for (u, v), k in zip(problem.bounds, counts):
        total *= k0_gewicht(u, v, k)
    return total


def vielfachheit_k0(problem: MProblem, selection) -> int:
    """So oft zählt K0 die Lösung `selection`: je Item C(v - u, k - u) · k! (k = gewählte Optionen mit dem Item)."""
    return vielfachheit_aus_zaehlstaenden(problem, item_counts(problem, selection))


def regel_erste_kopie(copies: Kopien) -> X.Rule:
    """Vorzugsregel (Gegenabstimmung „K3“ auf der K2-Kodierung): je ursprünglichem Item darf nur dessen erste noch offene
    Kopie gewählt werden; darunter die kürzeste Liste, Gleichstand kleinste Nummer. Nur für Kodierungen, in denen alle
    Kopien primär sind (K1, K2)."""
    groups = [sum(1 << i for i in group) for group in copies.copy_groups]

    def choose(masks: X.Masks, state: X.State, allowed: int) -> tuple[int, int]:
        firsts = 0
        for group in groups:
            still_open = group & allowed
            firsts |= still_open & -still_open
        return X.choose_smallest(masks, state, firsts or allowed)

    return choose


@dataclass(frozen=True)
class CopyResult:
    nodes: int           # gesetzte XC-Optionen, Leer-Optionen eingeschlossen
    empty_nodes: int     # davon Leer-Optionen
    solutions: int       # Lösungen der Kodierung (bei K0 mehrfach je Auswahl)
    aborted: bool
    found: tuple[tuple[int, ...], ...]  # auf die ursprünglichen Optionen zurückgeführt, Leer weggelassen

    @property
    def real_nodes(self) -> int:
        """Knoten ohne Leer-Optionen."""
        return self.nodes - self.empty_nodes


def projiziere(copies: Kopien, selection) -> tuple[int, ...]:
    """XC-Lösung auf die ursprünglichen Optionen: Leer-Optionen weglassen."""
    return tuple(sorted(copies.origin[x] for x in selection if copies.origin[x] is not None))


def solve_kopien(copies: Kopien, rule: str | X.Rule = "smallest", node_budget: int | None = None,
                 store_limit: int | None = 0) -> CopyResult:
    """Algorithmus X aus den Einheiten von `vfh_core`, zusätzlich mit Zählung der Leer-Knoten."""
    problem = copies.problem
    masks = X.build_masks(problem)
    choose = X.resolve_rule(rule)
    is_empty = [o is None for o in copies.origin]
    chosen: list[int] = []
    found: list[tuple[int, ...]] = []
    nodes = empty_nodes = solutions = 0
    aborted = False
    primary = masks.primary
    conflicts, covers, lists = masks.conflicts, masks.covers, masks.lists

    def visit(state: X.State) -> None:
        nonlocal nodes, empty_nodes, solutions, aborted
        still_open = primary & ~state.covered
        if not still_open:
            solutions += 1
            if store_limit is None or len(found) < store_limit:
                found.append(projiziere(copies, chosen))
            return
        item, length = choose(masks, state, still_open)
        if not length:
            return
        cand = lists[item] & state.active
        while cand:
            low = cand & -cand
            cand ^= low
            option = low.bit_length() - 1
            if node_budget is not None and nodes >= node_budget:
                aborted = True
                raise X.Stop
            nodes += 1
            empty_nodes += is_empty[option]
            chosen.append(option)
            # dasselbe wie X.apply_option, ohne den Funktionsaufruf (innerste Schleife)
            visit(X.State(state.active & ~conflicts[option], state.covered | covers[option]))
            chosen.pop()

    try:
        visit(X.root_state(masks))
    except X.Stop:
        pass
    return CopyResult(nodes, empty_nodes, solutions, aborted, tuple(found))
