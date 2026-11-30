"""Verdikte als reine Funktionen: jeder Zweig an handgesetzten Werten, dazu Raster über die Reglerstellungen, auf denen jede
Aussage zu den berechneten Größen passen muss."""

import math
import re
from dataclasses import replace
from fractions import Fraction

import pytest

import nwu_bounds as G
import nwu_constants as C
import nwu_daten as D
import nwu_evaluation as ev
import nwu_exact as X
import nwu_formulas as F

# ---------------------------------------------------------------- Zahlenschreibweise

def test_zahlen_deutsch():
    assert ev.zahl(1234.5) == "1.234,50" and ev.ganz(7500000) == "7.500.000" and ev.zahl(0.5, 3) == "0,500"
    assert ev.gross(1.33e-7) == "1,3 · 10⁻⁷" and ev.gross(7.5e6) == "7.500.000" and ev.gross(1.5e9) == "1,5 · 10⁹"
    assert ev.gross(0) == "0" and ev.gross(float("inf")) == "unendlich" and ev.gross(2745.2) == "2.745"
    assert ev.gross(52.3) == "52,3" and ev.gross(0.28) == "0,28" and ev.gross(0.019) == "0,0190" and ev.gross(1.22) == "1,22"
    assert ev.anzahl(1, "Klausel", "Klauseln") == "1 Klausel" and ev.anzahl(2, "Klausel", "Klauseln") == "2 Klauseln"


# ---------------------------------------------------------------- E1

E1_BASIS = ev.E1("ring", 200, 100, 3, "exakt", 1e-7, 20.0, "exakt", 15, True, 0, 100000, 23.6)


def kopf(zeilen):
    return zeilen[0][1]


def test_e1_faktor_handrechnung():
    alles, nur, faktor = ev.faktor_werte(E1_BASIS)
    assert alles == pytest.approx(200 / 1e-7) and nur == 260 and faktor == pytest.approx(200 / 1e-7 / 260)
    zeilen = ev.verdikt_e1(E1_BASIS)
    assert len(zeilen) == 1 and zeilen[0][0] == "success"
    assert "im Mittel das 7.692.308-Fache" in kopf(zeilen) and "2,0 · 10⁹ gegen 260,0 Werte" in kopf(zeilen) and "exakter Erwartungswert" in kopf(zeilen)


def test_e1_gemessen_und_genaehert():
    z = ev.verdikt_e1(replace(E1_BASIS, familie="k5", versuch_art="genaehert", p_versuch=0.022, e_art="gemessen"))
    assert "zieht genähert das" in kopf(z) and "Mittel aus 2.000 Läufen" in kopf(z) and "im Mittel das" not in kopf(z)


def test_e1_sat_hat_vorrang_und_zeigt_keinen_faktor():
    z = ev.verdikt_e1(replace(E1_BASIS, familie="sat", versuch_art="keine", p_versuch=None, e_neuziehungen=None, zusage=None))
    assert "weder einen Faktor noch eine Wahrscheinlichkeit je Formel" in kopf(z) and "-Fache" not in kopf(z)


def test_e1_versuch_gelingt_oft_ist_kein_effekt_und_hat_vorrang_vor_union_bound():
    z = ev.verdikt_e1(replace(E1_BASIS, m=3, n=6, p_versuch=0.625))
    assert z[0] == ("info", "Ein Versuch, alles neu zu würfeln, gelingt hier mit Wahrscheinlichkeit 0,625; dafür braucht es das Lemma nicht.")
    assert "dafür braucht es" in kopf(ev.verdikt_e1(replace(E1_BASIS, p_versuch=0.5)))          # Grenze inklusive
    assert "dafür braucht es" not in kopf(ev.verdikt_e1(replace(E1_BASIS, p_versuch=0.4999)))


def test_e1_union_bound_unter_eins():
    z = ev.verdikt_e1(replace(E1_BASIS, m=7, n=14, p_versuch=0.33))
    assert "Union Bound" in kopf(z) and "0,875" in kopf(z)
    assert "Union Bound" not in kopf(ev.verdikt_e1(replace(E1_BASIS, m=8, n=16, p_versuch=0.28)))   # m·p = 1 zählt nicht als unter 1


def test_e1_zusatz_lauf_ueber_zusage():
    z = ev.verdikt_e1(replace(E1_BASIS, schritte=24))
    assert len(z) == 2 and "Dieser Lauf lag mit 24 Neuziehungen über der Zusage aus Satz 1.2 oder 6.1 (23,60)" in z[1][1]
    assert len(ev.verdikt_e1(replace(E1_BASIS, schritte=23))) == 1
    assert len(ev.verdikt_e1(replace(E1_BASIS, schritte=100, zusage=None))) == 1


def test_e1_zusatz_budget_erschoepft():
    z = ev.verdikt_e1(replace(E1_BASIS, geloest=False, rest=1, budget=500, schritte=500))
    assert z[-1] == ("warning", "Nach 500 Neuziehungen noch 1 Klausel verletzt; das heißt nicht „unlösbar“.")


# ---------------------------------------------------------------- E2

OHNE = ev.OhneZufall(True, 0, 0, 2, True)
E2_BASIS = ev.E2("ring", 100, 3, OHNE, True, 20, True, 15, (20.7, 0.1, 16.2, 0.1, 4.5, 0.1), False)


def texte(zeilen):
    return " | ".join(t for _, t in zeilen)


def test_e2_zuordnung_mit_hall_zusatz():
    z = ev.verdikt_zuordnung(E2_BASIS)
    assert z[0] == "success" and "Diese Formel löst auch eine feste Zuordnung ohne Zufall" in z[1] and "jede solche Formel" in z[1]
    viele = ev.verdikt_zuordnung(replace(E2_BASIS, ohne=replace(OHNE, max_vorkommen=4)))
    assert "jede solche Formel" not in viele[1]
    grenze = ev.verdikt_zuordnung(replace(E2_BASIS, ohne=replace(OHNE, max_vorkommen=3)))       # höchstens k inklusive
    assert "jede solche Formel" in grenze[1]


def test_e2_keine_zuordnung():
    ohne = replace(OHNE, zuordnung=False, zuordnung_rest=None)
    assert ev.verdikt_zuordnung(replace(E2_BASIS, ohne=ohne))[1] == "Eine Zuordnung gibt es hier nicht."
    mehr = ev.verdikt_zuordnung(replace(E2_BASIS, ohne=ohne, mehr_klauseln_als_variablen=True))
    assert mehr[1] == "Eine Zuordnung gibt es hier nicht. Es gibt mehr Klauseln als Variablen."


def test_e2_durchgang_geloest_mit_und_ohne_zusage_auf_loesung():
    z = ev.verdikt_durchgang(E2_BASIS)
    assert "Der Schätzer sagte nur höchstens 12 verletzte Klauseln zu." in z[1] and "in jeder Reihenfolge" in z[1]
    klein = ev.verdikt_durchgang(replace(E2_BASIS, m=3, ohne=replace(OHNE, private_variable=False)))
    assert klein[1] == "Ein Durchgang bedingter Erwartungswerte hat die Formel gelöst; zugesagt war die Lösung."
    eins = ev.verdikt_durchgang(replace(E2_BASIS, m=8))                     # Schätzer genau 1: keine Lösung zugesagt
    assert "höchstens 1 verletzte Klausel zu." in eins[1]


def test_e2_durchgang_scheitert_und_neuwuerfeln_loest():
    d = replace(E2_BASIS, ohne=replace(OHNE, durchgang_rest=1))
    assert ev.verdikt_durchgang(d) == ("warning", "Ein Durchgang lässt 1 Klausel verletzt. Neuwürfeln löst die Formel.")
    assert ev.verdikt_durchgang(replace(d, neu_geloest=False))[1] == "Ein Durchgang lässt 1 Klausel verletzt."


def test_e2_durchgang_ueber_der_zusage_ist_programmfehler():
    art, text = ev.verdikt_durchgang(replace(E2_BASIS, ohne=replace(OHNE, durchgang_rest=13)))
    assert art == "error" and "Programmfehler" in text
    assert ev.verdikt_durchgang(replace(E2_BASIS, ohne=replace(OHNE, durchgang_rest=12)))[0] == "warning"


@pytest.mark.parametrize("neu_s,lauf_s,muster", [(20, 15, "weniger Schritte als das Neuwürfeln (15 gegen 20)"),
                                                  (15, 20, "mehr Schritte als das Neuwürfeln (20 gegen 15)"),
                                                  (7, 7, "gleich viele Schritte (7)")])
def test_e2_beide_geloest(neu_s, lauf_s, muster):
    assert muster in ev.verdikt_zufall(replace(E2_BASIS, neu_schritte=neu_s, lauf_schritte=lauf_s))[1]


def test_e2_nur_eines_oder_keines():
    assert ev.verdikt_zufall(replace(E2_BASIS, neu_geloest=False))[1] == "Im Budget löste nur der Zufallslauf."
    assert ev.verdikt_zufall(replace(E2_BASIS, lauf_geloest=False))[1] == "Im Budget löste nur Neuwürfeln."
    keins = replace(E2_BASIS, neu_geloest=False, lauf_geloest=False, ohne=ev.OhneZufall(False, None, 4, 12, False))
    assert ev.verdikt_zufall(keins)[1] == "Kein Zufallsverfahren hat im Budget gelöst. Ob die Formel lösbar ist, ist offen."
    # löst der Durchgang oder die Zuordnung, ist die Lösbarkeit nicht offen
    assert "offen" not in ev.verdikt_zufall(replace(keins, ohne=ev.OhneZufall(False, None, 0, 12, False)))[1]
    assert "offen" not in ev.verdikt_zufall(replace(keins, ohne=ev.OhneZufall(True, 0, 4, 12, False)))[1]


@pytest.mark.parametrize("diff,se,erwartet", [(4.5, 0.1, "der Zufallslauf braucht weniger"), (-4.5, 0.1, "das Neuwürfeln braucht weniger"),
                                              (0.2, 0.1, "nicht trennbar"), (-0.2, 0.1, "nicht trennbar"), (0.0, 0.0, "nicht trennbar"),
                                              (0.201, 0.1, "der Zufallslauf braucht weniger")])
def test_e2_mittel_relation(diff, se, erwartet):
    assert erwartet in ev.mittel_relation(diff, se)


def test_e2_mittel_zeile():
    z = ev.verdikt_mittel(E2_BASIS)[1]
    assert "Zufallslauf 16,20 ± 0,10" in z and "Neuwürfeln 20,70 ± 0,10" in z and "zieht 3 Werte" in z and "k = 5" not in z
    k5 = ev.verdikt_mittel(replace(E2_BASIS, familie="k5", k=5), (6.1, 7.1))[1]
    assert "k = 5, 7 und 9" in k5 and "6,1 bis 7,1 % weniger" in k5
    assert ev.verdikt_mittel(replace(E2_BASIS, mittel=None)) is None
    assert len(ev.verdikt_e2(replace(E2_BASIS, mittel=None))) == 3 and len(ev.verdikt_e2(E2_BASIS)) == 4


# ---------------------------------------------------------------- E3

def leiter(e=False, x=None, je=None, ko=None, sh=None, extremal=False, unmoeglich=False, status=None, k=3, d=2, m=100):
    def s(wert):
        return G.Schranke("da", wert) if wert is not None else G.Schranke("keine")
    sprossen = {"x": s(x), "x_je": s(je), "konflikt": s(ko), "shearer": s(sh)}
    for form, st in (status or {}).items():
        sprossen[form] = G.Schranke(st)
    return ev.Leiter(k, m, d, e, sprossen, extremal, unmoeglich)


def e3(le, mittel=10.0, se=0.1):
    return ev.E3(le, mittel, se)


def test_e3_fall_1_e_form():
    z = ev.hauptzeile_e3(e3(leiter(e=True, x=28.0, je=16.0, ko=11.0, sh=None)))
    assert z == ("success", "Die Zusage reicht je nach Form vom 1,10- bis zum 2,80-Fachen des Gemessenen.")
    gleich = ev.hauptzeile_e3(e3(leiter(e=True, je=11.0, ko=11.0, sh=11.0)))
    assert gleich[1] == "Jede gerechnete Form sagt hier das 1,10-Fache des Gemessenen zu."
    assert "Faustform" in ev.hauptzeile_e3(e3(leiter(e=True, x=1.0), None, None))[1]


@pytest.mark.parametrize("kleinste,groesste", [(10.0, 28.0), (9.9, 28.0), (10.2, 28.0)])
def test_e3_schaerfste_zusage_nicht_trennbar(kleinste, groesste):
    """Mittel 10, Standardfehler 0,1: Eine Schranke innerhalb von 2 Standardfehlern ergibt kein Vielfaches."""
    art, text = ev.hauptzeile_e3(e3(leiter(e=True, x=groesste, je=kleinste)))
    assert art == "success"
    assert text == ("Die schärfste Zusage ist vom Gemessenen nicht trennbar (2 Standardfehler); die gröbste liegt beim "
                    "2,80-Fachen des Gemessenen.")


def test_e3_alle_zusagen_nicht_trennbar_und_mittel_ueber_der_kleinsten():
    alle = ev.hauptzeile_e3(e3(leiter(e=True, je=10.0, ko=10.1, sh=9.9)))
    assert alle[0] == "success" and "Die gerechneten Schranken sind vom Gemessenen nicht trennbar" in alle[1]
    art, text = ev.hauptzeile_e3(e3(leiter(e=True, x=28.0, je=9.7)))        # 3 Standardfehler unter dem Mittel
    assert art == "info" and "über der kleinsten gerechneten Schranke" in text and "Fache" not in text
    assert ev.zeile_ueber_schranke(e3(leiter(e=True, x=28.0, je=9.7))) is not None     # die angekündigte Einordnung steht da


@pytest.mark.parametrize("g,seed", [(1, 1), (1, 22), (2, 1), (2, 14)])
def test_e3_block_nennt_kein_vielfaches_unter_eins(g, seed):
    """Bei g = 1 und 2 ist die schärfste Zusage der exakte Wert; je nach Zufalls-Seed liegt das Mittel darüber (g = 1 mit
    Seed 22 ergäbe das 0,88-Fache, g = 2 mit Seed 14 das 0,92-Fache)."""
    le = ev.leiter("block", F.block(g))
    mess = ev.messe(F.block(g), "zufall", seed)
    _, text = ev.hauptzeile_e3(ev.E3(le, mess.mittel, mess.se))
    assert "nicht trennbar (2 Standardfehler)" in text
    assert not re.search(r"\b0,\d\d-(Fache|bis)", text), text


def test_e3_kein_vielfaches_unter_eins_im_wertegitter():
    for mittel in (9.0, 9.7, 9.85, 10.0, 10.15, 10.3, 11.0):
        for kleinste in (9.5, 10.0, 10.5):
            for groesste in (kleinste, 12.0):
                _, text = ev.hauptzeile_e3(e3(leiter(e=True, x=groesste, je=kleinste), mittel, 0.1))
                zahlen = [float(t.replace(",", ".")) for t in re.findall(r"(\d+,\d\d)-(?:Fache|bis)", text)]
                assert all(v >= 1.0 for v in zahlen), (mittel, kleinste, groesste, text)
                if zahlen and "nicht trennbar" not in text:
                    assert kleinste - mittel > 0.2, (mittel, kleinste, groesste, text)


def test_e3_fall_2_bis_4():
    assert ev.hauptzeile_e3(e3(leiter(x=50.0, je=23.6)))[1] == "Das e in der Faustform kostet hier die Zusage."
    assert ev.hauptzeile_e3(e3(leiter(je=23.6, ko=17.0)))[1] == "Nur mit eigenem x je Klausel gibt es hier eine Zusage."
    z = ev.hauptzeile_e3(e3(leiter(ko=4.0, sh=5.7)))[1]
    assert "eine schärfere gibt eine Zusage" in z and "Konfliktgraph" in z and "Shearer" in z
    assert "Konfliktgraph" not in ev.hauptzeile_e3(e3(leiter(sh=5.7)))[1]


def test_e3_fall_5_und_nicht_entschieden():
    z = ev.hauptzeile_e3(e3(leiter(status={"shearer": "nicht_berechnet"}), None, None))
    assert z[1] == "Keine der gerechneten Formen gibt eine Zusage. Damit ist nicht gesagt, dass das Verfahren scheitert."
    assert "nicht entschieden" in ev.hauptzeile_e3(e3(leiter(status={"x_je": "offen"}, ko=4.0)))[1]
    assert "nicht entschieden" in ev.hauptzeile_e3(e3(leiter(status={"konflikt": "offen"})))[1]


def test_e3_unloesbarer_block_sagt_nie_das_verfahren_koenne_gelingen():
    z = ev.verdikt_e3(e3(leiter(unmoeglich=True, extremal=True, m=8, d=7), None, None))
    assert len(z) == 1 and "Keine Belegung erfüllt den Block" in z[0][1]


def test_e3_zusatz_konfliktgraph_aendert_nichts():
    assert any("ändert hier nichts" in t for _, t in ev.verdikt_e3(e3(leiter(x=50.0, extremal=True))))
    assert not any("ändert hier nichts" in t for _, t in ev.verdikt_e3(e3(leiter(x=50.0, extremal=False))))


@pytest.mark.parametrize("mittel,art,muster", [(20.0, "success", "nicht trennbar"), (20.2, "success", "nicht trennbar"),
                                              (20.35, "info", "liegen 3,5 Standardfehler auseinander"),
                                              (19.73, "info", "liegen 2,7 Standardfehler auseinander; mehr als 2 kommen"),
                                              (20.202, "info", "liegen 2,02 Standardfehler auseinander"),
                                              (20.5, "error", "Fehlerprüfung"), (19.5, "error", "Fehlerprüfung")])
def test_e3_extremal_zeile(mittel, art, muster):
    z = ev.zeile_extremal(e3(leiter(x=50.0, je=23.6, sh=20.0, extremal=True), mittel, 0.1))
    assert z[0] == art and muster.lower() in z[1].lower()


def test_e3_extremal_zeile_nur_wenn_extremal_und_gemessen():
    assert ev.zeile_extremal(e3(leiter(sh=20.0, extremal=False))) is None
    assert ev.zeile_extremal(e3(leiter(sh=20.0, extremal=True), None, None)) is None
    assert ev.zeile_extremal(e3(leiter(extremal=True))) is None


@pytest.mark.parametrize("mittel,art,muster", [(10.15, "info", "knapp über"), (10.3, "warning", "mehr Läufe ziehen"),
                                              (10.6, "error", "mehr als 4 Standardfehler")])
def test_e3_mittel_ueber_schranke(mittel, art, muster):
    z = ev.zeile_ueber_schranke(e3(leiter(je=12.0, ko=10.0), mittel, 0.1))
    assert z[0] == art and muster in z[1] and "Konfliktgraph" in z[1]


def test_e3_ueber_schranke_ignoriert_den_exakten_wert_und_meldet_nichts_darunter():
    assert ev.zeile_ueber_schranke(e3(leiter(ko=10.0), 9.99, 0.1)) is None
    assert ev.zeile_ueber_schranke(e3(leiter(sh=9.0, extremal=True, ko=12.0), 9.5, 0.1)) is None
    assert ev.zeile_ueber_schranke(e3(leiter(sh=9.0, ko=12.0), 9.5, 0.1)) is not None
    assert ev.zeile_ueber_schranke(e3(leiter(ko=10.0), None, None)) is None


# ---------------------------------------------------------------- E4

@pytest.mark.parametrize("werte,muster", [(None, "nicht gemessen"), ((0, 0, 20), "über Erfüllbarkeit sagt das nichts"),
                                          ((20, 20, 20), "Ohne Zusage, in dieser Zelle trotzdem alle gelöst."),
                                          ((12, 20, 20), "Der Zufallslauf löst hier mehr Formeln."),
                                          ((19, 19, 20), "gleich viele gelöst; das heißt nicht gleich gut"),
                                          ((5, 4, 20), "Hier löst Neuwürfeln mehr.")])
def test_e4_alle_faelle(werte, muster):
    assert muster in ev.verdikt_e4(werte)[1]
    if werte:
        assert f"Neuwürfeln {werte[0]} von 20, Zufallslauf {werte[1]} von 20" in ev.verdikt_e4(werte)[1]


def test_e4_zelle_bei_budget():
    zelle = {"budgets": [10, 100], "neu": [1, 2], "lauf": [3, 4], "formeln": 20}
    assert ev.zelle_bei(zelle, 100) == (2, 4, 20) and ev.zelle_bei(zelle, 1000) is None and ev.zelle_bei(None, 10) is None


def test_e4_ueber_das_ganze_reglerraster_passt_zu_den_daten():
    nicht = 0
    for n in C.SAT_N:
        for dichte in C.SAT_DICHTEN:
            for budget in C.BUDGETS:
                zelle = D.wandzelle(n, dichte)
                werte = ev.zelle_bei(zelle, budget)
                text = ev.verdikt_e4(werte)[1]
                if werte is None:
                    nicht += 1
                    assert "nicht gemessen" in text
                    continue
                a, b, f = werte
                faelle = {"nichts gelöst": a == 0 and b == 0, "trotzdem alle gelöst": a == f and b == f,
                          "Zufallslauf löst hier mehr": a < b, "gleich viele": a == b and 0 < a < f, "Neuwürfeln mehr": a > b}
                assert sum(faelle.values()) == 1
                muster = next(k for k, v in faelle.items() if v)
                assert muster in text, (n, dichte, budget, text)
    assert nicht > 0


# ---------------------------------------------------------------- Raster über die Regler (E1 und E3 auf echten Formeln)

@pytest.mark.parametrize("vz", F.VORZEICHEN)
def test_e1_ueber_alle_ringgroessen(vz):
    """Für jedes m von 3 bis 100: Die Hauptzeile passt zu P(Versuch) und Union Bound; steht ein Faktor da, ist er über 1."""
    gesehen = set()
    for m in range(C.RING_M_MIN, C.RING_M_MAX + 1):
        f = F.ring(m, vz, 1)
        p = float(X.p_versuch_ring(f))
        # Neuziehungen: Shearer-Summe als Obergrenze (gleich dem Erwartungswert bei Konflikten) reicht für die Vorzeichenprüfung
        d = ev.E1("ring", f.n, f.m, 3, "exakt", p, G.shearer_ring(m).wert, "exakt", 0, True, 0, 100000, None)
        text = ev.verdikt_e1(d)[0][1]
        if p >= 0.5:
            gesehen.add(2)
            assert "dafür braucht es das Lemma nicht" in text
        elif m / 8 < 1:
            gesehen.add(3)
            assert "Union Bound" in text
        else:
            gesehen.add(4)
            assert "-Fache an Werten" in text and ev.faktor_werte(d)[2] > 1
    assert gesehen >= {3, 4}
    if vz == "gegen":
        assert gesehen == {2, 3, 4}


def pruefe_hauptzeile(le, mittel):
    art, text = ev.hauptzeile_e3(ev.E3(le, mittel, 0.01))
    da = {f for f in ev.FORMEN if le.sprossen[f].status == "da"}
    if le.unmoeglich:
        assert "Keine Belegung" in text
    elif le.e_gilt:
        assert "Fache" in text or "Faustform" in text or "nicht trennbar" in text
    elif "x" in da:
        assert "kostet hier die Zusage" in text and ev.e_wert(le.k, le.d) > 1
    elif "x_je" in da:
        assert "eigenem x je Klausel" in text
    elif le.sprossen["x_je"].status == "offen":
        assert "nicht entschieden" in text
    elif da:
        assert "schärfere gibt eine Zusage" in text
    elif le.sprossen["konflikt"].status == "offen":
        assert "nicht entschieden" in text
    else:
        assert "Keine der gerechneten Formen" in text


@pytest.mark.parametrize("vz", F.VORZEICHEN)
def test_e3_raster_ring(vz):
    for m in list(range(3, 13)) + [25, 50, 77, 100]:
        le = ev.leiter("ring", F.ring(m, vz, 3))
        assert le.e_gilt is False and le.sprossen["x"].status == "da"        # Ring: d = 2, nur die e-Form schweigt
        assert le.extremal == (vz == "gegen")
        pruefe_hauptzeile(le, 0.2 * m)


@pytest.mark.parametrize("familie", ["k3", "k5"])
def test_e3_raster_feste_familien(familie):
    for seed in range(1, 21):
        e = ev.Einstellung(familie=familie, seed=seed)
        f = ev.formel(e)
        pruefe_hauptzeile(ev.leiter(familie, f), 3.0)


def test_e3_raster_block():
    for g in range(C.BLOCK_G_MIN, C.BLOCK_G_MAX + 1):
        le = ev.leiter("block", F.block(g))
        assert le.unmoeglich == (g == 8) and le.extremal
        assert le.e_gilt == (g <= 2)
        assert (le.sprossen["x"].status == "entfaellt") == (g == 1)
        pruefe_hauptzeile(le, None if g == 8 else float(Fraction(g, 8 - g)))


def test_e3_raster_sat_ohne_zusage():
    for n in C.SAT_N[:2]:
        for dichte in C.SAT_DICHTEN:
            le = ev.leiter("sat", F.zufalls_ksat(n, F.klauselzahl_3sat(n, dichte), 3, 1))
            assert not ev.vorhandene(le), (n, dichte)
            assert "Keine der gerechneten Formen" in ev.hauptzeile_e3(ev.E3(le, None, None))[1]


def test_satz_zur_auswahlregel_passt_zu_den_daten():
    u = D.regel_unterschiede()
    text = ev.satz_auswahlregel()
    assert u["faktorzeilen_max_se"] <= 2, "in den Faktorzeilen wäre ein Unterschied trennbar: Satz ändern"
    assert u["ring_trennbar_se"] > 4 and u["ring_gemischt_se"] <= 2
    assert u["sat100_trennbar_se"] > 4 and u["sat100_teurere_liste_wechselt"]
    assert f"{ev.zahl(u['ring_prozent'], 1)} %" in text and f"{ev.zahl(u['sat100_prozent'], 1)} %" in text
    assert "„Welche Lösung bekommt man?“" in text and "nichts Trennbares" in text
    assert math.isfinite(u["sat100_prozent"])
