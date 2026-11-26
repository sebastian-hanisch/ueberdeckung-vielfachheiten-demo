"""Konstanten: Aufgabenfamilien, Regler-Grenzen, Rechenbudgets, Farben und Presets."""

from pathlib import Path

from vfh_instanzen import RosterSpec

RESULTS_PATH = Path(__file__).resolve().parent / "vfh_results.json"

# Die sieben Dienstplan-Familien der vorgerechneten Reihen (je Zufalls-Seeds SERIES_SEEDS).
FAMILIES = {
    "d44": RosterSpec(4, 4, 2, 2, 2, 80, False),
    "d45": RosterSpec(4, 5, 3, 2, 3, 80, False),
    "d55i": RosterSpec(5, 5, 3, 2, 4, 80, False),
    "d55g": RosterSpec(5, 5, 3, 3, 3, 80, False),
    "d57": RosterSpec(5, 7, 3, 2, 3, 60, False),
    "d57r": RosterSpec(5, 7, 3, 2, 3, 80, True),
    "d67r": RosterSpec(6, 7, 3, 2, 3, 80, True),
}
EXACT_FAMILIES = ("d44", "d55g")                          # Tagesbedarf genau (u = v)
INTERVAL_FAMILIES = ("d45", "d55i", "d57", "d57r", "d67r")  # Tagesbedarf als Intervall
SERIES_SEEDS = tuple(range(1, 11))
TUNING_SEEDS = tuple(range(101, 111))                     # nur zum Abstimmen des Gegners, nie in den Reihen

# 0/1-Matrizen n×n mit Zeilen- und Spaltensumme k: Schlüssel -> (n, k)
MATRICES = {"m32": (3, 2), "m42": (4, 2), "m52": (5, 2), "m43": (4, 3), "m53": (5, 3), "m62": (6, 2)}


def family_label(key: str) -> str:
    s = FAMILIES[key]
    need = f"genau {s.day_low}" if s.day_low == s.day_high else f"{s.day_low} bis {s.day_high}"
    text = f"{s.people} Personen × {s.days} Tage, je {s.shifts} Dienste, je Tag {need}, {s.p_free} % verfügbar"
    return text + (", keine zwei Tage in Folge" if s.rest else "")


def short_label(key: str) -> str:
    """Kurzform für Diagramme und Tabellen."""
    if key in MATRICES:
        n, k = MATRICES[key]
        return f"Matrix {n}×{n}, Summe {k}"
    s = FAMILIES[key]
    need = f"genau {s.day_low}" if s.day_low == s.day_high else f"{s.day_low} bis {s.day_high}"
    return f"{s.people}×{s.days}, {need}" + (f", {s.p_free} %" if s.p_free != 80 else "") + (", ohne Folgetage" if s.rest else "")


# Experiment 2: Aufgaben (Schlüssel -> Beschriftung)
E2_TASKS = ("hand",) + tuple(MATRICES) + tuple(FAMILIES)
E2_LABELS = {"hand": "Handbeispiel (3 Personen, 3 Tage)", **{k: short_label(k) for k in MATRICES},
             **{k: f"Dienstplan {short_label(k)}" for k in FAMILIES}}
# Ungebrochene Kopien (K0) rechnet die App nur hier; sonst nennt sie, wie viele Lösungen K0 zählen müsste.
K0_LIVE = ("hand", "m32", "m42", "d44")
OPPONENTS = {"K0": "ungebrochene Kopien (K0)", "K2": "stärker gebrochene Kopien (K2, fairer Gegner)"}

# Experiment 4
E4_RULES = {"bruch": "Bruch: größter Anteil Restbedarf je Liste", "laenge": "kürzeste Liste (ohne Bedarf)",
            "grad_kurz": "Grad, Gleichstand kürzere Liste"}
RULE_SHORT = {"grad": "Grad", "bruch": "Bruch", "laenge": "kürzeste Liste", "grad_kurz": "Grad, kürzere Liste"}
E4_UNITS = {"knoten": "Knoten (gesetzte Optionen)", "zweige": "Zweige (Knoten + Abschlüsse)"}
E4_FAMILIES = tuple(MATRICES) + tuple(FAMILIES)

# Regler in Experiment 3 (Grenzen: DEMO-PLAYBOOK §1c). Worst Case ohne Ruheregel mit 100 % Verfügbarkeit hat Millionen
# Lösungen; deshalb die Budgets unten, nicht engere Regler.
P_MIN, P_MAX = 2, 6
D_MIN, D_MAX = 3, 7
K_MIN, K_MAX = 1, 3
LOW_MIN, LOW_MAX = 0, 6
HIGH_MIN, HIGH_MAX = 1, 6
P_FREE_CHOICES = (50, 60, 70, 80, 90, 100)
SEED_MAX, DEFAULT_SEED = 999999, 1

# Rechenbudgets der App: je Suche etwa 1 bis 3 Sekunden reines Python auf dem Entwicklungsrechner; wird eines erreicht,
# meldet die App die Zahlen als Untergrenzen und vergleicht nicht.
M_BRANCH_BUDGET = 400_000        # Zweige von Algorithmus M (größte vorgerechnete Instanz: 255 567)
COPY_NODE_BUDGET = 800_000       # Knoten der Kopien (größte vorgerechnete K2-Instanz: unter 700 000)
K0_NODE_BUDGET = 800_000
SERIES_NODE_LIMIT = 3_000_000    # nur tools/vfh_make_results.py

# Farben
COLOR_M = "#2F6B65"
COLOR_K0 = "#e15759"
COLOR_K1 = "#f2b134"
COLOR_K2 = "#4c78a8"
COLOR_K2_ITEM = "#9c755f"
COLOR_EMPTY_PART = "rgba(150,150,150,0.55)"
COLOR_CHOSEN = "#2F6B65"
COLOR_ACTIVE = "#4c78a8"
COLOR_REMOVED = "#c9c9c9"
COLOR_ITEM = "#e4572e"
COLOR_SOLUTION = "#59a14f"
COLOR_DEAD = "#e15759"
COLOR_OPEN = "#4c78a8"

# Presets („Schnellstart“) setzen alle Regler aller Experimente.
_E3 = {"e3_p": 5, "e3_d": 5, "e3_k": 3, "e3_low": 2, "e3_high": 4, "e3_free": 80, "e3_rest": False, "e3_seed": DEFAULT_SEED}


def _roster_settings(key: str) -> dict:
    s = FAMILIES[key]
    return {"e3_p": s.people, "e3_d": s.days, "e3_k": s.shifts, "e3_low": s.day_low, "e3_high": s.day_high,
            "e3_free": s.p_free, "e3_rest": s.rest, "e3_seed": DEFAULT_SEED}


_BASE = {"e1_step": 1, "e2": "hand", "e2_seed": DEFAULT_SEED, "e2_opp": "K2", **_E3, "e4_rule": "bruch",
         "e4_unit": "knoten", "e4_family": "d57"}
PRESETS = {
    "Handbeispiel 3 Personen": dict(_BASE),
    "Matrix 4×4, Summe 2": {**_BASE, "e2": "m42", "e2_opp": "K0", **_roster_settings("d44"), "e4_family": "m42",
                            "e4_rule": "laenge"},
    "Dienstplan 5×5, genau 3": {**_BASE, "e2": "d55g", **_roster_settings("d55g"), "e4_family": "d55g",
                                "e4_rule": "laenge"},
    "Dienstplan 5×5, 2 bis 4": {**_BASE, "e2": "d55i", **_roster_settings("d55i"), "e4_family": "d55i"},
    "Dienstplan 6×7 ohne Folgetage": {**_BASE, "e2": "d67r", **_roster_settings("d67r"), "e4_family": "d67r",
                                      "e4_unit": "zweige"},
}
PRESET_HELP = {
    "Handbeispiel 3 Personen": "Drei Personen, drei Tage, sieben Optionen: Algorithmus M zum Nachrechnen.",
    "Matrix 4×4, Summe 2": "0/1-Matrizen mit Zeilen- und Spaltensumme 2, mit den ungebrochenen Kopien als Gegner.",
    "Dienstplan 5×5, genau 3": "Fünf Personen, fünf Tage, je Tag genau drei: keine Intervalle.",
    "Dienstplan 5×5, 2 bis 4": "Dieselbe Größe, je Tag zwei bis vier Personen: Intervalle mit Abschluss-Zweigen.",
    "Dienstplan 6×7 ohne Folgetage": "Sechs Personen, sieben Tage, keine Person an zwei Tagen in Folge.",
}
