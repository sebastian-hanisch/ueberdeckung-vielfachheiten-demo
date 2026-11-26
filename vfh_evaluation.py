"""Kennzahlen aus den Reihen und Verdikte als reine Funktionen (Art, Text). Die App ruft `getattr(st, Art)(Text)`.

Jede Zahl im Verdikt kommt aus den Argumenten. Zwei Zähleinheiten vergleichen Algorithmus M mit den Kopien:
**Zweige** (M: Knoten + Abschlüsse; Kopien: Knoten einschließlich Leer-Optionen) und **Knoten ohne Leer-Optionen**
(M: Knoten; Kopien: Knoten ohne Leer-Optionen). Bei genauem Bedarf gibt es weder Abschlüsse noch Leer-Optionen; dann sind
beide Einheiten dieselbe Zahl."""

from __future__ import annotations

from statistics import median

import vfh_constants as C

OPPONENT_NAMES = {"k0": "K0 (ungebrochen)", "k1": "K1 (gebrochen)", "k2": "K2 (stärker gebrochen)",
                  "k2_item": "K2, nach Item nummeriert", "k2_first": "K2 mit Vorzugsregel", "k2_slim": "K2 schlank"}


def fmt_int(n: int) -> str:
    """Ganzzahl mit Leerzeichen als Tausendertrenner."""
    return f"{n:,}".replace(",", " ")


def fmt_dec(x: float, places: int = 2) -> str:
    return f"{x:.{places}f}".replace(".", ",")


def fmt_ratio(x: float) -> str:
    """Verhältnis: zwei Nachkommastellen unter 10, eine unter 100, sonst ganzzahlig."""
    return fmt_dec(x, 2 if x < 9.995 else 1 if x < 99.95 else 0)


def times(a: int, b: int) -> str:
    """„a gegen b: x-mal so viele“ als Zahl."""
    return fmt_ratio(a / b)


def plural(n: int, one: str, many: str) -> str:
    return f"{fmt_int(n)} {one if n == 1 else many}"


def _compare(a: int, b: int) -> int:
    return (a > b) - (a < b)


# -------------------------------------------------------------------------------------------- Kennzahlen aus Reihenzeilen

def m_nodes(row: dict, rule: str = "grad") -> int:
    return row["m"][rule]["nodes"]


def m_branches(row: dict, rule: str = "grad") -> int:
    return row["m"][rule]["nodes"] + row["m"][rule]["closings"]


def copy_real(row: dict, kind: str) -> int:
    return row[kind]["nodes"] - row[kind]["empty"]


def branch_ratios(rows: list[dict], kind: str = "k2") -> list[float]:
    """Je Instanz: Knoten der Kopien (mit Leer) je Zweig von M. Nur Zeilen ohne Abbruch."""
    return [r[kind]["nodes"] / m_branches(r) for r in rows if not r[kind]["aborted"]]


def real_ratios(rows: list[dict], kind: str = "k2") -> list[float]:
    """Je Instanz: Knoten der Kopien ohne Leer je Knoten von M. Nur Zeilen ohne Abbruch."""
    return [copy_real(r, kind) / m_nodes(r) for r in rows if not r[kind]["aborted"]]


K2_VARIANTS = ("k2", "k2_item", "k2_slim", "k2_first")


def best_ratios(rows: list[dict], unit: str = "zweige") -> list[float]:
    """Härtester Gegner: je Instanz die beste der vier K2-Fassungen (nachträglich ausgesucht, also begünstigt), geteilt
    durch M, in Zweigen ("zweige") oder in Knoten ohne Leer-Optionen ("ohne_leer")."""
    if unit == "zweige":
        return [min(r[k]["nodes"] for k in K2_VARIANTS) / m_branches(r) for r in rows]
    return [min(copy_real(r, k) for k in K2_VARIANTS) / m_nodes(r) for r in rows]


def entry_ratios(rows: list[dict], kind: str = "k2") -> list[float]:
    return [r[kind]["entries"] / r["entries"] for r in rows]


def rule_ratios(rows: list[dict], rule: str) -> tuple[list[float], list[float]]:
    """Wahlregel gegen „Grad“ je Instanz: (in Knoten, in Zweigen)."""
    return ([m_nodes(r, rule) / m_nodes(r) for r in rows], [m_branches(r, rule) / m_branches(r) for r in rows])


def count_fewer(rows: list[dict], kind: str = "k2") -> dict:
    """Wie oft die Kopien weniger, gleich viele oder mehr brauchen als M, je Einheit."""
    out = {}
    for unit, a, b in (("zweige", lambda r: r[kind]["nodes"], m_branches), ("ohne_leer", lambda r: copy_real(r, kind), m_nodes)):
        signs = [_compare(a(r), b(r)) for r in rows if not r[kind]["aborted"]]
        out[unit] = {"weniger": signs.count(-1), "gleich": signs.count(0), "mehr": signs.count(1)}
    return out


def has_intervals(rows: list[dict]) -> bool:
    """Gibt es Abschlüsse oder Leer-Optionen? Sonst sind beide Einheiten dieselbe Zahl."""
    return any(r["m"]["grad"]["closings"] or r["k2"]["empty"] for r in rows)


# ------------------------------------------------------------------------------------------------- Experiment 1: von Hand

def verdict_hand(nodes: int, closings: int, found: list[tuple[int, ...]], expected: set, checked: int) -> tuple[str, str]:
    head = f"**{plural(nodes, 'gesetzte Option', 'gesetzte Optionen')} und {plural(closings, 'Abschluss', 'Abschlüsse')}"
    if len(found) != len(set(found)):
        return "error", head + ":** eine Lösung kommt doppelt vor."
    if set(found) != expected:
        return "error", head + f":** die Lösungen weichen vom Prüfen aller {fmt_int(checked)} Teilmengen ab."
    count = len(found)
    if count == 0:
        return "info", head + f":** keine Lösung, wie das Prüfen aller {fmt_int(checked)} Teilmengen."
    which = {1: "die Lösung", 2: "beide Lösungen"}.get(count, f"alle {fmt_int(count)} Lösungen")
    return "success", (head + f"; {which} genau einmal.** Dieselben findet das Prüfen aller {fmt_int(checked)} "
                       "Teilmengen der Optionen.")


# ------------------------------------------------------------------------------- Experiment 2: mit welchem Gegner?

def _k2_sentence(k2, nodes: int, closings: int) -> tuple[int, str]:
    """(Vorzeichen K2 gegen M in Zweigen, Satz). Mit Abschlüssen oder Leer-Optionen beide Einheiten."""
    branches = nodes + closings
    sign = _compare(k2.nodes, branches)
    if not closings and not k2.empty_nodes:
        if sign == 0:
            return sign, f"gegen die stärker gebrochenen Kopien (K2) sind es gleich viele Knoten ({fmt_int(nodes)}): kein Vorsprung"
        return sign, (f"gegen die stärker gebrochenen Kopien (K2) sind es {fmt_int(k2.nodes)} gegen {fmt_int(nodes)} Knoten "
                      f"({times(k2.nodes, nodes)}-mal so viele wie M)")
    if sign == 0 and k2.real_nodes == nodes:
        return sign, (f"gegen die stärker gebrochenen Kopien (K2) sind es gleich viele Zweige ({fmt_int(branches)}) und gleich "
                      f"viele Knoten ohne Leer-Optionen ({fmt_int(nodes)}): kein Vorsprung")
    return sign, (f"gegen die stärker gebrochenen Kopien (K2) sind es {fmt_int(k2.nodes)} gegen {fmt_int(branches)} Zweige "
                  f"({times(k2.nodes, branches)}-mal so viele) und {fmt_int(k2.real_nodes)} gegen {fmt_int(nodes)} Knoten ohne "
                  f"Leer-Optionen ({times(k2.real_nodes, nodes)}-mal)")


def verdict_copies(label: str, m, opponent: str, k0, k2) -> tuple[str, str]:
    """`m`: MRun, `k0`: CopyRun oder None (nicht gerechnet), `k2`: CopyRun."""
    if m.aborted:
        return "warning", f"**{label}:** Algorithmus M hat das Budget erreicht; ein Vergleich ist nicht möglich."
    if k2.aborted:
        return "warning", (f"**{label}:** K2 hat das Budget erreicht (mindestens {fmt_int(k2.nodes)} Knoten gegen "
                           f"{fmt_int(m.branches)} Zweige von M); ein vollständiger Vergleich fehlt.")
    if k2.solutions != m.solutions or (k0 is not None and not k0.aborted and k0.solutions != m.k0_count):
        return "error", f"**{label}:** die Lösungszahlen der Fassungen passen nicht zusammen."
    sign, k2_text = _k2_sentence(k2, m.nodes, m.closings)
    if opponent == "K0":
        if k0 is None or k0.aborted:
            reason = (f"hat das Budget nach {fmt_int(k0.nodes)} Knoten erreicht" if k0 is not None
                      else "wird hier nicht gerechnet")
            return "warning", (f"**{label}:** K0 {reason}. Es müsste {fmt_int(m.k0_count)} Lösungen zählen, jede mindestens "
                               f"einen Knoten, für {fmt_int(m.solutions)} verschiedene. Dagegen: {k2_text}.")
        per = fmt_int(k0.solutions // m.solutions) if m.solutions and k0.solutions % m.solutions == 0 else (
            fmt_dec(k0.solutions / m.solutions, 1) if m.solutions else "0")
        against = f"{fmt_int(m.nodes)} Knoten von M" + (" ohne Abschlüsse" if m.closings else "")
        how_often = f"jede Lösung {'im Mittel ' if m.closings else ''}{per}-mal"
        return "warning", (f"**{label}:** gegen ungebrochene Kopien (K0) sind es {fmt_int(k0.nodes)} Knoten gegen {against} "
                           f"({times(k0.nodes, m.nodes)}-mal so viele; K0 zählt {how_often}), aber {k2_text}. "
                           "Der große Faktor stammt vom ungebrochenen Gegner.")
    k0_part = (f" Ungebrochen (K0) wären es {times(k0.nodes, m.nodes)}-mal so viele Knoten wie M."
               if k0 is not None and not k0.aborted else
               f" Ungebrochen (K0, hier nicht gerechnet) müssten die Kopien {fmt_int(m.k0_count)} Lösungen zählen.")
    if sign < 0:
        return "warning", f"**{label}:** {k2_text[0].upper() + k2_text[1:]}: K2 braucht hier **weniger** als M." + k0_part
    if sign == 0:
        return "info", f"**{label}:** {k2_text}." + k0_part
    return "success", f"**{label}:** {k2_text}." + k0_part


# ------------------------------------------------------------------------------------- Experiment 3: Intervalle live

def verdict_instance(single, m_budget: int, copy_budget: int) -> tuple[str, str]:
    m, k2 = single.m, single.k2
    if m.aborted:
        return "warning", (f"**Kein Vergleich:** Algorithmus M hat das Budget von {fmt_int(m_budget)} Zweigen erreicht "
                           "(sehr viele Lösungen). Weniger Personen, Tage oder Verfügbarkeit wählen.")
    if k2.aborted:
        return "warning", (f"**K2 hat das Budget von {fmt_int(copy_budget)} Knoten erreicht**, M braucht {fmt_int(m.branches)} "
                           f"Zweige: K2 braucht hier mindestens das {times(k2.nodes, m.branches)}-Fache.")
    if k2.solutions != m.solutions:
        return "error", "K2 und Algorithmus M zählen verschieden viele Lösungen."
    if m.solutions == 0:
        return "info", "Diese Instanz hat keine Lösung; es gibt nichts zu vergleichen."
    sign, text = _k2_sentence(k2, m.nodes, m.closings)
    solutions = plural(m.solutions, "Lösung", "Lösungen")
    text = f"**Diese Instanz ({solutions}):** {text}."
    if not m.closings and not k2.empty_nodes:
        text += " Ohne Intervalle gibt es weder Abschlüsse noch Leer-Optionen; Zweige und Knoten sind dieselbe Zahl."
    if sign < 0 or k2.real_nodes < m.nodes:
        return "warning", text + " In mindestens einer Zählweise braucht K2 hier weniger als M."
    return ("info" if sign == 0 else "success"), text


# ---------------------------------------------------------------------------------- Experiment 3: Reihe über Zufalls-Seeds

def verdict_series(label: str, rows: list[dict]) -> tuple[str, str]:
    n = len(rows)
    usable = [r for r in rows if not r["k2"]["aborted"]]
    if len(usable) < n:
        return "warning", f"**{label}:** {n - len(usable)} von {n} K2-Läufen am Budget abgebrochen; keine Mediane."
    z, e = branch_ratios(rows), real_ratios(rows)
    fewer = count_fewer(rows)
    if has_intervals(rows):
        text = (f"**{label}:** K2 braucht im Median {fmt_ratio(median(z))}-mal so viele Zweige wie M "
                f"({fmt_ratio(min(z))} bis {fmt_ratio(max(z))}) und {fmt_ratio(median(e))}-mal so viele Knoten ohne "
                f"Leer-Optionen ({fmt_ratio(min(e))} bis {fmt_ratio(max(e))}).")
    else:
        text = (f"**{label}:** K2 braucht im Median {fmt_ratio(median(z))}-mal so viele Knoten wie M "
                f"({fmt_ratio(min(z))} bis {fmt_ratio(max(z))}; ohne Intervalle sind Zweige und Knoten dieselbe Zahl).")
    losses = fewer["zweige"]["weniger"] + fewer["ohne_leer"]["weniger"]
    if losses:
        return "warning", text + (f" **K2 braucht in {fewer['zweige']['weniger']} von {n} Instanzen weniger Zweige und in "
                                  f"{fewer['ohne_leer']['weniger']} von {n} weniger Knoten ohne Leer.**")
    ties = max(fewer["zweige"]["gleich"], fewer["ohne_leer"]["gleich"])
    if ties:
        return "info", text + f" K2 braucht in keiner der {n} Instanzen weniger, in bis zu {ties} gleich viele."
    return "success", text + f" In {n} von {n} Instanzen braucht K2 in beiden Zählweisen mehr als M."


# ----------------------------------------------------------------------------------------- Experiment 4: welche Wahlregel?

def _word(ratio: str, unit: str) -> str:
    """Satzteil „x-mal so viele <Einheit>“, bei 1,00 „gleich viele“."""
    return f"gleich viele {unit} (1,00)" if ratio == "1,00" else f"{ratio}-mal so viele {unit}"


def verdict_rule(label: str, rule: str, rows: list[dict], unit: str) -> tuple[str, str]:
    """`unit`: "knoten" oder "zweige" (bestimmt, welche Zahl zuerst steht und wie das Verdikt eingefärbt wird)."""
    knots, branches = rule_ratios(rows, rule)
    k, z = median(knots), median(branches)
    sk, sz = fmt_dec(k), fmt_dec(z)
    n = len(rows)
    basis = f"im Median über {n} Instanzen" if n > 1 else "auf dieser einen Instanz"
    name = "Regel „" + C.RULE_SHORT[rule] + "“"
    values = {"knoten": (knots, k, sk, "Knoten"), "zweige": (branches, z, sz, "Zweige")}
    chosen, _, _, unit_word = values[unit]
    better = sum(x < 1 for x in chosen)
    worse = sum(x > 1 for x in chosen)
    count = (f" ({unit_word}: besser in {better}, schlechter in {worse}, gleich in {n - better - worse} von {n})"
             if n > 1 else "")
    if all(x == 1 for x in knots) and all(x == 1 for x in branches):
        return "info", f"**{label}:** {name} braucht in Knoten und Zweigen genau so viele wie die Grad-Regel{count}."
    if sk == "1,00" and sz == "1,00":
        return "info", f"**{label}:** {name} liegt {basis} bei 1,00 gegen die Grad-Regel, in Knoten wie in Zweigen{count}."
    if k < 1 and sk != "1,00" and z > 1 and sz != "1,00":
        return "warning", (f"**Einheitenfalle, {label}:** {name} setzt {basis} weniger Optionen als die Grad-Regel ({sk}), "
                           f"braucht aber {sz}-mal so viele Zweige{count}.")
    first, second = ("Knoten", sk), ("Zweige", sz)
    if unit == "zweige":
        first, second = second, first
    text = (f"**{label}:** {name} braucht {basis} gegen die Grad-Regel {_word(first[1], first[0])} und "
            f"{_word(second[1], second[0])}{count}.")
    value = z if unit == "zweige" else k
    shown = sz if unit == "zweige" else sk
    if shown == "1,00" or value < 1:
        return "info", text
    return "success", text
