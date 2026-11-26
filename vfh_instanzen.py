"""Die drei Aufgabenfamilien, alle ausgedacht: das Handbeispiel, 0/1-Matrizen mit festen Randsummen und Dienstpläne;
dazu kleine Zufallsaufgaben für Orakel und Gegenprobe (`zufallsaufgabe`).

**Dienstplan:** P Personen, D Tage. Jede Person bekommt genau k Dienste, jeder Tag zwischen u und v Personen. Eine Person ist
an einem Tag mit Wahrscheinlichkeit `p_free` Prozent verfügbar; ein vorher gezogener gültiger Dienstplan ist immer
verfügbar, die Aufgabe ist also lösbar. Mit `rest=True` darf keine Person an zwei aufeinanderfolgenden Tagen arbeiten (je
Person und Tagespaar ein sekundäres Item). Items: erst die Personen, dann die Tage; Optionen (Person, Tag) in der Folge
Person, Tag. Zufall nur über SplitMix64 (`vfh_rng.py`), ganzzahlig."""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from functools import lru_cache

from vfh_modell import MProblem
from vfh_rng import SplitMix64

DAY_NAMES = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
PERSON_NAMES = tuple("ABCDEFGH")


@dataclass(frozen=True)
class RosterSpec:
    people: int
    days: int
    shifts: int       # Dienste je Person (k)
    day_low: int      # u je Tag
    day_high: int     # v je Tag
    p_free: int       # Verfügbarkeit in Prozent
    rest: bool = False  # keine zwei Tage in Folge


@dataclass(frozen=True)
class Roster:
    spec: RosterSpec
    seed: int
    free: tuple[tuple[int, ...], ...]  # je Person die verfügbaren Tage
    planted: tuple[tuple[int, ...], ...]  # der vorher gezogene gültige Dienstplan
    problem: MProblem


def handbeispiel() -> MProblem:
    """Drei Personen A, B, C mit genau 2 Diensten; Mo genau 2, Di 2 bis 3, Mi 1 bis 2 Personen. Sieben Optionen."""
    items = ("A", "B", "C", "Mo", "Di", "Mi")
    bounds = ((2, 2), (2, 2), (2, 2), (2, 2), (2, 3), (1, 2))
    free = (("Mo", "Di"), ("Di", "Mi"), ("Mo", "Di", "Mi"))
    options = tuple((p, items.index(day)) for p, days in enumerate(free) for day in days)
    return MProblem(items, 6, bounds, options)


def matrix_problem(n: int, k: int) -> MProblem:
    """0/1-Matrizen n×n mit Zeilen- und Spaltensumme k: Items sind die Zeilen und Spalten, je Zelle eine Option."""
    items = tuple(f"Z{r + 1}" for r in range(n)) + tuple(f"S{c + 1}" for c in range(n))
    options = tuple((r, n + c) for r in range(n) for c in range(n))
    return MProblem(items, 2 * n, ((k, k),) * (2 * n), options)


def zufallsaufgabe(seed: int, k0_family: bool = False) -> MProblem:
    """Kleine Zufallsaufgabe mit Intervallen für Orakel und Gegenprobe: 2 bis 4 primäre Items mit u in 0..2 und v in
    u..u+2 (das erste mit u >= 1), höchstens ein sekundäres Item, 3 bis 11 Optionen. `k0_family`: jede Option enthält
    das erste Item, das u = v >= 1 bekommt (Voraussetzung von K0), höchstens 9 Optionen."""
    rng = SplitMix64(seed)
    n_primary = 2 + rng.below(3)
    n_secondary = rng.below(2)
    bounds = []
    for i in range(n_primary):
        u = rng.below(3)
        v = u + rng.below(3)
        if i == 0:
            u = max(u, 1)
            v = max(v, u)
        bounds.append((u, v))
    options = []
    for _ in range(3 + rng.below(9)):
        items = {rng.below(n_primary)}
        while rng.below(3) == 0:
            items.add(rng.below(n_primary))
        if n_secondary and rng.below(4) == 0:
            items.add(n_primary)
        options.append(tuple(sorted(items)))
    if k0_family:
        options = [tuple(sorted(set(option) | {0})) for option in options][:9]
        k = min(3, max(1, bounds[0][1]))
        bounds[0] = (k, k)
    names = tuple(f"I{i + 1}" for i in range(n_primary + n_secondary))
    return MProblem(names, n_primary, tuple(bounds), tuple(options))


def muster(days: int, shifts: int, rest: bool) -> tuple[tuple[int, ...], ...]:
    """Alle Dienstfolgen einer Person: `shifts` Tage aus `days`, mit `rest` ohne zwei Tage in Folge."""
    return tuple(m for m in itertools.combinations(range(days), shifts)
                 if not (rest and any(b - a == 1 for a, b in zip(m, m[1:]))))


@lru_cache(maxsize=256)
def plan_moeglich(spec: RosterSpec) -> bool:
    """Gibt es überhaupt einen Dienstplan ohne Rücksicht auf die Verfügbarkeit? Exakt: Person für Person die erreichbaren
    Besetzungsvektoren sammeln (Tage über v fallen weg)."""
    patterns = muster(spec.days, spec.shifts, spec.rest)
    if not patterns or spec.day_low > spec.day_high:
        return False
    if not spec.days * spec.day_low <= spec.people * spec.shifts <= spec.days * spec.day_high:
        return False
    states = {(0,) * spec.days}
    for _ in range(spec.people):
        following = set()
        for state in states:
            for pattern in patterns:
                counts = list(state)
                for d in pattern:
                    counts[d] += 1
                if max(counts) <= spec.day_high:
                    following.add(tuple(counts))
        states = following
    return any(min(state) >= spec.day_low for state in states)


def ziehe_plan(spec: RosterSpec, rng: SplitMix64, patterns, tries: int = 200_000):
    """Zieht je Person eine Dienstfolge, bis jeder Tag in seinem Intervall liegt."""
    for _ in range(tries):
        plan = [patterns[rng.below(len(patterns))] for _ in range(spec.people)]
        counts = [sum(d in m for m in plan) for d in range(spec.days)]
        if all(spec.day_low <= c <= spec.day_high for c in counts):
            return tuple(plan)
    raise RuntimeError("kein gültiger Dienstplan gezogen")


def verfuegbarkeit(spec: RosterSpec, rng: SplitMix64, plan) -> tuple[tuple[int, ...], ...]:
    """Je Person und Tag ein Zug; die Tage des gezogenen Dienstplans sind immer verfügbar."""
    return tuple(tuple(sorted({d for d in range(spec.days) if rng.below(100) < spec.p_free} | set(plan[p])))
                 for p in range(spec.people))


def roster_problem(spec: RosterSpec, free) -> MProblem:
    """Aus der Verfügbarkeit die Aufgabe mit Intervallen; mit Ruheregel je Person und Tagespaar ein sekundäres Item."""
    items = list(PERSON_NAMES[:spec.people]) + list(DAY_NAMES[:spec.days])
    n_primary = len(items)
    pair = {}
    if spec.rest:
        for p in range(spec.people):
            for d in range(spec.days - 1):
                pair[(p, d)] = len(items)
                items.append(f"{PERSON_NAMES[p]} {DAY_NAMES[d]}/{DAY_NAMES[d + 1]}")
    options = []
    for p in range(spec.people):
        for d in free[p]:
            option = [p, spec.people + d]
            option += [pair[key] for key in ((p, d), (p, d - 1)) if key in pair]
            options.append(tuple(option))
    bounds = ((spec.shifts, spec.shifts),) * spec.people + ((spec.day_low, spec.day_high),) * spec.days
    return MProblem(tuple(items), n_primary, bounds, tuple(options))


def make_roster(spec: RosterSpec, seed: int) -> Roster:
    """ValueError, wenn es zu den Einstellungen überhaupt keinen Dienstplan gibt."""
    if spec.people > len(PERSON_NAMES) or spec.days > len(DAY_NAMES):
        raise ValueError("zu viele Personen oder Tage")
    if not plan_moeglich(spec):
        raise ValueError("zu diesen Einstellungen gibt es keinen Dienstplan")
    rng = SplitMix64(seed)
    plan = ziehe_plan(spec, rng, muster(spec.days, spec.shifts, spec.rest))
    free = verfuegbarkeit(spec, rng, plan)
    return Roster(spec, seed, free, plan, roster_problem(spec, free))
