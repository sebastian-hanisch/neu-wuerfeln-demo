"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b).

Dreierring mit entgegengesetzten Vorzeichen, Variablen s0, s1, s2 (gemeinsam) und a0, a1, a2 (privat):
C0 = s0 oder a0 oder nicht s1, C1 = s1 oder a1 oder nicht s2, C2 = s2 oder a2 oder nicht s0."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import nwu_formulas as F  # noqa: E402


def klausel(*literale):
    """Klausel aus (Variable, verlangter Wert): das Literal ist falsch, wenn die Variable den anderen Wert hat."""
    return tuple(F.literal(v, 1 - wert) for v, wert in literale)


@pytest.fixture
def dreierring():
    return F.Formel(6, (
        klausel((0, 1), (3, 1), (1, 0)),
        klausel((1, 1), (4, 1), (2, 0)),
        klausel((2, 1), (5, 1), (0, 0)),
    ))


@pytest.fixture
def dreierring_gleich():
    return F.Formel(6, (
        klausel((0, 1), (3, 1), (1, 1)),
        klausel((1, 1), (4, 1), (2, 1)),
        klausel((2, 1), (5, 1), (0, 1)),
    ))


@pytest.fixture
def eine_klausel():
    return F.Formel(3, (klausel((0, 1), (1, 1), (2, 1)),))


class Wuerfel:
    """Ersatzgenerator mit vorgegebenen Würfen: `below` liefert die nächste Auswahl, `next_u64` die nächsten Neuwürfe."""

    def __init__(self, auswahl=(), worte=()):
        self.auswahl, self.worte = list(auswahl), list(worte)

    def below(self, n):
        w = self.auswahl.pop(0)
        assert 0 <= w < n
        return w

    def next_u64(self):
        return self.worte.pop(0)
