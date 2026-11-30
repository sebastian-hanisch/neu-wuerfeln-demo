"""Bedingungen und Schranken des Lokalitätslemmas (nur Standardbibliothek).

Nachbarschaften: Graph der gemeinsamen Variablen (Satz 1.2) und Konfliktgraph (Satz 6.1: nur Klauseln, bei denen eine
ein Literal und die andere dessen Gegenteil enthält). Alle Ereignisse haben dieselbe Wahrscheinlichkeit p = 2^-k.

Status einer Schranke: "da" (Zusage mit Wert), "keine" (Bedingung nicht erfüllbar), "offen" (Iteration am Deckel,
nicht entschieden), "nicht_berechnet" (hier nicht gerechnet), "entfaellt" (Fassung passt nicht, z. B. x-Form ohne Nachbarn)."""

import math
from dataclasses import dataclass
from fractions import Fraction

from nwu_formulas import Formel

ITERATIONS_DECKEL = 20000   # Durchgänge über alle Klauseln; ohne Konvergenz heißt das Ergebnis „nicht entschieden“
KONVERGENZ = 1e-13


@dataclass(frozen=True)
class Schranke:
    status: str
    wert: float | None = None
    exakt: Fraction | None = None


def nachbarn(f: Formel, nur_konflikt: bool = False) -> list[list[int]]:
    """Gamma(A) je Klausel: andere Klauseln mit gemeinsamer Variable; mit `nur_konflikt` nur solche mit einem
    entgegengesetzten Literal."""
    wo: dict[int, list[int]] = {}
    for j, klausel in enumerate(f.klauseln):
        for l in klausel:
            wo.setdefault(l, []).append(j)
    out = []
    for j, klausel in enumerate(f.klauseln):
        menge: set[int] = set()
        for l in klausel:
            menge.update(wo.get(l ^ 1, ()))
            if not nur_konflikt:
                menge.update(wo.get(l, ()))
        menge.discard(j)
        out.append(sorted(menge))
    return out


def groesster_grad(nb) -> int:
    return max((len(a) for a in nb), default=0)


def e_form_gilt(k: int, d: int) -> bool:
    """Faustform e * p * (d + 1) <= 1 mit p = 2^-k."""
    return math.e * (d + 1) <= 2**k


def x_form_gilt(k: int, d: int) -> bool:
    """p <= d^d / (d + 1)^(d + 1), ganzzahlig geprüft (dasselbe x = 1/(d+1) wie bei der e-Form, ohne e abzuschätzen)."""
    if d == 0:
        return True
    return (d + 1) ** (d + 1) <= 2**k * d**d


def x_form_schranke(m: int, k: int, d: int) -> Schranke:
    """Mit x = 1/(d+1) gibt Satz 1.2 die Summe x/(1-x) = 1/d je Klausel, also m/d. Ohne Nachbarn (d = 0) ist x = 1 und die
    Fassung unbrauchbar."""
    if d == 0:
        return Schranke("entfaellt")
    if not x_form_gilt(k, d):
        return Schranke("keine")
    return Schranke("da", m / d, Fraction(m, d))


def kleinstes_x(nb, p: float, deckel: int = ITERATIONS_DECKEL) -> tuple[str, list[float] | None]:
    """Kleinste Hilfszahlen: Iteration x_A <- p / prod(1 - x_B) ab 0. Sie steigt monoton und bleibt unter jedem zulässigen
    Vektor; erreicht ein x den Wert 1, gibt es keinen. Ohne Konvergenz bis zum Deckel ist nichts entschieden."""
    x = [0.0] * len(nb)
    for _ in range(deckel):
        groesste_aenderung = 0.0
        for a in range(len(nb)):
            produkt = 1.0
            for b in nb[a]:
                produkt *= 1.0 - x[b]
            neu = p / produkt if produkt > 0 else 2.0
            if neu >= 1.0:
                return "keine", None
            if neu - x[a] > groesste_aenderung:
                groesste_aenderung = neu - x[a]
            x[a] = neu
        if groesste_aenderung < KONVERGENZ:
            return "da", x
    return "offen", None


def summe_aus_x(x) -> float:
    """Schranke aus Satz 1.2 bzw. 6.1: Summe über x_A / (1 - x_A)."""
    return sum(v / (1.0 - v) for v in x)


def schranke_aus_nachbarn(nb, k: int, deckel: int = ITERATIONS_DECKEL) -> Schranke:
    status, x = kleinstes_x(nb, 2.0**-k, deckel)
    if status != "da":
        return Schranke(status)
    return Schranke("da", summe_aus_x(x))


# ---- Shearer-Schranke nach Kolipaka und Szegedy (Notation Guo, Jerrum, Liu) ---------------------------------------------------

def kreis_polynom(m: int, p: Fraction) -> tuple[Fraction, Fraction]:
    """Unabhängigkeitspolynom bei -p auf dem Kreis mit m >= 3 Knoten, und das auf dem Pfad, der nach Entfernen eines Knotens
    samt beider Nachbarn bleibt (m - 3 Knoten). Rekursion über Pfade: P(i) = P(i-1) - p * P(i-2)."""
    if m < 3:
        raise ValueError("der Kreis braucht mindestens 3 Knoten")
    pfad = [Fraction(1), 1 - p]
    for _ in range(2, m + 1):
        pfad.append(pfad[-1] - p * pfad[-2])
    return pfad[m - 1] - p * pfad[m - 3], pfad[m - 3]


def shearer_ring(m: int, k: int = 3) -> Schranke:
    """Summe q_{i}/q_leer auf dem Kreis (Graph der gemeinsamen Variablen; die Vorzeichen kommen nicht vor). Für p = 1/8 ist
    jedes Pfadpolynom positiv, die Shearer-Bedingung also erfüllt."""
    p = Fraction(1, 2**k)
    z, rest = kreis_polynom(m, p)
    if z <= 0:
        return Schranke("keine")
    wert = m * p * rest / z
    return Schranke("da", float(wert), wert)


def shearer_block(g: int, k: int = 3) -> Schranke:
    """Vollständiger Graph aus g Ereignissen: Z = 1 - g*p, q_i = p; Summe g*p / (1 - g*p), solange g*p < 1."""
    p = Fraction(1, 2**k)
    if g * p >= 1:
        return Schranke("keine")
    wert = g * p / (1 - g * p)
    return Schranke("da", float(wert), wert)


SHEARER_MAX_KLAUSELN = 24  # darüber wird nicht gerechnet (Aufwand wächst exponentiell)


def shearer_allgemein(nb, k: int) -> Schranke:
    """Dieselbe Summe auf einem beliebigen Graphen mit höchstens 24 Knoten, exakt in ganzen Zahlen: W(S) = Z(S) * 2^(k*m).
    Die Bedingung verlangt Z(V ohne die abgeschlossene Nachbarschaft von I) >= 0 für jede unabhängige Menge I und Z(V) > 0."""
    m = len(nb)
    if m > SHEARER_MAX_KLAUSELN:
        return Schranke("nicht_berechnet")
    geschlossen = [(1 << a) | sum(1 << b for b in nb[a]) for a in range(m)]
    eins = 1 << (k * m)
    merk = {0: eins}

    def w(s: int) -> int:
        wert = merk.get(s)
        if wert is None:
            a = s.bit_length() - 1
            wert = w(s & ~(1 << a)) - (w(s & ~geschlossen[a]) >> k)  # Division durch 2^k geht ganzzahlig auf
            merk[s] = wert
        return wert

    voll = (1 << m) - 1
    gesehen: set[int] = set()
    stapel = [voll]
    while stapel:
        s = stapel.pop()
        if s in gesehen:
            continue
        gesehen.add(s)
        if w(s) < 0:
            return Schranke("keine")
        rest = s
        while rest:
            niedrig = rest & -rest
            rest ^= niedrig
            stapel.append(s & ~geschlossen[niedrig.bit_length() - 1])
    z = w(voll)
    if z <= 0:
        return Schranke("keine")
    zaehler = sum(w(voll & ~geschlossen[a]) for a in range(m))
    wert = Fraction(zaehler, z * 2**k)
    return Schranke("da", float(wert), wert)


def shearer_symmetrisch_gilt(k: int, d: int) -> bool:
    """Hinreichende symmetrische Fassung (Guo, Jerrum, Liu, Satz 14): p < (d-1)^(d-1) / d^d für d >= 2."""
    if d < 2:
        raise ValueError("die Formel gilt ab d = 2")
    return Fraction(1, 2**k) < Fraction((d - 1) ** (d - 1), d**d)


def groesstes_d(k: int, bedingung, grenze: int = 1000) -> int:
    """Größtes d, für das eine symmetrische Bedingung bei p = 2^-k gilt (die Bedingungen sind monoton in d)."""
    beste = None
    for d in range(2, grenze):
        if bedingung(k, d):
            beste = d
        elif beste is not None:
            break
    return beste if beste is not None else 1


def lopsidepender_graph_gleich(nb_gemeinsam, nb_konflikt) -> bool:
    """Extremal im Sinn der Seite: Jedes Paar benachbarter Klauseln schließt sich als verletzte aus, der Konfliktgraph ist
    also der Graph der gemeinsamen Variablen."""
    return nb_gemeinsam == nb_konflikt
