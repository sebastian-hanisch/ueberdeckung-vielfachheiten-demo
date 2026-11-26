"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Buttons. Die Regler stehen bei den
Experimenten; die Presets setzen sie alle."""

import random
from dataclasses import dataclass

import streamlit as st

import vfh_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


def parse_bool(raw) -> bool:
    text = str(raw).strip().lower()
    if text in ("1", "true"):
        return True
    if text in ("0", "false"):
        return False
    raise ValueError(raw)


_DEFAULT = C.PRESETS["Handbeispiel 3 Personen"]


def _spec(url_param, caster, key, lo=None, hi=None, choices=None):
    return SettingSpec(url_param, caster, _DEFAULT[key], lo, hi, tuple(choices) if choices is not None else None)


E1_STEP_MAX = 10  # Zustände des Handbeispiels (Start plus 9 Zweige)

SETTING_SPECS = {
    "e1_step": _spec("schritt", int, "e1_step", 1, E1_STEP_MAX),
    "e2": _spec("aufgabe", str, "e2", choices=C.E2_TASKS),
    "e2_seed": _spec("seed2", int, "e2_seed", 0, C.SEED_MAX),
    "e2_opp": _spec("gegner", str, "e2_opp", choices=C.OPPONENTS),
    "e3_p": _spec("p", int, "e3_p", C.P_MIN, C.P_MAX),
    "e3_d": _spec("d", int, "e3_d", C.D_MIN, C.D_MAX),
    "e3_k": _spec("k", int, "e3_k", C.K_MIN, C.K_MAX),
    "e3_low": _spec("u", int, "e3_low", C.LOW_MIN, C.LOW_MAX),
    "e3_high": _spec("v", int, "e3_high", C.HIGH_MIN, C.HIGH_MAX),
    "e3_free": _spec("frei", int, "e3_free", choices=C.P_FREE_CHOICES),
    "e3_rest": _spec("ruhe", parse_bool, "e3_rest"),
    "e3_seed": _spec("seed", int, "e3_seed", 0, C.SEED_MAX),
    "e4_rule": _spec("regel", str, "e4_rule", choices=C.E4_RULES),
    "e4_unit": _spec("einheit", str, "e4_unit", choices=C.E4_UNITS),
    "e4_family": _spec("reihe", str, "e4_family", choices=C.E4_FAMILIES),
}
PRESET_KEYS = {key: key for key in SETTING_SPECS}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse_value(spec: SettingSpec, raw):
    """Ein Wert aus der Adresszeile: umgewandelt, auf die Grenzen begrenzt; ungültig -> None."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None and value not in spec.choices:
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel in alle Experimente laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed(state_key):
    st.session_state[state_key] = random.randint(0, C.SEED_MAX)
