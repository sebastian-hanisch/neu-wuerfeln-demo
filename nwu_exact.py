"""Alles neu würfeln (Verwerfen): Wahrscheinlichkeit, dass ein Versuch (alle n Werte fair neu) jede Klausel erfüllt.

Exakt am Ring über eine 2x2-Übertragungsmatrix, auf kleinen Formeln (höchstens 22 Klauseln) über Einschluss und Ausschluss;
sonst nur die Näherung (1 - 2^-k)^m, die unabhängige Ereignisse unterstellt."""

from fractions import Fraction

import numpy as np

from nwu_formulas import Formel

INKLUSION_MAX_KLAUSELN = 22
INKLUSION_MAX_VARIABLEN = 62


def uebergangsmatrix(klausel: tuple[int, int, int]) -> list[list[int]]:
    """Ringklausel (s_i, a_i, s_(i+1)): Eintrag [s][t] = Zahl der Werte der privaten Variablen a_i, bei denen die Klausel
    erfüllt ist. Verletzt ist sie nur, wenn s, a und t alle den verbotenen Wert haben."""
    b0, _, b2 = (l & 1 for l in klausel)
    return [[1 if (s == b0 and t == b2) else 2 for t in (0, 1)] for s in (0, 1)]


def p_versuch_ring(f: Formel) -> Fraction:
    """Exakt für den Ring aus `nwu_formulas.ring`: Spur des Produkts der Übertragungsmatrizen, geteilt durch 4^m."""
    produkt = [[1, 0], [0, 1]]
    for klausel in f.klauseln:
        t = uebergangsmatrix(klausel)
        produkt = [[sum(produkt[i][j] * t[j][l] for j in (0, 1)) for l in (0, 1)] for i in (0, 1)]
    return Fraction(produkt[0][0] + produkt[1][1], 4**f.m)


def anzahl_loesungen(f: Formel) -> int:
    """Zahl der erfüllenden Belegungen durch Einschluss und Ausschluss über alle 2^m Klauselmengen: Eine Menge S kann
    gleichzeitig verletzt sein, wenn keine Variable zwei verschiedene verbotene Werte braucht; dann bleiben
    2^(n - Zahl ihrer Variablen) Belegungen."""
    if f.m > INKLUSION_MAX_KLAUSELN or f.n > INKLUSION_MAX_VARIABLEN:
        raise ValueError("Einschluss und Ausschluss nur für kleine Formeln")
    eins = np.zeros(1, dtype=np.uint64)
    null = np.zeros(1, dtype=np.uint64)
    vorzeichen = np.ones(1, dtype=np.int64)
    for klausel in f.klauseln:
        braucht_eins = np.uint64(sum(1 << (l >> 1) for l in klausel if l & 1))
        braucht_null = np.uint64(sum(1 << (l >> 1) for l in klausel if not l & 1))
        eins = np.concatenate([eins, eins | braucht_eins])
        null = np.concatenate([null, null | braucht_null])
        vorzeichen = np.concatenate([vorzeichen, -vorzeichen])
    vertraeglich = (eins & null) == 0
    benutzt = (eins | null)[vertraeglich]
    zahl = np.zeros(len(benutzt), dtype=np.int64)
    for bit in range(f.n):
        zahl += ((benutzt >> np.uint64(bit)) & np.uint64(1)).astype(np.int64)
    summanden = vorzeichen[vertraeglich] * (np.int64(1) << (f.n - zahl))
    return int(summanden.sum())


def p_versuch_exakt(f: Formel) -> Fraction:
    return Fraction(anzahl_loesungen(f), 2**f.n)


def p_versuch_naeherung(m: int, k: int) -> float:
    """(1 - 2^-k)^m: richtig nur bei unabhängigen Ereignissen (Klauseln ohne gemeinsame Variable)."""
    return (1.0 - 2.0**-k) ** m


def union_bound(m: int, k: int) -> float:
    """Summe der Einzelwahrscheinlichkeiten aller schlechten Ereignisse: m * 2^-k."""
    return m * 2.0**-k


def werte_alles_neu(n: int, p: float) -> float:
    """Erwartete Zahl gezogener Werte beim Verwerfen: n je Versuch, im Mittel 1/p Versuche."""
    return float("inf") if p <= 0 else n / p


def werte_nur_verletzte(n: int, k: int, neuziehungen: float) -> float:
    """Erwartete Zahl gezogener Werte beim Neuwürfeln: n beim Start plus k je Neuziehung."""
    return n + k * neuziehungen
