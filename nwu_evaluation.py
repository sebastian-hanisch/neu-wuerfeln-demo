"""Auswertung: Rechnungen für die vier Abschnitte der Seite und die Verdikte als reine Funktionen.

Jedes Verdikt bekommt nur berechnete Größen und gibt eine Liste (Art, Text) zurück: die erste Zeile ist die Hauptzeile,
weitere sind Zusätze. „Nicht trennbar“ heißt überall: Abstand höchstens 2 Standardfehler. Fehlerprüfungen nutzen 4."""

import math
from dataclasses import dataclass

import nwu_algorithm as A
import nwu_baselines as B
import nwu_bounds as G
import nwu_constants as C
import nwu_daten as D
import nwu_exact as X
import nwu_formulas as F

SE_TRENNUNG = 2.0
SE_ALARM = 4.0
FORM_NAMEN = {
    "x": "x-Form (x = 1/(d+1))",
    "x_je": "kleinstes x, gemeinsame Variable",
    "konflikt": "kleinstes x, Konfliktgraph",
    "shearer": "Shearer-Schranke, gemeinsame Variable",
}
FORMEN = tuple(FORM_NAMEN)


# ---- Zahlen in deutscher Schreibweise ----------------------------------------------------------------------------------------

def zahl(x: float, stellen: int = 2) -> str:
    """Deutsche Schreibweise mit Tausenderpunkt und Dezimalkomma."""
    s = f"{x:,.{stellen}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


def ganz(x: float) -> str:
    return zahl(x, 0)


_HOCH = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def gross(x: float) -> str:
    """Große oder sehr kleine Zahlen lesbar: ab 10 Millionen und unter 0,001 als Zehnerpotenz, sonst gerundet."""
    if x != x or x in (float("inf"), float("-inf")):
        return "unendlich"
    if x == 0:
        return "0"
    if abs(x) >= 1e7 or abs(x) < 1e-3:
        mantisse, exponent = f"{x:.1e}".split("e")
        return f"{mantisse.replace('.', ',')} · 10{str(int(exponent)).translate(_HOCH)}"
    if abs(x) >= 1000:
        return ganz(x)
    if abs(x) >= 10:
        return zahl(x, 1)
    if abs(x) >= 0.1:
        return zahl(x, 2)
    return zahl(x, 4)


def anzahl(n: int, einzahl: str, mehrzahl: str) -> str:
    return f"{ganz(n)} {einzahl if n == 1 else mehrzahl}"


# ---- Einstellung und Formel ----------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Einstellung:
    familie: str = "ring"
    ring_m: int = C.RING_M_DEFAULT
    vorzeichen: str = "gegen"
    regel: str = "zufall"
    seed: int = C.SEED_DEFAULT
    sat_n: int = C.SAT_N_DEFAULT
    sat_mn: float = C.SAT_DICHTE_DEFAULT
    budget: int = C.BUDGET_DEFAULT


def aus_preset(name: str) -> Einstellung:
    return Einstellung(**C.PRESETS[name])


def formel(e: Einstellung) -> F.Formel:
    if e.familie == "ring":
        return F.ring(e.ring_m, e.vorzeichen, e.seed)
    if e.familie in C.FESTE_GROESSE:
        n, k, vorkommen = C.FESTE_GROESSE[e.familie]
        return F.beschraenkt(n, k, vorkommen, e.seed)
    if e.familie == "sat":
        return F.zufalls_ksat(e.sat_n, F.klauselzahl_3sat(e.sat_n, e.sat_mn), 3, e.seed)
    raise ValueError(f"unbekannte Familie: {e.familie}")


def schrittbudget(e: Einstellung, m: int) -> int:
    return e.budget * m if e.familie == "sat" else C.BUDGET_FEST


# ---- Hauptlauf und die Verfahren der Tafel ---------------------------------------------------------------------------------------

@dataclass
class Lauf:
    formel: F.Formel
    budget: int
    neu: A.Ergebnis
    zufallslauf: A.Ergebnis
    kurve_neu: tuple[list[int], list[int]]      # (Schritte, verletzte Klauseln), ausgedünnt
    kurve_lauf: tuple[list[int], list[int]]


def ausduennen(verlauf, punkte: int = C.VERLAUF_PUNKTE) -> tuple[list[int], list[int]]:
    """(Schrittnummern, Werte) mit höchstens etwa `punkte` Einträgen; erster und letzter Schritt bleiben."""
    n = len(verlauf)
    weite = max(1, -(-n // punkte))
    xs = list(range(0, n, weite))
    if xs[-1] != n - 1:
        xs.append(n - 1)
    return xs, [int(verlauf[i]) for i in xs]


def hauptlauf(e: Einstellung) -> Lauf:
    """Je ein Lauf Neuwürfeln (mit Aufzeichnung) und Zufallslauf ab derselben Startbelegung."""
    f = formel(e)
    v = A.Vorlage(f)
    budget = schrittbudget(e, f.m)
    neu = A.ein_lauf(v, "neu", e.regel, e.seed, budget, spur_grenze=C.SPUR_GRENZE, mit_verlauf=True)
    lauf = A.ein_lauf(v, "lauf", e.regel, e.seed, budget, mit_verlauf=True)
    kurven = ausduennen(neu.verlauf), ausduennen(lauf.verlauf)
    neu.verlauf = lauf.verlauf = None             # nur die ausgedünnten Kurven behalten (Zwischenspeicher klein halten)
    return Lauf(f, budget, neu, lauf, *kurven)


def pruefe_ergebnis(f: F.Formel, e: A.Ergebnis) -> str | None:
    """Unabhängiger Prüfer vor der Anzeige: die Zahl verletzter Klauseln der Endbelegung nach Definition."""
    echt = len(F.verletzt(f, e.belegung))
    if echt != e.rest or e.geloest != (echt == 0):
        return f"Der Lauf meldet {e.rest} verletzte Klauseln, nachgezählt sind es {echt}."
    return None


# ---- Alles neu würfeln -------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Versuch:
    art: str                  # "exakt", "genaehert" oder "keine"
    p: float | None


def versuch(familie: str, f: F.Formel) -> Versuch:
    """Wahrscheinlichkeit, dass ein Versuch (alle n Werte neu) alles erfüllt."""
    if familie == "ring":
        return Versuch("exakt", float(X.p_versuch_ring(f)))
    if familie == "k3":
        return Versuch("exakt", float(X.p_versuch_exakt(f)))
    if familie == "k5":
        return Versuch("genaehert", X.p_versuch_naeherung(f.m, f.k))
    return Versuch("keine", None)


# ---- Schranken und Messung (Abschnitt Zusage) ---------------------------------------------------------------------------------------

@dataclass
class Leiter:
    k: int
    m: int
    d: int
    e_gilt: bool
    sprossen: dict            # Form -> G.Schranke
    extremal: bool            # Konfliktgraph = Graph der gemeinsamen Variablen
    unmoeglich: bool          # keine Belegung erfüllt die Formel (voller Block)


def leiter(familie: str, f: F.Formel) -> Leiter:
    """Alle Schranken zu einer Formel; `familie` ist "ring", "k3", "k5", "sat" oder "block"."""
    nb, nk = G.nachbarn(f), G.nachbarn(f, True)
    d = G.groesster_grad(nb)
    if familie == "ring":
        shearer = G.shearer_ring(f.m, f.k)
    elif familie == "block":
        shearer = G.shearer_block(f.m, f.k)
    elif familie == "k3":
        shearer = G.shearer_allgemein(nb, f.k)
    else:
        shearer = G.Schranke("nicht_berechnet")
    sprossen = {"x": G.x_form_schranke(f.m, f.k, d), "x_je": G.schranke_aus_nachbarn(nb, f.k),
                "konflikt": G.schranke_aus_nachbarn(nk, f.k), "shearer": shearer}
    unmoeglich = familie == "block" and f.m == 2**f.k
    return Leiter(f.k, f.m, d, G.e_form_gilt(f.k, d), sprossen, nb == nk, unmoeglich)


def e_wert(k: int, d: int) -> float:
    """Linke Seite der Faustform: e * p * (d + 1)."""
    return math.e * 2.0**-k * (d + 1)


def zusage_satz(le: Leiter) -> float | None:
    """Kleinste Schranke, die Satz 1.2 oder 6.1 hier hergibt (kleinstes x, beide Graphen); die Shearer-Schranke zählt
    nicht dazu."""
    werte = [le.sprossen[s].wert for s in ("x_je", "konflikt") if le.sprossen[s].status == "da"]
    return min(werte) if werte else None


@dataclass
class Messung:
    laeufe: int
    mittel: float
    se: float
    schritte: object          # numpy-Feld: Neuziehungen je Lauf
    lauf_mittel: float
    lauf_se: float
    paar_diff: float          # Neuwürfeln minus Zufallslauf, gleiche Startbelegungen
    paar_se: float
    anfangs_mittel: float
    anfangs_se: float
    ungeloest: int


def messe(f: F.Formel, regel: str, seed: int, laeufe: int = C.LEITER_LAEUFE) -> Messung:
    v = A.Vorlage(f)
    neu = A.viele_laeufe(v, "neu", regel, seed, laeufe, C.BUDGET_FEST)
    lauf = A.viele_laeufe(v, "lauf", regel, seed, laeufe, C.BUDGET_FEST)
    mittel, se = A.mittel_se(neu.schritte)
    lm, lse = A.mittel_se(lauf.schritte)
    diff, dse = A.mittel_se(neu.schritte - lauf.schritte)
    am, ase = A.mittel_se(neu.anfangs)
    return Messung(laeufe, mittel, se, neu.schritte, lm, lse, diff, dse, am, ase, int((~neu.geloest).sum() + (~lauf.geloest).sum()))


def startpruefung(m: int, k: int, mess: Messung) -> str | None:
    """Fehlerprüfung: die mittlere Zahl anfangs verletzter Klauseln liegt innerhalb von 4 Standardfehlern um m * 2^-k."""
    soll = m * 2.0**-k
    if abs(mess.anfangs_mittel - soll) > SE_ALARM * mess.anfangs_se + 1e-12:
        return f"Anfangs verletzt {zahl(mess.anfangs_mittel, 3)} statt erwartet {zahl(soll, 3)} (mehr als 4 Standardfehler)."
    return None


# ---- Tafel „Ginge es auch ohne Zufall?“ --------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class OhneZufall:
    zuordnung: bool
    zuordnung_rest: int | None
    durchgang_rest: int
    max_vorkommen: int
    private_variable: bool    # jede Klausel hat eine Variable, die nur in ihr vorkommt


def jede_klausel_mit_eigener_variable(f: F.Formel) -> bool:
    vorkommen = [0] * f.n
    for klausel in f.klauseln:
        for l in klausel:
            vorkommen[l >> 1] += 1
    return all(any(vorkommen[l >> 1] == 1 for l in klausel) for klausel in f.klauseln)


def ohne_zufall(f: F.Formel) -> OhneZufall:
    z = B.zuordnung(f)
    rest_z = None if z is None else len(F.verletzt(f, z))
    rest_d = len(F.verletzt(f, B.festlegen(f)))
    return OhneZufall(z is not None, rest_z, rest_d, F.max_vorkommen(f), jede_klausel_mit_eigener_variable(f))


# ---- Verdikt E1: alles neu würfeln oder nur die kaputten Stellen? -------------------------------------------------------------------

@dataclass(frozen=True)
class E1:
    familie: str
    n: int
    m: int
    k: int
    versuch_art: str
    p_versuch: float | None
    e_neuziehungen: float | None     # Erwartungswert (exakt) oder Mittel aus 2 000 Läufen
    e_art: str                       # "exakt" oder "gemessen"
    schritte: int
    geloest: bool
    rest: int
    budget: int
    zusage: float | None


def faktor_werte(d: E1) -> tuple[float, float, float]:
    """(erwartete Werte beim Verwerfen, beim Neuwürfeln der verletzten Klauseln, Faktor)."""
    alles = X.werte_alles_neu(d.n, d.p_versuch)
    nur = X.werte_nur_verletzte(d.n, d.k, d.e_neuziehungen)
    return alles, nur, alles / nur


def verdikt_e1(d: E1) -> list[tuple[str, str]]:
    zeilen: list[tuple[str, str]] = []
    zusatz_art = " (genähert)" if d.versuch_art == "genaehert" else ""
    if d.familie == "sat":
        zeilen.append(("info", "Auf Zufalls-3-SAT zeigt die Seite weder einen Faktor noch eine Wahrscheinlichkeit je Formel. Über viele "
                       "Zufallsformeln gemittelt erfüllt ein Versuch alles mit (7/8)^m; für diese eine Formel kann der Wert stark "
                       "abweichen, und sie kann unerfüllbar sein."))
    elif d.p_versuch >= 0.5:
        zeilen.append(("info", f"Ein Versuch, alles neu zu würfeln, gelingt hier mit Wahrscheinlichkeit {zahl(d.p_versuch, 3)}{zusatz_art}; "
                       "dafür braucht es das Lemma nicht."))
    elif X.union_bound(d.m, d.k) < 1:
        zeilen.append(("info", f"Hier sagt schon der Union Bound, dass es eine Lösung gibt: Die Wahrscheinlichkeiten aller schlechten "
                       f"Ereignisse zusammen sind {zahl(X.union_bound(d.m, d.k), 3)}, also unter 1."))
    else:
        alles, nur, faktor = faktor_werte(d)
        wie = "genähert " if d.versuch_art == "genaehert" else "im Mittel "
        quelle = "exakter Erwartungswert" if d.e_art == "exakt" else f"Mittel aus {ganz(C.LEITER_LAEUFE)} Läufen"
        zeilen.append(("success", f"Alles neu zu würfeln zieht {wie}das {gross(faktor)}-Fache an Werten verglichen mit dem Neuziehen "
                       f"nur der verletzten Klauseln ({gross(alles)} gegen {gross(nur)} Werte; Neuziehungen: {quelle})."))
    if d.geloest and d.zusage is not None and d.schritte > d.zusage:
        zeilen.append(("info", f"Dieser Lauf lag mit {anzahl(d.schritte, 'Neuziehung', 'Neuziehungen')} über der Zusage aus Satz 1.2 oder 6.1 "
                       f"({zahl(d.zusage)}). Sie gilt für den Mittelwert."))
    if not d.geloest:
        zeilen.append(("warning", f"Nach {anzahl(d.budget, 'Neuziehung', 'Neuziehungen')} noch {anzahl(d.rest, 'Klausel', 'Klauseln')} "
                       "verletzt; das heißt nicht „unlösbar“."))
    return zeilen


# ---- Verdikt E2: ginge es auch ohne Zufall? -------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class E2:
    familie: str
    m: int
    k: int
    ohne: OhneZufall
    neu_geloest: bool
    neu_schritte: int
    lauf_geloest: bool
    lauf_schritte: int
    mittel: tuple[float, float, float, float, float, float] | None = None   # Neu, SE, Lauf, SE, Differenz, SE der Differenz
    mehr_klauseln_als_variablen: bool = False


def verdikt_zuordnung(d: E2) -> tuple[str, str]:
    if d.ohne.zuordnung:
        text = "Diese Formel löst auch eine feste Zuordnung ohne Zufall: Jede Klausel bekommt eine eigene Variable, die passend gesetzt wird."
        if d.ohne.max_vorkommen <= d.k:
            text += (f" Das gelingt dann für jede solche Formel, weil keine Variable in mehr als {d.k} Klauseln vorkommt "
                     "(Heiratssatz von Hall).")
        return "success", text
    grund = " Es gibt mehr Klauseln als Variablen." if d.mehr_klauseln_als_variablen else ""
    return "info", "Eine Zuordnung gibt es hier nicht." + grund


def verdikt_durchgang(d: E2) -> tuple[str, str]:
    floor = d.m >> d.k
    rest = d.ohne.durchgang_rest
    if rest > floor:
        return "error", (f"Programmfehler: Ein Durchgang lässt {rest} Klauseln verletzt, zugesagt sind höchstens {floor}. "
                         "Bitte melden.")
    if rest == 0:
        if d.m >= 2**d.k:
            text = ("Ein Durchgang bedingter Erwartungswerte hat die Formel gelöst. Der Schätzer sagte nur höchstens "
                    f"{anzahl(floor, 'verletzte Klausel', 'verletzte Klauseln')} zu.")
        else:
            text = "Ein Durchgang bedingter Erwartungswerte hat die Formel gelöst; zugesagt war die Lösung."
        if d.ohne.private_variable:
            text += " Hier gelingt das in jeder Reihenfolge, weil jede Klausel eine eigene Variable hat."
        return "success", text
    text = f"Ein Durchgang lässt {anzahl(rest, 'Klausel', 'Klauseln')} verletzt."
    if d.neu_geloest:
        text += " Neuwürfeln löst die Formel."
    return "warning", text


def verdikt_zufall(d: E2) -> tuple[str, str]:
    a, b = d.lauf_schritte, d.neu_schritte
    if d.neu_geloest and d.lauf_geloest:
        if a < b:
            kern = f"In diesem Lauf brauchte der Zufallslauf weniger Schritte als das Neuwürfeln ({ganz(a)} gegen {ganz(b)})."
        elif a > b:
            kern = f"In diesem Lauf brauchte der Zufallslauf mehr Schritte als das Neuwürfeln ({ganz(a)} gegen {ganz(b)})."
        else:
            kern = f"In diesem Lauf brauchten beide gleich viele Schritte ({ganz(a)})."
        return "info", kern
    if d.lauf_geloest:
        return "warning", "Im Budget löste nur der Zufallslauf."
    if d.neu_geloest:
        return "warning", "Im Budget löste nur Neuwürfeln."
    text = "Kein Zufallsverfahren hat im Budget gelöst."
    if d.ohne.durchgang_rest > 0 and not d.ohne.zuordnung:
        text += " Ob die Formel lösbar ist, ist offen."
    return "warning", text


def mittel_relation(diff: float, se: float) -> str:
    """diff = Neuwürfeln minus Zufallslauf (gepaart)."""
    if abs(diff) <= SE_TRENNUNG * se:
        return "nicht trennbar (2 Standardfehler)"
    return "der Zufallslauf braucht weniger" if diff > 0 else "das Neuwürfeln braucht weniger"


def verdikt_mittel(d: E2, messreihe: tuple[float, float] | None = None) -> tuple[str, str] | None:
    if d.mittel is None:
        return None
    neu, se_neu, lauf, se_lauf, diff, dse = d.mittel
    text = (f"Im Mittel über {ganz(C.LEITER_LAEUFE)} Läufe auf dieser Formel: Zufallslauf {zahl(lauf)} ± {zahl(se_lauf)}, "
            f"Neuwürfeln {zahl(neu)} ± {zahl(se_neu)} Schritte (± ein Standardfehler); {mittel_relation(diff, dse)}. "
            f"Ein Schritt ist nicht dieselbe Arbeit: Neuwürfeln zieht {d.k} Werte, der Zufallslauf ändert genau einen.")
    if d.familie == "k5" and messreihe is not None:
        lo, hi = messreihe
        text += (f" In den Messungen mit k = 5, 7 und 9 brauchte der Zufallslauf im Mittel {zahl(lo, 1)} bis {zahl(hi, 1)} % weniger "
                 "Schritte (je 20 Formeln).")
    return "info", text


def verdikt_e2(d: E2, messreihe=None) -> list[tuple[str, str]]:
    zeilen = [verdikt_zuordnung(d), verdikt_durchgang(d), verdikt_zufall(d)]
    m = verdikt_mittel(d, messreihe)
    if m is not None:
        zeilen.append(m)
    return zeilen


def e2_daten(e: Einstellung, lauf: Lauf, ohne: OhneZufall, mess: Messung | None) -> E2:
    mittel = None if mess is None else (mess.mittel, mess.se, mess.lauf_mittel, mess.lauf_se, mess.paar_diff, mess.paar_se)
    return E2(familie=e.familie, m=lauf.formel.m, k=lauf.formel.k, ohne=ohne, neu_geloest=lauf.neu.geloest,
              neu_schritte=lauf.neu.schritte, lauf_geloest=lauf.zufallslauf.geloest, lauf_schritte=lauf.zufallslauf.schritte,
              mittel=mittel, mehr_klauseln_als_variablen=lauf.formel.m > lauf.formel.n)


# ---- Verdikt E3: welche Zusage zeigt man? -------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class E3:
    leiter: Leiter
    mittel: float | None
    se: float | None


def vorhandene(le: Leiter) -> dict[str, float]:
    return {s: le.sprossen[s].wert for s in FORMEN if le.sprossen[s].status == "da"}


def zeile_vielfache(mittel: float, se: float, kleinste: float, groesste: float) -> tuple[str, str]:
    """Hauptzeile unter der Faustform: die kleinste und die größte Schranke als Vielfaches des gemessenen Mittels. Ein
    Vielfaches wird nur genannt, wenn die Schranke mehr als 2 Standardfehler über dem Mittel liegt."""
    spiel = SE_TRENNUNG * se + 1e-12
    if mittel - kleinste > spiel:
        return "info", ("Die Faustform e · p · (d+1) ≤ 1 gibt hier eine Zusage. Das gemessene Mittel liegt mehr als 2 Standardfehler "
                        "über der kleinsten gerechneten Schranke; die Einordnung steht darunter.")
    lo, hi = kleinste / mittel, groesste / mittel
    if kleinste - mittel <= spiel:
        if groesste - mittel <= spiel:
            return "success", ("Die Faustform e · p · (d+1) ≤ 1 gibt hier eine Zusage. Die gerechneten Schranken sind vom Gemessenen "
                               "nicht trennbar (2 Standardfehler).")
        return "success", ("Die schärfste Zusage ist vom Gemessenen nicht trennbar (2 Standardfehler); die gröbste liegt beim "
                           f"{zahl(hi)}-Fachen des Gemessenen.")
    if zahl(lo) == zahl(hi):
        return "success", f"Jede gerechnete Form sagt hier das {zahl(lo)}-Fache des Gemessenen zu."
    return "success", f"Die Zusage reicht je nach Form vom {zahl(lo)}- bis zum {zahl(hi)}-Fachen des Gemessenen."


def hauptzeile_e3(d: E3) -> tuple[str, str]:
    le = d.leiter
    if le.unmoeglich:
        return "warning", (f"Alle {le.m} Muster sind verboten: Keine Belegung erfüllt den Block. Eine Zusage kann es hier nicht geben, "
                           "und das Neuwürfeln findet nie eine Lösung.")
    da = vorhandene(le)
    if le.e_gilt:
        if d.mittel is None or d.mittel <= 0 or not da:
            return "success", "Schon die Faustform e · p · (d+1) ≤ 1 gibt hier eine Zusage."
        return zeile_vielfache(d.mittel, d.se, min(da.values()), max(da.values()))
    if le.sprossen["x"].status == "da":
        return "info", "Das e in der Faustform kostet hier die Zusage."
    if le.sprossen["x_je"].status == "da":
        return "info", "Nur mit eigenem x je Klausel gibt es hier eine Zusage."
    if le.sprossen["x_je"].status == "offen":
        return "info", "Ob es mit eigenem x je Klausel eine Zusage gibt, ist hier nicht entschieden (Iteration am Deckel)."
    schaerfer = [FORM_NAMEN[s] for s in ("konflikt", "shearer") if le.sprossen[s].status == "da"]
    if schaerfer:
        return "info", ("Die Formen mit x auf dem Graphen gemeinsamer Variablen schweigen, eine schärfere gibt eine Zusage: "
                        + " und ".join(schaerfer) + ".")
    if le.sprossen["konflikt"].status == "offen":
        return "info", "Für den Konfliktgraphen ist nicht entschieden, ob es eine Zusage gibt (Iteration am Deckel)."
    return "warning", "Keine der gerechneten Formen gibt eine Zusage. Damit ist nicht gesagt, dass das Verfahren scheitert."


def zeile_extremal(d: E3) -> tuple[str, str] | None:
    """Messung gegen die exakte Shearer-Summe, wenn sich je zwei Nachbarn ausschließen."""
    le = d.leiter
    exakt = le.sprossen["shearer"]
    if not (le.extremal and exakt.status == "da" and d.mittel is not None):
        return None
    abstand = abs(d.mittel - exakt.wert)
    if abstand <= SE_TRENNUNG * d.se + 1e-12:
        return "success", (f"Messung ({zahl(d.mittel)}) und exakter Wert ({zahl(exakt.wert)}) sind nicht trennbar (2 Standardfehler). "
                           "Hier ist die Shearer-Schranke gleich dem Erwartungswert, weil sich je zwei Nachbarn ausschließen.")
    if abstand <= SE_ALARM * d.se:
        z = abstand / d.se
        return "info", (f"Messung ({zahl(d.mittel)}) und exakter Wert ({zahl(exakt.wert)}) liegen {zahl(z, 1 if z >= 2.05 else 2)} "
                        "Standardfehler auseinander; mehr als 2 kommen in etwa 1 von 20 Stichproben vor. Der Satz gilt für den "
                        "Erwartungswert.")
    return "error", ("Fehlerprüfung: Messung und exakter Wert liegen mehr als 4 Standardfehler auseinander. "
                     "Bitte als Programmfehler melden.")


def zeile_ueber_schranke(d: E3) -> tuple[str, str] | None:
    """Liegt das Mittel über einer Schranke (ohne den exakten Wert), zählt der größte Überschuss in Standardfehlern."""
    le = d.leiter
    if d.mittel is None:
        return None
    schlimmste = None
    for form, wert in vorhandene(le).items():
        if form == "shearer" and le.extremal:
            continue
        ueber = d.mittel - wert
        if ueber > 1e-12 and (schlimmste is None or ueber > schlimmste[0]):
            schlimmste = (ueber, form, wert)
    if schlimmste is None:
        return None
    ueber, form, wert = schlimmste
    kopf = f"Das Mittel ({zahl(d.mittel)}) liegt "
    ziel = f"der Zusage {FORM_NAMEN[form]} ({zahl(wert)})"
    if ueber <= SE_TRENNUNG * d.se:
        return "info", f"{kopf}knapp über {ziel}; nicht trennbar (2 Standardfehler)."
    if ueber <= SE_ALARM * d.se:
        return "warning", f"{kopf}über {ziel}; sie gilt für den Erwartungswert, mehr Läufe ziehen."
    return "error", (f"Fehlerprüfung: Das Mittel liegt mehr als 4 Standardfehler über {ziel}. "
                     "Bitte als Programmfehler melden.")


def verdikt_e3(d: E3) -> list[tuple[str, str]]:
    zeilen = [hauptzeile_e3(d)]
    le = d.leiter
    if le.extremal and not le.unmoeglich:
        zeilen.append(("info", "Der Konfliktgraph ändert hier nichts: Er ist derselbe wie der Graph der gemeinsamen Variablen."))
    for z in (zeile_extremal(d), zeile_ueber_schranke(d)):
        if z is not None:
            zeilen.append(z)
    return zeilen


# ---- Verdikt E4: wo ist die Wand? ---------------------------------------------------------------------------------------------------------

def zelle_bei(zelle: dict | None, budget: int) -> tuple[int, int, int] | None:
    """(gelöst Neuwürfeln, gelöst Zufallslauf, Formeln) beim Budget, oder None, wenn nicht gemessen."""
    if zelle is None or budget not in zelle["budgets"]:
        return None
    i = zelle["budgets"].index(budget)
    return zelle["neu"][i], zelle["lauf"][i], zelle["formeln"]


def verdikt_e4(werte: tuple[int, int, int] | None) -> tuple[str, str]:
    if werte is None:
        return "info", "Diese Kombination aus n, m/n und Budget ist nicht gemessen."
    a, b, f = werte
    stand = f" (Neuwürfeln {a} von {f}, Zufallslauf {b} von {f}.)"
    if a == 0 and b == 0:
        return "warning", "Im Budget nichts gelöst; über Erfüllbarkeit sagt das nichts." + stand
    if a == f and b == f:
        return "success", "Ohne Zusage, in dieser Zelle trotzdem alle gelöst." + stand
    if a < b:
        return "info", "Der Zufallslauf löst hier mehr Formeln." + stand
    if a == b:
        return "info", "In dieser Zelle gleich viele gelöst; das heißt nicht gleich gut." + stand
    return "info", "Hier löst Neuwürfeln mehr." + stand


# ---- Sätze aus den Messungen ---------------------------------------------------------------------------------------------------------------

def satz_auswahlregel() -> str:
    u = D.regel_unterschiede()
    return ("An der **Zahl** der Neuziehungen ändert die Regel auf den gemessenen Formeln mit k = 5, 7 und 9 (jede Variable gleich oft) "
            "nichts Trennbares. Am Ring und auf Zufalls-3-SAT gibt es Unterschiede, die an der **Nummerierung** der Klauseln hängen. "
            "Am Ring (m = 100, "
            f"gleiche oder halb und halb gemischte Vorzeichen) lagen beide Listen bis zu {zahl(u['ring_prozent'], 1)} % über der "
            "zufälligen Wahl, solange die Klauseln der Reihe nach um den Kreis nummeriert waren; mit gemischten Nummern war nichts "
            "trennbar. Auf Zufalls-3-SAT ohne Zusage (n = 100) lag in zwei gemessenen Nummerierungen eine Liste bis zu "
            f"{zahl(u['sat100_prozent'], 1)} % darüber, und welche die teurere war, wechselte zwischen beiden; für andere "
            "Nummerierungen ist das keine Obergrenze. Ob die Regel die **Lösung** ändert, ist eine andere Frage; die "
            "Seite „Welche Lösung bekommt man?“ dieser Reihe stellt sie.")
