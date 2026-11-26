"""Das Modell mit Vielfachheiten: Items, Optionen und je primärem Item ein Intervall [u..v] (nur Standardbibliothek).

In einer Lösung enthalten mindestens u und höchstens v der gewählten Optionen das primäre Item; jede Option wird höchstens
einmal gewählt; sekundäre Items kommen höchstens einmal vor. Bei u = v = 1 für alle primären Items ist das die exakte
Überdeckung. Knuth nennt diese Verallgemeinerung MCC. Items und Optionen sind ab 0 nummeriert, die ersten `n_primary` Items
sind primär."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class MProblem:
    """`bounds[i] = (u, v)` für jedes primäre Item i. Jede Option nennt mindestens ein primäres Item."""

    items: tuple[str, ...]
    n_primary: int
    bounds: tuple[tuple[int, int], ...]
    options: tuple[tuple[int, ...], ...]

    def __post_init__(self):
        if len(set(self.items)) != len(self.items):
            raise ValueError("Item-Namen müssen verschieden sein")
        if not 0 <= self.n_primary <= len(self.items):
            raise ValueError(f"n_primary = {self.n_primary} passt nicht zu {len(self.items)} Items")
        if len(self.bounds) != self.n_primary:
            raise ValueError("jedes primäre Item braucht genau ein Intervall")
        for i, (u, v) in enumerate(self.bounds):
            if u < 0 or u > v:
                raise ValueError(f"Item {self.items[i]}: Intervall [{u}..{v}] braucht 0 <= u <= v")
        for number, option in enumerate(self.options):
            if len(set(option)) != len(option):
                raise ValueError(f"Option {number} nennt ein Item doppelt")
            if any(not 0 <= i < len(self.items) for i in option):
                raise ValueError(f"Option {number} nennt ein unbekanntes Item")
            if not any(i < self.n_primary for i in option):
                raise ValueError(f"Option {number} enthält kein primäres Item")

    @property
    def n_items(self) -> int:
        return len(self.items)

    @property
    def n_options(self) -> int:
        return len(self.options)

    @property
    def entries(self) -> int:
        """Matrixeinträge: Summe der Optionslängen."""
        return sum(len(option) for option in self.options)


def item_counts(problem: MProblem, selection: Sequence[int]) -> list[int]:
    """Wie oft jedes Item in der Auswahl vorkommt."""
    count = [0] * problem.n_items
    for o in selection:
        for i in problem.options[o]:
            count[i] += 1
    return count


def pruefe_belegung(problem: MProblem, selection: Sequence[int]) -> bool:
    """Unabhängiger Prüfer (zählt Vorkommen, keine Bitmasken): jede Option einmal, jedes primäre Item in seinem
    Intervall, jedes sekundäre höchstens einmal."""
    if len(set(selection)) != len(selection) or any(not 0 <= o < problem.n_options for o in selection):
        return False
    count = item_counts(problem, selection)
    within = all(u <= count[i] <= v for i, (u, v) in enumerate(problem.bounds))
    return within and all(c <= 1 for c in count[problem.n_primary:])
