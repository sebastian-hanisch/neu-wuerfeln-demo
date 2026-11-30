"""Formeln der Demo: Klauseln mit je k verschiedenen Variablen (nur Standardbibliothek).

Kodierung eines Literals: l = 2*v + b. Dabei ist v die Variable und b der „verbotene“ Wert: Das Literal ist falsch,
wenn die Variable den Wert b hat. Eine Klausel ist verletzt, wenn alle ihre Literale falsch sind. Das schlechte
Ereignis A einer Klausel ist genau das; bei fairen, unabhängigen Variablen hat es die Wahrscheinlichkeit 2^-k.

Jeder Erzeuger ist eine eigene Funktion; Zufall kommt nur aus dem eigenen Generator (`nwu_rng.SplitMix64`)."""

from dataclasses import dataclass

from nwu_rng import SplitMix64
from nwu_rngvec import derive

VORZEICHEN = ("gegen", "halb", "gleich")  # Ring: entgegengesetzt, halb und halb, gleiche Vorzeichen

# Kennzahlen der Zufallsströme (erster Teil von `derive`), damit Formel und Läufe nie denselben Strom benutzen
TAG_RING = 11
TAG_BOUNDED = 12
TAG_RANDOM = 13


@dataclass(frozen=True)
class Formel:
    n: int
    klauseln: tuple[tuple[int, ...], ...]

    @property
    def m(self) -> int:
        return len(self.klauseln)

    @property
    def k(self) -> int:
        return len(self.klauseln[0]) if self.klauseln else 0


def literal(variable: int, verboten: int) -> int:
    return 2 * variable + verboten


def pruefe_formel(f: Formel) -> None:
    """Jede Klausel hat gleich viele, verschiedene Variablen im Bereich 0..n-1; sonst ValueError."""
    for j, klausel in enumerate(f.klauseln):
        variablen = [l >> 1 for l in klausel]
        if len(klausel) != f.k or len(set(variablen)) != len(variablen) or not all(0 <= v < f.n for v in variablen):
            raise ValueError(f"Klausel {j} ist ungültig: {klausel}")


def verletzt(f: Formel, belegung) -> list[int]:
    """Unabhängiger Prüfer nach Definition: Nummern aller verletzten Klauseln."""
    return [j for j, klausel in enumerate(f.klauseln) if all(belegung[l >> 1] == (l & 1) for l in klausel)]


def ring_konfliktstellen(m: int, vorzeichen: str, seed: int) -> set[int]:
    """Welche gemeinsamen Variablen des Rings entgegengesetzte Vorzeichen bekommen: alle, keine oder die Hälfte (abgerundet,
    per Zufalls-Seed gewählt). Stelle i meint die Variable, die sich Klausel i-1 und Klausel i teilen."""
    if vorzeichen == "gegen":
        return set(range(m))
    if vorzeichen == "gleich":
        return set()
    if vorzeichen != "halb":
        raise ValueError(f"unbekannte Vorzeichenwahl: {vorzeichen}")
    stellen = list(range(m))
    SplitMix64(derive(TAG_RING, m, seed)).shuffle(stellen)
    return set(stellen[: m // 2])


def ring(m: int, vorzeichen: str, seed: int = 1) -> Formel:
    """Ring: Klausel i enthält die gemeinsamen Variablen s_i und s_(i+1) und eine private Variable a_i (s_i = i, a_i = m + i).
    In Klausel i steht s_i immer als Literal „s_i“ (verboten: 0); in Klausel i-1 steht dieselbe Variable bei einer
    Konfliktstelle verneint (verboten: 1), sonst ebenfalls als „s_i“."""
    if m < 3:
        raise ValueError("ein Ring braucht mindestens 3 Klauseln")
    konflikt = ring_konfliktstellen(m, vorzeichen, seed)
    klauseln = tuple(
        (literal(i, 0), literal(m + i, 0), literal((i + 1) % m, 1 if (i + 1) % m in konflikt else 0)) for i in range(m)
    )
    return Formel(2 * m, klauseln)


def tausche_doppelte(gruppen: list[list[int]], rng: SplitMix64, versuche: int = 1_000_000) -> None:
    """Reparaturschritt: Steht in einer Gruppe eine Variable zweimal, wird eine der beiden mit einem Platz einer anderen
    Gruppe getauscht, sofern beide Gruppen danach keine neue Doppelung bekommen."""
    m = len(gruppen)
    k = len(gruppen[0])
    for _ in range(versuche):
        schlecht = next((i for i, g in enumerate(gruppen) if len(set(g)) < k), None)
        if schlecht is None:
            return
        g = gruppen[schlecht]
        gesehen: set[int] = set()
        a = next(i for i, v in enumerate(g) if v in gesehen or gesehen.add(v))
        j = rng.below(m)
        b = rng.below(k)
        if j != schlecht and gruppen[j][b] not in g and g[a] not in gruppen[j]:
            g[a], gruppen[j][b] = gruppen[j][b], g[a]
    raise RuntimeError("keine Klauseln ohne doppelte Variable gefunden")


def beschraenkt(n: int, k: int, vorkommen: int, seed: int) -> Formel:
    """k-SAT mit genau `vorkommen` Vorkommen je Variable: Plätze mischen, in Gruppen zu k teilen, Doppelungen heraustauschen,
    Vorzeichen fair würfeln. Die Verteilung dieser Bauweise ist nicht die Gleichverteilung über alle solchen Formeln."""
    if n * vorkommen % k:
        raise ValueError("n mal Vorkommen muss durch k teilbar sein")
    m = n * vorkommen // k
    rng = SplitMix64(derive(TAG_BOUNDED, n, k, vorkommen, seed))
    plaetze = [v for v in range(n) for _ in range(vorkommen)]
    rng.shuffle(plaetze)
    gruppen = [plaetze[i * k : (i + 1) * k] for i in range(m)]
    tausche_doppelte(gruppen, rng)
    return Formel(n, tuple(tuple(literal(v, rng.below(2)) for v in g) for g in gruppen))


def zufalls_ksat(n: int, m: int, k: int, seed: int) -> Formel:
    """Zufalls-k-SAT: je Klausel k verschiedene Variablen (Wiederholungen verwerfen) und faire Vorzeichen. Die Klauseln kommen
    nacheinander aus einem Strom: Eine Formel mit größerem m enthält die mit kleinerem m als Anfang."""
    if k > n:
        raise ValueError("k darf n nicht übersteigen")
    rng = SplitMix64(derive(TAG_RANDOM, n, k, seed))
    klauseln = []
    for _ in range(m):
        variablen: list[int] = []
        while len(variablen) < k:
            v = rng.below(n)
            if v not in variablen:
                variablen.append(v)
        klauseln.append(tuple(literal(v, rng.below(2)) for v in variablen))
    return Formel(n, tuple(klauseln))


def klauselzahl_3sat(n: int, dichte: float) -> int:
    return int(round(n * dichte))


def block(g: int, k: int = 3) -> Formel:
    """Blockfamilie: g Klauseln auf denselben k Variablen mit verschiedenen verbotenen Mustern (die ersten g Muster in
    Zählreihenfolge). Je zwei schließen sich als verletzte aus. Bei g = 2^k gibt es keine Lösung."""
    if not 1 <= g <= 2**k:
        raise ValueError(f"g muss zwischen 1 und {2 ** k} liegen")
    return Formel(k, tuple(tuple(literal(v, (muster >> (k - 1 - v)) & 1) for v in range(k)) for muster in range(g)))


def gegenbeispiel_baum(k: int = 5) -> tuple[Formel, list[int]]:
    """Gebaute Formel, auf der EIN Durchgang bedingter Erwartungswerte in der mitgelieferten Reihenfolge scheitert.

    Eine Zielklausel mit k gemeinsamen Variablen; jede davon hat zwei Gegenklauseln, die beim Entscheiden schon gleich viele
    falsche Literale haben wie die Zielklausel (rekursiv). Jede Klausel wird mit eigenen Variablen auf k aufgefüllt.
    Rückgabe (Formel, Reihenfolge der Variablen)."""
    klauseln: list[list[int]] = []
    folge: list[int] = []
    zahl = [0]

    def neue_variable() -> int:
        zahl[0] += 1
        return zahl[0] - 1

    def baue(j: int, anschluss):
        klausel = [] if anschluss is None else [anschluss]
        klauseln.append(klausel)
        for i in range(j):
            v = neue_variable()
            baue(i, literal(v, 0))  # die beiden Gegenklauseln enthalten das Literal „v“
            baue(i, literal(v, 0))
            klausel.append(literal(v, 1))  # die Elternklausel enthält „nicht v“
            folge.append(v)

    baue(k, None)
    for klausel in klauseln:
        while len(klausel) < k:
            klausel.append(literal(neue_variable(), 0))
    entschieden = set(folge)
    reihenfolge = folge + [v for v in range(zahl[0]) if v not in entschieden]
    return Formel(zahl[0], tuple(tuple(c) for c in klauseln)), reihenfolge


def max_vorkommen(f: Formel) -> int:
    """Größte Zahl von Klauseln, in denen eine Variable vorkommt."""
    zahl = [0] * f.n
    for klausel in f.klauseln:
        for l in klausel:
            zahl[l >> 1] += 1
    return max(zahl, default=0)
