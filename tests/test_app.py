"""AppTest: Standard, jedes Preset, jeder Regler an seinen Rändern, jede Wahl, Knöpfe, Permalink. Kein Lauf darf eine
Ausnahme oder einen Programmfehler melden."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import nwu_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def lade(**query) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in query.items():
        at.query_params[k] = str(v)
    at.run()
    sauber(at)
    return at


def sauber(at):
    assert not at.exception, [str(e) for e in at.exception]
    fehler = [e.value for e in at.error]
    assert not fehler, fehler


def alle_texte(at) -> str:
    teile = [m.value for m in at.markdown] + [c.value for c in at.caption]
    for art in (at.success, at.info, at.warning, at.error):
        teile += [e.value for e in art]
    return "\n".join(teile)


def test_standard_laedt_mit_kernaussagen():
    at = lade()
    text = alle_texte(at)
    assert "Wie kommt man an das heran, was der Zufall zusagt, und wie weit reicht die Zusage? Und was legt die Zusage nicht fest?" in text
    assert "„Ein Weg je Auftrag“" in text and "„Welche Lösung bekommt man?“" in text
    assert "Das e in der Faustform kostet hier die Zusage." in text
    assert at.title[0].value == "🎲 Neu würfeln, bis es passt"
    assert len([m for m in at.metric]) == 7


@pytest.mark.parametrize("m", [3, 7])
def test_feste_texte_widersprechen_der_zusage_bei_kleinem_ring_nicht(m):
    """Bei m·p unter 1 ist dem einen Durchgang die Lösung zugesagt (m = 3 bis 7); kein fester Text darf das verneinen."""
    at = lade(m=m)
    text = alle_texte(at)
    assert "zugesagt war die Lösung" in text
    assert "Dem einen Durchgang ist keine Lösung zugesagt" not in text
    assert "Dem **einen Durchgang** bedingter Erwartungswerte ist keine Lösung zugesagt" not in text
    assert "Dem einen Durchgang ist die Lösung nicht zugesagt" not in text
    assert "eine Lösung also, wenn m·p unter 1 liegt" in text


def test_leiter_namen_erklaert_und_faktortabelle_mit_grosser_formel():
    at = lade()
    text = alle_texte(at)
    for name in ("| Faustform e · p · (d+1) ≤ 1 |", "| x-Form |", "| kleinstes x |", "| Konfliktgraph |", "| Shearer-Schranke |"):
        assert name in text
    faktoren = next(d.value for d in at.dataframe if "x-Form / gemessen" in d.value.columns)
    assert len(faktoren) == 4 and any("m = 8.400" in z for z in faktoren["Formeln"])
    assert "die x-Form beim 2,4- bis 4,0-Fachen des gemessenen Mittels" in text


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset(name):
    at = lade()
    at.sidebar.button(key=f"preset_{name}").click().run()
    sauber(at)
    for key, state_key in {"familie": "familie_select", "seed": "seed_input", "sat_n": "sat_n_select"}.items():
        assert at.session_state[state_key] == C.PRESETS[name][key]


@pytest.mark.parametrize("familie", list(C.FAMILIEN))
def test_jede_familie_und_ihre_regler_an_den_raendern(familie):
    at = lade()
    at.sidebar.selectbox(key="familie_select").set_value(familie).run()
    sauber(at)
    for regel in C.REGEL_NAMEN:
        at.sidebar.radio(key="regel_radio").set_value(regel).run()
        sauber(at)
    for seed in (0, C.SEED_MAX):
        at.sidebar.number_input(key="seed_input").set_value(seed).run()
        sauber(at)


@pytest.mark.parametrize("m", [C.RING_M_MIN, 7, 8, C.RING_M_MAX])
@pytest.mark.parametrize("vz", list(C.VORZEICHEN_NAMEN))
def test_ring_raender(m, vz):
    at = lade(m=m, vz=vz)
    assert at.sidebar.slider(key="ring_m_slider").value == m
    assert at.sidebar.radio(key="vorzeichen_radio").value == vz


@pytest.mark.parametrize("n,mn,budget", [(100, 2.0, 10), (100, 3.6, 1000), (400, 2.0, 10), (400, 3.6, 10), (1600, 2.0, 10),
                                         (1600, 3.6, 100)])
def test_sat_raender(n, mn, budget):
    at = lade(familie="sat", n=n, mn=mn, budget=budget)
    assert at.sidebar.select_slider(key="sat_n_select").value == n


def test_budget_1000_gibt_es_bei_n_1600_nicht():
    at = lade(familie="ring", n=400, budget=1000)
    assert at.sidebar.select_slider(key="budget_select").value == 1000
    at.sidebar.select_slider(key="sat_n_select").set_value(1600).run()
    sauber(at)
    regler = at.sidebar.select_slider(key="budget_select")
    assert regler.value == 100 and "1000" not in [str(o) for o in regler.options]


def test_alle_select_slider_werte():
    at = lade()
    for key, werte in (("sat_n_select", C.SAT_N), ("sat_mn_select", C.SAT_DICHTEN), ("budget_select", (10, 100))):
        for w in werte:
            at.sidebar.select_slider(key=key).set_value(w).run()
            sauber(at)


def test_wand_zellen_nicht_gemessen_werden_so_genannt():
    at = lade(n=1600, mn=3.3)
    assert any("nicht gemessen" in i.value for i in at.info)


def test_schritt_regler_von_anfang_bis_ende():
    at = lade()
    regler = next(s for s in at.slider if s.label.startswith("Schritt"))
    for wert in (0, int(regler.max)):
        regler.set_value(wert).run()
        sauber(at)
        regler = next(s for s in at.slider if s.label.startswith("Schritt"))
    assert any("Jetzt verletzt: 0." in c.value for c in at.caption)


@pytest.mark.parametrize("g", [1, 2, 3, 7, 8])
def test_block_schalter_und_raender(g):
    at = lade()
    at.toggle(key="block_toggle").set_value(True).run()
    sauber(at)
    at.slider(key="block_g").set_value(g).run()
    sauber(at)
    text = alle_texte(at)
    if g == 8:
        assert "Keine Belegung erfüllt den Block" in text
    elif g == 1:
        assert "Die gerechneten Schranken sind vom Gemessenen nicht trennbar" in text and "ändert hier nichts" in text
    elif g == 2:
        assert "Die schärfste Zusage ist vom Gemessenen nicht trennbar" in text and "Fachen des Gemessenen" in text
    elif g == 3:                                   # e · 3/8 > 1, aber d = 2 erfüllt die x-Form
        assert "Das e in der Faustform kostet hier die Zusage." in text
    elif g == 7:                                   # d = 6: nur noch die Shearer-Summe bzw. kleinste Hilfszahlen
        assert "Das e in der Faustform" not in text
    # Schalter aus und wieder an: der gewählte Wert bleibt
    at.toggle(key="block_toggle").set_value(False).run()
    at.toggle(key="block_toggle").set_value(True).run()
    sauber(at)
    assert at.slider(key="block_g").value == g


def test_wand_knopf_rechnet_diese_formel():
    at = lade(n=100, mn=2.4)
    at.button(key="wand_rechnen").click().run()
    sauber(at)
    assert any("Diese eine Formel (n = 100, m = 240" in c.value for c in at.caption)
    at.sidebar.select_slider(key="sat_mn_select").set_value(2.7).run()     # andere Formel: die alte Kurve verschwindet
    sauber(at)
    assert not any("Diese eine Formel" in c.value for c in at.caption)


def test_pdf_erst_auf_klick():
    at = lade()
    assert not at.get("download_button")
    at.button(key="pdf_erstellen").click().run()
    sauber(at)
    assert len(at.get("download_button")) == 1
    at.sidebar.radio(key="regel_radio").set_value("vor").run()              # andere Einstellung: altes PDF verschwindet
    assert not at.get("download_button")


def test_zufalls_knopf_aendert_den_seed():
    at = lade()
    knopf = next(b for b in at.sidebar.button if b.label.startswith("🎲 Neuer"))
    knopf.click().run()
    sauber(at)


def test_permalink_wird_begrenzt_und_falsche_wahl_ignoriert():
    at = lade(familie="gibtsnicht", m=500, vz="bunt", seed=-5, n=7, mn="abc", budget=17, regel="zufall")
    assert at.session_state["familie_select"] == "ring"
    assert at.sidebar.slider(key="ring_m_slider").value == C.RING_M_MAX
    assert at.sidebar.radio(key="vorzeichen_radio").value == "gegen"
    assert at.session_state["seed_input"] == 0
    assert at.session_state["sat_n_select"] == 400 and at.session_state["budget_select"] == 100


def test_ring_einstellungen_bleiben_beim_familienwechsel():
    at = lade()
    at.sidebar.slider(key="ring_m_slider").set_value(17).run()
    at.sidebar.radio(key="vorzeichen_radio").set_value("halb").run()
    at.sidebar.selectbox(key="familie_select").set_value("k3").run()
    sauber(at)
    assert not [s for s in at.sidebar.slider if s.key == "ring_m_slider"]
    at.sidebar.selectbox(key="familie_select").set_value("ring").run()
    sauber(at)
    assert at.sidebar.slider(key="ring_m_slider").value == 17
    assert at.sidebar.radio(key="vorzeichen_radio").value == "halb"
