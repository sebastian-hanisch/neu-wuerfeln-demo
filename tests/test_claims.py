"""Jede Zahl der README wird hier belegt: aus den eingefrorenen Messreihen (data/) oder live gerechnet, und die Zeile mit
der Zahl muss wörtlich in der README stehen. Ein Teil der Messreihen wird neu gerechnet und mit der Datei verglichen."""

import importlib.util
import json
import math
from fractions import Fraction
from pathlib import Path

import pytest

import nwu_algorithm as A
import nwu_baselines as B
import nwu_bounds as G
import nwu_constants as C
import nwu_daten as D
import nwu_evaluation as ev
import nwu_exact as X
import nwu_formulas as F
from test_oracle_neu_wuerfeln import kette_exakt, kette_lauf_exakt

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _werkzeug():
    spec = importlib.util.spec_from_file_location("nwu_make_data", ROOT / "tools" / "nwu_make_data.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


MAKE = _werkzeug()


def steht(*zeilen):
    for z in zeilen:
        assert z in README, f"fehlt in der README: {z!r}"


def z2(x, stellen=2):
    return ev.zahl(x, stellen)


# ---------------------------------------------------------------- Faktoren (B-Tabelle)

FAKTOR_FEST = {  # (k, n): (Mittel, Faktor x-Form, Faktor kleinstes x, Faktor Konfliktgraph)
    (5, 1000): (21.190, 2.83, 1.64, 1.125), (7, 1000): (8.575, 2.78, 1.66, 1.125), (9, 900): (4.493, 2.60, 1.77, 1.134),
    (9, 3600): (18.045, 2.59, 1.86, 1.134), (5, 200): (4.222, 2.84, 1.60, 1.123),
}


def test_faktortabelle_und_readmezeilen():
    assert {(z["k"], z["n"]) for z in D.faktoren()} == set(FAKTOR_FEST)
    for z in D.faktoren():
        mittel, fx, fje, fko = FAKTOR_FEST[(z["k"], z["n"])]
        assert z["laeufe"] == 40000 and z["formeln"] == 20 and z["e_form"]
        assert round(z["neu"]["zufall"][0], 3) == mittel
        assert (round(z["faktor_x_form"], 2), round(z["faktor_x_je"], 2), round(z["faktor_konflikt"], 3)) == (fx, fje, fko)
        assert z["faktor_x_form"] == pytest.approx(z["x_form"]["mittel"] / z["neu"]["zufall"][0])
        assert abs(z["start_mittel"] - z["start_erwartet"]) < 4 * z["start_se"]             # Fehlerprüfung Startzahl
        steht(f"| {z['k']} / {z['vorkommen']} | {ev.ganz(z['m'])} | {z['d_max']} | {z2(z['neu']['zufall'][0], 3)} ± {z2(z['neu_se'], 3)} "
              f"| {z2(z['x_form']['mittel'])} ({z2(z['faktor_x_form'])}) | {z2(z['x_je']['mittel'])} ({z2(z['faktor_x_je'])}) "
              f"| {z2(z['konflikt']['mittel'])} ({z2(z['faktor_konflikt'], 3)}) |")


def test_faktor_spannen_der_kernaussage():
    kern = [z for z in D.faktoren() if (z["k"], z["n"]) in ((5, 1000), (7, 1000), (9, 900))]
    xs, je, ko = ([z[s] for z in kern] for s in ("faktor_x_form", "faktor_x_je", "faktor_konflikt"))
    assert (round(min(xs), 1), round(max(xs), 1)) == (2.6, 2.8)
    assert (round(min(je), 1), round(max(je), 1)) == (1.6, 1.8)
    assert all(1.12 < v < 1.14 for v in ko)
    steht("2,6- bis 2,8-Fachen", "1,6- bis 1,8-Fachen", "rund 1,13-Fachen")
    gross = D.faktorzeile(9, 3600)
    assert gross["m"] == 4 * D.faktorzeile(9, 900)["m"]
    steht(f"(m = {ev.ganz(gross['m'])}) liegt\ndie Schranke mit kleinstem x beim {z2(gross['faktor_x_je'])}-Fachen")
    ring_lo, ring_hi = D.ring_x_form_faktoren()
    assert (round(ring_lo, 1), round(ring_hi, 1)) == (2.4, 4.0)
    steht(f"die x-Form beim {z2(ring_lo, 1)}- bis {z2(ring_hi, 1)}-Fachen")


def test_anfangs_verletzte_machen_den_groessten_teil_aus():
    anteile = [100 * z["start_erwartet"] / z["neu"]["zufall"][0] for z in D.faktoren()]
    assert (round(min(anteile)), round(max(anteile))) == (88, 91)
    steht("88 bis 91 %")


def test_regel_in_den_faktorzeilen_nicht_trennbar():
    hoechstens = D.regel_unterschiede()["faktorzeilen_max_se"]
    assert hoechstens <= 2
    steht(f"höchstens {z2(hoechstens, 1)} Standardfehler")


def test_zufallslauf_weniger_schritte_innerhalb_der_bedingung():
    lo, hi = D.weniger_schritte_prozent()
    assert (round(lo, 1), round(hi, 1)) == (6.1, 7.1)
    paar = [z["paar_neu_lauf"] for z in D.faktoren()]
    se = [d / s for d, s in paar]
    assert min(se) > 40
    steht(f"{z2(lo, 1)} bis {z2(hi, 1)} % weniger Schritte", f"{round(min(se))} bis {round(max(se))} Standardfehler")
    z = D.faktorzeile(5, 1000)
    steht(f"{z2(z['geaendert_lauf'], 1)} gegen {z2(z['geaendert_neu'], 1)} geänderte Werte")
    nach = [z["gezogen_nach_start"] for z in D.faktoren() if z["n"] != 200]
    steht(f"im Mittel rund {round(min(nach), -1):.0f} bis {round(max(nach), -1):.0f} nachgezogene Werte")


def test_ohne_zufall_unter_der_bedingung():
    zeilen = [z for z in D.faktoren() if z["n"] != 200]
    for z in zeilen:
        o = z["ohne_zufall"]
        assert o["durchgang_nummern_wahr"] == o["durchgang_nummern_falsch"] == 20
        assert o["durchgang_folgen_wahr"] == o["durchgang_folgen_falsch"] == 100
        assert o["zuordnung_moeglich"] == (20 if z["m"] <= z["n"] else 0)
        assert o["zugesagt_hoechstens"] == z["m"] // 2 ** z["k"]
        steht(f"| {z['k']} / {z['vorkommen']} (m = {ev.ganz(z['m'])}) | "
              + (f"{o['zuordnung_moeglich']} von 20" if z["m"] <= z["n"] else "unmöglich (m > n)")
              + f" | 20 von 20 und 100 von 100 | höchstens {o['zugesagt_hoechstens']} | {z2(z['lauf'][0])} / {z2(z['neu']['zufall'][0])} |")
    assert sum(z["ohne_zufall"]["durchgang_nummern_wahr"] for z in zeilen) == 80
    assert sum(z["ohne_zufall"]["zuordnung_moeglich"] for z in zeilen) == 40
    assert sum(z["ohne_zufall"]["durchgang_folgen_wahr"] for z in zeilen) == 400
    assert sum(z["ohne_zufall"]["durchgang_folgen_falsch"] for z in zeilen) == 400
    steht("80 von 80", "40 dieser 80", "in 400 Zufallsfolgen")


def test_faktorzeile_n200_neu_gerechnet():
    """Neu gerechnet und mit der Datei verglichen (Zufall aus SplitMix64, Gleitkomma relativ 1e-9)."""
    alt_zeilen, alt_laeufe = MAKE.FAKTOR_ZEILEN, MAKE.FAKTOR_LAEUFE
    MAKE.FAKTOR_ZEILEN = ((5, 3, 200),)
    try:
        neu = json.loads(json.dumps(MAKE.teil_faktoren()))["zeilen"][0]
    finally:
        MAKE.FAKTOR_ZEILEN, MAKE.FAKTOR_LAEUFE = alt_zeilen, alt_laeufe
    assert MAKE.vergleiche(D.faktorzeile(5, 200), neu) == []


# ---------------------------------------------------------------- Ring: alles neu würfeln und Leiter

def test_tabelle_alles_neu_wuerfeln_am_ring():
    for m in (8, 25, 50, 100):
        f = F.ring(m, "gegen")
        p = float(X.p_versuch_ring(f))
        er = G.shearer_ring(m).wert
        union = f"{X.union_bound(m, 3):g}".replace(".", ",")
        steht(f"| {m} | {union} | {ev.gross(p)} | {ev.gross(1 / p)} | {z2(er)} |")
    f = F.ring(100, "gegen")
    p = float(X.p_versuch_ring(f))
    alles, nur = f.n / p, f.n + 3 * G.shearer_ring(100).wert
    steht(f"{ev.gross(alles)} gegen {ev.gross(nur)} gezogene Werte")
    f8 = F.ring(8, "gegen")
    steht(f"{ev.gross(f8.n / float(X.p_versuch_ring(f8)))} gegen {ev.gross(f8.n + 3 * G.shearer_ring(8).wert)}")
    steht(f"{ev.gross(float(X.p_versuch_ring(F.ring(100, 'gleich'))))}")


def test_leiter_am_ring_100():
    namen = {"gegen": "entgegengesetzt", "halb": "halb und halb", "gleich": "gleich"}
    zeilen = {r["vorzeichen"]: r for r in D.familien()["ring_leiter"]}
    for r in zeilen.values():
        assert r["d"] == 2 and not r["e_form"]
        assert r["x_form"]["mittel"] == 50.0 and r["x_je"]["mittel"] == pytest.approx(100 * (math.sqrt(5) - 2))
        assert r["shearer"] == pytest.approx(50 * (math.sqrt(2) - 1))
    assert zeilen["gegen"]["konflikt"]["mittel"] == pytest.approx(zeilen["gegen"]["x_je"]["mittel"])
    assert zeilen["gleich"]["konflikt"]["mittel"] == pytest.approx(100 / 7)
    steht("| kleinstes x, Konfliktgraph | " + " | ".join(z2(zeilen[v]["konflikt"]["mittel"]) for v in namen) + " |",
          "| **gemessen** (20 000 Läufe je Spalte) | "
          + " | ".join(f"**{z2(zeilen[v]['neu'][0])} ± {z2(zeilen[v]['neu'][1])}**" for v in namen) + " |",
          "| Zufallslauf (Vergleich) | " + " | ".join(f"{z2(zeilen[v]['lauf'][0])} ± {z2(zeilen[v]['lauf'][1])}" for v in namen) + " |")
    g = zeilen["gegen"]
    assert abs(g["neu"][0] - g["shearer"]) < 2 * g["neu"][1]
    assert g["anteil_ueber_x_form"] == 0.0
    steht(f"{z2(100 * g['anteil_ueber_x_je'], 1)} % der 20 000 Läufe", f"größte Lauf {g['groesster_lauf']}")


def test_ring_formeln_je_zufalls_seed():
    """Nur bei halb und halb liefern die 10 Zufalls-Seeds der Messung verschiedene Ringe."""
    anzahl = {v: len({F.ring(100, v, s).klauseln for s in MAKE.MESS_SEEDS[:10]}) for v in F.VORZEICHEN}
    assert anzahl == {"gegen": 1, "halb": 10, "gleich": 1}
    for r in D.familien()["ring_leiter"]:
        assert r["formeln"] == 10 and r["laeufe"] == 20000
    assert D.regelzelle("ring100_gleich")["laeufe"] == 200000
    steht("Bei halb und halb sind das 10 Vorzeichen-Ziehungen", "entsteht jedes Mal derselbe Ring",
          "ebenso bei den 200.000 Läufen der Auswahlregel am Ring")


def test_block_zufallslauf_braucht_ab_zwei_klauseln_mehr_schritte():
    """Exakte Ketten mit Brüchen (eigener Rechenweg aus dem Orakel-Modul) für den Block der Seite."""
    werte = {g: (kette_lauf_exakt(3, F.block(g).klauseln), kette_exakt(3, F.block(g).klauseln, "zufall")) for g in range(1, 8)}
    assert werte[1][0] < werte[1][1]
    assert all(lauf > neu for g, (lauf, neu) in werte.items() if g >= 2)
    assert werte[2] == (Fraction(3, 8), Fraction(1, 3))
    # die Aussage gilt für diese Musterwahl: bei zwei Mustern, die sich in zwei Variablen unterscheiden, liegt der Lauf darunter
    alle = F.block(8).klauseln
    assert kette_lauf_exakt(3, (alle[0], alle[3])) < kette_exakt(3, (alle[0], alle[3]), "zufall")
    steht("braucht der Zufallslauf bei g = 2 bis 7 Klauseln im Erwartungswert", "bei g = 2 exakt 3/8 gegen 1/3; bei g = 1 sind es weniger")
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "Auf dem Block der Seite mit zwei Klauseln braucht er im Erwartungswert 3/8 Schritte, das Neuwürfeln 1/3" in app


def test_ring_leiter_halb_neu_gerechnet():
    neu = json.loads(json.dumps(MAKE.ring_leiter()))
    assert MAKE.vergleiche(D.familien()["ring_leiter"], neu) == []


# ---------------------------------------------------------------- k = 3, jede Variable 2-mal

def test_k3_familie_neu_gerechnet_und_readme():
    alt = D.familien()["k3"]
    neu = json.loads(json.dumps(MAKE.k3_familie()))
    assert MAKE.vergleiche(alt, neu) == []
    assert alt["zusage"] == {"e": 0, "x": 0, "x_je": 0, "konflikt": 16, "shearer": 20}
    assert alt["kleinste_luft_in_se"] > 4
    o = alt["ohne_zufall"]
    assert o["zuordnung_moeglich"] == 20 and o["durchgang_nummern_wahr"] == o["durchgang_nummern_falsch"] == 20
    steht("| e-Form | x-Form | kleinstes x je Klausel | Konfliktgraph | Shearer |",
          f"| {alt['zusage']['e']} | {alt['zusage']['x']} | {alt['zusage']['x_je']} | {alt['zusage']['konflikt']} | {alt['zusage']['shearer']} |",
          f"{z2(alt['mittel']['min'])} bis {z2(alt['mittel']['max'])}", f"{z2(alt['konflikt']['min'])} bis {z2(alt['konflikt']['max'])}",
          f"{z2(alt['shearer']['min'])} bis {z2(alt['shearer']['max'])}",
          f"{z2(alt['p_exakt_durch_naeherung']['min'])}- bis {z2(alt['p_exakt_durch_naeherung']['max'])}-Fachen")
    # Gegenprobe zur Nullspalte: derselbe Programmzweig liefert am Ring eine Zusage
    assert G.schranke_aus_nachbarn(G.nachbarn(F.ring(100, "gegen")), 3).wert == pytest.approx(23.6068, abs=1e-4)
    # bei k = 3 gilt Shearer für jede solche Formel ohne Messung (Satz 14: höchstens 3 Nachbarn, p < 4/27)
    for s in range(1, 21):
        f = F.beschraenkt(30, 3, 2, s)
        assert G.groesster_grad(G.nachbarn(f)) <= 3 and Fraction(1, 8) < Fraction(4, 27)


def test_k5_naeherung_readme():
    v = D.familien()["k5_naeherung"]
    assert v["naeherung"] == pytest.approx((31 / 32) ** 120)
    assert 0.9 < v["verhaeltnis"]["min"] < v["verhaeltnis"]["max"] < 1.1
    steht(f"{z2(v['verhaeltnis']['min'])}- bis {z2(v['verhaeltnis']['max'])}-Fachen")


def test_k5_stichprobe_zaehler_gegen_aufzaehlung():
    """Der blockweise Zähler stimmt auf einer kleinen Formel mit der exakten Wahrscheinlichkeit überein (4 Standardfehler)."""
    f = F.zufalls_ksat(14, 12, 3, 8)
    p = float(X.p_versuch_exakt(f))
    versuche = 64 * 4000
    gemessen = MAKE.anteil_erfuellender_versuche(f, 3, versuche) / versuche
    assert abs(gemessen - p) < 4 * math.sqrt(p * (1 - p) / versuche)


def test_gegenbeispiel_243_klauseln():
    g = D.familien()["gegenbeispiel"]
    assert (g["m"], g["n"], g["d"], g["max_vorkommen"], g["zugesagt_hoechstens"]) == (243, 973, 10, 3, 7)
    assert g["e_wert"] <= 1 and g["schaetzer"] == 243 / 32
    for regel in ("wahr", "falsch"):
        assert g[f"baufolge_{regel}"] == 1 and g[f"rueckwaerts_{regel}"] == 0 and g[f"zufallsfolgen_mit_fehler_{regel}"] == 0
    assert g["zuordnung_loest"] and g["neuwuerfeln_geloest_von_2000"] == 2000
    f, folge = F.gegenbeispiel_baum(5)
    assert len(F.verletzt(f, B.festlegen(f, folge, "falsch"))) == 1
    for regel in ("wahr", "falsch"):                                          # nach Nummern gelingt der Durchgang
        assert not F.verletzt(f, B.festlegen(f, gleichstand=regel))
    steht("nach Nummern, in der umgekehrten Baufolge und in 1 000 Zufallsfolgen je Regel gelingt er")
    assert "(nach Nummern löst er auch diese)" in (ROOT / "app.py").read_text(encoding="utf-8")
    steht(f"{g['m']} Klauseln, {g['n']} Variablen", f"e · p · (d+1) = {z2(g['e_wert'], 3)}", f"Schätzer {z2(g['schaetzer'])}",
          "1 000 Zufallsfolgen", f"{z2(g['neuziehungen'][0])} ± {z2(g['neuziehungen'][1])} Neuziehungen")


# ---------------------------------------------------------------- Auswahlregel

def test_regeltabelle_readme():
    namen = {"ring100_gegen": "Ring m = 100, entgegengesetzt", "ring100_halb": "Ring m = 100, halb und halb",
             "ring100_gleich": "Ring m = 100, gleich", "k3": "k = 3, 2 Vorkommen", "sat100_2.0": "3-SAT n = 100, m/n = 2,0",
             "sat100_2.4": "3-SAT n = 100, m/n = 2,4", "sat400_2.4": "3-SAT n = 400, m/n = 2,4"}
    assert [z["name"] for z in D.regeln()] == list(namen)
    for z in D.regeln():
        assert z["ungeloest"] == 0
        stellen = 3 if z["neu"]["zufall"][0] < 100 else 1
        werte = " / ".join(z2(z["neu"][r][0], stellen) for r in A.REGELN)
        gemischt = " / ".join(z2(z["umnummeriert"][r][0], stellen) for r in ("vor", "rueck")) if "umnummeriert" in z else "nicht gemessen"
        steht(f"| {namen[z['name']]} | {ev.ganz(z['laeufe'])} | {werte} | {gemischt} |")


def test_regel_aussagen():
    u = D.regel_unterschiede()
    steht(f"bis zu {z2(u['ring_prozent'], 1)} %", f"bis zu {z2(u['sat100_prozent'], 1)} %")
    gegen = D.regelzelle("ring100_gegen")
    assert all(abs(gegen[s][0]) <= 2 * gegen[s][1] for s in D.PAARE)          # extremal: nicht trennbar
    k3 = D.regelzelle("k3")
    k3_max = max(abs(k3[s][0]) / k3[s][1] for s in D.PAARE)
    k3_prozent = 100 * max(abs(k3[s][0]) for s in D.PAARE) / k3["neu"]["zufall"][0]
    gross = D.regelzelle("sat400_2.4")
    assert all(abs(gross[s][0]) <= 2 * gross[s][1] for s in D.PAARE)
    steht(f"höchstens {z2(k3_prozent, 1)} % ({z2(k3_max, 1)} Standardfehler)")
    folge = len(D.regeln()) * len(D.PAARE)
    gemischt = sum(s in z.get("umnummeriert", {}) for z in D.regeln() for s in D.PAARE)
    steht(f"{folge + gemischt} gepaarte Vergleiche ({folge} in der Erzeugungsfolge, {gemischt} mit gemischten Nummern)")


def test_regelzelle_k3_neu_gerechnet():
    formeln = [(F.beschraenkt(30, 3, 2, s), s) for s in MAKE.MESS_SEEDS]
    neu = json.loads(json.dumps(MAKE.zelle_regeln("k3", formeln, 4000, mischen=True)))
    assert MAKE.vergleiche(D.regelzelle("k3"), neu) == []


# ---------------------------------------------------------------- Symmetrische Fassungen

def test_tabelle_groesstes_d():
    def zeile(bedingung, start=0):
        return " / ".join(str(max(d for d in range(start, 200) if bedingung(k, d))) for k in (3, 5, 7))
    steht(f"| e-Form | {zeile(G.e_form_gilt)} |", f"| x-Form | {zeile(G.x_form_gilt)} |",
          f"| Shearer symmetrisch | {' / '.join(str(G.groesstes_d(k, G.shearer_symmetrisch_gilt)) for k in (3, 5, 7))} |")


def test_handbeispiel_dreierring():
    assert G.x_form_schranke(3, 3, 2).wert == 1.5
    assert G.schranke_aus_nachbarn(G.nachbarn(F.ring(3, "gegen")), 3).wert == pytest.approx(3 * (math.sqrt(5) - 2))
    assert G.shearer_ring(3).exakt == Fraction(3, 5)
    steht("3/2 > 0,708 > 3/5", "40 von 64", "129/343")


# ---------------------------------------------------------------- Wand

def zellen_aller_n():
    return [(n, z) for n in C.SAT_N for z in D.wand(n)["zellen"]]


def dichte_text(x):
    return z2(x, 1)


def test_wandtabelle_in_der_readme():
    for n, z in zellen_aller_n():
        assert z["formeln"] == 20 and z["budgets"] == list(MAKE.WAND_BUDGETS[n])
        spalten = []
        for art in ("neu", "lauf"):
            werte = [str(w) for w in z[art]] + (["nicht gemessen"] if n == 1600 else [])
            spalten.append(" / ".join(werte))
        steht(f"| {n} | {dichte_text(z['dichte'])} | {spalten[0]} | {spalten[1]} | {z['durchgang']['wahr']} / {z['bis_100_durchgaenge']['wahr']} |")


def test_wand_aussagen_ueber_das_ganze_raster():
    kombis = [(z["neu"][i], z["lauf"][i]) for _, z in zellen_aller_n() for i in range(len(z["budgets"]))]
    assert len(kombis) == 41 and all(lauf >= neu for neu, lauf in kombis)
    mehr = sum(lauf > neu for neu, lauf in kombis)
    assert mehr == 18
    beide = [z for _, z in zellen_aller_n() if z["median_je_klausel_neu"] and z["median_je_klausel_lauf"]]
    assert len(beide) == 12 and all(z["median_je_klausel_lauf"] < z["median_je_klausel_neu"] for z in beide)
    beispiel = D.wandzelle(400, 2.4)
    steht("in allen 41 Kombinationen", f"(in {mehr} mehr)", "12 Zellen, in denen beide etwas lösten",
          f"{z2(beispiel['median_je_klausel_lauf'])} gegen {z2(beispiel['median_je_klausel_neu'])}")
    # bei größerem n in keiner Zelle mit gleichem Budget mehr gelöst; mehr Budget nie weniger
    for dichte in C.SAT_DICHTEN:
        for budget in C.BUDGETS:
            for art, i in (("neu", 0), ("lauf", 1)):
                folge = [w[i] for n in C.SAT_N if (w := ev.zelle_bei(D.wandzelle(n, dichte), budget)) is not None]
                assert folge == sorted(folge, reverse=True), (dichte, budget, art)
    for _, z in zellen_aller_n():
        assert z["neu"] == sorted(z["neu"]) and z["lauf"] == sorted(z["lauf"])
        # bis zu 100 Durchgänge lösten bei 10·m und 100·m in keiner Zelle mehr als das Neuwürfeln
        for budget in (10, 100):
            assert ev.zelle_bei(z, budget)[0] >= max(z["bis_100_durchgaenge"].values())
        assert abs(z["durchgang"]["wahr"] - z["durchgang"]["falsch"]) <= 1
        assert abs(z["bis_100_durchgaenge"]["wahr"] - z["bis_100_durchgaenge"]["falsch"]) <= 1
    assert all(max(z["durchgang"].values()) == 0 for n, z in zellen_aller_n() if n >= 400)
    steht(f"n = 100, m/n = 3,3: {' / '.join(map(str, D.wandzelle(100, 3.3)['neu']))}",
          f"n = 400, m/n = 2,7: {' / '.join(map(str, D.wandzelle(400, 2.7)['neu']))}")


def test_grenzen_der_zusage_und_keine_zusage_im_raster():
    g = {n: D.wand(n)["grenzen"] for n in C.SAT_N}
    hoechste = [g[n]["konflikt"]["max"] for n in C.SAT_N]
    assert max(hoechste) < min(C.SAT_DICHTEN)
    assert all(g[n]["konflikt"]["offen"] == 0 for n in C.SAT_N)
    steht(f"höchstens bei {z2(hoechste[0])} (n = 100), {z2(hoechste[1])} (n = 400) und {z2(hoechste[2])} (n = 1600)",
          "Median " + " / ".join(z2(g[n]["konflikt"]["median"]) for n in C.SAT_N),
          "Graphen gemeinsamer Variablen " + " / ".join(z2(g[n]["gemeinsam"]["median"]) for n in C.SAT_N))


def test_andere_formeln():
    a = D.wand(400)["andere_formeln"]
    assert (a["formeln"], a["neu"], a["lauf"], a["beide"], a["lauf_weniger_schritte"]) == (40, 35, 40, 35, 35)
    steht(f"das Neuwürfeln {a['neu']}, der Zufallslauf {a['lauf']}", f"auf allen {a['beide']}, die beide lösten")


def test_wandzellen_neu_gerechnet():
    """Zwei Zellen und die Grenzen bei n = 100 neu gerechnet (alles aus SplitMix64 und ganzen Zahlen)."""
    for dichte in (2.0, 2.4, 2.7):
        neu = json.loads(json.dumps(MAKE.wandzelle(100, dichte)))
        assert MAKE.vergleiche(D.wandzelle(100, dichte), neu) == [], dichte
    neu = json.loads(json.dumps(MAKE.wand_grenzen(100)))
    assert MAKE.vergleiche(D.wand(100)["grenzen"], neu) == []


def test_datendateien_nennen_quelle_und_stand():
    for name in ("faktoren", "regeln", "familien", "wand_100", "wand_400", "wand_1600"):
        d = D.lade(name)
        assert d["quelle"].startswith("tools/nwu_make_data.py --teil") and d["stand"] == "2026-11-30"


def test_vergleichsfunktion_findet_abweichungen():
    a = {"x": [1, 2.0, "a"], "y": {"z": None}}
    assert MAKE.vergleiche(a, json.loads(json.dumps(a))) == []
    assert MAKE.vergleiche(a, {"x": [1, 2.0, "b"], "y": {"z": None}})
    assert MAKE.vergleiche(a, {"x": [2, 2.0, "a"], "y": {"z": None}})
    assert MAKE.vergleiche(a, {"x": [1, 2.1, "a"], "y": {"z": None}})
    assert MAKE.vergleiche(a, {"x": [1, 2.0 * (1 + 1e-12), "a"], "y": {"z": None}}) == []
    assert MAKE.vergleiche(a, {"x": [1, 2.0, "a"]})


def test_anzeigetexte_der_app_stimmen_mit_den_daten():
    """Die festen Zahlen in App-Texten kommen aus den Messreihen."""
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "löste er in der Messung jede der 80 Formeln mit k = 5, 7 und 9" in app
    assert sum(z["ohne_zufall"]["durchgang_nummern_wahr"] for z in D.faktoren() if z["n"] != 200) == 80
    assert "in keiner gemessenen Kombination weniger Formeln als das Neuwürfeln" in app
    for z in D.familien()["ring_leiter"]:
        assert z["lauf"][0] < z["neu"][0]
    assert D.familien()["k3"]["lauf"]["mittel"] < D.familien()["k3"]["mittel"]["mittel"]
    assert all(z["lauf"][0] < z["neu"]["zufall"][0] for z in D.faktoren())
