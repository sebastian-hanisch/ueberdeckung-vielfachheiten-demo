"""Vielfachheiten (Algorithmus M): wenn „genau einmal“ nicht reicht - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Vier Experimente: die Suche mit Intervallen Zustand für Zustand, der Vergleich mit Item-Kopien (mit welchem Gegner?),
Dienstpläne mit Intervallen in zwei Zählweisen und die Frage, welches Item man bei Vielfachheiten zuerst nimmt.
Kern: vfh_suche.py (eigene Fassung nach Art von Algorithmus M), vfh_kopien.py (Item-Kopien) und vfh_core.py (Algorithmus X).

Lauffähig mit: streamlit run app.py
"""

import json
from dataclasses import astuple

import streamlit as st

import vfh_aufgaben as T
import vfh_constants as C
import vfh_evaluation as E
import vfh_kopien as K
import vfh_suche as S
import vfh_visualization as V
from vfh_instanzen import DAY_NAMES, PERSON_NAMES, handbeispiel, make_roster, plan_moeglich
from vfh_layout import dunkles_design, kopf_css
from vfh_modell import pruefe_belegung
from vfh_pdf_export import build_pdf
from vfh_presets import (bounds, init_session_state_defaults, load_permalink_settings, randomize_seed, sidebar_presets,
                         sync_query_params)

st.set_page_config(page_title="Vielfachheiten – Sebastian Hanisch", layout="wide")

REPO = "https://github.com/sebastian-hanisch/"
PLOT = {"config": {"displayModeBar": False}}


@st.cache_data(show_spinner=False)
def results():
    return json.loads(C.RESULTS_PATH.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def hand_data():
    problem = handbeispiel()
    record = S.trace(problem)
    full = S.solve(problem, store_limit=None)
    every = [s for mask in range(1 << problem.n_options)
             for s in [tuple(o for o in range(problem.n_options) if (mask >> o) & 1)] if pruefe_belegung(problem, s)]
    return record, full, set(every)


@st.cache_data(show_spinner=False, max_entries=64)
def m_run(task, seed, budget):
    return T.run_m(T.task_problem(task, seed), budget=budget)


@st.cache_data(show_spinner=False, max_entries=64)
def copy_run(task, seed, kind, numbering, budget):
    return T.run_copies(T.task_problem(task, seed), kind, numbering, budget)


@st.cache_data(show_spinner=False, max_entries=64)
def roster_run(spec_tuple, seed, m_budget, copy_budget):
    roster = make_roster(T.custom_spec(*spec_tuple), seed)
    return roster, T.single_comparison(roster.problem, m_budget, copy_budget)


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def check_solution(problem, solution):
    """Unabhängiger Prüfer vor der Anzeige."""
    if solution is not None and not pruefe_belegung(problem, solution):
        st.error("Prüfung fehlgeschlagen: die angezeigte Auswahl verletzt ein Intervall oder ein sekundäres Item.")


def series_row(task, seed):
    """Die vorgerechnete Zeile zu Aufgabe und Zufalls-Seed, sonst None."""
    data = results()
    if task == "hand" or task in C.MATRICES:
        return data["matrix"][task]
    return next((r for r in data["dienst"][task] if r["seed"] == seed), None)


def board(task, seed, solution, key):
    """Das Brett zur Aufgabe: Matrix (0/1) oder Dienstplan (Person × Tag), mit einer Lösung."""
    problem = T.task_problem(task, seed)
    check_solution(problem, solution)
    if task in C.MATRICES:
        n, _ = C.MATRICES[task]
        rows, cols = list(problem.items[:n]), list(problem.items[n:])
    else:
        n = 3 if task == "hand" else C.FAMILIES[task].people
        rows, cols = list(problem.items[:n]), list(problem.items[n:problem.n_primary])
    cells = V.grid_cells(problem, n)
    chosen = {cells[o] for o in solution or ()}
    st.plotly_chart(V.build_grid(rows, cols, set(cells), chosen), width="stretch", key=key, **PLOT)


def comparison_entries(m, runs):
    """Balken: M und die gerechneten Kopien-Fassungen."""
    entries = [{"name": "Algorithmus M", "color": C.COLOR_M, "real": m.nodes, "total": m.branches, "aborted": m.aborted}]
    for name, color, run in runs:
        if run is not None:
            entries.append({"name": name, "color": color, "real": run.nodes - run.empty_nodes, "total": run.nodes,
                            "aborted": run.aborted})
    return entries


def row_as_run(row, kind):
    """Eine vorgerechnete Zeile in dieselbe Form wie ein Lauf der App."""
    data = row[kind]
    return T.CopyRun(kind.upper(), "kopie", data["nodes"], data["empty"], data["solutions"], data["aborted"], data["items"],
                     data["options"], data["entries"])


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in vfh_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Vielfachheiten (Algorithmus M): wenn „genau einmal“ nicht reicht")
st.markdown(
    """
Bei der **exakten Überdeckung** muss jedes Ding genau einmal vorkommen. Hier bekommt jedes Ding ein **Intervall** [u..v]:
etwa jede Person genau drei Dienste, jeder Tag zwei bis vier Personen. Eine Suche nach Art von Knuths **Algorithmus M**
(hier kurz **M**) zählt dann direkt mit. Der naheliegende Ersatz sind **Item-Kopien**: jedes Ding wird vervielfacht, und
man nimmt wieder Algorithmus X. Wie viel M spart, hängt vor allem davon ab, ob und wie die Symmetrie dieser Kopien
**gebrochen** ist. Die Dienstpläne sind ein **ausgedachtes Modell**.

Weiter unten: vier **🔬 Experimente**, der Abschnitt **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische
Formulierung**.
"""
)

with st.expander("So funktioniert Algorithmus M", expanded=True):
    st.markdown(
        """
**Items** sind die Dinge, **Optionen** die zulässigen Einzelentscheidungen (so nennt es Knuth; OR-Texte führen Items als
**Zeilen** und Optionen als **Spalten** einer 0/1-Matrix). Jedes **primäre** Item i hat ein Intervall [u..v]; jede Option
wird höchstens einmal gewählt, **sekundäre** Items höchstens einmal. Gesucht sind **alle** Lösungen. Die Suche hier ist eine
**eigene Fassung nach Art von Algorithmus M**, nicht Knuths Programm:

1. Ist kein primäres Item mehr offen, ist eine **Lösung** gefunden. Braucht ein offenes Item mehr Optionen, als seine Liste
   hergibt, ist der Zustand eine **Sackgasse**.
2. Sonst ein offenes Item wählen. Verzweigt wird nur über die **erste** weitere Option, die es bekommt (bei 5 Optionen
   und Bedarf 3 sind das 3 Zweige, nicht 10 Dreiermengen). Die übersprungenen scheiden aus.
3. Ist die Untergrenze schon erfüllt, kommt der Zweig **„keine weitere“** dazu (**Abschluss**; er setzt keine Option).
4. Erreicht ein Item seine Obergrenze v, werden alle Optionen mit ihm gestrichen.

**Gezählt:** **Knoten** = gesetzte Optionen; **Zweige** = Knoten + Abschlüsse.
        """
    )
    st.markdown(
        """
| Wahlregel (welches offene Item?) | Wahl | wo |
|---|---|---|
| **Grad** (Standard) | kleinster Verzweigungsgrad (Liste + 1) ∸ Restbedarf; Gleichstand: kleinerer Spielraum v − u, dann längere Liste, dann kleinste Nummer. Nach Knuths Vorabheft zu Dancing Links (2019, nicht am Druck geprüft) | überall |
| Grad, Gleichstand kürzere Liste | wie oben, beim Gleichstand die kürzere Liste | Experiment 4 |
| kürzeste Liste | ohne Blick auf den Bedarf, die Standardregel von Algorithmus X | Experiment 4 |
| Bruch (eigene Vergleichsregel) | größter Anteil Restbedarf geteilt durch Listenlänge; Gleichstand: kürzere Liste, dann Nummer | Experiment 4 |
        """
    )
    st.markdown(
        """
| Gegner: **Item-Kopien**, gelöst mit Algorithmus X | was er tut |
|---|---|
| **K0, ungebrochen** | Item i wird zu u Pflichtkopien und v − u freien Kopien, jede Option einmal je Kopienwahl. Jede Lösung wird **vielfach** gezählt |
| **K1, gebrochen** | die Optionsnummern benachbarter Kopien müssen wachsen; leere Kopien nehmen eine **Leer-Option**. Jede Lösung genau einmal |
| **K2, stärker gebrochen: der faire Gegner** | die Ordnung für **alle** Kopienpaare, unmögliche Ränge gar nicht erst erzeugt (**Rangschnitt**; in sechs der sieben Dienstplan-Reihen bringt er den Hauptteil des Unterschieds zu K1). Jede Lösung genau einmal. Eine noch stärkere Kodierung kann es geben |
| **K2 schlank** (nur in Tabellen) | Rangschnitt, Ordnung nur für Nachbarpaare: in den gemessenen Reihen fast gleich viele Knoten wie K2, höchstens so viele Matrixeinträge (weniger kann es erst ab v ≥ 3 geben) |

Algorithmus X nimmt bei den Kopien die **kürzeste Liste**, bei Gleichstand die kleinste Item-Nummer. Die Nummern der Kopien
sind deshalb eine Einstellung des Gegners. Auf getrennten Zufalls-Seeds abgestimmt wurde: **erst alle ersten Kopien, dann
alle zweiten** (so rechnet jede Kodierung hier). Die nicht abgestimmte Folge „nach Item“ steht zum Vergleich dabei.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.caption("Die Regler stehen direkt bei den Experimenten.")

# --- Experiment 1: von Hand -------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: die Suche Zustand für Zustand")
hand = handbeispiel()
record, full, expected = hand_data()
n_frames = len(record.frames)
st.markdown(
    "Drei Personen A, B, C bekommen je **genau 2** Dienste; am Montag arbeiten **genau 2**, am Dienstag **2 bis 3**, am "
    "Mittwoch **1 bis 2** Personen. A kann Mo und Di, B Di und Mi, C an allen drei Tagen. Sieben Optionen (Person, Tag)."
)
step = st.slider("Zustand", 1, n_frames, key="e1_step", help="Zustände in der Reihenfolge, in der die Suche sie erreicht.")
frame = record.frames[step - 1]
reached = "Start" if frame.parent is None else "über " + V.edge_label(hand, frame)
if frame.kind == S.SOLUTION:
    what = f"Kein Item mehr offen: **Lösung** {V.selection_text(frame.chosen)}."
elif frame.kind == S.DEAD:
    what = "Ein Item braucht mehr Optionen, als seine Liste hat: **Sackgasse**."
else:
    branches = len(frame.options) + int(frame.can_close)
    parts = [", ".join(f"O{o + 1}" for o in frame.options)] if frame.options else []
    if frame.can_close:
        parts.append("„keine weitere“")
    what = (f"Gewählt wird **{hand.items[frame.item]}**: {E.plural(branches, 'Zweig', 'Zweige')} "
            f"({' oder '.join(parts)}).")
st.markdown(f"**Zustand {frame.number} von {n_frames}** ({reached}), gesetzt {V.selection_text(frame.chosen)}. {what}")

col_matrix, col_items = st.columns([3, 2])
with col_matrix:
    st.markdown("**Optionen** (Zeilen) und Items (Spalten)")
    st.plotly_chart(V.build_options_matrix(hand, frame), width="stretch", key=f"e1_matrix_{step}", **PLOT)
    st.caption("Dunkelgrün: gesetzt; blau: noch wählbar; grau: gestrichen. Orange umrandet: das gewählte Item.")
with col_items:
    st.markdown("**Je Item** (Zählstand, Intervall, Grad)")
    st.dataframe(V.item_table(hand, frame), hide_index=True, width="stretch")
    st.caption("Grad = (Liste + 1) ∸ Restbedarf; ∸ schneidet bei 0 ab. Ist schon mehr als u gewählt, ist der Restbedarf "
               "negativ und der Grad größer als die Zahl der Zweige.")

st.markdown("**Suchbaum** (gestrichelt: Abschluss „keine weitere“; blass: noch nicht erreicht; orange Rand: aktueller "
            "Zustand; grün: Lösung)")
st.plotly_chart(V.build_tree(hand, record, frame.number), width="stretch", key=f"e1_tree_{step}", **PLOT)

hand_verdict = E.verdict_hand(full.nodes, full.closings, list(full.found), expected, 2 ** hand.n_options)
show(hand_verdict)

if st.button("PDF mit Zuständen und Lösungen erstellen", key="pdf_button"):
    rows = []
    for f in record.frames:
        via = "Start" if f.parent is None else V.edge_label(hand, f)
        chosen_item = "-" if f.item is None else hand.items[f.item]
        does = ("Lösung" if f.kind == S.SOLUTION else "Sackgasse" if f.kind == S.DEAD else
                ", ".join([f"O{o + 1}" for o in f.options] + (["keine weitere"] if f.can_close else [])))
        rows.append((str(f.number), via, chosen_item, does))
    lines = ["{" + ", ".join(V.option_label(hand, o) for o in s) + "}" for s in full.found]
    st.session_state["pdf"] = build_pdf("Suche mit Vielfachheiten: Zustände", "Handbeispiel mit 3 Personen und 3 Tagen",
                                        hand_verdict[1], rows, lines)
if "pdf" in st.session_state:
    st.download_button("PDF herunterladen", st.session_state["pdf"], file_name="vielfachheiten-handbeispiel.pdf",
                       mime="application/pdf", key="pdf_download")

st.markdown("---")

# --- Experiment 2: mit welchem Gegner? ---------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2 (Kernfrage): Wie viel spart Algorithmus M – gegen welchen Gegner?")
st.markdown(
    "**Die Falle:** „Algorithmus M ist um Größenordnungen besser als Item-Kopien.“ Wählen Sie den Gegner und sehen Sie "
    "nach, woher die Größenordnungen kommen."
)
col_task, col_seed, col_opp = st.columns([2, 1, 2])
with col_task:
    e2 = st.selectbox("Aufgabe", C.E2_TASKS, key="e2", format_func=C.E2_LABELS.__getitem__)
with col_seed:
    e2_seed = st.number_input("Zufalls-Seed (nur Dienstpläne)", *bounds("e2_seed"), key="e2_seed", step=1,
                              disabled=e2 not in C.FAMILIES)
    if e2 in C.FAMILIES:
        st.button("🎲 Neuer Dienstplan", key="e2_dice", on_click=randomize_seed, args=("e2_seed",))
with col_opp:
    e2_opp = st.radio("Gegner", list(C.OPPONENTS), key="e2_opp", format_func=C.OPPONENTS.__getitem__)
seed2 = int(e2_seed) if e2 in C.FAMILIES else C.DEFAULT_SEED

with st.spinner("Suche läuft (meist unter 2 Sekunden, höchstens etwa 5) ..."):
    k0 = None
    if e2 in C.FAMILIES:
        # derselbe Zwischenspeicher wie Experiment 3: gleiche Einstellungen werden nur einmal gerechnet
        single2 = roster_run(astuple(C.FAMILIES[e2]), seed2, C.M_BRANCH_BUDGET, C.COPY_NODE_BUDGET)[1]
        m, k2, k2_item = single2.m, single2.k2, single2.k2_item
    else:
        m = m_run(e2, seed2, C.M_BRANCH_BUDGET)
        k2 = k2_item = None
        if not m.aborted:
            k2 = copy_run(e2, seed2, "K2", K.NUMBERING_COPY, C.COPY_NODE_BUDGET)
            k2_item = None if k2.aborted else copy_run(e2, seed2, "K2", K.NUMBERING_ITEM, C.COPY_NODE_BUDGET)
    if not m.aborted and e2 in C.K0_LIVE:
        k0 = copy_run(e2, seed2, "K0", K.NUMBERING_COPY, C.K0_NODE_BUDGET)

if m.aborted:
    show(E.verdict_copies(C.E2_LABELS[e2], m, e2_opp, k0, k2))
else:
    stored = series_row(e2, seed2)
    k1 = row_as_run(stored, "k1") if stored is not None else None
    problem2 = T.task_problem(e2, seed2)
    opp_run = k0 if e2_opp == "K0" else k2
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Algorithmus M: Knoten", E.fmt_int(m.nodes))
    if opp_run is None:
        m2.metric("Gegner K0: Knoten", "nicht gerechnet")
        m3.metric("K0 ÷ M (Knoten)", "–")
        m4.metric("Lösungen, die K0 zählen müsste", E.fmt_int(m.k0_count))
    else:
        bound = "≥ " if opp_run.aborted else ""
        m2.metric(f"Gegner {e2_opp}: Knoten ohne Leer", bound + E.fmt_int(opp_run.real_nodes))
        m3.metric(f"{e2_opp} ÷ M (Knoten ohne Leer)", bound + E.fmt_ratio(opp_run.real_nodes / m.nodes) if m.nodes else "–")
        m4.metric("Lösungen: M / Gegner", f"{E.fmt_int(m.solutions)} / {bound}{E.fmt_int(opp_run.solutions)}")
    if m.closings:
        st.caption(f"M hat dazu {E.fmt_int(m.closings)} Abschlüsse; Zweige = {E.fmt_int(m.branches)}. Die zweite "
                   "Zählweise steht im Verdikt und im Diagramm.")
    show(E.verdict_copies(C.E2_LABELS[e2], m, e2_opp, k0, k2))

    runs = [("K2 (fair)", C.COLOR_K2, k2), ("K2 nach Item", C.COLOR_K2_ITEM, k2_item), ("K1", C.COLOR_K1, k1),
            ("K0", C.COLOR_K0, k0)]
    st.plotly_chart(V.build_comparison(comparison_entries(m, runs)), width="stretch", key=f"e2_chart_{e2}_{seed2}", **PLOT)

    table = [{"Fassung": "Algorithmus M", "Knoten": E.fmt_int(m.nodes), "davon Leer": "-",
              "Zweige": E.fmt_int(m.branches), "Lösungen gezählt": E.fmt_int(m.solutions),
              "Items": E.fmt_int(problem2.n_items), "Optionen": E.fmt_int(problem2.n_options),
              "Matrixeinträge": E.fmt_int(problem2.entries)}]
    slim = row_as_run(stored, "k2_slim") if stored is not None else None
    for name, run, note in (("K2 (fair)", k2, ""), ("K2 schlank", slim, " (vorgerechnet)"),
                            ("K2 nach Item nummeriert", k2_item, ""), ("K1", k1, " (vorgerechnet)"), ("K0", k0, "")):
        if run is None:
            kind = {"K0": "K0", "K2 schlank": "K2s"}.get(name, "K1")
            try:
                items, options, entries = T.model_sizes(problem2, kind)
                sizes = {"Items": E.fmt_int(items), "Optionen": E.fmt_int(options), "Matrixeinträge": E.fmt_int(entries)}
            except ValueError:
                sizes = {"Items": "-", "Optionen": "-", "Matrixeinträge": "-"}
            table.append({"Fassung": name, "Knoten": "nicht gerechnet", "davon Leer": "-", "Zweige": "-",
                          "Lösungen gezählt": (f"{E.fmt_int(m.k0_count)} nötig" if kind == "K0" else "-"), **sizes})
            continue
        bound = "≥ " if run.aborted else ""
        table.append({"Fassung": name + note, "Knoten": bound + E.fmt_int(run.real_nodes),
                      "davon Leer": E.fmt_int(run.empty_nodes), "Zweige": bound + E.fmt_int(run.nodes),
                      "Lösungen gezählt": bound + E.fmt_int(run.solutions), "Items": E.fmt_int(run.items),
                      "Optionen": E.fmt_int(run.options), "Matrixeinträge": E.fmt_int(run.entries)})
    st.dataframe(table, hide_index=True, width="stretch")
    notes = ["Knoten bei den Kopien ohne Leer-Optionen, Zweige mit ihnen."]
    if k1 is None:
        notes.append("K1 und K2 schlank sind nur für die Matrizen, das Handbeispiel und die Zufalls-Seeds 1 bis 10 "
                     "vorgerechnet.")
    if k0 is None:
        stored_k0 = None if stored is None else stored.get("k0")
        if e2 == "d45":
            aborted = sum(r["k0"]["aborted"] for r in results()["dienst"]["d45"])
            notes.append(f"K0 bei 4×5: {aborted} von {len(C.SERIES_SEEDS)} vorgerechneten Läufen über "
                         f"{E.fmt_int(C.SERIES_NODE_LIMIT)} Knoten abgebrochen.")
        elif stored_k0 is None:
            notes.append("K0 rechnet die App nur beim Handbeispiel, bei 3×3 und 4×4 mit Summe 2 und beim Dienstplan 4×4.")
    st.caption(" ".join(notes))
    st.markdown("**Eine Lösung** auf dem Brett (die erste, die M findet)")
    board(e2, seed2, m.first, key=f"e2_board_{e2}_{seed2}")

st.markdown("---")

# --- Experiment 3: Intervalle ------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Intervalle im Dienstplan, zwei Zählweisen")
st.markdown(
    "Mit Intervallen entscheidet M auch, **wann Schluss ist** (Abschluss); bei K1 und K2 bekommen die nicht gebrauchten "
    "Kopien **Leer-Optionen**. Deshalb zwei Vergleiche: **Zweige gegen Knoten mit Leer** (jede ungenutzte Kopie zählt "
    "einzeln) und **Knoten gegen Knoten ohne Leer**. Gegner ist hier immer K2. Der Dienstplan ist **ausgedacht**: Jede Person bekommt genau k Dienste, jeder Tag "
    "zwischen u und v Personen; verfügbar ist man je Tag mit der gewählten Wahrscheinlichkeit, ein vorher gezogener gültiger "
    "Dienstplan ist immer erlaubt."
)
c1, c2, c3, c4 = st.columns(4)
e3_p = c1.slider("Personen P", *bounds("e3_p"), key="e3_p")
e3_d = c2.slider("Tage D", *bounds("e3_d"), key="e3_d")
e3_k = c3.slider("Dienste je Person k", *bounds("e3_k"), key="e3_k")
e3_free = c4.select_slider("Verfügbarkeit in %", C.P_FREE_CHOICES, key="e3_free")
c5, c6, c7, c8 = st.columns(4)
e3_low = c5.slider("je Tag mindestens u", *bounds("e3_low"), key="e3_low")
e3_high = c6.slider("je Tag höchstens v", *bounds("e3_high"), key="e3_high")
e3_rest = c7.toggle("keine zwei Tage in Folge", key="e3_rest")
with c8:
    e3_seed = st.number_input("Zufalls-Seed", *bounds("e3_seed"), key="e3_seed", step=1)
    st.button("🎲 Neuer Dienstplan", key="e3_dice", on_click=randomize_seed, args=("e3_seed",))

spec_tuple = (e3_p, e3_d, e3_k, e3_low, e3_high, e3_free, e3_rest)
spec = T.custom_spec(*spec_tuple)
family = T.matching_family(spec)
if e3_low > e3_high:
    st.error("Eingabefehler: Die Untergrenze u ist größer als die Obergrenze v.")
elif not plan_moeglich(spec):
    st.warning(f"Zu diesen Einstellungen gibt es keinen Dienstplan: {e3_p} Personen mit je "
               f"{E.plural(e3_k, 'Dienst', 'Diensten')} ergeben zusammen {e3_p * e3_k}; die {e3_d} Tage brauchen zusammen "
               f"{e3_d * e3_low} bis {e3_d * e3_high}. Auch die Ruheregel und die Grenzen je Tag können es verhindern.")
else:
    with st.spinner("Algorithmus M und K2 suchen alle Lösungen (meist unter 2 Sekunden, höchstens etwa 5) ..."):
        roster, single = roster_run(spec_tuple, int(e3_seed), C.M_BRANCH_BUDGET, C.COPY_NODE_BUDGET)
    m = single.m
    a1, a2, a3, a4 = st.columns(4)
    a1.metric("M: Knoten", ("≥ " if m.aborted else "") + E.fmt_int(m.nodes))
    a2.metric("M: Abschlüsse", ("≥ " if m.aborted else "") + E.fmt_int(m.closings))
    if single.k2 is None:
        a3.metric("K2: Knoten mit Leer", "–")
        a4.metric("K2: Knoten ohne Leer", "–")
    else:
        bound = "≥ " if single.k2.aborted else ""
        a3.metric("K2: Knoten mit Leer", bound + E.fmt_int(single.k2.nodes))
        a4.metric("K2: Knoten ohne Leer", bound + E.fmt_int(single.k2.real_nodes))
    show(E.verdict_instance(single, C.M_BRANCH_BUDGET, C.COPY_NODE_BUDGET))
    col_chart, col_board = st.columns([3, 2])
    with col_chart:
        if single.k2 is not None:
            entries = comparison_entries(m, [("K2 (fair)", C.COLOR_K2, single.k2),
                                             ("K2 nach Item", C.COLOR_K2_ITEM, single.k2_item)])
            st.plotly_chart(V.build_comparison(entries), width="stretch", key=f"e3_chart_{spec_tuple}_{e3_seed}", **PLOT)
    with col_board:
        st.markdown("**Verfügbarkeit und eine Lösung**")
        check_solution(roster.problem, m.first)
        cells = V.grid_cells(roster.problem, e3_p)
        chosen = {cells[o] for o in m.first or ()}
        st.plotly_chart(V.build_grid(list(PERSON_NAMES[:e3_p]), list(DAY_NAMES[:e3_d]), set(cells), chosen),
                        width="stretch", key=f"e3_board_{spec_tuple}_{e3_seed}", **PLOT)

st.markdown("**Reihe über 10 Zufalls-Seeds (vorgerechnet)**")
if family is None:
    st.info("Zu diesen Einstellungen gibt es keine vorgerechnete Reihe. Die sieben Familien der Übersicht stehen unten; "
            "die Presets stellen drei davon ein.")
else:
    rows = results()["dienst"][family]
    st.caption(f"{C.family_label(family)}; Zufalls-Seeds 1 bis 10; vorgerechnet mit tools/vfh_make_results.py.")
    show(E.verdict_series(C.short_label(family), rows))
    st.plotly_chart(V.build_series(rows, E.has_intervals(rows)), width="stretch", key=f"e3_series_{family}", **PLOT)

overview = []
for key in C.FAMILIES:
    rows = results()["dienst"][key]
    overview.append({"Familie": C.short_label(key),
                     "M Knoten (Median)": E.fmt_int(round(E.median([E.m_nodes(r) for r in rows]))),
                     "K2 / M Zweige": E.fmt_ratio(E.median(E.branch_ratios(rows))),
                     "K2 / M ohne Leer": E.fmt_ratio(E.median(E.real_ratios(rows))),
                     "K2 nach Item / M Zweige": E.fmt_ratio(E.median(E.branch_ratios(rows, "k2_item"))),
                     "K1 / M Zweige": E.fmt_ratio(E.median(E.branch_ratios(rows, "k1"))),
                     "K2 schlank / M Zweige": E.fmt_ratio(E.median(E.branch_ratios(rows, "k2_slim"))),
                     "beste K2-Fassung je Instanz / M Zweige": E.fmt_ratio(E.median(E.best_ratios(rows))),
                     "Einträge K2 / M": E.fmt_ratio(E.median(E.entry_ratios(rows))),
                     "Einträge K2 schlank / M": E.fmt_ratio(E.median(E.entry_ratios(rows, "k2_slim")))})
with st.expander("Übersicht aller sieben Familien (Mediane über 10 Zufalls-Seeds, vorgerechnet)"):
    st.dataframe(overview, hide_index=True, width="stretch")
    st.caption("Verhältnisse je Instanz gebildet, dann der Median. Einträge = Matrixeinträge der Kodierung. K2 schlank "
               "(Rangschnitt, Ordnung nur für Nachbarpaare) braucht in diesen Reihen fast gleich viele Knoten wie K2, mit "
               "höchstens so vielen Einträgen; für die Modellgröße ist es der faire Gegner. „Beste K2-Fassung je Instanz“ sucht nachträglich je Instanz die "
               "beste von vier Fassungen aus (abgestimmt, nach Item, schlank, mit Vorzugsregel „erste offene Kopie“), "
               "begünstigt den Gegner also.")

st.markdown("---")

# --- Experiment 4: Wahlregel -------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Welches Item bei Vielfachheiten?")
st.markdown(
    f"Algorithmus M gegen sich selbst: dieselbe Suche, nur eine andere Wahlregel. Bei genau einmal (u = v = 1) fällt der "
    f"Grad mit der Listenlänge zusammen; mit Vielfachheiten rechnet er den Bedarf ein. Wie viel die Wahl des Items bei der "
    f"reinen exakten Überdeckung ausmacht, zeigt [Welches Item zuerst?]({REPO}item-wahl-demo). Vorgerechnet."
)
r1, r2, r3 = st.columns([2, 2, 1])
with r1:
    e4_family = st.selectbox("Aufgabe", C.E4_FAMILIES, key="e4_family", format_func=C.E2_LABELS.__getitem__)
with r2:
    e4_rule = st.selectbox("Regel (verglichen mit Grad)", list(C.E4_RULES), key="e4_rule", format_func=C.E4_RULES.__getitem__)
with r3:
    e4_unit = st.radio("Zählweise", list(C.E4_UNITS), key="e4_unit", format_func=C.E4_UNITS.__getitem__)


def e4_rows(key):
    return [results()["matrix"][key]] if key in C.MATRICES else results()["dienst"][key]


rows4 = e4_rows(e4_family)
show(E.verdict_rule(C.short_label(e4_family), e4_rule, rows4, e4_unit))
knots, branches = E.rule_ratios(rows4, e4_rule)
labels = ["Matrix"] if e4_family in C.MATRICES else [f"Seed {r['seed']}" for r in rows4]
st.plotly_chart(V.build_rule(knots, branches, labels, C.RULE_SHORT[e4_rule]), width="stretch",
                key=f"e4_chart_{e4_family}_{e4_rule}", **PLOT)
st.caption("Je Instanz zwei verbundene Punkte: links in Knoten, rechts in Zweigen; oranger Strich: Median. Über 1 heißt: "
           "mehr Arbeit als mit der Grad-Regel.")
index = 0 if e4_unit == "knoten" else 1
overview4 = []
for key in C.E4_FAMILIES:
    entry = {"Aufgabe": C.short_label(key), "Instanzen": str(len(e4_rows(key)))}
    for rule in C.E4_RULES:
        entry[C.RULE_SHORT[rule]] = E.fmt_dec(E.median(E.rule_ratios(e4_rows(key), rule)[index]))
    overview4.append(entry)
with st.expander(f"Übersicht aller Aufgaben und Regeln in {C.E4_UNITS[e4_unit]}"):
    st.dataframe(overview4, hide_index=True, width="stretch")
    st.caption("Median des Verhältnisses je Instanz gegen die Grad-Regel (1,00 = gleich).")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme | Was gilt, wenn sie nicht gilt | Wer setzt an |
|---|---|---|
| **eigene Fassung nach Art von Algorithmus M** auf Bitmasken | Knuths Algorithmus M ist nicht nachgebaut und nicht mit seinen Beispielen verglichen; seine Fassung auf Dancing Links kann anders zählen. Aushängungen, Speicherzugriffe und Zeiten sind nicht gemessen | – |
| **der Gegner K2** ist abgestimmt, aber nicht in jeder Instanz die beste gemessene Fassung | Die Vorzugsregel „erste offene Kopie“ ist beim 5×7-Dienstplan mit 60 % in den meisten Instanzen in Knoten ohne Leer besser; die Übersicht in Experiment 3 zeigt deshalb auch die beste Fassung je Instanz. Andere Kodierungen (etwa Zählerketten oder eine Ordnung über beide Seiten zugleich) sind nicht gemessen; eine stärkere kann es geben | – |
| **alle Lösungen** werden aufgezählt | Wer nur eine Lösung oder nur ihre Zahl sucht, braucht anderes: Ohne Ruheregel ist die Frage, ob es einen Dienstplan gibt, ein Flussproblem mit Unter- und Obergrenzen; zum Verwandten siehe [shift-demo]({REPO}shift-demo) | – |
| **K2 braucht nie weniger** gilt nur für die Reihen | Auf {E.fmt_int(results()['gegenprobe']['aufgaben'])} kleinen Zufallsaufgaben mit Intervallen braucht K2 in {E.fmt_int(results()['gegenprobe']['k2_weniger_zweige'])} weniger Zweige als M und in {E.fmt_int(results()['gegenprobe']['k2_weniger_knoten'])} weniger Knoten ohne Leer-Optionen (vorgerechnet) | – |
| **ausgedachte Dienstpläne** | keine Schichtarten, Wünsche, Qualifikationen oder Kosten; zu Zusatzqualifikationen siehe [kreuzschulung-demo]({REPO}kreuzschulung-demo), zu Kosten [gewichtete-ueberdeckung-demo]({REPO}gewichtete-ueberdeckung-demo) | [gewichtete-ueberdeckung-demo]({REPO}gewichtete-ueberdeckung-demo) |
| **Farben** werden nicht gebraucht | gefärbte sekundäre Items: [ueberdeckung-farben-demo]({REPO}ueberdeckung-farben-demo); die Kombination mit Vielfachheiten ist nicht gebaut | – |
| **Knoten sind keine Laufzeit** | die Demo vergleicht keine Sekunden; die Rechenbudgets ({E.fmt_int(C.M_BRANCH_BUDGET)} Zweige, {E.fmt_int(C.COPY_NODE_BUDGET)} Knoten) begrenzen nur die Wartezeit | – |

Das Umkodieren gibt es auch bei SAT: Dort wird „höchstens k“ in Klauseln übersetzt (drei Kodierungen in der
[kardinalitaet-kodieren-demo]({REPO}kardinalitaet-kodieren-demo)), wie hier die Intervalle in Item-Kopien. Die Zahlen dort
(Konflikte) und hier (Knoten) sind nicht vergleichbar. Das Modellieren mit primären und sekundären Items, auf dem diese Demo aufbaut, steht in
[ueberdeckung-modellieren-demo]({REPO}ueberdeckung-modellieren-demo).
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben:** primäre Items $i \in P$ mit Intervall $[u_i, v_i]$, sekundäre Items $S$, Optionen $o = 1, \dots, m$ als Mengen
$A_o \subseteq P \cup S$ mit $A_o \cap P \neq \emptyset$. **Gesucht:** alle Mengen $F$ von Optionen mit

$$u_i \le |\{o \in F : i \in A_o\}| \le v_i \qquad (i \in P)$$

$$|\{o \in F : s \in A_o\}| \le 1 \qquad (s \in S)$$

Mit $u_i = v_i = 1$ ist das die exakte Überdeckung. Knuth nennt das Problem MCC.

**Suche (eigene Fassung).** Zustand: gesetzte Optionen, wählbare Optionen, offene Items, Zählstände $c_i$. Für ein offenes Item
sei $L_i$ die Länge seiner Liste wählbarer Optionen und $b_i = u_i - c_i$ der Restbedarf (negativ, wenn schon mehr als $u_i$
gewählt sind). Ist $b_i > L_i$ für ein offenes Item, endet der Zweig. Verzweigt wird auf einem Item: Zweig $t$ setzt die
$t$-te Option seiner Liste als erste weitere, für $t = 1, \dots, L_i - \max(b_i, 1) + 1$; die Optionen $1, \dots, t$ sind
danach in diesem Zweig nicht mehr wählbar. Ist $b_i \le 0$, kommt der Abschluss hinzu: Item schließen, seine Optionen streichen.
Die Grad-Regel nimmt das Item mit kleinstem

$$g_i = \max(0,\; L_i + 1 - b_i)$$

bei Gleichstand das mit kleinerem $v_i - u_i$, dann größerem $L_i$, dann kleinerer Nummer. Für $0 \le b_i \le L_i$ ist $g_i$
die Zahl der Zweige des Items.

**Item-Kopien (Gegner).** Item $i$ wird zu Kopien $a = 1, \dots, v_i$; eine Option wählt für jedes ihrer primären Items eine
Kopie. **K0:** die Kopien $a \le u_i$ sind primär, die übrigen sekundär, und ein sekundäres Item je Option verbietet, sie
zweimal zu wählen (Voraussetzung: jede Option enthält ein Item mit $u = v \ge 1$). Eine Lösung mit $k_i$ Optionen am Item $i$
wird so oft gezählt:

$$\prod_{i \in P} \binom{v_i - u_i}{k_i - u_i} \, k_i!$$

**K1, K2 und K2 schlank:** alle Kopien sind primär; die Kopien $a > u_i$ dürfen eine Leer-Option nehmen. Verlangt wird, dass die Nummern
$o_a$ der auf den Kopien gewählten Optionen streng wachsen, Leer zählt als $+\infty$ (mehrere Leer-Kopien stehen hinten):

$$o_a < o_b \quad \text{für } a < b \text{ mit } o_a < \infty, \qquad o_a = \infty \Rightarrow o_b = \infty$$

Als reine exakte Überdeckung: je Item, Kopienpaar $a<b$ und Schwelle $t$ ein sekundäres Item in {Kopie $a$ mit $o \ge t$ oder
leer} und {Kopie $b$ mit echter Nummer $\le t$}. K1 nimmt nur Nachbarpaare. K2 nimmt alle Paare und streicht zusätzlich Wahlen, die
nie gehen (K2 schlank streicht sie auch, nimmt aber nur Nachbarpaare): Die Option vom Rang $j$ (ab 1) in der Liste eines Items kann nicht auf Kopie $a > j$, und auf eine Pflichtkopie
$a \le u_i$ nur, wenn $j \le L_i - u_i + a$.

**Zählweisen.** M: Knoten $N$ = gesetzte Optionen, Abschlüsse $C$, Zweige $N + C$. Kopien: Knoten $N'$ mit $E'$ Leer-Knoten.
Verglichen werden $N'$ mit $N + C$ (jede ungenutzte Kopie ist ein eigener Leer-Knoten, je Abschluss können es mehrere
sein) und, in gleicher Einheit, $N' - E'$ mit $N$.

**Nicht enthalten:** Kosten, Farben und Zählungen der Aushängungen auf Dancing Links.

**Literatur.** D. E. Knuth, *The Art of Computer Programming*, Vorabheft zu Dancing Links (2019), Abschnitt zu Vielfachheiten
(nicht am Druck geprüft).
        """
    )

sync_query_params({
    "e1_step": step, "e2": e2, "e2_seed": int(e2_seed), "e2_opp": e2_opp, "e3_p": e3_p, "e3_d": e3_d, "e3_k": e3_k,
    "e3_low": e3_low, "e3_high": e3_high, "e3_free": e3_free, "e3_rest": e3_rest, "e3_seed": int(e3_seed),
    "e4_rule": e4_rule, "e4_unit": e4_unit, "e4_family": e4_family,
})

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html)."
)
