"""Schrittweise festlegen und Zuordnung: Einheiten, Zusagen und Gegenfälle."""

import itertools

import pytest

import nwu_baselines as B
import nwu_formulas as F
from nwu_rng import SplitMix64


def test_waehle_wert_und_gleichstand():
    assert B.waehle_wert(3, 2, "falsch") == 1 and B.waehle_wert(2, 3, "wahr") == 0
    assert B.waehle_wert(0, 0, "wahr") == 1 and B.waehle_wert(0, 0, "falsch") == 0
    assert B.waehle_wert(1, 1, "zufall", SplitMix64(1)) in (0, 1)
    with pytest.raises(ValueError):
        B.waehle_wert(0, 0, "x")


def test_schaetzer_und_zusage():
    f = F.ring(100, "gegen")
    assert B.schaetzer_start(f) == 12.5 and B.zugesagt_hoechstens(f) == 12
    assert B.schaetzer_start(F.ring(3, "gegen")) == 0.375 and B.zugesagt_hoechstens(F.ring(3, "gegen")) == 0
    assert B.schaetzer_start(F.Formel(3, ())) == 0 and B.zugesagt_hoechstens(F.Formel(3, ())) == 0


def test_dreierring_in_allen_720_reihenfolgen(dreierring):
    for folge in itertools.permutations(range(6)):
        for regel in ("wahr", "falsch"):
            assert F.verletzt(dreierring, B.festlegen(dreierring, folge, regel)) == []


@pytest.mark.parametrize("vz", F.VORZEICHEN)
def test_ring_gelingt_in_jeder_reihenfolge_wegen_privater_variablen(vz):
    """Beweis: Wird die private Variable festgelegt und ist die Klausel noch offen, ist der erfüllende Wert echt besser."""
    f = F.ring(40, vz, 2)
    rng = SplitMix64(11)
    for _ in range(100):
        folge = list(range(f.n))
        rng.shuffle(folge)
        for regel in B.GLEICHSTAND:
            assert F.verletzt(f, B.festlegen(f, folge, regel, SplitMix64(3))) == []


def test_nie_mehr_verletzt_als_zugesagt():
    for seed in range(300):
        rng = SplitMix64(seed)
        f = F.zufalls_ksat(8, 1 + rng.below(38), 3, seed)
        folge = list(range(8))
        rng.shuffle(folge)
        for regel in ("wahr", "falsch"):
            assert len(F.verletzt(f, B.festlegen(f, folge, regel))) <= B.zugesagt_hoechstens(f)


def test_gleichstandsregeln_weichen_auf_einer_instanz_ab():
    f = F.zufalls_ksat(20, 60, 3, 5)
    assert B.festlegen(f, gleichstand="wahr") != B.festlegen(f, gleichstand="falsch")


def test_gegenbeispiel_unter_der_e_form_scheitert_in_der_baufolge():
    f, folge = F.gegenbeispiel_baum(5)
    assert len(F.verletzt(f, B.festlegen(f, folge))) == 1
    assert F.verletzt(f, B.festlegen(f, folge[::-1])) == []


def test_gegenbeispiel_neuwuerfeln_loest():
    import nwu_algorithm as A

    f, _ = F.gegenbeispiel_baum(5)
    s = A.viele_laeufe(A.Vorlage(f), "neu", "zufall", 1, 200, 10**6)
    assert s.geloest.all()


def test_zuordnung_an_der_mini_instanz(dreierring):
    b = B.zuordnung(dreierring)
    assert b is not None and F.verletzt(dreierring, b) == []


def test_zuordnung_unmoeglich():
    assert B.zuordnung(F.block(4)) is None                       # 4 Klauseln, 3 Variablen
    f = F.Formel(6, F.block(3).klauseln + ((0, 2, 4),))          # 4 Klauseln teilen 3 Variablen: kein Matching, obwohl m <= n
    assert f.m <= f.n and B.zuordnung(f) is None
    assert B.zuordnung(F.Formel(2, ())) == [0, 0]


def test_zuordnung_gelingt_immer_bei_hoechstens_k_vorkommen():
    """Satz von Hall: s Klauseln berühren mindestens s*k/r >= s Variablen. 1 000 Formeln."""
    for seed in range(1000):
        f = F.beschraenkt(30, 3, 2 if seed % 2 else 3, seed)
        b = B.zuordnung(f)
        assert b is not None and F.verletzt(f, b) == [], seed


def test_gegenfall_ohne_die_vorkommensschranke():
    alle8 = F.block(8)
    assert F.max_vorkommen(alle8) == 8 and B.zuordnung(alle8) is None
