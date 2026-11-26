"""Plotly-Abbildungen und Tabellen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am
Diagramm hängen bleiben."""

from __future__ import annotations

import math
from statistics import median

import plotly.graph_objects as go

import vfh_constants as C
import vfh_evaluation as ev
import vfh_suche as S
from vfh_modell import MProblem


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360, **layout):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.25), **layout)
    return lock_axes(fig)


def option_label(problem: MProblem, option: int) -> str:
    """„O3 (B Di)“: Nummer ab 1 und die primären Items."""
    names = " ".join(problem.items[i] for i in problem.options[option] if i < problem.n_primary)
    return f"O{option + 1} ({names})"


def interval_text(u: int, v: int) -> str:
    return f"genau {u}" if u == v else f"{u} bis {v}"


def selection_text(selection) -> str:
    return "{" + ", ".join(f"O{o + 1}" for o in sorted(selection)) + "}" if selection else "nichts"


# ------------------------------------------------------------------------------------------------- Experiment 1: von Hand

def item_table(problem: MProblem, frame: S.Frame) -> list[dict]:
    """Je Item Zählstand, Intervall, Liste, Restbedarf und Grad im Zustand `frame`."""
    status = {s.item: s for s in frame.statuses}
    rows = []
    for i in range(problem.n_primary):
        u, v = problem.bounds[i]
        s = status.get(i)
        rows.append({
            "Item": problem.items[i] + (" ← gewählt" if frame.item == i else ""),
            "Intervall": interval_text(u, v),
            "gewählt": str(frame.counts[i]),
            "Liste": str(s.length) if s else "zu",
            "Bedarf bis u": str(s.need) if s else "-",
            "Grad": str(S.verzweigungsgrad(s.length, s.need)) if s else "-",
        })
    return rows


def build_options_matrix(problem: MProblem, frame: S.Frame):
    """Zeilen = Optionen, Spalten = Items; Farbe: gesetzt, noch wählbar, gestrichen."""
    columns = list(problem.items)
    rows = [option_label(problem, o) for o in range(problem.n_options)]
    z, text = [], []
    for o, option in enumerate(problem.options):
        state = 3 if o in frame.chosen else 2 if (frame.active >> o) & 1 else 1
        z.append([state if i in option else 0 for i in range(problem.n_items)])
        text.append(["●" if i in option else "" for i in range(problem.n_items)])
    colors = ["rgba(150,150,150,0.08)", C.COLOR_REMOVED, C.COLOR_ACTIVE, C.COLOR_CHOSEN]
    scale = []
    for k, color in enumerate(colors):
        scale += [[k / 4, color], [(k + 1) / 4, color]]
    fig = go.Figure(go.Heatmap(z=z, x=columns, y=rows, zmin=-0.5, zmax=3.5, colorscale=scale, showscale=False, xgap=3,
                               ygap=3, hovertemplate="%{y}: %{x}<extra></extra>"))
    for r in range(len(rows)):
        for c in range(len(columns)):
            if text[r][c]:
                fig.add_annotation(x=columns[c], y=rows[r], text="●", showarrow=False, font=dict(color="white", size=11))
    if frame.item is not None:
        fig.add_shape(type="rect", x0=frame.item - 0.5, x1=frame.item + 0.5, y0=-0.5, y1=len(rows) - 0.5,
                      line=dict(color=C.COLOR_ITEM, width=3))
    fig.update_yaxes(autorange="reversed", type="category")
    fig.update_xaxes(side="top", type="category")
    return _base(fig, height=60 + 34 * len(rows))


def tree_positions(trace: S.Trace) -> dict[int, tuple[float, int]]:
    """x: Blätter gleichmäßig, innere Knoten über der Mitte ihrer Kinder; y: Tiefe im Baum (Kanten ab der Wurzel)."""
    children: dict[int, list[int]] = {f.number: [] for f in trace.frames}
    depth = {1: 0}
    for f in trace.frames:
        if f.parent is not None:
            children[f.parent].append(f.number)
            depth[f.number] = depth[f.parent] + 1
    x: dict[int, float] = {}
    leaf = 0

    def place(n: int) -> float:
        nonlocal leaf
        if not children[n]:
            x[n] = float(leaf)
            leaf += 1
        else:
            values = [place(c) for c in children[n]]
            x[n] = (values[0] + values[-1]) / 2
        return x[n]

    place(1)
    return {n: (x[n], depth[n]) for n in x}


def edge_label(problem: MProblem, frame: S.Frame) -> str:
    if frame.closed is not None:
        return f"{problem.items[frame.closed]}: keine weitere"
    return option_label(problem, frame.via)


def build_tree(problem: MProblem, trace: S.Trace, current: int):
    """Suchbaum mit Abschluss-Kanten (gestrichelt); noch nicht erreichte Zustände blass."""
    pos = tree_positions(trace)
    fig = go.Figure()
    kinds = {S.SOLUTION: C.COLOR_SOLUTION, S.DEAD: C.COLOR_DEAD, S.OPEN: C.COLOR_OPEN}
    for f in trace.frames:
        if f.parent is None:
            continue
        (x0, y0), (x1, y1) = pos[f.parent], pos[f.number]
        reached = f.number <= current
        fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines", hoverinfo="skip", showlegend=False,
                                 line=dict(color="rgba(120,120,120,%s)" % (0.9 if reached else 0.2), width=2,
                                           dash="dash" if f.closed is not None else "solid")))
        fig.add_annotation(x=(x0 + x1) / 2, y=(y0 + y1) / 2, text=edge_label(problem, f), showarrow=False,
                           font=dict(size=11, color="#222"), bgcolor="rgba(255,255,255,0.88)",
                           opacity=1.0 if reached else 0.35)
    for f in trace.frames:
        reached = f.number <= current
        fig.add_trace(go.Scatter(
            x=[pos[f.number][0]], y=[pos[f.number][1]], mode="markers+text", text=[str(f.number)], textposition="middle center",
            textfont=dict(color="white", size=11), showlegend=False, hovertemplate=f"Zustand {f.number}<extra></extra>",
            marker=dict(size=24, color=kinds[f.kind], opacity=1.0 if reached else 0.25,
                        line=dict(color=C.COLOR_ITEM, width=4 if f.number == current else 0))))
    xs = [p[0] for p in pos.values()]
    fig.update_xaxes(visible=False, range=[min(xs) - 0.9, max(xs) + 0.9])
    fig.update_yaxes(visible=False, autorange="reversed")
    return _base(fig, height=90 + 62 * max(p[1] for p in pos.values()))


# --------------------------------------------------------------------------------------------- Bretter (alle Experimente)

def grid_cells(problem: MProblem, n_rows: int):
    """Für Matrix und Dienstplan: je Option die Zelle (Zeile, Spalte); die ersten `n_rows` Items sind die Zeilen."""
    return [(option[0], option[1] - n_rows) for option in problem.options]


def build_grid(row_names: list[str], col_names: list[str], available: set, chosen: set, cell_px: int = 40):
    """Brett: dunkelgrün mit Punkt = gewählt, blau = verfügbar, grau = nicht verfügbar."""
    z = [[2 if (r, c) in chosen else 1 if (r, c) in available else 0 for c in range(len(col_names))]
         for r in range(len(row_names))]
    colors = [C.COLOR_REMOVED, "rgba(76,120,168,0.45)", C.COLOR_CHOSEN]
    scale = []
    for k, color in enumerate(colors):
        scale += [[k / 3, color], [(k + 1) / 3, color]]
    words = {0: "nicht verfügbar", 1: "verfügbar", 2: "gewählt"}
    custom = [[words[v] for v in row] for row in z]
    fig = go.Figure(go.Heatmap(z=z, x=col_names, y=row_names, customdata=custom, zmin=-0.5, zmax=2.5, colorscale=scale,
                               showscale=False, xgap=3, ygap=3, hovertemplate="%{y}, %{x}: %{customdata}<extra></extra>"))
    for r, c in sorted(chosen):
        fig.add_annotation(x=col_names[c], y=row_names[r], text="●", showarrow=False, font=dict(color="white", size=15))
    fig.update_yaxes(autorange="reversed", type="category")
    fig.update_xaxes(side="top", type="category")
    return _base(fig, height=50 + cell_px * len(row_names))


# ------------------------------------------------------------------------------------- Experiment 2 und 3: Vergleichsbalken

def build_comparison(entries: list[dict]):
    """`entries`: {name, color, real (Knoten ohne Leer), total (Zweige bzw. Knoten mit Leer), aborted}. Log-Achse."""
    names = [e["name"] for e in entries]
    fig = go.Figure()
    for field, title, pattern in (("total", "Zweige (mit Abschlüssen bzw. Leer-Optionen)", ""),
                                  ("real", "Knoten ohne Leer-Optionen bzw. ohne Abschlüsse", "/")):
        fig.add_trace(go.Bar(
            x=names, y=[e[field] for e in entries], name=title,
            marker=dict(color=[e["color"] for e in entries], pattern_shape=pattern, opacity=1.0 if not pattern else 0.75),
            text=[("≥ " if e["aborted"] else "") + ev.fmt_int(e[field]) for e in entries], textposition="outside",
            hovertemplate="%{x}: %{y:,.0f}<extra></extra>", cliponaxis=False))
    top = max(max(e["total"], e["real"], 1) for e in entries)
    bottom = min(max(1, min(e["total"], e["real"])) for e in entries)
    fig.update_yaxes(type="log", title_text="Anzahl (logarithmisch)",
                     range=[math.log10(bottom) - 0.4, math.log10(top) + 0.35])
    fig.update_xaxes(type="category")
    return _base(fig, height=400, barmode="group")


# ------------------------------------------------------------------------------------------ Experiment 3: Reihe

def build_series(rows: list[dict], intervals: bool):
    """Je Zufalls-Seed: K2 geteilt durch M, in beiden Zählweisen; dazu K2 nach Item nummeriert (hohle Punkte)."""
    seeds = [str(r["seed"]) for r in rows]
    fig = go.Figure()
    series = [("K2 / M in Zweigen" if intervals else "K2 / M in Knoten", ev.branch_ratios(rows), C.COLOR_K2, "circle")]
    if intervals:
        series.append(("K2 / M in Knoten ohne Leer", ev.real_ratios(rows), C.COLOR_CHOSEN, "diamond"))
    series.append(("K2 nach Item nummeriert / M in " + ("Zweigen" if intervals else "Knoten"),
                   ev.branch_ratios(rows, "k2_item"), C.COLOR_K2_ITEM, "circle-open"))
    for name, values, color, symbol in series:
        fig.add_trace(go.Scatter(x=seeds, y=values, mode="markers", name=name, marker=dict(color=color, size=11, symbol=symbol),
                                 hovertemplate="Seed %{x}: %{y:.2f}<extra></extra>"))
    for name, values, color, _ in series[:2 if intervals else 1]:
        fig.add_hline(y=median(values), line=dict(color=color, width=1.5, dash="dot"))
    fig.add_hline(y=1.0, line=dict(color="#888", width=1))
    fig.update_xaxes(type="category", title_text="Zufalls-Seed (vorgerechnete Reihe)")
    top = max(max(v) for _, v, _, _ in series)
    fig.update_yaxes(title_text="Vielfaches von Algorithmus M", range=[0, top * 1.1])
    return _base(fig, height=380)


# ------------------------------------------------------------------------------------------ Experiment 4: Wahlregeln

def build_rule(knots: list[float], branches: list[float], labels: list[str], rule_name: str):
    """Je Instanz ein Punkt in beiden Zählweisen (verbunden), Median als Querstrich; 1,00 = wie die Grad-Regel."""
    fig = go.Figure()
    names = ["Knoten", "Zweige"]
    for k, z, label in zip(knots, branches, labels):
        fig.add_trace(go.Scatter(x=names, y=[k, z], mode="lines+markers", showlegend=False, name=label,
                                 line=dict(color="rgba(120,120,120,0.35)", width=1), marker=dict(color=C.COLOR_K2, size=10),
                                 hovertemplate=label + ", %{x}: %{y:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=names, y=[median(knots), median(branches)], mode="markers", name="Median",
                             marker=dict(symbol="line-ew", size=48, line=dict(color=C.COLOR_ITEM, width=4)),
                             hovertemplate="Median %{x}: %{y:.2f}<extra></extra>"))
    fig.add_hline(y=1.0, line=dict(color="#888", width=1, dash="dot"))
    values = knots + branches
    fig.update_yaxes(title_text=f"{rule_name} geteilt durch Grad", range=[min(0.8, min(values) - 0.1), max(1.2, max(values) * 1.08)])
    fig.update_xaxes(type="category")
    return _base(fig, height=380, showlegend=True)
