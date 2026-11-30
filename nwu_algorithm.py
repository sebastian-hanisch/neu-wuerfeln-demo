"""Neuwürfeln (Moser und Tardos, Algorithmus 1.1) und der Zufallslauf als Kontrolle.

Ein **Schritt** ist beim Neuwürfeln eine gewählte verletzte Klausel, deren k Variablen unabhängig und fair neu gewürfelt
werden (eine „Neuziehung“); beim Zufallslauf eine gewählte verletzte Klausel, von der eine zufällige Variable gekippt wird.
Kleine Einheiten: Startbelegung, Zustand (verletzte Klauseln), Auswahlregel, die beiden Schrittarten, Wert kippen, Lauf."""

import heapq
from array import array
from dataclasses import dataclass, field

import numpy as np

from nwu_formulas import Formel
from nwu_rng import SplitMix64
from nwu_rngvec import bits_block, bits_einzeln, derive

REGELN = ("zufall", "vor", "rueck")  # zufällige Wahl, Liste vorwärts, Liste rückwärts
ARTEN = ("neu", "lauf")              # Neuwürfeln, Zufallslauf

TAG_START = 21
TAG_SCHRITTE = 22


class Vorlage:
    """Einmal je Formel vorberechnet: Variablen und verbotene Werte je Klausel, Klauseln je Variable."""

    def __init__(self, formel: Formel):
        self.formel = formel
        self.n, self.m, self.k = formel.n, formel.m, formel.k
        self.variablen = [tuple(l >> 1 for l in c) for c in formel.klauseln]
        self.verboten = [tuple(l & 1 for l in c) for c in formel.klauseln]
        vorkommen: list[list[tuple[int, int]]] = [[] for _ in range(formel.n)]
        for j, klausel in enumerate(formel.klauseln):
            for l in klausel:
                vorkommen[l >> 1].append((j, l & 1))
        self.vorkommen = [tuple(v) for v in vorkommen]
        self.V = np.array(self.variablen, dtype=np.int64).reshape(formel.m, formel.k)
        self.B = np.array(self.verboten, dtype=np.uint8).reshape(formel.m, formel.k)

    def wahre_literale(self, belegungen: np.ndarray) -> np.ndarray:
        """Zahl wahrer Literale je Klausel für einen Block von Belegungen (Zeilen)."""
        return (belegungen[:, self.V] != self.B).sum(axis=2)


def startbelegung(n: int, seed: int, laufnummer: int = 0) -> list[int]:
    """Faire, unabhängige Startwerte; alle Verfahren eines Laufs (gleicher Zufalls-Seed, gleiche Laufnummer) bekommen dieselben."""
    return bits_einzeln(derive(TAG_START, seed, laufnummer), n)


def startbloecke(vorlage: Vorlage, seed: int, laeufe: int, block: int = 256):
    """Wie `startbelegung` für die Laufnummern 0..laeufe-1, blockweise mit numpy; liefert (Belegung, wahre Literale je Klausel)."""
    for anfang in range(0, laeufe, block):
        nummern = range(anfang, min(anfang + block, laeufe))
        a = bits_block([derive(TAG_START, seed, i) for i in nummern], vorlage.n)
        wahr = vorlage.wahre_literale(a)
        for i in range(len(a)):
            yield a[i].tolist(), wahr[i].tolist()


def schritt_strom(seed: int, art: str, regel: str, laufnummer: int = 0) -> SplitMix64:
    """Eigener Zufallsstrom der Schritte je Verfahren, Regel und Lauf (getrennt vom Strom der Startbelegung)."""
    return SplitMix64(derive(TAG_SCHRITTE, seed, ARTEN.index(art), REGELN.index(regel), laufnummer))


def waehle_klausel(offen: list[int], haufen, vz: int, wahr: list[int], rng) -> int:
    """Auswahlregel: zufällig gleichverteilt unter den verletzten Klauseln, oder die mit der kleinsten (vorwärts) bzw. größten
    (rückwärts) Nummer. Der Haufen darf veraltete Einträge enthalten; sie werden hier verworfen."""
    if haufen is None:
        return offen[rng.below(len(offen))]
    while wahr[vz * haufen[0]] != 0:
        heapq.heappop(haufen)
    return vz * haufen[0]


def neu_zu_kippen(variablen: tuple[int, ...], wuerfel: int, val: list[int]) -> list[int]:
    """Neuwürfeln: Variable t bekommt Bit t von `wuerfel`; zurück kommen die, deren Wert sich dadurch ändert."""
    return [v for t, v in enumerate(variablen) if ((wuerfel >> t) & 1) != val[v]]


def kippe(v: int, vorkommen, val: list[int], wahr: list[int], offen: list[int], wo: list[int], haufen, vz: int) -> None:
    """Kippt eine Variable und führt die Zähler wahrer Literale und die Liste der verletzten Klauseln nach
    („letztes Element rückt nach“)."""
    neu = val[v] ^ 1
    val[v] = neu
    for j, verboten in vorkommen[v]:
        if neu != verboten:  # Literal wird wahr
            if wahr[j] == 0:
                platz = wo[j]
                letzte = offen.pop()
                if letzte != j:
                    offen[platz] = letzte
                    wo[letzte] = platz
                wo[j] = -1
            wahr[j] += 1
        else:
            wahr[j] -= 1
            if wahr[j] == 0:
                wo[j] = len(offen)
                offen.append(j)
                if haufen is not None:
                    heapq.heappush(haufen, vz * j)


@dataclass
class Schritt:
    """Ein aufgezeichneter Schritt: gewählte Klausel, gekippte Variablen, neu zerbrochene und neu erfüllte Klauseln."""

    klausel: int
    gekippt: tuple[int, ...]
    zerbrochen: tuple[int, ...]
    repariert: tuple[int, ...]


@dataclass
class Ergebnis:
    geloest: bool
    schritte: int
    anfangs_verletzt: int
    geaendert: int
    gezogen: int              # beim Neuwürfeln n + k je Schritt; beim Zufallslauf n (nur der Start)
    belegung: list[int]
    rest: int                 # am Ende noch verletzte Klauseln
    start_offen: tuple[int, ...] = ()
    spur: list[Schritt] = field(default_factory=list)
    verlauf: array | None = None  # Zahl verletzter Klauseln nach jedem Schritt (Eintrag 0 = Start)


def laufe(vorlage: Vorlage, art: str, regel: str, start: list[int], rng, budget: int, wahr: list[int] | None = None,
          spur_grenze: int = 0, mit_verlauf: bool = False) -> Ergebnis:
    """Ein Lauf bis alle Klauseln erfüllt sind oder `budget` Schritte verbraucht sind. `start` bleibt unverändert."""
    if art not in ARTEN or regel not in REGELN:
        raise ValueError(f"unbekannt: {art!r}, {regel!r}")
    variablen, verboten, vorkommen, m, k = vorlage.variablen, vorlage.verboten, vorlage.vorkommen, vorlage.m, vorlage.k
    val = list(start)
    if wahr is None:
        wahr = [sum(val[v] != b for v, b in zip(variablen[j], verboten[j])) for j in range(m)]
    else:
        wahr = list(wahr)
    offen = [j for j in range(m) if wahr[j] == 0]
    wo = [-1] * m
    for platz, j in enumerate(offen):
        wo[j] = platz
    anfang = len(offen)
    start_offen = tuple(offen) if spur_grenze else ()
    vz = 1 if regel != "rueck" else -1
    haufen = None
    if regel != "zufall":
        haufen = [vz * j for j in offen]
        heapq.heapify(haufen)
    verlauf = array("l", [anfang]) if mit_verlauf else None
    spur: list[Schritt] = []
    schritte = geaendert = 0
    neuwuerfeln = art == "neu"
    below, next_u64 = rng.below, rng.next_u64
    while offen and schritte < budget:
        j = waehle_klausel(offen, haufen, vz, wahr, rng)
        schritte += 1
        vs = variablen[j]
        flips = neu_zu_kippen(vs, next_u64(), val) if neuwuerfeln else (vs[below(k)],)
        aufzeichnen = schritte <= spur_grenze
        if aufzeichnen:
            vorher = set(offen)
        for v in flips:
            kippe(v, vorkommen, val, wahr, offen, wo, haufen, vz)
        geaendert += len(flips)
        if aufzeichnen:
            nachher = set(offen)
            spur.append(Schritt(j, tuple(flips), tuple(sorted(nachher - vorher)), tuple(sorted(vorher - nachher))))
        if verlauf is not None:
            verlauf.append(len(offen))
    gezogen = vorlage.n + (k * schritte if neuwuerfeln else 0)
    return Ergebnis(not offen, schritte, anfang, geaendert, gezogen, val, len(offen), start_offen, spur, verlauf)


def ein_lauf(vorlage: Vorlage, art: str, regel: str, seed: int, budget: int, laufnummer: int = 0, **kwargs) -> Ergebnis:
    """Lauf aus Zufalls-Seed und Laufnummer: gleiche Startbelegung für beide Verfahren und alle Regeln."""
    return laufe(vorlage, art, regel, startbelegung(vorlage.n, seed, laufnummer),
                 schritt_strom(seed, art, regel, laufnummer), budget, **kwargs)


@dataclass
class Stichprobe:
    """Viele Läufe auf einer Formel: Schritte, gelöst, anfangs verletzte Klauseln und geänderte Werte je Lauf."""

    schritte: np.ndarray
    geloest: np.ndarray
    anfangs: np.ndarray
    geaendert: np.ndarray


def viele_laeufe(vorlage: Vorlage, art: str, regel: str, seed: int, laeufe: int, budget: int) -> Stichprobe:
    """Läufe 0..laeufe-1 wie `ein_lauf`, nur mit blockweise gezogenen Startbelegungen."""
    schritte = np.zeros(laeufe, dtype=np.int64)
    geloest = np.zeros(laeufe, dtype=bool)
    anfangs = np.zeros(laeufe, dtype=np.int64)
    geaendert = np.zeros(laeufe, dtype=np.int64)
    for i, (start, wahr) in enumerate(startbloecke(vorlage, seed, laeufe)):
        e = laufe(vorlage, art, regel, start, schritt_strom(seed, art, regel, i), budget, wahr=wahr)
        schritte[i], geloest[i], anfangs[i], geaendert[i] = e.schritte, e.geloest, e.anfangs_verletzt, e.geaendert
    return Stichprobe(schritte, geloest, anfangs, geaendert)


def mittel_se(werte) -> tuple[float, float]:
    """Mittelwert und Standardfehler des Mittelwerts; bei einem Wert ist der Standardfehler 0."""
    a = np.asarray(werte, dtype=float)
    se = float(a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 1 else 0.0
    return float(a.mean()), se


def zustand_nach(ergebnis: Ergebnis, t: int) -> set[int]:
    """Menge der verletzten Klauseln nach t aufgezeichneten Schritten (aus Startmenge und den Änderungen je Schritt)."""
    if not 0 <= t <= len(ergebnis.spur):
        raise ValueError("Schritt außerhalb der Aufzeichnung")
    offen = set(ergebnis.start_offen)
    for s in ergebnis.spur[:t]:
        offen.difference_update(s.repariert)
        offen.update(s.zerbrochen)
    return offen
