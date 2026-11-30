"""Ausblendbare Regler (KEPT): Permalink und Preset legen ihren Wert nur in KEPT ab, nie im Zustand des Reglers; sonst zeigt
der Regler später den Mindestwert, während die App mit dem gesetzten Wert rechnet (nur im Browser sichtbar; der Zustand ist hier
die prüfbare Invariante)."""

import pytest
from streamlit.testing.v1 import AppTest

import nwu_constants as C
import nwu_presets as P


def _load(module):
    import importlib

    import streamlit as st

    P_ = importlib.import_module(module)
    P_.load_permalink_settings()
    st.session_state["stale"] = sorted(k for k in P_.KEPT if k in st.session_state)
    st.session_state["kept"] = sorted(v for v in P_.KEPT.values() if v in st.session_state)


def _preset(module, name):
    import importlib

    import streamlit as st

    P_ = importlib.import_module(module)
    P_.apply_preset(name)
    st.session_state["stale"] = sorted(k for k in P_.KEPT if k in st.session_state)
    st.session_state["kept"] = sorted(v for v in P_.KEPT.values() if v in st.session_state)
    st.session_state["wirksam"] = [P_.wert_von(k) == P_.C.PRESETS[name][p] for p, k in P_.PRESET_KEYS.items() if k in P_.KEPT]
    for key in P_.KEPT:
        P_.seed_widget(key)
    st.session_state["seeded"] = [st.session_state[k] == st.session_state[v] for k, v in P_.KEPT.items()]


def test_permalink_schreibt_fuer_ausblendbare_regler_nur_kept():
    at = AppTest.from_function(_load, args=("nwu_presets",))
    for state_key, spec in P.SETTING_SPECS.items():
        if state_key in P.KEPT:
            at.query_params[spec.url_param] = str(spec.default)
    at.run()
    assert not at.exception
    assert at.session_state["stale"] == []
    assert at.session_state["kept"] == sorted(P.KEPT.values())


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_schreibt_nur_kept_und_seed_widget_stellt_wieder_her(name):
    at = AppTest.from_function(_preset, args=("nwu_presets", name))
    at.run()
    assert not at.exception
    assert at.session_state["stale"] == []
    assert at.session_state["kept"] == sorted(P.KEPT.values())
    assert all(at.session_state["wirksam"]) and all(at.session_state["seeded"])


def test_budget_optionen_und_permalink_text():
    assert P.budget_optionen(100) == (10, 100, 1000) and P.budget_optionen(1600) == (10, 100)
    spec = P.SETTING_SPECS["ring_m_slider"]
    assert P.aus_text(spec, "500") == C.RING_M_MAX and P.aus_text(spec, "x") is None
    wahl = P.SETTING_SPECS["sat_mn_select"]
    assert P.aus_text(wahl, "2.7") == 2.7 and P.aus_text(wahl, "2.5") is None and P.aus_text(wahl, "nan") is None
