"""Verfahren ohne Blick auf die Zusage: schrittweise festlegen (bedingte Erwartung) und die feste Zuordnung.

Festlegen: Die Variablen werden nacheinander festgelegt, jeweils auf den Wert mit der kleineren erwarteten Zahl verletzter
Klauseln, wenn der Rest fair gewürfelt würde. Gerechnet wird in ganzen Zahlen (Gewicht 2^(k - freie Variablen)).
Zuordnung: Jede Klausel bekommt eine eigene Variable, die ihr Literal wahr macht; das geht, wenn es eine solche Zuordnung gibt."""

from collections import deque

from nwu_formulas import Formel

GLEICHSTAND = ("wahr", "falsch", "zufall")


def schaetzer_start(f: Formel) -> float:
    """Erwartete Zahl verletzter Klauseln vor der ersten Festlegung: m * 2^-k."""
    return f.m * 2.0**-f.k if f.m else 0.0


def zugesagt_hoechstens(f: Formel) -> int:
    """Der Schätzer steigt beim Festlegen nie; am Ende ist er die Zahl verletzter Klauseln, also höchstens floor(Start)."""
    return f.m >> f.k if f.m else 0


def waehle_wert(delta_null: int, delta_eins: int, gleichstand: str, rng=None) -> int:
    """Der Wert mit kleinerem Zuwachs des Schätzers; bei Gleichstand nach der genannten Regel."""
    if delta_eins < delta_null:
        return 1
    if delta_null < delta_eins:
        return 0
    if gleichstand == "wahr":
        return 1
    if gleichstand == "falsch":
        return 0
    if gleichstand == "zufall":
        return rng.below(2)
    raise ValueError(f"unbekannte Gleichstandsregel: {gleichstand}")


def festlegen(f: Formel, reihenfolge=None, gleichstand: str = "wahr", rng=None) -> list[int]:
    """Ein Durchgang ohne Zurücknehmen. Rückgabe: Belegung (Variablen, die in der Reihenfolge fehlen, bleiben 0)."""
    k = f.k
    vorkommen: list[list[tuple[int, int]]] = [[] for _ in range(f.n)]
    for j, klausel in enumerate(f.klauseln):
        for l in klausel:
            vorkommen[l >> 1].append((j, l & 1))
    frei = [k] * f.m
    erfuellt = [False] * f.m
    belegung = [0] * f.n
    for v in range(f.n) if reihenfolge is None else reihenfolge:
        delta = [0, 0]
        for j, verboten in vorkommen[v]:
            if erfuellt[j]:
                continue
            gewicht = 1 << (k - frei[j])
            delta[verboten] += gewicht            # Literal falsch: Gewicht verdoppelt sich
            delta[1 - verboten] -= gewicht        # Literal wahr: Gewicht fällt weg
        wert = waehle_wert(delta[0], delta[1], gleichstand, rng)
        belegung[v] = wert
        for j, verboten in vorkommen[v]:
            frei[j] -= 1
            if wert != verboten:
                erfuellt[j] = True
    return belegung


def zuordnung(f: Formel) -> list[int] | None:
    """Größtes Matching Klausel gegen Variable (Hopcroft und Karp, ohne Rekursion). Deckt es alle Klauseln ab, wird jede
    zugeordnete Variable auf den Wert gesetzt, der ihr Literal wahr macht; sonst None."""
    if f.m > f.n:
        return None
    kanten = [[l >> 1 for l in c] for c in f.klauseln]
    partner_k = [-1] * f.m
    partner_v = [-1] * f.n
    while True:
        abstand = [-1] * f.m
        schlange = deque()
        for j in range(f.m):
            if partner_k[j] < 0:
                abstand[j] = 0
                schlange.append(j)
        gefunden = False
        while schlange:
            j = schlange.popleft()
            for v in kanten[j]:
                naechste = partner_v[v]
                if naechste < 0:
                    gefunden = True
                elif abstand[naechste] < 0:
                    abstand[naechste] = abstand[j] + 1
                    schlange.append(naechste)
        if not gefunden:
            break
        zeiger = [0] * f.m
        for wurzel in range(f.m):
            if partner_k[wurzel] >= 0:
                continue
            stapel = [(wurzel, -1)]
            while stapel:
                j, _ = stapel[-1]
                if zeiger[j] >= len(kanten[j]):
                    abstand[j] = -1
                    stapel.pop()
                    continue
                v = kanten[j][zeiger[j]]
                zeiger[j] += 1
                naechste = partner_v[v]
                if naechste < 0:
                    while stapel:  # Weg umklappen
                        j2, ueber = stapel.pop()
                        partner_k[j2], partner_v[v] = v, j2
                        v = ueber
                    break
                if abstand[naechste] == abstand[j] + 1:
                    stapel.append((naechste, v))
    if any(p < 0 for p in partner_k):
        return None
    belegung = [0] * f.n
    for j, klausel in enumerate(f.klauseln):
        v = partner_k[j]
        verboten = next(l & 1 for l in klausel if l >> 1 == v)
        belegung[v] = 1 - verboten
    return belegung
