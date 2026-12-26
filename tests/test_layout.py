"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben,
keine Reiter, Reihenfolge der Abschnitte.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler aus SETTING_SPECS mit dem Preset). Ein Test stellt
sicher, dass wirklich JEDER Regler der Seitenleiste dort steht."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import nwu_constants as C
import nwu_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    """Button-Typ je Preset-Name (die Preset-Buttons der Seitenleiste)."""
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


# Neue Werte, die mit dem Standard-Preset zusammen KEIN anderes Preset ergeben (sonst wäre zu Recht dieses hervorgehoben)
OHNE_PRESET = {"familie_select": "k5", "ring_m_slider": 50}


def _anderer_wert(state_key, spec, wert):
    if state_key in OHNE_PRESET:
        return OHNE_PRESET[state_key]
    if spec.wahl is not None:
        return next(w for w in spec.wahl if w != wert)
    return spec.hi if wert != spec.hi else spec.lo


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_keine_reiter_und_abschnitte_untereinander_in_dieser_reihenfolge():
    at = _app()
    assert not at.tabs
    ueberschriften = [m.value for m in at.markdown if m.value.startswith("## ")] + [s.value for s in at.subheader]
    assert ueberschriften[:2] == ["## 🎯 Das Blatt und die kaputten Stellen", "## ❓ Kernfrage: Alles neu würfeln oder nur die kaputten Stellen?"]
    assert [s.value for s in at.subheader] == ["⚖️ Ginge es auch ohne Zufall?", "📏 Wie viel verspricht die Zusage?",
                                              "🧱 Jenseits der Bedingung", "🚧 Wo die Annahmen enden"]
    namen = [e.label for e in at.expander]
    assert namen[:2] == ["💬 In einfachen Worten", "So funktioniert Neu würfeln"] and namen[-1] == "📐 Mathematische Formulierung"


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    fehlt = schluessel - set(P.SETTING_SPECS)
    assert not fehlt, f"Regler {sorted(fehlt)} fehlen in SETTING_SPECS"
    assert schluessel == set(P.SETTING_SPECS)    # beim Standard (Ring) sind alle Regler zu sehen


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    spec = P.SETTING_SPECS[state_key]
    regler = _regler(at, state_key)
    regler.set_value(_anderer_wert(state_key, spec, regler.value)).run()
    assert not at.exception
    assert "primary" not in _typen(at).values()
    name = next(iter(C.PRESETS))
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"


def test_andere_familie_ohne_ringregler_markiert_das_passende_preset():
    """Die Familie k3 mit sonst lauter Standardwerten ist genau das Preset „Nur die schärferen Formen“."""
    at = _app()
    at.sidebar.selectbox(key="familie_select").set_value("k3").run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == ["Nur die schärferen Formen"]


def test_regler_ohne_wirkung_sind_ausgeblendet():
    """Die Ring-Regler gibt es nur beim Ring; die 3-SAT-Regler wirken immer im Abschnitt „Jenseits der Bedingung“."""
    at = _app()
    at.sidebar.selectbox(key="familie_select").set_value("k5").run()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert "ring_m_slider" not in schluessel and "vorzeichen_radio" not in schluessel
    assert {"sat_n_select", "sat_mn_select", "budget_select"} <= schluessel
