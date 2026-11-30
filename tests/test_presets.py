"""Presets: vollständig und gültig, Zufalls-Seed 1 (vor dem Rechnen festgelegt), und je Preset die erscheinenden Verdikt-Zeilen.

Die Zeilen sind eingefroren: Sie zeigen, was jedes Preset verspricht (und was beim Zufalls-Seed 1 wirklich herauskommt)."""

import functools

import pytest

import nwu_constants as C
import nwu_daten as D
import nwu_evaluation as ev
import nwu_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_werte_in_den_reglergrenzen_und_seed_1():
    for preset in C.PRESETS.values():
        assert preset["seed"] == 1
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            wert = preset[key]
            if spec.wahl is not None:
                assert wert in spec.wahl, (key, wert)
            else:
                assert spec.lo <= wert <= spec.hi
        assert preset["budget"] in P.budget_optionen(preset["sat_n"])


def test_standard_preset_gleich_standardeinstellung():
    assert ev.aus_preset(next(iter(C.PRESETS))) == ev.Einstellung()
    assert ev.Einstellung() == ev.Einstellung(**{k: P.SETTING_SPECS[s].default for k, s in P.PRESET_KEYS.items()})


def test_alle_presets_sind_verschieden():
    assert len({ev.aus_preset(n) for n in C.PRESETS}) == len(C.PRESETS)


@functools.lru_cache(maxsize=None)
def zeilen(name):
    """Dieselben Schritte wie die App: Läufe, Tafel, Leiter, Messung, vier Verdikte."""
    e = ev.aus_preset(name)
    lauf = ev.hauptlauf(e)
    ohne = ev.ohne_zufall(lauf.formel)
    f = lauf.formel
    v = ev.versuch(e.familie, f)
    le = ev.leiter(e.familie, f)
    mess = None if e.familie == "sat" else ev.messe(f, e.regel, e.seed)
    if e.familie == "sat":
        en, art = None, "keine"
    elif le.extremal and le.sprossen["shearer"].status == "da":
        en, art = le.sprossen["shearer"].wert, "exakt"
    else:
        en, art = mess.mittel, "gemessen"
    e1 = ev.E1(e.familie, f.n, f.m, f.k, v.art, v.p, en, art, lauf.neu.schritte, lauf.neu.geloest, lauf.neu.rest, lauf.budget,
               ev.zusage_satz(le))
    assert ev.pruefe_ergebnis(f, lauf.neu) is None and ev.pruefe_ergebnis(f, lauf.zufallslauf) is None
    if mess is not None:
        assert ev.startpruefung(f.m, f.k, mess) is None and mess.ungeloest == 0
    e3 = ev.E3(le, None if mess is None else mess.mittel, None if mess is None else mess.se)
    e4 = ev.verdikt_e4(ev.zelle_bei(D.wandzelle(e.sat_n, e.sat_mn), e.budget))
    return (ev.verdikt_e1(e1), ev.verdikt_e2(ev.e2_daten(e, lauf, ohne, mess), D.weniger_schritte_prozent()), ev.verdikt_e3(e3), e4)


# Je Preset: Kern jeder erscheinenden Zeile (E1, E2, E3 in dieser Reihenfolge, dann E4)
_ZUORDNUNG = "Diese Formel löst auch eine feste Zuordnung ohne Zufall"
_E4 = "Der Zufallslauf löst hier mehr Formeln. (Neuwürfeln 15 von 20, Zufallslauf 20 von 20.)"
ERWARTET = {
    "Ring mit Konflikten": {
        "e1": ["Alles neu zu würfeln zieht im Mittel das 5.746.994-Fache",
               "Dieser Lauf lag mit 28 Neuziehungen über der Zusage aus Satz 1.2 oder 6.1 (23,61)"],
        "e2": [_ZUORDNUNG, "Der Schätzer sagte nur höchstens 12 verletzte Klauseln zu. Hier gelingt das in jeder Reihenfolge",
               "Zufallslauf weniger Schritte als das Neuwürfeln (22 gegen 28)",
               "Zufallslauf 16,20 ± 0,11, Neuwürfeln 20,36 ± 0,13 Schritte (± ein Standardfehler); der Zufallslauf braucht weniger"],
        "e3": ["Das e in der Faustform kostet hier die Zusage.", "Der Konfliktgraph ändert hier nichts",
               "Messung (20,36) und exakter Wert (20,71) liegen 2,7 Standardfehler auseinander"],
        "e4": _E4,
    },
    "Ring ohne Konflikte": {
        "e1": ["Alles neu zu würfeln zieht im Mittel das 92.769-Fache"],
        "e2": [_ZUORDNUNG, "Der Schätzer sagte nur höchstens 12 verletzte Klauseln zu", "In diesem Lauf brauchten beide gleich viele Schritte (12)",
               "Zufallslauf 11,58 ± 0,07, Neuwürfeln 12,50 ± 0,08"],
        "e3": ["Das e in der Faustform kostet hier die Zusage."],
        "e4": _E4,
    },
    "Nur die schärferen Formen": {
        "e1": ["Alles neu zu würfeln zieht im Mittel das 11,6-Fache"],
        "e2": [_ZUORDNUNG, "Der Schätzer sagte nur höchstens 2 verletzte Klauseln zu.", "beide gleich viele Schritte (1)",
               "Zufallslauf 2,93 ± 0,04, Neuwürfeln 3,50 ± 0,05"],
        "e3": ["Die Formen mit x auf dem Graphen gemeinsamer Variablen schweigen, eine schärfere gibt eine Zusage: kleinstes x, "
               "Konfliktgraph und Shearer-Schranke"],
        "e4": _E4,
    },
    "Kleiner Ring": {
        "e1": ["gelingt hier mit Wahrscheinlichkeit 0,625; dafür braucht es das Lemma nicht."],
        "e2": [_ZUORDNUNG, "zugesagt war die Lösung", "beide gleich viele Schritte (0)", "Zufallslauf 0,49 ± 0,02, Neuwürfeln 0,64 ± 0,02"],
        "e3": ["Das e in der Faustform kostet hier die Zusage.", "Der Konfliktgraph ändert hier nichts",
               "Messung (0,64) und exakter Wert (0,60) sind nicht trennbar"],
        "e4": _E4,
    },
    "Ohne Zusage": {
        "e1": ["weder einen Faktor noch eine Wahrscheinlichkeit je Formel"],
        "e2": ["Eine Zuordnung gibt es hier nicht. Es gibt mehr Klauseln als Variablen.",
               "Ein Durchgang lässt 13 Klauseln verletzt. Neuwürfeln löst die Formel.",
               "Zufallslauf weniger Schritte als das Neuwürfeln (1.132 gegen 5.194)"],
        "e3": ["Keine der gerechneten Formen gibt eine Zusage."],
        "e4": _E4,
    },
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_zeigt_die_eingefrorenen_zeilen(name):
    e1, e2, e3, e4 = zeilen(name)
    soll = ERWARTET[name]
    for gruppe, ist in zip(("e1", "e2", "e3"), (e1, e2, e3)):
        assert len(ist) == len(soll[gruppe]), (gruppe, [t for _, t in ist])
        for (_, text), teil in zip(ist, soll[gruppe]):
            assert teil in text, (gruppe, text)
    assert soll["e4"] in e4[1]
    assert not [t for art, t in e1 + e2 + e3 if art == "error"]
