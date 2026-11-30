"""Neuwürfeln und Zufallslauf: jede Einheit an der Mini-Instanz (DEMO-PLAYBOOK §1b), dazu Invarianten und Randfälle."""

import heapq

import numpy as np
import pytest
from conftest import Wuerfel

import nwu_algorithm as A
import nwu_formulas as F

START = [0, 1, 1, 0, 0, 0]  # s0 s1 s2 a0 a1 a2


def test_handlauf_drei_neuziehungen(dreierring):
    """Start 011 000: nur C0 verletzt. C0 neu (0,0,0): C1 geht kaputt. C1 neu (1,0,1): C0 wieder. C0 neu (1,0,1): gelöst."""
    wuerfe = Wuerfel(auswahl=[0, 0, 0], worte=[0b000, 0b101, 0b101])   # Bit t gehört zur t-ten Variablen der Klausel
    e = A.laufe(A.Vorlage(dreierring), "neu", "zufall", START, wuerfe, budget=10, spur_grenze=10, mit_verlauf=True)
    assert e.geloest and e.schritte == 3 and e.anfangs_verletzt == 1
    assert [(s.klausel, s.zerbrochen, s.repariert) for s in e.spur] == [(0, (1,), (0,)), (1, (0,), (1,)), (0, (), (0,))]
    # je Schritt ändert sich nur ein Wert: s1 (1 -> 0), s1 wieder (0 -> 1), dann s0 (0 -> 1)
    assert [s.gekippt for s in e.spur] == [(1,), (1,), (0,)]
    assert e.geaendert == 3 and e.gezogen == 6 + 3 * 3
    assert list(e.verlauf) == [1, 1, 1, 0]
    assert F.verletzt(dreierring, e.belegung) == []
    assert [A.zustand_nach(e, t) for t in range(4)] == [{0}, {1}, {0}, set()]


def test_start_bleibt_unveraendert(dreierring):
    start = list(START)
    A.laufe(A.Vorlage(dreierring), "neu", "zufall", start, Wuerfel([0, 0, 0], [0, 5, 5]), 10)
    assert start == START


def test_zufallslauf_kippt_genau_eine_variable(dreierring):
    e = A.laufe(A.Vorlage(dreierring), "lauf", "zufall", START, Wuerfel(auswahl=[0, 0]), 10, spur_grenze=5)
    # erste Auswahl: Klausel C0 (below 1), zweite: Variable 0 der Klausel (s0)
    assert e.geloest and e.schritte == 1 and e.spur[0].gekippt == (0,) and e.geaendert == 1 and e.gezogen == 6


def test_neu_zu_kippen_nur_geaenderte():
    assert A.neu_zu_kippen((4, 7, 9), 0b101, {4: 1, 7: 0, 9: 0}) == [9]
    assert A.neu_zu_kippen((4, 7, 9), 0b010, {4: 1, 7: 0, 9: 0}) == [4, 7]


def test_kippe_haelt_zaehler_und_liste(dreierring):
    v = A.Vorlage(dreierring)
    val = list(START)
    wahr = [0, 1, 1]
    offen, wo = [0], [0, -1, -1]
    A.kippe(1, v.vorkommen, val, wahr, offen, wo, None, 1)   # s1: 1 -> 0
    assert val[1] == 0 and wahr == [1, 0, 1] and offen == [1] and wo == [-1, 0, -1]


def test_auswahlregeln(dreierring):
    wahr = [1, 0, 1, 0, 0]
    offen = [3, 1, 4]
    assert A.waehle_klausel(offen, None, 1, wahr, Wuerfel(auswahl=[2])) == 4
    haufen = [0, 1, 3, 4]        # 0 ist veraltet (wahr[0] = 1) und wird verworfen
    heapq.heapify(haufen)
    assert A.waehle_klausel(offen, haufen, 1, wahr, None) == 1
    rueck = [-j for j in (0, 1, 3, 4)]
    heapq.heapify(rueck)
    assert A.waehle_klausel(offen, rueck, -1, wahr, None) == 4


def test_unbekannte_art_oder_regel(dreierring):
    with pytest.raises(ValueError):
        A.laufe(A.Vorlage(dreierring), "x", "zufall", START, Wuerfel(), 1)
    with pytest.raises(ValueError):
        A.laufe(A.Vorlage(dreierring), "neu", "x", START, Wuerfel(), 1)


@pytest.mark.parametrize("regel", A.REGELN)
@pytest.mark.parametrize("art", A.ARTEN)
def test_zaehler_stimmen_mit_nachrechnen_ueberein(art, regel):
    """Nach jedem aufgezeichneten Schritt ist die Menge verletzter Klauseln dieselbe wie nach Definition."""
    f = F.zufalls_ksat(30, 80, 3, 4)
    v = A.Vorlage(f)
    e = A.ein_lauf(v, art, regel, 4, 5000, spur_grenze=300)
    val = A.startbelegung(f.n, 4)
    assert A.zustand_nach(e, 0) == set(F.verletzt(f, val))
    for t, s in enumerate(e.spur, start=1):
        assert s.klausel in A.zustand_nach(e, t - 1)
        for var in s.gekippt:
            val[var] ^= 1
        assert A.zustand_nach(e, t) == set(F.verletzt(f, val))
    if e.schritte <= 300:
        assert val == e.belegung
    assert e.rest == len(F.verletzt(f, e.belegung)) and e.geloest == (e.rest == 0)


@pytest.mark.parametrize("regel,erwartet", [("vor", min), ("rueck", max)])
def test_listenregel_waehlt_in_jedem_schritt_kleinste_bzw_groesste_nummer(regel, erwartet):
    f = F.zufalls_ksat(40, 100, 3, 2)
    e = A.ein_lauf(A.Vorlage(f), "neu", regel, 2, 3000, spur_grenze=500)
    assert e.spur, "die Formel braucht Neuziehungen"
    for t, s in enumerate(e.spur):
        assert s.klausel == erwartet(A.zustand_nach(e, t))


def test_die_drei_regeln_weichen_auf_einer_instanz_ab():
    v = A.Vorlage(F.zufalls_ksat(40, 100, 3, 2))
    laeufe = {r: A.ein_lauf(v, "neu", r, 2, 10**5).schritte for r in A.REGELN}
    assert len(set(laeufe.values())) == 3, laeufe


def test_neuwuerfeln_und_zufallslauf_haben_dieselbe_startbelegung():
    v = A.Vorlage(F.beschraenkt(200, 5, 3, 1))
    a = A.ein_lauf(v, "neu", "zufall", 3, 10**5, spur_grenze=1)
    b = A.ein_lauf(v, "lauf", "zufall", 3, 10**5, spur_grenze=1)
    assert a.start_offen == b.start_offen and a.anfangs_verletzt == b.anfangs_verletzt


def test_viele_laeufe_gleich_einzellaeufe():
    v = A.Vorlage(F.ring(12, "halb", 5))
    s = A.viele_laeufe(v, "neu", "rueck", 5, 40, 1000)
    for i in (0, 1, 17, 39):
        e = A.ein_lauf(v, "neu", "rueck", 5, 1000, laufnummer=i)
        assert (s.schritte[i], s.geloest[i], s.anfangs[i], s.geaendert[i]) == (e.schritte, e.geloest, e.anfangs_verletzt, e.geaendert)


def test_gleiche_vorzeichen_am_ring_zerbricht_nie_einen_nachbarn():
    v = A.Vorlage(F.ring(30, "gleich", 1))
    for i in range(200):
        e = A.ein_lauf(v, "neu", "zufall", 1, 10**5, laufnummer=i, spur_grenze=1000)
        assert all(not s.zerbrochen for s in e.spur)
    # Gegenfall: mit entgegengesetzten Vorzeichen zerbrechen Nachbarn
    w = A.Vorlage(F.ring(30, "gegen", 1))
    assert any(s.zerbrochen for i in range(50) for s in A.ein_lauf(w, "neu", "zufall", 1, 10**5, laufnummer=i, spur_grenze=1000).spur)


def test_budget_null_und_erschoepftes_budget():
    v = A.Vorlage(F.block(8))   # unlösbar: jede Belegung verletzt genau eine Klausel
    e = A.ein_lauf(v, "neu", "zufall", 1, 0)
    assert e.schritte == 0 and not e.geloest and e.rest == 1
    e = A.ein_lauf(v, "neu", "zufall", 1, 500)
    assert e.schritte == 500 and not e.geloest and e.rest == 1
    e = A.ein_lauf(v, "lauf", "vor", 1, 500)
    assert e.schritte == 500 and not e.geloest


def test_eine_klausel_und_leere_formel(eine_klausel):
    e = A.ein_lauf(A.Vorlage(eine_klausel), "neu", "zufall", 1, 10**4)
    assert e.geloest and e.anfangs_verletzt in (0, 1)
    leer = F.Formel(4, ())
    e = A.ein_lauf(A.Vorlage(leer), "neu", "vor", 1, 10)
    assert e.geloest and e.schritte == 0 and e.gezogen == 4


def test_mittel_se():
    assert A.mittel_se([1, 2, 3]) == (2.0, pytest.approx(1 / np.sqrt(3)))
    assert A.mittel_se([5]) == (5.0, 0.0)


def test_zustand_nach_ausserhalb_der_aufzeichnung(dreierring):
    e = A.laufe(A.Vorlage(dreierring), "neu", "zufall", START, Wuerfel([0, 0, 0], [0, 5, 5]), 10, spur_grenze=2)
    with pytest.raises(ValueError):
        A.zustand_nach(e, 3)


def test_worst_case_am_reglermaximum_laeuft_durch():
    """Zufalls-3-SAT mit n = 1600, m/n = 3,6 und Budget 100·m: kein Hänger, Budget wird eingehalten (Timeout nur als Netz)."""
    f = F.zufalls_ksat(1600, 5760, 3, 1)
    e = A.ein_lauf(A.Vorlage(f), "neu", "zufall", 1, 100 * f.m)
    assert e.schritte <= 100 * f.m and e.rest == len(F.verletzt(f, e.belegung))
