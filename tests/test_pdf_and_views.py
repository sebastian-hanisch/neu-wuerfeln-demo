"""PDF-Export und Abbildungen: Zeichen außerhalb von Latin-1, feste Achsen, Inhalt der Spuren."""

import re

import pytest

import nwu_constants as C
import nwu_daten as D
import nwu_evaluation as ev
import nwu_formulas as F
import nwu_pdf_export as P
import nwu_visualization as V


def test_latin1_ersetzt_zeichen_und_hochzahlen():
    assert P.latin1("„x“ – y ≤ 1,3 · 10⁻⁷ → √5 ±2 ä **fett**") == '"x" - y <= 1,3 · 10^-7 -> Wurzel 5 ±2 ä fett'


def test_pdf_wird_erzeugt_auch_mit_langen_verdikten():
    zeilen = [ev.satz_auswahlregel(), "1,3 · 10⁻⁷ ≤ ≥ → " * 30]
    daten = P.baue_pdf([("Familie", "Ring")], [("Neuziehungen", "21")], [("Abschnitt", zeilen)], [("x-Form", "50,00")])
    assert daten[:5] == b"%PDF-" and len(daten) > 1000


def achsen_fest(fig):
    layout = fig.to_dict()["layout"]
    return all(layout[k].get("fixedrange") for k in layout if re.fullmatch(r"[xy]axis\d*", k))


def test_ringbild_und_kacheln_zeigen_die_zustaende():
    fig = V.build_ring(10, {1, 2, 3}, 2, {3}, {0, 1})
    namen = {t.name: len(t.x) for t in fig.data if t.mode == "markers" and t.name}
    assert namen == {"erfüllt": 7, "verletzt": 2, "gerade zerbrochen": 1, "eben neu gewürfelt": 1} and achsen_fest(fig)
    kacheln = V.build_kacheln(1200, set(range(10)), None, set())
    assert kacheln.data[0].type == "scattergl" and len(kacheln.data[0].x) == 1190 and achsen_fest(kacheln)
    assert V.build_kacheln(20, set(), None, set()).data[0].type == "scatter"


def test_leiter_zeigt_fehlende_sprossen_als_text():
    le = ev.leiter("sat", F.zufalls_ksat(100, 200, 3, 1))
    zeilen = V.leiter_zeilen(le, None, None)
    assert [z["text"] for z in zeilen] == ["keine Zusage", "keine Zusage", "keine Zusage", "nicht berechnet"]
    mit = V.leiter_zeilen(ev.leiter("block", F.block(1)), 0.14, 0.01)
    assert mit[0]["text"] == "entfällt (keine Nachbarn)" and len(mit) == 5 and mit[-1]["fehler"] == pytest.approx(0.02)
    fig = V.build_leiter(mit)
    assert achsen_fest(fig) and len(fig.layout.annotations) == 5


def test_verteilung_und_wand_und_verlauf_haben_feste_achsen():
    fig = V.build_verteilung([0, 1, 1, 5], {"Zusage": 4.0, "Mittel": 1.75})
    assert list(fig.data[0].y) == [1, 2, 0, 0, 0, 1] and achsen_fest(fig)
    wand = V.build_wand({n: D.wand(n) for n in C.SAT_N}, 1000, 400, 2.7)
    assert {t.name for t in wand.data} == {f"n = {n}, {a}" for n in (100, 400) for a in ("Neuwürfeln", "Zufallslauf")}
    assert achsen_fest(wand) and len(V.build_wand({n: D.wand(n) for n in C.SAT_N}, 100, 400, 2.7).data) == 6
    assert achsen_fest(V.build_verlauf(([0, 1], [3, 0]), ([0, 2], [3, 0])))


def test_ausduennen_behaelt_anfang_und_ende():
    xs, ys = ev.ausduennen(list(range(100000, 0, -1)), 100)
    assert xs[0] == 0 and xs[-1] == 99999 and ys[-1] == 1 and len(xs) <= 102
    assert ev.ausduennen([5], 100) == ([0], [5])
    assert ev.ausduennen([3, 2, 1], 100) == ([0, 1, 2], [3, 2, 1])
