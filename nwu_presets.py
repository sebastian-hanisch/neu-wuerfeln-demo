"""Permalink (Begrenzen und Einrasten), Presets, Zufalls-Seed-Button und die Pflege ausblendbarer Regler.

Die beiden Ring-Regler sind nur bei der Familie „Ring“ sichtbar. Streamlit verwirft den Zustand eines Reglers, der in
einem Lauf nicht gezeichnet wird; deshalb steht ihr zuletzt gewählter Wert in einem eigenen Schlüssel (KEPT)."""

import random
from dataclasses import dataclass

import streamlit as st

import nwu_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    wahl: tuple | None = None


SETTING_SPECS = {
    "familie_select": SettingSpec("familie", str, "ring", wahl=tuple(C.FAMILIEN)),
    "ring_m_slider": SettingSpec("m", int, C.RING_M_DEFAULT, C.RING_M_MIN, C.RING_M_MAX),
    "vorzeichen_radio": SettingSpec("vz", str, "gegen", wahl=tuple(C.VORZEICHEN_NAMEN)),
    "regel_radio": SettingSpec("regel", str, "zufall", wahl=tuple(C.REGEL_NAMEN)),
    "seed_input": SettingSpec("seed", int, C.SEED_DEFAULT, 0, C.SEED_MAX),
    "sat_n_select": SettingSpec("n", int, C.SAT_N_DEFAULT, wahl=C.SAT_N),
    "sat_mn_select": SettingSpec("mn", float, C.SAT_DICHTE_DEFAULT, wahl=C.SAT_DICHTEN),
    "budget_select": SettingSpec("budget", int, C.BUDGET_DEFAULT, wahl=C.BUDGETS),
}
PRESET_KEYS = {"familie": "familie_select", "ring_m": "ring_m_slider", "vorzeichen": "vorzeichen_radio", "regel": "regel_radio",
               "seed": "seed_input", "sat_n": "sat_n_select", "sat_mn": "sat_mn_select", "budget": "budget_select"}
KEPT = {key: f"_kept_{key}" for key in ("ring_m_slider", "vorzeichen_radio")}


def budget_optionen(n: int) -> tuple[int, ...]:
    """1000*m gibt es nur für kleinere n."""
    return tuple(b for b in C.BUDGETS if b < 1000 or n < C.BUDGET_OHNE_1000_AB_N)


def budget_anpassen():
    """Vor dem Zeichnen des Budget-Reglers: eine Wahl, die es für dieses n nicht gibt, auf das nächstkleinere Budget setzen."""
    n = st.session_state.get("sat_n_select", C.SAT_N_DEFAULT)
    optionen = budget_optionen(n)
    if st.session_state.get("budget_select", C.BUDGET_DEFAULT) not in optionen:
        st.session_state["budget_select"] = optionen[-1]


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in KEPT and state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Vor dem Zeichnen eines ausblendbaren Reglers: fehlt sein Zustand, kommt der zuletzt gewählte (oder der Standard-) Wert."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def merke(state_key, wert):
    """Nach dem Zeichnen: den gewählten Wert eines ausblendbaren Reglers aufheben."""
    st.session_state[KEPT[state_key]] = wert


def wert_von(state_key):
    """Aktueller Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    spec = SETTING_SPECS[state_key]
    if state_key in st.session_state:
        return st.session_state[state_key]
    return st.session_state.get(KEPT.get(state_key, state_key), spec.default)


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def aus_text(spec: SettingSpec, text: str):
    """Wert aus der Adresszeile: auf die Reglergrenzen begrenzt bzw. nur eine erlaubte Wahl; sonst None."""
    try:
        value = spec.caster(text)
    except (ValueError, TypeError):
        return None
    if spec.wahl is not None:
        return value if value in spec.wahl else None
    if isinstance(value, float) and value != value:
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = aus_text(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[KEPT.get(state_key, state_key)] = value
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
        if state_key in KEPT:
            st.session_state[KEPT[state_key]] = C.PRESETS[name][key]
            st.session_state.pop(state_key, None)
        else:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None."""
    for name, preset in C.PRESETS.items():
        if all(wert_von(state_key) == preset[key] for key, state_key in PRESET_KEYS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
