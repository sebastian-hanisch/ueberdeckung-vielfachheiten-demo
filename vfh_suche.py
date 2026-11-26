"""Suche mit Vielfachheiten, eine eigene Fassung nach Art von Knuths Algorithmus M (Bitmasken, nur Standardbibliothek).

Knuths Programm ist nicht nachgebaut und nicht damit verglichen. Regeln dieser Fassung:

* Je Zustand wird ein offenes primäres Item gewählt. Verzweigt wird nur über die **erste** weitere Option, die es bekommt
  (in Nummernfolge); die übersprungenen scheiden für diese und die folgenden Zweige aus.
* Ist die Untergrenze des Items schon erfüllt, kommt der Zweig **„keine weitere“** (Abschluss) hinzu. Er setzt keine Option.
* Erreicht ein Item seine Obergrenze, werden alle Optionen mit ihm gestrichen.
* Braucht ein offenes Item mehr Optionen, als seine Liste noch hat, ist der Zustand eine Sackgasse.

Zähleinheiten: **Knoten** = gesetzte Optionen. **Abschlüsse** = Zweige „keine weitere“. **Zweige** = Knoten + Abschlüsse
(jeder Zustand außer der Wurzel). Optionen werden in Nummernfolge probiert, der Abschluss kommt zuletzt.

Jede Regel ist eine eigene Funktion (DEMO-PLAYBOOK §1b); `solve` und `trace` setzen sie nur zusammen."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, NamedTuple

from vfh_modell import MProblem

OPEN = "open"          # Zustand, der verzweigt
DEAD = "dead"          # Sackgasse
SOLUTION = "solution"  # kein primäres Item mehr offen


# ---------------------------------------------------------------------------------------------------------- Wahlregeln

class ItemStatus(NamedTuple):
    item: int
    length: int  # noch wählbare Optionen mit dem Item
    need: int    # u minus schon gewählte; negativ, wenn mehr als u gewählt sind
    slack: int   # Spielraum v - u


def verzweigungsgrad(length: int, need: int) -> int:
    """(length + 1) minus need, nach unten bei 0 abgeschnitten. Für 0 <= need <= length ist das die Zahl der Zweige
    dieses Items; ist mehr als u gewählt (need < 0), ist die Zahl der Zweige length + 1 und der Grad größer."""
    return max(0, length + 1 - need)


def besser_grad(a: ItemStatus, b: ItemStatus) -> bool:
    """„Grad“: kleinster Verzweigungsgrad; Gleichstand: kleinerer Spielraum, dann längere Liste, dann kleinste Nummer."""
    return ((verzweigungsgrad(a.length, a.need), a.slack, -a.length, a.item)
            < (verzweigungsgrad(b.length, b.need), b.slack, -b.length, b.item))


def besser_grad_kurz(a: ItemStatus, b: ItemStatus) -> bool:
    """Wie „Grad“, aber beim Gleichstand die kürzere Liste."""
    return ((verzweigungsgrad(a.length, a.need), a.slack, a.length, a.item)
            < (verzweigungsgrad(b.length, b.need), b.slack, b.length, b.item))


def besser_laenge(a: ItemStatus, b: ItemStatus) -> bool:
    """Kürzeste Liste ohne Blick auf den Bedarf (die Standardregel von Algorithmus X)."""
    return (a.length, a.item) < (b.length, b.item)


def _anteil(s: ItemStatus) -> tuple[int, int]:
    """Anteil Restbedarf / Listenlänge als Zähler und Nenner; leere Liste zählt als 0."""
    return (max(0, s.need), s.length) if s.length else (0, 1)


def besser_bruch(a: ItemStatus, b: ItemStatus) -> bool:
    """„Bruch“: größter Anteil Restbedarf / Listenlänge (ganzzahliger Kreuzvergleich); Gleichstand: kürzere Liste,
    dann kleinste Nummer."""
    za, na = _anteil(a)
    zb, nb = _anteil(b)
    if za * nb != zb * na:
        return za * nb > zb * na
    return (a.length, a.item) < (b.length, b.item)


Rule = Callable[[ItemStatus, ItemStatus], bool]
RULES: dict[str, Rule] = {"grad": besser_grad, "grad_kurz": besser_grad_kurz, "laenge": besser_laenge,
                          "bruch": besser_bruch}


# --------------------------------------------------------------------------------------------------- Masken und Zustand

class Masks(NamedTuple):
    lists: tuple[int, ...]    # je Item die Optionen, die es enthalten (Bit o)
    lower: tuple[int, ...]    # u je primärem Item
    upper: tuple[int, ...]    # v je primärem Item


def build_masks(problem: MProblem) -> Masks:
    lists = [0] * problem.n_items
    for o, option in enumerate(problem.options):
        for i in option:
            lists[i] |= 1 << o
    return Masks(tuple(lists), tuple(u for u, _ in problem.bounds), tuple(v for _, v in problem.bounds))


def root_state(problem: MProblem, masks: Masks) -> tuple[int, int]:
    """(wählbare Optionen, offene primäre Items). Ein Item mit v = 0 ist von Anfang an zu, seine Optionen fallen weg."""
    active = (1 << problem.n_options) - 1
    still_open = 0
    for i in range(problem.n_primary):
        if masks.upper[i] == 0:
            active &= ~masks.lists[i]
        else:
            still_open |= 1 << i
    return active, still_open


def bits(mask: int) -> tuple[int, ...]:
    out = []
    while mask:
        low = mask & -mask
        out.append(low.bit_length() - 1)
        mask ^= low
    return tuple(out)


def item_status(masks: Masks, active: int, counts: list[int], item: int) -> ItemStatus:
    u = masks.lower[item]
    return ItemStatus(item, (masks.lists[item] & active).bit_count(), u - counts[item], masks.upper[item] - u)


def waehle_item(masks: Masks, active: int, still_open: int, counts: list[int], besser: Rule) -> ItemStatus | None:
    """Das nach der Regel beste offene Item; None, wenn ein offenes Item mehr braucht, als seine Liste hergibt
    (Sackgasse). `still_open` darf nicht 0 sein."""
    if not still_open:
        raise ValueError("kein primäres Item offen: der Zustand ist schon eine Lösung")
    best = None
    lists, lower, upper = masks
    while still_open:
        low = still_open & -still_open
        still_open ^= low
        i = low.bit_length() - 1
        length = (lists[i] & active).bit_count()
        need = lower[i] - counts[i]
        if length < need:
            return None
        status = ItemStatus(i, length, need, upper[i] - lower[i])
        if best is None or besser(status, best):
            best = status
    return best


def erste_optionen(candidates: tuple[int, ...], need: int) -> tuple[int, ...]:
    """Die möglichen **ersten** weiteren Optionen eines Items mit `need` Restbedarf: es müssen danach noch need - 1
    spätere übrig sein. Bei erfüllter Untergrenze kommt jede Option in Frage."""
    keep = len(candidates) - max(need, 1) + 1
    return candidates[:keep] if keep > 0 else ()


def nimm_option(problem: MProblem, masks: Masks, active: int, still_open: int, counts: list[int],
                option: int) -> tuple[int, int]:
    """Setzt die Option: Zählstände ihrer primären Items erhöhen (ändert `counts`), bei erreichter Obergrenze das Item
    schließen und seine Optionen streichen; sekundäre Items streichen alle ihre Optionen. Gibt (wählbar, offen) zurück."""
    active &= ~(1 << option)
    for j in problem.options[option]:
        if j < problem.n_primary:
            counts[j] += 1
            if counts[j] == masks.upper[j]:
                still_open &= ~(1 << j)
                active &= ~masks.lists[j]
        else:
            active &= ~masks.lists[j]
    return active, still_open


def zurueck(problem: MProblem, counts: list[int], option: int) -> None:
    """Nimmt die Zählstände einer Option zurück. Die Masken braucht man nicht zurückzurechnen: die alten Werte
    bleiben in der aufrufenden Ebene erhalten."""
    for j in problem.options[option]:
        if j < problem.n_primary:
            counts[j] -= 1


def abschluss(masks: Masks, active: int, still_open: int, counts: list[int], item: int) -> tuple[int, int]:
    """„Keine weitere Option für dieses Item“: nur bei erfüllter Untergrenze; setzt keine Option, streicht die
    übrigen Optionen mit dem Item und schließt es."""
    if counts[item] < masks.lower[item]:
        raise ValueError("Abschluss nur bei erfüllter Untergrenze")
    return active & ~masks.lists[item], still_open & ~(1 << item)


# ----------------------------------------------------------------------------------------------------------------- Suche

@dataclass(frozen=True)
class MResult:
    """`nodes` = gesetzte Optionen, `closings` = Abschlüsse, `branches` = beide zusammen. Nach einem Abbruch am Budget
    (`aborted`) sind alle Zahlen Untergrenzen."""

    nodes: int
    closings: int
    solutions: int
    dead_ends: int
    aborted: bool
    found: tuple[tuple[int, ...], ...]

    @property
    def branches(self) -> int:
        return self.nodes + self.closings


class _Stop(Exception):
    pass


def solve(problem: MProblem, rule: str = "grad", branch_budget: int | None = None, store_limit: int | None = 0,
          on_solution: Callable[[list[int]], None] | None = None) -> MResult:
    """Alle Lösungen (nur Zusammensetzen der Einheiten). `branch_budget`: höchstens so viele Zweige;
    `store_limit`: so viele Lösungen aufheben (None: alle); `on_solution` bekommt je Lösung die Zählstände der
    primären Items (die Liste wird weiterverwendet: nicht aufheben)."""
    masks = build_masks(problem)
    besser = RULES[rule]
    counts = [0] * problem.n_primary
    chosen: list[int] = []
    found: list[tuple[int, ...]] = []
    nodes = closings = solutions = dead_ends = 0
    aborted = False

    def spend() -> None:
        nonlocal aborted
        if branch_budget is not None and nodes + closings >= branch_budget:
            aborted = True
            raise _Stop

    def visit(active: int, still_open: int) -> None:
        nonlocal nodes, closings, solutions, dead_ends
        if not still_open:
            solutions += 1
            if store_limit is None or len(found) < store_limit:
                found.append(tuple(sorted(chosen)))
            if on_solution is not None:
                on_solution(counts)
            return
        status = waehle_item(masks, active, still_open, counts, besser)
        if status is None:
            dead_ends += 1
            return
        item = status.item
        rest = active
        for option in erste_optionen(bits(masks.lists[item] & active), status.need):
            spend()
            nodes += 1
            rest &= ~(1 << option)
            chosen.append(option)
            visit(*nimm_option(problem, masks, rest, still_open, counts, option))
            zurueck(problem, counts, option)
            chosen.pop()
        if status.need <= 0:
            spend()
            closings += 1
            visit(*abschluss(masks, active, still_open, counts, item))

    try:
        visit(*root_state(problem, masks))
    except _Stop:
        pass
    return MResult(nodes, closings, solutions, dead_ends, aborted, tuple(found))


# ------------------------------------------------------------------------------------------------ Aufzeichnung (Schritt-Ansicht)

@dataclass(frozen=True)
class Frame:
    """Ein Zustand in Besuchsreihenfolge (Nummer ab 1, die Wurzel ist 1). `via` ist die Option, die hierher führt,
    `closed` das Item, dessen Abschluss hierher führt (nur eines von beiden)."""

    number: int
    parent: int | None
    via: int | None
    closed: int | None
    chosen: tuple[int, ...]
    active: int
    still_open: int
    counts: tuple[int, ...]
    kind: str                           # OPEN, DEAD oder SOLUTION
    item: int | None                    # gewähltes Item (nur OPEN)
    statuses: tuple[ItemStatus, ...]    # alle offenen Items mit Liste, Bedarf, Spielraum
    options: tuple[int, ...]            # probierte erste Optionen
    can_close: bool                     # kommt der Abschluss hinzu?

    @property
    def depth(self) -> int:
        return len(self.chosen)


@dataclass(frozen=True)
class Trace:
    frames: tuple[Frame, ...]
    truncated: bool


def trace(problem: MProblem, rule: str = "grad", max_frames: int = 500) -> Trace:
    """Dieselbe Suche wie `solve`, zeichnet aber jeden Zustand auf (nur für kleine Aufgaben)."""
    masks = build_masks(problem)
    besser = RULES[rule]
    frames: list[Frame] = []

    def visit(active, still_open, counts, chosen, parent, via, closed):
        if len(frames) >= max_frames:
            raise _Stop
        number = len(frames) + 1
        statuses = tuple(item_status(masks, active, list(counts), i) for i in bits(still_open))
        base = (number, parent, via, closed, chosen, active, still_open, counts)
        if not still_open:
            frames.append(Frame(*base, SOLUTION, None, statuses, (), False))
            return
        status = waehle_item(masks, active, still_open, list(counts), besser)
        if status is None:
            frames.append(Frame(*base, DEAD, None, statuses, (), False))
            return
        options = erste_optionen(bits(masks.lists[status.item] & active), status.need)
        can_close = status.need <= 0
        frames.append(Frame(*base, OPEN, status.item, statuses, options, can_close))
        rest = active
        for option in options:
            rest &= ~(1 << option)
            new_counts = list(counts)
            child = nimm_option(problem, masks, rest, still_open, new_counts, option)
            visit(*child, tuple(new_counts), chosen + (option,), number, option, None)
        if can_close:
            child = abschluss(masks, active, still_open, list(counts), status.item)
            visit(*child, counts, chosen, number, None, status.item)

    truncated = False
    try:
        visit(*root_state(problem, masks), tuple([0] * problem.n_primary), (), None, None, None)
    except _Stop:
        truncated = True
    return Trace(tuple(frames), truncated)
