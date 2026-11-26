"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; Permalink-Begrenzen."""

import pytest

import vfh_aufgaben as T
import vfh_constants as C
import vfh_presets as P
from vfh_instanzen import plan_moeglich


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_bounds_and_choices():
    for name, preset in C.PRESETS.items():
        for key, value in preset.items():
            spec = P.SETTING_SPECS[key]
            if spec.choices is not None:
                assert value in spec.choices, (name, key)
            if spec.lo is not None:
                assert spec.lo <= value <= spec.hi, (name, key)


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS))
    assert all(C.PRESETS[first][k] == spec.default for k, spec in P.SETTING_SPECS.items())


def test_every_preset_roster_is_possible():
    for name, preset in C.PRESETS.items():
        spec = T.custom_spec(preset["e3_p"], preset["e3_d"], preset["e3_k"], preset["e3_low"], preset["e3_high"],
                             preset["e3_free"], preset["e3_rest"])
        assert plan_moeglich(spec), name


@pytest.mark.parametrize("name, family", [("Matrix 4×4, Summe 2", "d44"), ("Dienstplan 5×5, genau 3", "d55g"),
                                          ("Dienstplan 5×5, 2 bis 4", "d55i"), ("Dienstplan 6×7 ohne Folgetage", "d67r")])
def test_roster_presets_have_a_precomputed_series(name, family):
    p = C.PRESETS[name]
    spec = T.custom_spec(p["e3_p"], p["e3_d"], p["e3_k"], p["e3_low"], p["e3_high"], p["e3_free"], p["e3_rest"])
    assert T.matching_family(spec) == family


def test_permalink_values_are_clamped_and_checked():
    spec = P.SETTING_SPECS["e3_p"]
    assert P.parse_value(spec, "99") == C.P_MAX and P.parse_value(spec, "-3") == C.P_MIN and P.parse_value(spec, "x") is None
    assert P.parse_value(P.SETTING_SPECS["e2"], "m99") is None and P.parse_value(P.SETTING_SPECS["e2"], "m43") == "m43"
    assert P.parse_value(P.SETTING_SPECS["e3_free"], "65") is None and P.parse_value(P.SETTING_SPECS["e3_free"], "60") == 60
    assert P.parse_value(P.SETTING_SPECS["e3_rest"], "True") is True
    assert P.parse_value(P.SETTING_SPECS["e3_rest"], "0") is False
    assert P.parse_value(P.SETTING_SPECS["e3_rest"], "ja") is None
    assert P.parse_value(P.SETTING_SPECS["e1_step"], "99") == P.E1_STEP_MAX
    assert len({spec.url_param for spec in P.SETTING_SPECS.values()}) == len(P.SETTING_SPECS)
