"""Rechnet die eingefrorenen Messreihen der Demo (data/*.json).

Aufruf:  python tools/nwu_make_data.py --teil faktoren|regeln|familien|wand --n 100|400|1600 [--check]

Ohne --check wird die Datei neu geschrieben, mit --check neu gerechnet und mit der Datei verglichen (ganze Zahlen und Texte
exakt, Gleitkommazahlen relativ 1e-9). Alle Zufallszahlen kommen aus `nwu_rng.SplitMix64`; die Messformeln haben die
Zufalls-Seeds 5000 bis 5019 (Presets der App: Seed 1, also nicht aus den Messungen ausgewählt)."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import nwu_algorithm as A  # noqa: E402
import nwu_baselines as B  # noqa: E402
import nwu_bounds as G  # noqa: E402
import nwu_exact as X  # noqa: E402
import nwu_formulas as F  # noqa: E402
from nwu_rng import SplitMix64  # noqa: E402
from nwu_rngvec import derive, u64_block  # noqa: E402

DATEN = Path(__file__).resolve().parent.parent / "data"
STAND = "2026-11-30"
MESS_SEEDS = tuple(range(5000, 5020))
ANDERE_SEEDS = tuple(range(6000, 6040))      # zweiter Satz Formeln für die Wandzelle (400; 2,7)
OHNE_GRENZE = 10**8                          # Schrittbudget, das innerhalb der Bedingung nie erreicht wird

# (k, Vorkommen, n): drei Faktorzeilen, eine größere und die Zeichengröße der Seite
FAKTOR_ZEILEN = ((5, 3, 1000), (7, 7, 1000), (9, 21, 900), (9, 21, 3600), (5, 3, 200))
FAKTOR_LAEUFE = 40000                        # je Zeile und Verfahren, gleich auf die 20 Formeln verteilt

WAND_N = (100, 400, 1600)
WAND_DICHTEN = {100: (2.0, 2.4, 2.7, 3.0, 3.3, 3.6), 400: (2.0, 2.4, 2.7, 3.0, 3.3), 1600: (2.0, 2.4, 2.7, 3.0)}
WAND_BUDGETS = {100: (10, 100, 1000), 400: (10, 100, 1000), 1600: (10, 100)}
FOLGEN_MAX = 100                             # Durchgänge mit Zufallsreihenfolge je Formel


def r(x: float) -> float:
    return float(x)


def paar(a, b) -> list[float]:
    """Gepaarter Unterschied a - b (gleiche Startbelegungen): Mittel und Standardfehler."""
    return list(A.mittel_se(np.asarray(a) - np.asarray(b)))


def laeufe_je_formel(vorlagen, art, regel, je_formel, budget=OHNE_GRENZE):
    teile = [A.viele_laeufe(v, art, regel, seed, je_formel, budget) for v, seed in vorlagen]
    return {k: np.concatenate([getattr(t, k) for t in teile]) for k in ("schritte", "geloest", "anfangs", "geaendert")}


def schranken(f: F.Formel) -> dict:
    nb, nk = G.nachbarn(f), G.nachbarn(f, True)
    d = G.groesster_grad(nb)
    x = G.x_form_schranke(f.m, f.k, d)
    je = G.schranke_aus_nachbarn(nb, f.k)
    ko = G.schranke_aus_nachbarn(nk, f.k)
    return {"d": d, "e": G.e_form_gilt(f.k, d), "x": x.wert if x.status == "da" else None,
            "x_je": je.wert if je.status == "da" else None, "x_je_status": je.status,
            "konflikt": ko.wert if ko.status == "da" else None, "konflikt_status": ko.status}


def spanne(werte) -> dict:
    return {"mittel": r(np.mean(werte)), "min": r(min(werte)), "max": r(max(werte))}


def ohne_zufall(formeln) -> dict:
    """Zuordnung und Durchgänge (Variablen nach Nummern und in 5 Zufallsfolgen je Formel) mit beiden Gleichstandsregeln."""
    out = {"zuordnung_moeglich": 0, "formeln": len(formeln), "zugesagt_hoechstens": B.zugesagt_hoechstens(formeln[0][0])}
    for regel in ("wahr", "falsch"):
        nummern = folgen = 0
        for f, seed in formeln:
            nummern += not F.verletzt(f, B.festlegen(f, gleichstand=regel))
            rng = SplitMix64(derive(31, seed))
            for _ in range(5):
                folge = list(range(f.n))
                rng.shuffle(folge)
                folgen += not F.verletzt(f, B.festlegen(f, folge, gleichstand=regel))
        out[f"durchgang_nummern_{regel}"] = int(nummern)
        out[f"durchgang_folgen_{regel}"] = int(folgen)
    for f, _ in formeln:
        z = B.zuordnung(f)
        if z is not None:
            assert not F.verletzt(f, z)
            out["zuordnung_moeglich"] += 1
    return out


def teil_faktoren() -> dict:
    zeilen = []
    for k, vorkommen, n in FAKTOR_ZEILEN:
        t0 = time.time()
        formeln = [(F.beschraenkt(n, k, vorkommen, s), s) for s in MESS_SEEDS]
        vorlagen = [(A.Vorlage(f), s) for f, s in formeln]
        m = formeln[0][0].m
        je = FAKTOR_LAEUFE // len(formeln)
        erg = {regel: laeufe_je_formel(vorlagen, "neu", regel, je) for regel in A.REGELN}
        lauf = laeufe_je_formel(vorlagen, "lauf", "zufall", je)
        mt = erg["zufall"]
        assert all(e["geloest"].all() for e in erg.values()) and lauf["geloest"].all()
        am, ase = A.mittel_se(mt["anfangs"])
        bounds = [schranken(f) for f, _ in formeln]
        mittel, se = A.mittel_se(mt["schritte"])
        zeile = {
            "k": k, "vorkommen": vorkommen, "n": n, "m": m, "formeln": len(formeln), "laeufe": FAKTOR_LAEUFE,
            "d_min": min(b["d"] for b in bounds), "d_max": max(b["d"] for b in bounds), "e_form": all(b["e"] for b in bounds),
            "start_erwartet": m / 2**k, "start_mittel": am, "start_se": ase,
            "neu": {regel: list(A.mittel_se(erg[regel]["schritte"])) for regel in A.REGELN},
            "lauf": list(A.mittel_se(lauf["schritte"])),
            "paar_zufall_vor": paar(erg["zufall"]["schritte"], erg["vor"]["schritte"]),
            "paar_zufall_rueck": paar(erg["zufall"]["schritte"], erg["rueck"]["schritte"]),
            "paar_vor_rueck": paar(erg["vor"]["schritte"], erg["rueck"]["schritte"]),
            "paar_neu_lauf": paar(mt["schritte"], lauf["schritte"]),
            "geaendert_neu": r(mt["geaendert"].mean()), "geaendert_lauf": r(lauf["geaendert"].mean()),
            "gezogen_nach_start": k * mittel,
            "x_form": spanne([b["x"] for b in bounds]), "x_je": spanne([b["x_je"] for b in bounds]),
            "konflikt": spanne([b["konflikt"] for b in bounds]),
            "faktor_x_form": r(np.mean([b["x"] for b in bounds]) / mittel),
            "faktor_x_je": r(np.mean([b["x_je"] for b in bounds]) / mittel),
            "faktor_konflikt": r(np.mean([b["konflikt"] for b in bounds]) / mittel),
            "neu_se": se,
            "ohne_zufall": ohne_zufall(formeln),
        }
        zeilen.append(zeile)
        print(f"  k={k} n={n} m={m}: {mittel:.3f} ± {se:.3f}; Faktoren {zeile['faktor_x_form']:.2f} / "
              f"{zeile['faktor_x_je']:.2f} / {zeile['faktor_konflikt']:.3f}  [{time.time() - t0:.0f}s]", flush=True)
    return {"zeilen": zeilen}


def umnummeriert(f: F.Formel, seed: int) -> F.Formel:
    """Dieselbe Formel mit gemischter Klauselreihenfolge (andere Liste, gleiche Aufgabe)."""
    klauseln = list(f.klauseln)
    SplitMix64(derive(32, seed)).shuffle(klauseln)
    return F.Formel(f.n, tuple(klauseln))


def zelle_regeln(name, formeln, je_formel, mischen=False) -> dict:
    t0 = time.time()
    vorlagen = [(A.Vorlage(f), s) for f, s in formeln]
    erg = {regel: laeufe_je_formel(vorlagen, "neu", regel, je_formel) for regel in A.REGELN}
    zelle = {"name": name, "formeln": len(formeln), "laeufe": je_formel * len(formeln),
             "ungeloest": int(sum((~e["geloest"]).sum() for e in erg.values())),
             "neu": {regel: list(A.mittel_se(erg[regel]["schritte"])) for regel in A.REGELN}}
    for a, b in (("zufall", "vor"), ("zufall", "rueck"), ("vor", "rueck")):
        zelle[f"paar_{a}_{b}"] = paar(erg[a]["schritte"], erg[b]["schritte"])
    if mischen:
        neu = [(A.Vorlage(umnummeriert(f, s)), s) for f, s in formeln]
        um = {regel: laeufe_je_formel(neu, "neu", regel, je_formel) for regel in ("vor", "rueck")}
        zelle["umnummeriert"] = {regel: list(A.mittel_se(um[regel]["schritte"])) for regel in um}
        zelle["umnummeriert"]["paar_zufall_vor"] = paar(erg["zufall"]["schritte"], um["vor"]["schritte"])
        zelle["umnummeriert"]["paar_zufall_rueck"] = paar(erg["zufall"]["schritte"], um["rueck"]["schritte"])
        zelle["umnummeriert"]["paar_vor_rueck"] = paar(um["vor"]["schritte"], um["rueck"]["schritte"])
    print(f"  {name}: " + " / ".join(f"{zelle['neu'][g][0]:.3f}" for g in A.REGELN) + f"  [{time.time() - t0:.0f}s]", flush=True)
    return zelle


def teil_regeln() -> dict:
    zellen = []
    for vz in F.VORZEICHEN:
        zellen.append(zelle_regeln(f"ring100_{vz}", [(F.ring(100, vz, s), s) for s in MESS_SEEDS[:10]], 20000,
                                   mischen=True))
    zellen.append(zelle_regeln("k3", [(F.beschraenkt(30, 3, 2, s), s) for s in MESS_SEEDS], 4000, mischen=True))
    for n, dichte, je in ((100, 2.0, 1000), (100, 2.4, 1000), (400, 2.4, 100)):
        formeln = [(F.zufalls_ksat(n, F.klauselzahl_3sat(n, dichte), 3, s), s) for s in MESS_SEEDS]
        zellen.append(zelle_regeln(f"sat{n}_{dichte}", formeln, je, mischen=n == 100))
    return {"zellen": zellen}


def ring_leiter() -> list[dict]:
    out = []
    for vz in F.VORZEICHEN:
        formeln = [(F.ring(100, vz, s), s) for s in MESS_SEEDS[:10]]
        vorlagen = [(A.Vorlage(f), s) for f, s in formeln]
        neu = laeufe_je_formel(vorlagen, "neu", "zufall", 2000)
        lauf = laeufe_je_formel(vorlagen, "lauf", "zufall", 2000)
        bounds = [schranken(f) for f, _ in formeln]
        shearer = G.shearer_ring(100)
        zusage = bounds[0]["x_je"]
        out.append({"vorzeichen": vz, "formeln": 10, "laeufe": 20000, "e_form": bounds[0]["e"], "d": bounds[0]["d"],
                    "x_form": spanne([b["x"] for b in bounds]), "x_je": spanne([b["x_je"] for b in bounds]),
                    "konflikt": spanne([b["konflikt"] for b in bounds]), "shearer": shearer.wert,
                    "neu": list(A.mittel_se(neu["schritte"])), "lauf": list(A.mittel_se(lauf["schritte"])),
                    "anteil_ueber_x_je": r((neu["schritte"] > zusage).mean()),
                    "anteil_ueber_x_form": r((neu["schritte"] > bounds[0]["x"]).mean()), "groesster_lauf": int(neu["schritte"].max())})
    return out


def k3_familie() -> dict:
    t0 = time.time()
    zahl = {"e": 0, "x": 0, "x_je": 0, "konflikt": 0, "shearer": 0}
    mittel, ses, konflikt, shearer, verhaeltnis, luft, lauf_mittel = [], [], [], [], [], [], []
    formeln = [(F.beschraenkt(30, 3, 2, s), s) for s in MESS_SEEDS]
    for f, s in formeln:
        v = A.Vorlage(f)
        b = schranken(f)
        sh = G.shearer_allgemein(G.nachbarn(f), 3)
        zahl["e"] += b["e"]
        zahl["x"] += b["x"] is not None
        zahl["x_je"] += b["x_je"] is not None
        zahl["konflikt"] += b["konflikt"] is not None
        zahl["shearer"] += sh.status == "da"
        st = A.viele_laeufe(v, "neu", "zufall", s, 2000, OHNE_GRENZE)
        mu, se = A.mittel_se(st.schritte)
        mittel.append(mu)
        ses.append(se)
        lauf_mittel.append(A.mittel_se(A.viele_laeufe(v, "lauf", "zufall", s, 2000, OHNE_GRENZE).schritte)[0])
        vorhanden = [w for w in (b["konflikt"], sh.wert) if w is not None]
        luft.append(min((w - mu) / se for w in vorhanden))
        if b["konflikt"] is not None:
            konflikt.append(b["konflikt"])
        shearer.append(sh.wert)
        verhaeltnis.append(float(X.p_versuch_exakt(f)) / X.p_versuch_naeherung(f.m, 3))
    print(f"  k=3: {zahl}  [{time.time() - t0:.0f}s]", flush=True)
    return {"formeln": len(formeln), "laeufe_je_formel": 2000, "m": 20, "n": 30, "zusage": {k: int(v) for k, v in zahl.items()},
            "mittel": spanne(mittel), "se_max": max(ses), "lauf": spanne(lauf_mittel), "konflikt": spanne(konflikt), "shearer": spanne(shearer),
            "kleinste_luft_in_se": min(luft), "p_exakt_durch_naeherung": spanne(verhaeltnis), "ohne_zufall": ohne_zufall(formeln)}


def anteil_erfuellender_versuche(f: F.Formel, seed: int, versuche: int, block: int = 1024) -> int:
    """Zählt unter `versuche` (Vielfaches von 64) fair gewürfelten Belegungen die erfüllenden; je Variable ein Bit je Versuch."""
    assert versuche % 64 == 0
    worte = versuche // 64
    V = np.array([[l >> 1 for l in c] for c in f.klauseln])
    B_ = np.array([[l & 1 for l in c] for c in f.klauseln])
    maske = np.where(B_ == 1, np.uint64(0xFFFFFFFFFFFFFFFF), np.uint64(0))
    treffer = 0
    teil = 0
    while worte > 0:
        w = min(block, worte)
        werte = u64_block(derive(33, seed, teil), f.n * w).reshape(f.n, w)
        irgendeine = np.zeros(w, dtype=np.uint64)
        for j in range(f.m):
            # Literal falsch: Wert == verboten; Klausel verletzt: alle Literale falsch
            falsch = ~(werte[V[j]] ^ maske[j][:, None])
            irgendeine |= np.bitwise_and.reduce(falsch, axis=0)
        treffer += int(sum(bin(int(x)).count("1") for x in ~irgendeine))
        worte -= w
        teil += 1
    return treffer


def k5_naeherung() -> dict:
    t0 = time.time()
    versuche = 1_000_000 // 64 * 64
    naeherung = X.p_versuch_naeherung(120, 5)
    verhaeltnis, ses = [], []
    for s in MESS_SEEDS:
        f = F.beschraenkt(200, 5, 3, s)
        treffer = anteil_erfuellender_versuche(f, s, versuche)
        p = treffer / versuche
        verhaeltnis.append(p / naeherung)
        ses.append(math.sqrt(p * (1 - p) / versuche) / naeherung)
    print(f"  k=5 Näherung: {min(verhaeltnis):.3f} bis {max(verhaeltnis):.3f}  [{time.time() - t0:.0f}s]", flush=True)
    return {"formeln": len(MESS_SEEDS), "versuche_je_formel": versuche, "n": 200, "m": 120, "naeherung": naeherung,
            "verhaeltnis": spanne(verhaeltnis), "se_max": max(ses)}


def gegenbeispiel() -> dict:
    f, folge = F.gegenbeispiel_baum(5)
    nb = G.nachbarn(f)
    d = G.groesster_grad(nb)
    out = {"m": f.m, "n": f.n, "d": d, "e_wert": math.e * (d + 1) / 2**f.k, "schaetzer": B.schaetzer_start(f),
           "zugesagt_hoechstens": B.zugesagt_hoechstens(f), "max_vorkommen": F.max_vorkommen(f)}
    for regel in ("wahr", "falsch"):
        out[f"baufolge_{regel}"] = len(F.verletzt(f, B.festlegen(f, folge, regel)))
        out[f"rueckwaerts_{regel}"] = len(F.verletzt(f, B.festlegen(f, folge[::-1], regel)))
        rng = SplitMix64(derive(34, 1))
        fehl = 0
        for _ in range(1000):
            reihe = list(range(f.n))
            rng.shuffle(reihe)
            fehl += bool(F.verletzt(f, B.festlegen(f, reihe, regel)))
        out[f"zufallsfolgen_mit_fehler_{regel}"] = fehl
    z = B.zuordnung(f)
    out["zuordnung_loest"] = z is not None and not F.verletzt(f, z)
    v = A.Vorlage(f)
    st = A.viele_laeufe(v, "neu", "zufall", 1, 2000, OHNE_GRENZE)
    out["neuwuerfeln_geloest_von_2000"] = int(st.geloest.sum())
    out["neuziehungen"] = list(A.mittel_se(st.schritte))
    return out


def teil_familien() -> dict:
    return {"ring_leiter": ring_leiter(), "k3": k3_familie(), "k5_naeherung": k5_naeherung(), "gegenbeispiel": gegenbeispiel()}


def wandlauf(vorlage, art, seed, budgets):
    """Ein Lauf bis zum größten Budget; bei kleinerem Budget gilt er als gelöst, wenn er bis dahin fertig war."""
    e = A.ein_lauf(vorlage, art, "zufall", seed, budgets[-1] * vorlage.m)
    return [bool(e.geloest and e.schritte <= b * vorlage.m) for b in budgets], (e.schritte / vorlage.m if e.geloest else None)


def wandzelle(n, dichte) -> dict:
    t0 = time.time()
    budgets = WAND_BUDGETS[n]
    m = F.klauselzahl_3sat(n, dichte)
    zaehler = {art: [0] * len(budgets) for art in A.ARTEN}
    schritte = {art: [] for art in A.ARTEN}
    durchgang = {"wahr": 0, "falsch": 0}
    folgen = {"wahr": 0, "falsch": 0}
    verletzt_ein = []
    for s in MESS_SEEDS:
        f = F.zufalls_ksat(n, m, 3, s)
        v = A.Vorlage(f)
        for art in A.ARTEN:
            ok, je = wandlauf(v, art, s, budgets)
            zaehler[art] = [a + int(b) for a, b in zip(zaehler[art], ok)]
            if je is not None:
                schritte[art].append(je)
        for regel in ("wahr", "falsch"):
            rest = len(F.verletzt(f, B.festlegen(f, gleichstand=regel)))
            if regel == "wahr":
                verletzt_ein.append(rest)
            durchgang[regel] += rest == 0
            rng = SplitMix64(derive(35, s))
            reihe = list(range(n))
            gelungen = rest == 0
            for _ in range(FOLGEN_MAX - 1):  # zusammen mit dem Durchgang nach Nummern höchstens FOLGEN_MAX Durchgänge
                if gelungen:
                    break
                rng.shuffle(reihe)
                gelungen = not F.verletzt(f, B.festlegen(f, reihe, regel))
            folgen[regel] += gelungen
    zelle = {"n": n, "dichte": dichte, "m": m, "formeln": len(MESS_SEEDS), "budgets": list(budgets),
             "neu": zaehler["neu"], "lauf": zaehler["lauf"],
             "median_je_klausel_neu": r(np.median(schritte["neu"])) if schritte["neu"] else None,
             "median_je_klausel_lauf": r(np.median(schritte["lauf"])) if schritte["lauf"] else None,
             "durchgang": {k: int(v) for k, v in durchgang.items()}, "bis_100_durchgaenge": {k: int(v) for k, v in folgen.items()},
             "verletzt_nach_einem_durchgang": r(np.mean(verletzt_ein))}
    print(f"  n={n} m/n={dichte}: neu {zelle['neu']} lauf {zelle['lauf']} Durchgang {durchgang} bis100 {folgen}  "
          f"[{time.time() - t0:.0f}s]", flush=True)
    return zelle


def grenze_zusage(n, seed, nur_konflikt) -> int:
    """Größte Anfangslänge m der Klauselfolge, bis zu der die Bedingung mit kleinsten Hilfszahlen erfüllbar ist
    (mehr Klauseln machen sie nie leichter). Nicht konvergiert zählt hier als „nicht erfüllbar“ und wird gezählt."""
    voll = F.zufalls_ksat(n, 2 * n, 3, seed)

    def geht(m):
        status, _ = G.kleinstes_x(G.nachbarn(F.Formel(n, voll.klauseln[:m]), nur_konflikt), 0.125)
        return status

    assert geht(voll.m) == "keine"
    lo, hi = 0, voll.m
    offen = 0
    while hi - lo > 1:
        mitte = (lo + hi) // 2
        status = geht(mitte)
        offen += status == "offen"
        if status == "da":
            lo = mitte
        else:
            hi = mitte
    return lo, offen


def wand_grenzen(n) -> dict:
    t0 = time.time()
    out = {}
    for name, nur in (("gemeinsam", False), ("konflikt", True)):
        paare = [grenze_zusage(n, s, nur) for s in MESS_SEEDS]
        werte = [m / n for m, _ in paare]
        out[name] = {"median": r(np.median(werte)), "max": r(max(werte)), "min": r(min(werte)), "offen": int(sum(o for _, o in paare))}
    print(f"  Grenzen n={n}: {out}  [{time.time() - t0:.0f}s]", flush=True)
    return out


def andere_formeln() -> dict:
    t0 = time.time()
    n, dichte, budget = 400, 2.7, 100
    m = F.klauselzahl_3sat(n, dichte)
    zahl = {art: 0 for art in A.ARTEN}
    beide = lauf_weniger = 0
    for s in ANDERE_SEEDS:
        v = A.Vorlage(F.zufalls_ksat(n, m, 3, s))
        e = {art: A.ein_lauf(v, art, "zufall", s, budget * m) for art in A.ARTEN}
        for art in A.ARTEN:
            zahl[art] += int(e[art].geloest)
        if e["neu"].geloest and e["lauf"].geloest:
            beide += 1
            lauf_weniger += e["lauf"].schritte < e["neu"].schritte
    print(f"  40 andere Formeln: {zahl}  [{time.time() - t0:.0f}s]", flush=True)
    return {"n": n, "dichte": dichte, "budget": budget, "formeln": len(ANDERE_SEEDS), "neu": zahl["neu"], "lauf": zahl["lauf"],
            "beide": beide, "lauf_weniger_schritte": int(lauf_weniger)}


def teil_wand(n) -> dict:
    out = {"n": n, "zellen": [wandzelle(n, d) for d in WAND_DICHTEN[n]], "grenzen": wand_grenzen(n)}
    if n == 400:
        out["andere_formeln"] = andere_formeln()
    return out


def vergleiche(alt, neu, pfad="") -> list[str]:
    """Rekursiver Vergleich: Struktur, ganze Zahlen und Texte exakt, Gleitkomma relativ 1e-9."""
    if isinstance(alt, dict) and isinstance(neu, dict):
        if set(alt) != set(neu):
            return [f"{pfad}: Schlüssel {sorted(set(alt) ^ set(neu))}"]
        return [x for k in alt for x in vergleiche(alt[k], neu[k], f"{pfad}.{k}")]
    if isinstance(alt, list) and isinstance(neu, list):
        if len(alt) != len(neu):
            return [f"{pfad}: Länge {len(alt)} gegen {len(neu)}"]
        return [x for i, (a, b) in enumerate(zip(alt, neu)) for x in vergleiche(a, b, f"{pfad}[{i}]")]
    if isinstance(alt, float) or isinstance(neu, float):
        if alt is None or neu is None or not math.isclose(alt, neu, rel_tol=1e-9, abs_tol=1e-12):
            return [f"{pfad}: {alt} gegen {neu}"]
        return []
    return [] if alt == neu else [f"{pfad}: {alt} gegen {neu}"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--teil", required=True, choices=("faktoren", "regeln", "familien", "wand"))
    ap.add_argument("--n", type=int, choices=WAND_N)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.teil == "wand":
        if args.n is None:
            ap.error("--teil wand braucht --n")
        name, flags = f"nwu_wand_{args.n}.json", f"--teil wand --n {args.n}"
        rechne = lambda: teil_wand(args.n)  # noqa: E731
    else:
        name, flags = f"nwu_{args.teil}.json", f"--teil {args.teil}"
        rechne = {"faktoren": teil_faktoren, "regeln": teil_regeln, "familien": teil_familien}[args.teil]
    t0 = time.time()
    inhalt = json.loads(json.dumps({"quelle": f"tools/nwu_make_data.py {flags}", "stand": STAND, **rechne()}))
    ziel = DATEN / name
    if args.check:
        alt = json.loads(ziel.read_text(encoding="utf-8"))
        fehler = vergleiche(alt, inhalt)
        print("\n".join(fehler[:40]) if fehler else f"{name}: stimmt überein")
        print(f"[{time.time() - t0:.0f}s]")
        return 1 if fehler else 0
    DATEN.mkdir(exist_ok=True)
    ziel.write_text(json.dumps(inhalt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"geschrieben: {ziel}  [{time.time() - t0:.0f}s]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
