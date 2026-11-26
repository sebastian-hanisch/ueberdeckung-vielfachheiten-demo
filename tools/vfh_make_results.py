"""Erzeugt die vorgerechneten Zählungen `vfh_results.json` (nur ganze Zahlen und daraus gebildete Mediane, keine Zeiten).

    python tools/vfh_make_results.py                    # alle Teile rechnen und schreiben (einige Minuten)
    python tools/vfh_make_results.py --check            # alle Teile neu rechnen und mit der Datei vergleichen
    python tools/vfh_make_results.py --check --teil matrix   # nur einzelne Teile

Teile:
  matrix      0/1-Matrizen: Algorithmus M mit vier Wahlregeln, K1, K2 (beide Nummerierungen), K2 mit Vorzugsregel,
              K2 schlank;
              K0 für 3×3, 4×4 (Summe 2) und das Handbeispiel
  dienst      sieben Dienstplan-Familien, je Zufalls-Seeds 1 bis 10, wie oben; K0 für 4×4 und 4×5 (Budget je Lauf)
  abstimmung  der Gegner K2 mit zehn Item-Reihenfolgen und Ordnungsrichtungen auf den getrennten Zufalls-Seeds 101
              bis 110: Median K2-Knoten je M-Zweig (kleiner = stärkerer Gegner)
  gegenprobe  3000 kleine Zufallsaufgaben mit Intervallen: wie oft braucht K2 weniger als Algorithmus M?"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import vfh_aufgaben as T  # noqa: E402
import vfh_constants as C  # noqa: E402
import vfh_core as X  # noqa: E402
import vfh_kopien as K  # noqa: E402
import vfh_suche as S  # noqa: E402
from vfh_instanzen import handbeispiel, make_roster, matrix_problem, zufallsaufgabe  # noqa: E402
from vfh_modell import MProblem  # noqa: E402

K0_MATRICES = ("m32", "m42")
K0_FAMILIES = ("d44", "d45")


def teil_matrix() -> dict:
    out = {"hand": T.measure_row(handbeispiel(), with_k0=True)}
    for key, (n, k) in C.MATRICES.items():
        out[key] = T.measure_row(matrix_problem(n, k), with_k0=key in K0_MATRICES)
    return out


def teil_dienst() -> dict:
    out = {}
    for key, spec in C.FAMILIES.items():
        rows = []
        for seed in C.SERIES_SEEDS:
            row = T.measure_row(make_roster(spec, seed).problem, with_k0=key in K0_FAMILIES)
            rows.append({"seed": seed, **row})
        out[key] = rows
        print(f"   {key} fertig", flush=True)
    return out


# ------------------------------------------------------------------------------------------------------------ Abstimmung

ORDERS = ("item", "kopie", "tage-item", "tage-kopie", "kopie-rueck")
DIRECTIONS = ("vorwärts", "rückwärts")


def _order_key(order: str, i: int, a: int, is_day: bool):
    return {"item": (i, a), "kopie": (a, i), "tage-item": (not is_day, i, a), "tage-kopie": (a, not is_day, i),
            "kopie-rueck": (-a, i)}[order]


def renumbered(copies: K.Kopien, order: str, n_people: int) -> K.Kopien:
    """Die primären Kopien-Items in einer anderen Folge nummerieren (nur zur Abstimmung)."""
    p = copies.problem
    keys = {}
    for i, group in enumerate(copies.copy_groups):
        for a, item in enumerate(group):
            keys[item] = _order_key(order, i, a, i >= n_people)
    perm = sorted(keys, key=keys.get) + list(range(p.n_primary, p.n_items))
    new_of = {old: new for new, old in enumerate(perm)}
    problem = X.Problem(tuple(p.items[o] for o in perm), p.n_primary,
                        tuple(tuple(new_of[i] for i in option) for option in p.options))
    return K.Kopien(problem, copies.origin, tuple(tuple(new_of[i] for i in g) for g in copies.copy_groups))


def reversed_options(problem: MProblem) -> MProblem:
    """Optionen in umgekehrter Folge: die Kopien eines Items müssen dann fallende Optionsnummern haben."""
    return MProblem(problem.items, problem.n_primary, problem.bounds, problem.options[::-1])


def variant_nodes(problem: MProblem, n_people: int, order: str, direction: str, solutions: int) -> int:
    base = reversed_options(problem) if direction == "rückwärts" else problem
    copies = renumbered(K.build(base, "K2", K.NUMBERING_ITEM), order, n_people)
    r = K.solve_kopien(copies, node_budget=20_000_000)
    if r.aborted or r.solutions != solutions:
        raise RuntimeError(f"Variante {order}/{direction}: {r.solutions} statt {solutions} Lösungen (Abbruch {r.aborted})")
    return r.nodes


def teil_abstimmung() -> dict:
    names = [f"{order}, {direction}" for order in ORDERS for direction in DIRECTIONS]
    medians = {name: {} for name in names}
    for key, spec in C.FAMILIES.items():
        ratios = {name: [] for name in names}
        for seed in C.TUNING_SEEDS:
            problem = make_roster(spec, seed).problem
            m = S.solve(problem)
            for order in ORDERS:
                for direction in DIRECTIONS:
                    nodes = variant_nodes(problem, spec.people, order, direction, m.solutions)
                    ratios[f"{order}, {direction}"].append(nodes / m.branches)
        for name in names:
            medians[name][key] = round(statistics.median(ratios[name]), 6)
        print(f"   {key} fertig", flush=True)
    geometric = {name: round(math.prod(medians[name].values()) ** (1 / len(medians[name])), 6) for name in names}
    return {"mediane": medians, "geometrisches_mittel": geometric}


GEGENPROBE_SEEDS = range(1, 3001)


def teil_gegenprobe() -> dict:
    """Braucht K2 immer mindestens so viel wie Algorithmus M? Gezählt auf kleinen Zufallsaufgaben mit Intervallen."""
    fewer_branches, fewer_real, example = 0, 0, None
    for seed in GEGENPROBE_SEEDS:
        problem = zufallsaufgabe(seed)
        m = S.solve(problem)
        k2 = K.solve_kopien(K.build(problem, "K2"))
        if k2.solutions != m.solutions:
            raise RuntimeError(f"Zufallsaufgabe {seed}: {k2.solutions} statt {m.solutions} Lösungen")
        if k2.nodes < m.branches:
            fewer_branches += 1
            gap = m.branches - k2.nodes
            if example is None or gap > example["branches"] - example["k2_nodes"]:
                example = {"seed": seed, "branches": m.branches, "nodes": m.nodes, "k2_nodes": k2.nodes,
                           "k2_real": k2.real_nodes, "options": problem.n_options, "solutions": m.solutions}
        fewer_real += k2.real_nodes < m.nodes
    return {"aufgaben": len(GEGENPROBE_SEEDS), "k2_weniger_zweige": fewer_branches, "k2_weniger_knoten": fewer_real,
            "groesster_abstand": example}


TEILE = {"matrix": teil_matrix, "dienst": teil_dienst, "abstimmung": teil_abstimmung, "gegenprobe": teil_gegenprobe}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Vorgerechnete Zählungen erzeugen oder prüfen")
    parser.add_argument("--check", action="store_true", help="neu rechnen und mit der Datei vergleichen, nichts schreiben")
    parser.add_argument("--teil", action="append", choices=list(TEILE), help="nur diese Teile")
    args = parser.parse_args(argv)
    teile = args.teil or list(TEILE)
    stored = json.loads(C.RESULTS_PATH.read_text(encoding="utf-8")) if C.RESULTS_PATH.exists() else {}
    wrong = []
    for name in teile:
        start = time.time()
        value = json.loads(json.dumps(TEILE[name]()))   # dieselbe Form wie nach dem Lesen aus JSON
        verdict = ""
        if args.check:
            same = stored.get(name) == value
            verdict = "stimmt" if same else "WEICHT AB"
            if not same:
                wrong.append(name)
        else:
            stored[name] = value
        print(f"{name:12s} {time.time() - start:7.1f} s  {verdict}", flush=True)
    if args.check:
        print(f"GESAMT: {len(teile)} Teile geprüft, {len(wrong)} Abweichungen" + (f": {', '.join(wrong)}" if wrong else ""))
        return 1 if wrong else 0
    C.RESULTS_PATH.write_text(json.dumps(stored, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {C.RESULTS_PATH.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
