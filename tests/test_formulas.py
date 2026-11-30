"""Erzeuger: Aufbau, Eigenschaften, Wiederholbarkeit (auch in zwei Prozessen mit verschiedenem Hash-Zufall)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

import nwu_formulas as F

WURZEL = Path(__file__).resolve().parent.parent


def test_dreierring_ist_die_handformel(dreierring, dreierring_gleich):
    assert F.ring(3, "gegen") == dreierring
    assert F.ring(3, "gleich") == dreierring_gleich


def test_verletzt_nach_definition(dreierring):
    # s0 s1 s2 a0 a1 a2 = 0 1 1 0 0 0: nur C0 ist verletzt
    assert F.verletzt(dreierring, [0, 1, 1, 0, 0, 0]) == [0]
    assert F.verletzt(dreierring, [1, 1, 1, 0, 0, 0]) == []


@pytest.mark.parametrize("m", [3, 4, 7, 10, 99, 100])
def test_ring_vorzeichen(m):
    for vz, erwartet in (("gegen", m), ("gleich", 0), ("halb", m // 2)):
        stellen = F.ring_konfliktstellen(m, vz, 1)
        assert len(stellen) == erwartet and stellen <= set(range(m))
        f = F.ring(m, vz, 1)
        F.pruefe_formel(f)
        assert f.n == 2 * m and f.m == m and F.max_vorkommen(f) == 2
        # die gemeinsame Variable i steht in Klausel i und in Klausel i-1, entgegengesetzt genau an den Konfliktstellen
        for i in range(m):
            hier = next(l for l in f.klauseln[i] if l >> 1 == i)
            dort = next(l for l in f.klauseln[(i - 1) % m] if l >> 1 == i)
            assert (hier ^ dort) == (1 if i in stellen else 0)


def test_halb_haengt_vom_seed_ab_die_anderen_nicht():
    assert F.ring(40, "halb", 1) != F.ring(40, "halb", 2)
    assert F.ring(40, "gegen", 1) == F.ring(40, "gegen", 2)


def test_ring_braucht_drei_klauseln_und_bekannte_vorzeichen():
    with pytest.raises(ValueError):
        F.ring(2, "gegen")
    with pytest.raises(ValueError):
        F.ring_konfliktstellen(5, "bunt", 1)


@pytest.mark.parametrize("n,k,r", [(30, 3, 2), (200, 5, 3), (1000, 7, 7), (900, 9, 21)])
def test_beschraenkte_vorkommen_genau(n, k, r):
    for seed in (1, 2):
        f = F.beschraenkt(n, k, r, seed)
        F.pruefe_formel(f)
        zahl = [0] * n
        for c in f.klauseln:
            for l in c:
                zahl[l >> 1] += 1
        assert f.m == n * r // k and set(zahl) == {r}


def test_tausch_entfernt_doppelte_variablen():
    class Fest:
        def __init__(self):
            self.folge = [1, 0]   # Klausel 1, Platz 0

        def below(self, n):
            return self.folge.pop(0)

    gruppen = [[0, 0, 1], [2, 3, 4]]
    F.tausche_doppelte(gruppen, Fest())
    assert gruppen == [[0, 2, 1], [0, 3, 4]]


def test_beschraenkt_verlangt_teilbarkeit():
    with pytest.raises(ValueError):
        F.beschraenkt(10, 3, 2, 1)


def test_zufalls_ksat_anfang_ist_die_kleinere_formel():
    klein, gross = F.zufalls_ksat(50, 100, 3, 9), F.zufalls_ksat(50, 170, 3, 9)
    assert gross.klauseln[:100] == klein.klauseln
    F.pruefe_formel(gross)
    with pytest.raises(ValueError):
        F.zufalls_ksat(2, 1, 3, 1)


def test_klauselzahl():
    assert [F.klauselzahl_3sat(400, d) for d in (2.0, 2.7, 3.3)] == [800, 1080, 1320]


def test_block_hat_verschiedene_verbotene_muster():
    f = F.block(8)
    assert f.n == 3 and len({c for c in f.klauseln}) == 8
    # genau ein Muster je Belegung verletzt: bei g = 8 ist jede der 8 Belegungen verboten
    for bits in range(8):
        belegung = [(bits >> (2 - v)) & 1 for v in range(3)]
        assert len(F.verletzt(f, belegung)) == 1
    for g in (0, 9):
        with pytest.raises(ValueError):
            F.block(g)


def test_gegenbeispiel_groesse():
    f, folge = F.gegenbeispiel_baum(5)
    F.pruefe_formel(f)
    assert (f.m, f.n) == (243, 973) and F.max_vorkommen(f) == 3
    assert sorted(folge) == list(range(f.n))


def test_pruefe_formel_lehnt_doppelte_variable_ab():
    with pytest.raises(ValueError):
        F.pruefe_formel(F.Formel(3, ((0, 1, 2),)))   # Literale 0 und 1 gehören beide zu Variable 0


_PROZESS = """import sys
sys.path.insert(0, sys.argv[1])
import nwu_algorithm as A
import nwu_formulas as F

f = F.beschraenkt(200, 5, 3, 1)
e = A.ein_lauf(A.Vorlage(f), 'neu', 'zufall', 1, 10**6)
g = F.zufalls_ksat(100, 250, 3, 1)
h = A.ein_lauf(A.Vorlage(g), 'lauf', 'zufall', 1, 10**6)
print(f.klauseln, e.schritte, e.belegung, h.schritte, h.belegung, sorted(F.ring_konfliktstellen(30, 'halb', 1)))
"""


def test_gleicher_seed_gleicher_lauf_in_zwei_prozessen(tmp_path):
    skript = tmp_path / "zweiter_prozess.py"
    skript.write_text(_PROZESS, encoding="utf-8")
    ausgaben = []
    for hashseed in ("1", "2"):
        env = dict(os.environ, PYTHONHASHSEED=hashseed)
        r = subprocess.run([sys.executable, str(skript), str(WURZEL)], capture_output=True, text=True, env=env, timeout=120,
                           stdin=subprocess.DEVNULL)
        assert r.returncode == 0, r.stderr
        ausgaben.append(r.stdout)
    assert ausgaben[0] == ausgaben[1]
