"""Zufallsgenerator: Vorlage unverändert kopiert, Referenzwerte, und der numpy-Baustein zieht dieselben Zahlen."""

from pathlib import Path

import numpy as np
import pytest

from nwu_rng import MASK, SplitMix64
from nwu_rngvec import bits_block, bits_einzeln, derive, u64_block

WURZEL = Path(__file__).resolve().parent.parent
VORLAGE = WURZEL.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"


def test_referenzwerte_von_splitmix64_mit_startwert_0():
    rng = SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_kopie_ist_die_unveraenderte_vorlage():
    if not VORLAGE.exists():
        pytest.skip("Vorlage liegt nur im lokalen Projektordner (in der CI nicht vorhanden)")
    assert (WURZEL / "nwu_rng.py").read_text(encoding="utf-8").splitlines() == VORLAGE.read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("seed", [0, 1, 12345, MASK, derive(5, 6)])
def test_numpy_block_gleich_skalare_vorlage(seed):
    rng = SplitMix64(seed)
    assert [int(x) for x in u64_block(seed, 50)] == [rng.next_u64() for _ in range(50)]


@pytest.mark.parametrize("n", [1, 63, 64, 65, 200])
def test_startbits_block_gleich_einzeln(n):
    seeds = [derive(1, i) for i in range(5)]
    block = bits_block(seeds, n)
    assert block.shape == (5, n) and block.dtype == np.uint8
    for zeile, s in zip(block, seeds):
        assert zeile.tolist() == bits_einzeln(s, n)


def test_bit_i_ist_bit_i_mod_64_des_wortes():
    wort = SplitMix64(7).next_u64()
    assert bits_einzeln(7, 64) == [(wort >> i) & 1 for i in range(64)]


def test_derive_unterscheidet_reihenfolge_und_teile():
    assert derive(1, 2) != derive(2, 1) and derive(1) != derive(1, 0)
    assert derive(1, 2) == derive(1, 2)
