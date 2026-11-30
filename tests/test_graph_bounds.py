"""Nachbarschaften, die Fassungen der Bedingung, kleinste Hilfszahlen und die Shearer-Schranke."""

import math
from fractions import Fraction

import pytest

import nwu_bounds as G
import nwu_formulas as F


def test_nachbarn_am_dreierring(dreierring, dreierring_gleich):
    voll = [[1, 2], [0, 2], [0, 1]]
    assert G.nachbarn(dreierring) == voll == G.nachbarn(dreierring_gleich)
    assert G.nachbarn(dreierring, True) == voll                    # entgegengesetzt: jedes Paar kommt sich in die Quere
    assert G.nachbarn(dreierring_gleich, True) == [[], [], []]     # gleiche Vorzeichen: keines
    assert G.lopsidepender_graph_gleich(G.nachbarn(dreierring), G.nachbarn(dreierring, True))
    assert not G.lopsidepender_graph_gleich(G.nachbarn(dreierring_gleich), G.nachbarn(dreierring_gleich, True))


@pytest.mark.parametrize("k,erwartet", [(3, (1, 2, 3)), (5, (10, 11, 12)), (7, (46, 46, 47))])
def test_groesstes_d_je_fassung(k, erwartet):
    e = max(d for d in range(0, 200) if G.e_form_gilt(k, d))
    x = max(d for d in range(0, 200) if G.x_form_gilt(k, d))
    s = G.groesstes_d(k, G.shearer_symmetrisch_gilt)
    assert (e, x, s) == erwartet


def test_x_form_ist_die_ungleichung_ohne_abschaetzung_von_e():
    for k in (3, 5, 7):
        for d in range(1, 60):
            assert G.x_form_gilt(k, d) == (Fraction(1, 2**k) <= Fraction(d**d, (d + 1) ** (d + 1)))


def test_x_form_schranke():
    assert G.x_form_schranke(100, 3, 2) == G.Schranke("da", 50.0, Fraction(50, 1))
    assert G.x_form_schranke(20, 3, 3).status == "keine"
    assert G.x_form_schranke(1, 3, 0).status == "entfaellt"


def test_kleinstes_x_am_kreis_ist_die_kleine_wurzel():
    """x(1-x)^2 = 1/8 zerfällt in (2x-1)(4x^2-6x+1) = 0; kleinste Wurzel (3 - Wurzel 5)/4, je Klausel Wurzel 5 - 2."""
    nb = G.nachbarn(F.ring(5, "gegen"))
    status, x = G.kleinstes_x(nb, 0.125)
    kleinste = (3 - math.sqrt(5)) / 4
    assert status == "da" and all(abs(v - kleinste) < 1e-11 for v in x)
    assert G.summe_aus_x(x) == pytest.approx(5 * (math.sqrt(5) - 2))
    assert Fraction(1, 3) * Fraction(2, 3) ** 2 == Fraction(4, 27) >= Fraction(1, 8)   # x = 1/3 ist zulässig
    # je Klausel 1/2 > 0,236; Dreierring: 3/2 > 0,708
    assert 3 * 0.5 == 1.5 and 3 * (math.sqrt(5) - 2) == pytest.approx(0.708, abs=5e-4)


def test_kleinstes_x_ohne_nachbarn_ist_p():
    status, x = G.kleinstes_x([[]], 0.125)
    assert status == "da" and x == [0.125]
    assert G.summe_aus_x(x) == pytest.approx(1 / 7)


def test_kleinstes_x_keine_und_offen():
    voll = [[j for j in range(8) if j != i] for i in range(8)]
    assert G.kleinstes_x(voll, 0.125) == ("keine", None)
    nb = G.nachbarn(F.ring(5, "gegen"))
    assert G.kleinstes_x(nb, 0.125, deckel=1) == ("offen", None)
    assert G.schranke_aus_nachbarn(nb, 3, deckel=1) == G.Schranke("offen")


@pytest.mark.parametrize("m", [3, 4, 5, 8, 10])
def test_kreis_polynom_gegen_aufzaehlen(m):
    p = Fraction(1, 8)
    nb = G.nachbarn(F.ring(m, "gegen"))
    z = sum((-p) ** len(menge) for menge in _unabhaengig(nb))
    assert G.kreis_polynom(m, p)[0] == z


def _unabhaengig(nb):
    m = len(nb)
    for maske in range(1 << m):
        menge = [i for i in range(m) if maske >> i & 1]
        if all(b not in nb[a] for a in menge for b in menge):
            yield menge


def test_shearer_am_ring_handwerte():
    assert G.shearer_ring(3).exakt == Fraction(3, 5)                        # 3p/(1-3p)
    assert G.shearer_ring(100).wert == pytest.approx(50 * (math.sqrt(2) - 1), abs=1e-9)
    with pytest.raises(ValueError):
        G.kreis_polynom(2, Fraction(1, 8))


@pytest.mark.parametrize("g,erwartet", [(1, Fraction(1, 7)), (2, Fraction(1, 3)), (4, Fraction(1)), (7, Fraction(7))])
def test_shearer_block_ist_g_durch_8_minus_g(g, erwartet):
    assert G.shearer_block(g).exakt == erwartet
    assert G.shearer_allgemein(G.nachbarn(F.block(g)), 3).exakt == erwartet


def test_block_mit_acht_klauseln_hat_keine_schranke():
    assert G.shearer_block(8).status == "keine"
    assert G.shearer_allgemein(G.nachbarn(F.block(8)), 3).status == "keine"


@pytest.mark.parametrize("m", [3, 6, 11])
def test_shearer_allgemein_gleich_ringformel(m):
    assert G.shearer_allgemein(G.nachbarn(F.ring(m, "gegen")), 3).exakt == G.shearer_ring(m).exakt


def test_shearer_nur_fuer_kleine_graphen():
    assert G.shearer_allgemein(G.nachbarn(F.ring(30, "gegen")), 3).status == "nicht_berechnet"


def test_satz_14_bei_k3_und_drei_nachbarn():
    assert Fraction(1, 8) < Fraction(2**2, 3**3)
    assert G.shearer_symmetrisch_gilt(3, 3) and not G.shearer_symmetrisch_gilt(3, 4)
    with pytest.raises(ValueError):
        G.shearer_symmetrisch_gilt(3, 1)


def test_eigenschaften_unter_umbenennen_und_spiegeln():
    """Variablen umnummerieren und Vorzeichen einzelner Variablen spiegeln lässt alle Schranken gleich."""
    f = F.beschraenkt(30, 3, 2, 3)
    perm = [(7 * v + 3) % f.n for v in range(f.n)]
    spiegel = [v % 3 == 0 for v in range(f.n)]
    g = F.Formel(f.n, tuple(tuple(2 * perm[l >> 1] + ((l & 1) ^ spiegel[l >> 1]) for l in c) for c in f.klauseln))
    for nur in (False, True):
        a, b = G.schranke_aus_nachbarn(G.nachbarn(f, nur), 3), G.schranke_aus_nachbarn(G.nachbarn(g, nur), 3)
        assert a.status == b.status and (a.wert is None or a.wert == pytest.approx(b.wert, rel=1e-9))
    assert G.shearer_allgemein(G.nachbarn(f), 3).exakt == G.shearer_allgemein(G.nachbarn(g), 3).exakt


def test_zusaetzliche_klausel_senkt_kein_kleinstes_x():
    voll = F.zufalls_ksat(200, 30, 5, 7)
    kleiner = F.Formel(200, voll.klauseln[:29])
    for nur in (False, True):
        _, a = G.kleinstes_x(G.nachbarn(kleiner, nur), 1 / 32)
        _, b = G.kleinstes_x(G.nachbarn(voll, nur), 1 / 32)
        assert a is not None and b is not None and all(y >= x - 1e-12 for x, y in zip(a, b))


def test_reihenfolge_der_schranken():
    """Konfliktgraph ist höchstens so groß wie gemeinsame Variable; Shearer (gleicher Graph) höchstens so groß wie kleinstes x."""
    faelle = 0
    for seed in range(60):
        f = F.zufalls_ksat(12 + seed % 20, 4 + seed % 9, 3, seed)
        nb, nk = G.nachbarn(f), G.nachbarn(f, True)
        je, ko, sh = G.schranke_aus_nachbarn(nb, 3), G.schranke_aus_nachbarn(nk, 3), G.shearer_allgemein(nb, 3)
        if je.status == "da":
            faelle += 1
            assert ko.status == "da" and ko.wert <= je.wert + 1e-9
            assert sh.status == "da" and sh.wert <= je.wert + 1e-9
    assert faelle >= 5


def test_kette_der_formen():
    """e-Form => x-Form => x je Klausel => Konfliktgraph; über 1 500 Formeln kommen alle fünf Fälle vor."""
    faelle = set()
    for seed in range(1500):
        f = F.zufalls_ksat(6 + seed % 34, 1 + seed % 11, 3, 1000 + seed)
        nb, nk = G.nachbarn(f), G.nachbarn(f, True)
        d = G.groesster_grad(nb)
        e = G.e_form_gilt(3, d)
        x = G.x_form_gilt(3, d)
        je = G.schranke_aus_nachbarn(nb, 3).status == "da"
        ko = G.schranke_aus_nachbarn(nk, 3).status == "da"
        assert (not e or x) and (not x or je) and (not je or ko), seed
        faelle.add("e" if e else "x" if x else "je" if je else "konflikt" if ko else "keine")
    assert faelle == {"e", "x", "je", "konflikt", "keine"}
