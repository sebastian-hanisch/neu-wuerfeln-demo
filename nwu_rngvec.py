"""Ableiten von Zufallsströmen und ein numpy-Baustein, der dieselben Zahlen wie `nwu_rng.SplitMix64` blockweise zieht.

Die i-te Ausgabe von SplitMix64 hängt nur von Startwert + i * Schrittweite ab; deshalb lässt sie sich ohne Schleife
berechnen. `tests/test_rng.py` prüft die Gleichheit mit der Vorlage."""

import numpy as np

from nwu_rng import MASK, SplitMix64

_SCHRITT = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)


def derive(*teile: int) -> int:
    """Startwert eines eigenen Stroms aus Kennzahlen (Zweck, Größe, Zufalls-Seed, Laufnummer ...), Reihenfolge zählt."""
    h = 0x243F6A8885A308D3
    for t in teile:
        h = SplitMix64((h ^ (int(t) & MASK)) & MASK).next_u64()
    return h


def u64_bloecke(seeds, anzahl: int) -> np.ndarray:
    """Zeile j enthält die ersten `anzahl` Ausgaben von SplitMix64(seeds[j])."""
    zustand = np.asarray(seeds, dtype=np.uint64)[:, None] + _SCHRITT * np.arange(1, anzahl + 1, dtype=np.uint64)[None, :]
    z = (zustand ^ (zustand >> np.uint64(30))) * _M1
    z = (z ^ (z >> np.uint64(27))) * _M2
    return z ^ (z >> np.uint64(31))


def u64_block(seed: int, anzahl: int) -> np.ndarray:
    return u64_bloecke([seed & MASK], anzahl)[0]


def bits_block(seeds, n: int) -> np.ndarray:
    """Je Startwert n faire Bits (uint8): Bit i ist Bit (i mod 64) der Ausgabe Nummer i // 64."""
    worte = u64_bloecke(seeds, (n + 63) // 64)
    verschiebung = np.arange(64, dtype=np.uint64)
    bits = (worte[:, :, None] >> verschiebung[None, None, :]) & np.uint64(1)
    return bits.reshape(len(worte), -1)[:, :n].astype(np.uint8)


def bits_einzeln(seed: int, n: int) -> list[int]:
    """Dasselbe wie eine Zeile von `bits_block`, mit der skalaren Vorlage gerechnet."""
    rng = SplitMix64(seed)
    out: list[int] = []
    while len(out) < n:
        wort = rng.next_u64()
        out.extend((wort >> i) & 1 for i in range(min(64, n - len(out))))
    return out
