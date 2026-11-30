"""Orakel: jede Größe aus den Annahmen neu bestimmt, mit anderem Rechenweg und ohne die Rechenfunktionen der Demo.

* Erwartungswert der Neuziehungen: exakte Markov-Kette über alle Belegungen mit Brüchen (Gauß-Elimination) bzw. dicht mit numpy.
* Verwerfen: alle Belegungen zählen.
* Shearer-Summe: Unabhängigkeitspolynom durch Aufzählen aller Teilmengen.
* Kleinste Hilfszahlen: Zufallssuche zulässiger Vektoren, jeder liegt komponentenweise darüber.
* Festlegen: naive Fassung mit Brüchen, die jede Klausel neu bewertet.
* Zuordnung: networkx (nur in Tests)."""

import itertools
import random
from fractions import Fraction

import numpy as np
import pytest

import nwu_algorithm as A
import nwu_baselines as B
import nwu_bounds as G
import nwu_exact as X
import nwu_formulas as F


def kaputt(klauseln, a):
    return [i for i, c in enumerate(klauseln) if all(a[lit >> 1] == (lit & 1) for lit in c)]


def uebergaenge(klauseln, a, regel):
    """Ein Neuziehschritt aus Zustand a: (Wahrscheinlichkeit, neuer Zustand)."""
    bad = kaputt(klauseln, a)
    wahl = {"vor": [bad[0]], "rueck": [bad[-1]], "zufall": bad}[regel]
    for i in wahl:
        vs = [lit >> 1 for lit in klauseln[i]]
        for werte in itertools.product((0, 1), repeat=len(vs)):
            b = list(a)
            for v, w in zip(vs, werte):
                b[v] = w
            yield Fraction(1, len(wahl) * 2 ** len(vs)), tuple(b)


def uebergaenge_lauf(klauseln, a):
    """Ein Schritt des Zufallslaufs aus Zustand a: verletzte Klausel gleichverteilt, eine ihrer Variablen kippen."""
    bad = kaputt(klauseln, a)
    for i in bad:
        for lit in klauseln[i]:
            b = list(a)
            b[lit >> 1] ^= 1
            yield Fraction(1, len(bad) * len(klauseln[i])), tuple(b)


def kette_lauf_exakt(n, klauseln):
    """E[Schritte des Zufallslaufs] bei gleichverteiltem Start, mit Brüchen."""
    return kette_exakt(n, klauseln, "lauf")


def kette_exakt(n, klauseln, regel):
    """E[Schritte] bei gleichverteiltem Start, mit Brüchen: Gleichungssystem über die schlechten Zustände. `regel` ist eine
    Auswahlregel des Neuwürfelns oder „lauf“ (Zufallslauf)."""
    schlecht = [a for a in itertools.product((0, 1), repeat=n) if kaputt(klauseln, a)]
    nr = {a: i for i, a in enumerate(schlecht)}
    zeilen = []
    for i, a in enumerate(schlecht):
        z = {i: Fraction(1)}
        for p, b in uebergaenge_lauf(klauseln, a) if regel == "lauf" else uebergaenge(klauseln, a, regel):
            if b in nr:
                z[nr[b]] = z.get(nr[b], Fraction(0)) - p
        zeilen.append([z, Fraction(1)])
    groesse = len(zeilen)
    for s in range(groesse):
        pivot = next(r for r in range(s, groesse) if zeilen[r][0].get(s))
        zeilen[s], zeilen[pivot] = zeilen[pivot], zeilen[s]
        zs, bs = zeilen[s]
        inv = 1 / zs[s]
        for r in range(s + 1, groesse):
            f = zeilen[r][0].get(s)
            if f:
                f *= inv
                for k, v in zs.items():
                    neu = zeilen[r][0].get(k, Fraction(0)) - f * v
                    if neu:
                        zeilen[r][0][k] = neu
                    else:
                        zeilen[r][0].pop(k, None)
                zeilen[r][1] -= f * bs
    x = [Fraction(0)] * groesse
    for s in range(groesse - 1, -1, -1):
        zs, bs = zeilen[s]
        x[s] = (bs - sum(v * x[k] for k, v in zs.items() if k > s)) / zs[s]
    return sum(x) / 2**n


def kette_numpy(n, klauseln, regel):
    """Anderer Weg: Besuchszahlen vorwärts statt Restkosten rückwärts, in Gleitkomma."""
    schlecht = [a for a in itertools.product((0, 1), repeat=n) if kaputt(klauseln, a)]
    nr = {a: i for i, a in enumerate(schlecht)}
    q = np.zeros((len(schlecht), len(schlecht)))
    for i, a in enumerate(schlecht):
        for p, b in uebergaenge(klauseln, a, regel):
            if b in nr:
                q[i, nr[b]] += float(p)
    besuche = np.linalg.solve((np.eye(len(schlecht)) - q).T, np.full(len(schlecht), 0.5**n))
    return float(besuche.sum())


@pytest.mark.parametrize("regel", ("zufall", "vor", "rueck"))
def test_dreierring_exakt_3_fuenftel_und_gleiche_vorzeichen_129_durch_343(dreierring, dreierring_gleich, regel):
    assert kette_exakt(6, dreierring.klauseln, regel) == Fraction(3, 5)
    assert kette_exakt(6, dreierring_gleich.klauseln, regel) == Fraction(129, 343)
    assert kette_numpy(6, dreierring.klauseln, regel) == pytest.approx(0.6, abs=1e-12)


def test_loesungen_am_dreierring_40_von_64(dreierring):
    assert sum(not kaputt(dreierring.klauseln, a) for a in itertools.product((0, 1), repeat=6)) == 40


def test_eine_klausel_ein_siebtel(eine_klausel):
    assert kette_exakt(3, eine_klausel.klauseln, "zufall") == Fraction(1, 7)


@pytest.mark.parametrize("g,erwartet", [(1, Fraction(1, 7)), (2, Fraction(1, 3)), (4, Fraction(1)), (7, Fraction(7))])
def test_block_g_durch_8_minus_g(g, erwartet):
    for regel in ("zufall", "vor"):
        assert kette_exakt(3, F.block(g).klauseln, regel) == erwartet


@pytest.mark.parametrize("m", [3, 4, 5, 6])
def test_ringe_kette_gleich_shearer_summe(m):
    f = F.ring(m, "gegen")
    assert kette_numpy(2 * m, f.klauseln, "vor") == pytest.approx(G.shearer_ring(m).wert, abs=1e-10)
    assert kette_numpy(2 * m, F.ring(m, "gleich").klauseln, "vor") <= m / 7 + 1e-12


@pytest.mark.parametrize("name,formel", [
    ("dreierring", F.ring(3, "gegen")), ("dreierring_gleich", F.ring(3, "gleich")), ("block4", F.block(4)),
    ("ring6_halb", F.ring(6, "halb", 4))])
@pytest.mark.parametrize("regel", ("zufall", "vor", "rueck"))
def test_simulation_gegen_exakte_kette(name, formel, regel):
    """Fehlerprüfung: Mittel aus 20 000 Läufen innerhalb 4 Standardfehler des Erwartungswerts der Kette."""
    soll = kette_numpy(formel.n, formel.klauseln, regel)
    s = A.viele_laeufe(A.Vorlage(formel), "neu", regel, 77, 20000, 10**6)
    mittel, se = A.mittel_se(s.schritte)
    assert s.geloest.all() and abs(mittel - soll) < 4 * se, (name, regel, mittel, soll, se)


def test_zufallslauf_gegen_exakte_kette(dreierring):
    """Zufallslauf: eigene Kette (eine zufällige Variable der gewählten Klausel kippen)."""
    n, klauseln = dreierring.n, dreierring.klauseln
    schlecht = [a for a in itertools.product((0, 1), repeat=n) if kaputt(klauseln, a)]
    nr = {a: i for i, a in enumerate(schlecht)}
    q = np.zeros((len(schlecht), len(schlecht)))
    for i, a in enumerate(schlecht):
        bad = kaputt(klauseln, a)
        for j in bad:
            for lit in klauseln[j]:
                b = list(a)
                b[lit >> 1] ^= 1
                if tuple(b) in nr:
                    q[i, nr[tuple(b)]] += 1 / (len(bad) * 3)
    soll = np.linalg.solve((np.eye(len(schlecht)) - q).T, np.full(len(schlecht), 0.5**n)).sum()
    mittel, se = A.mittel_se(A.viele_laeufe(A.Vorlage(dreierring), "lauf", "zufall", 5, 20000, 10**6).schritte)
    assert abs(mittel - soll) < 4 * se


def test_extremal_gleiche_zahl_je_klausel_fuer_alle_regeln():
    """Im extremalen Fall hängt auch die erwartete Zahl je Klausel nicht von der Regel ab (gemessen über viele Läufe)."""
    f = F.ring(5, "gegen")
    v = A.Vorlage(f)
    je = {}
    for regel in A.REGELN:
        zaehler = np.zeros((4000, 5))
        for i in range(4000):
            e = A.ein_lauf(v, "neu", regel, 9, 10**4, laufnummer=i, spur_grenze=10**4)
            for s in e.spur:
                zaehler[i, s.klausel] += 1
        je[regel] = (zaehler.mean(0), zaehler.std(0, ddof=1) / np.sqrt(4000))
    soll = G.shearer_ring(5).wert / 5
    for mittel, se in je.values():
        assert np.all(np.abs(mittel - soll) < 4 * se)


# ---- Verwerfen -----------------------------------------------------------------------------------------------------------------

def anteil_aufgezaehlt(f):
    return Fraction(sum(not kaputt(f.klauseln, a) for a in itertools.product((0, 1), repeat=f.n)), 2**f.n)


@pytest.mark.parametrize("m", [3, 4, 5, 6, 7])
@pytest.mark.parametrize("vz", F.VORZEICHEN)
def test_uebertragungsmatrix_gleich_aufzaehlung(m, vz):
    f = F.ring(m, vz, 3)
    assert X.p_versuch_ring(f) == anteil_aufgezaehlt(f)


def test_uebertragungsmatrix_ring_100_handwerte():
    assert float(X.p_versuch_ring(F.ring(100, "gegen"))) == pytest.approx(1.33e-7, rel=5e-3)
    assert float(X.p_versuch_ring(F.ring(100, "gleich"))) == pytest.approx(9.08e-6, rel=1e-3)
    # extremal: P(alles erfüllt) ist das Unabhängigkeitspolynom bei -p
    for m in (3, 8, 100):
        assert X.p_versuch_ring(F.ring(m, "gegen")) == G.kreis_polynom(m, Fraction(1, 8))[0]


def test_einschluss_ausschluss_gleich_aufzaehlung():
    for seed in range(40):
        f = F.zufalls_ksat(4 + seed % 9, 1 + seed % 12, 3, 300 + seed)
        assert X.p_versuch_exakt(f) == anteil_aufgezaehlt(f), seed
    f = F.beschraenkt(12, 3, 2, 1)
    assert X.p_versuch_exakt(f) == anteil_aufgezaehlt(f)
    with pytest.raises(ValueError):
        X.anzahl_loesungen(F.zufalls_ksat(30, 23, 3, 1))


def test_naeherung_versagt_an_der_unerfuellbaren_formel():
    """Alle 8 Klauseln über 3 Variablen: unerfüllbar, obwohl (7/8)^8 > 0,34."""
    assert anteil_aufgezaehlt(F.block(8)) == 0 and X.p_versuch_naeherung(8, 3) > 0.34


def test_werte_rechnung():
    assert X.werte_alles_neu(200, 0.5) == 400 and X.werte_nur_verletzte(200, 3, 20) == 260
    assert X.werte_alles_neu(3, 0.0) == float("inf")


# ---- Schranken --------------------------------------------------------------------------------------------------------------------

def z_alle_teilmengen(menge, nb, p):
    menge = list(menge)
    s = Fraction(0)
    for r in range(len(menge) + 1):
        for j in itertools.combinations(menge, r):
            if all(b not in nb[a] for a, b in itertools.combinations(j, 2)):
                s += (-p) ** r
    return s


def test_shearer_gegen_alle_teilmengen_auf_300_zufallsgraphen():
    rng = random.Random(5)
    drin = draussen = 0
    for _ in range(300):
        m = rng.randrange(2, 9)
        kanten = [(a, b) for a, b in itertools.combinations(range(m), 2) if rng.random() < 0.5]
        nb = [sorted({b for a, b in kanten if a == i} | {a for a, b in kanten if b == i}) for i in range(m)]
        k = rng.choice((2, 3))
        p = Fraction(1, 2**k)
        unabh = [s for r in range(m + 1) for s in itertools.combinations(range(m), r)
                 if all(b not in nb[a] for a, b in itertools.combinations(s, 2))]
        rest = [[v for v in range(m) if v not in s and not any(v in nb[i] for i in s)] for s in unabh]
        bedingung = all(z_alle_teilmengen(r, nb, p) >= 0 for r in rest) and z_alle_teilmengen(range(m), nb, p) > 0
        ergebnis = G.shearer_allgemein(nb, k)
        assert (ergebnis.status == "da") == bedingung
        if bedingung:
            drin += 1
            z = z_alle_teilmengen(range(m), nb, p)
            summe = sum(p * z_alle_teilmengen([j for j in range(m) if j != i and j not in nb[i]], nb, p) for i in range(m)) / z
            assert ergebnis.exakt == summe
        else:
            draussen += 1
    assert drin > 50 and draussen > 20


def test_kleinste_hilfszahlen_liegen_unter_jedem_zufaellig_gefundenen_zulaessigen_vektor():
    nb = G.nachbarn(F.ring(5, "gegen"))
    _, x = G.kleinstes_x(nb, 0.125)
    rng = random.Random(1)
    zulaessig = 0
    for _ in range(100000):
        y = [rng.uniform(0.15, 0.55) for _ in range(5)]
        if all(0.125 <= y[a] * np.prod([1 - y[b] for b in nb[a]]) for a in range(5)):
            zulaessig += 1
            assert all(y[a] >= x[a] - 1e-12 for a in range(5))
    assert zulaessig > 30


# ---- Festlegen und Zuordnung -----------------------------------------------------------------------------------------------------------

def festlegen_brueche(n, klauseln, folge, gleichstand="wahr"):
    """Naive Fassung mit Brüchen: der Schätzer wird je Wert über ALLE Klauseln neu gerechnet."""
    a = [None] * n

    def schaetzer():
        s = Fraction(0)
        for c in klauseln:
            if any(a[lit >> 1] is not None and a[lit >> 1] != (lit & 1) for lit in c):
                continue
            s += Fraction(1, 2 ** sum(a[lit >> 1] is None for lit in c))
        return s

    for v in folge:
        wert = []
        for w in (0, 1):
            a[v] = w
            wert.append(schaetzer())
        if wert[0] == wert[1]:
            a[v] = 1 if gleichstand == "wahr" else 0
        else:
            a[v] = 0 if wert[0] < wert[1] else 1
    return a


def test_festlegen_gleich_naiver_bruchfassung():
    fehlschlaege = 0
    for seed in range(200):
        rng = random.Random(seed)
        f = F.zufalls_ksat(10, rng.randrange(5, 60), 3, seed)
        folge = list(range(10))
        rng.shuffle(folge)
        for regel in ("wahr", "falsch"):
            erwartet = festlegen_brueche(10, f.klauseln, folge, regel)
            assert B.festlegen(f, folge, regel) == erwartet, seed
            fehlschlaege += bool(kaputt(f.klauseln, erwartet))
    assert fehlschlaege > 20   # die Gegenprobe hat auch Fälle, in denen der Durchgang nicht löst


def test_zuordnung_gegen_networkx():
    nx = pytest.importorskip("networkx")
    ja = nein = 0
    for seed in range(300):
        rng = random.Random(seed)
        n = rng.randrange(3, 14)
        f = F.zufalls_ksat(n, rng.randrange(1, n + 1), 3, seed)
        g = nx.Graph()
        links = [("c", i) for i in range(f.m)]
        g.add_nodes_from(links)
        g.add_edges_from((("c", i), ("v", lit >> 1)) for i, c in enumerate(f.klauseln) for lit in c)
        voll = len([u for u in nx.bipartite.hopcroft_karp_matching(g, top_nodes=links) if u[0] == "c"]) == f.m
        b = B.zuordnung(f)
        assert (b is not None) == voll, seed
        if b is not None:
            assert not kaputt(f.klauseln, b)
            ja += 1
        else:
            nein += 1
    assert ja > 100 and nein > 5
