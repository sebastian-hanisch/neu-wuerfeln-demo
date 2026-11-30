"""Eingefrorene Messreihen aus data/ (erzeugt von tools/nwu_make_data.py; Quelle und Stand stehen in jeder Datei)."""

import json
from functools import lru_cache
from pathlib import Path

DATEN = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=None)
def lade(name: str) -> dict:
    return json.loads((DATEN / f"nwu_{name}.json").read_text(encoding="utf-8"))


def faktoren() -> list[dict]:
    return lade("faktoren")["zeilen"]


def faktorzeile(k: int, n: int) -> dict:
    return next(z for z in faktoren() if z["k"] == k and z["n"] == n)


def regeln() -> list[dict]:
    return lade("regeln")["zellen"]


def regelzelle(name: str) -> dict:
    return next(z for z in regeln() if z["name"] == name)


def familien() -> dict:
    return lade("familien")


def wand(n: int) -> dict:
    return lade(f"wand_{n}")


def wandzelle(n: int, dichte: float) -> dict | None:
    """Gemessene Zelle der Wand oder None, wenn sie nicht gemessen ist."""
    return next((z for z in wand(n)["zellen"] if abs(z["dichte"] - dichte) < 1e-9), None)


def weniger_schritte_prozent() -> tuple[float, float]:
    """Wie viel weniger Schritte der Zufallslauf im Mittel brauchte: kleinster und größter Wert über die Faktorzeilen."""
    werte = [100.0 * (1.0 - z["lauf"][0] / z["neu"]["zufall"][0]) for z in faktoren()]
    return min(werte), max(werte)


def ring_x_form_faktoren() -> tuple[float, float]:
    """x-Form-Schranke durch gemessenes Mittel am Ring (m = 100): kleinster und größter Wert über die drei Vorzeichenwahlen."""
    werte = [z["x_form"]["mittel"] / z["neu"][0] for z in familien()["ring_leiter"]]
    return min(werte), max(werte)


PAARE = ("paar_zufall_vor","paar_zufall_rueck", "paar_vor_rueck")


def _listen_gegen_zufall(block: dict) -> list[tuple[float, float]]:
    """(Mittel zufällige Wahl minus Mittel Liste, Standardfehler) für beide Listen."""
    return [tuple(block["paar_zufall_vor"]), tuple(block["paar_zufall_rueck"])]


def regel_unterschiede() -> dict:
    """Die Zahlen des Satzes zur Auswahlregel (Unterschiede in Prozent des Mittels der zufälligen Wahl und in Standardfehlern).
    „Gemischt“ meint dieselben Formeln mit zufällig umnummerierten Klauseln."""
    in_se = [abs(d) / se for z in faktoren() for d, se in (z[s] for s in PAARE) if se > 0]

    ring_prozent, ring_trennbar, ring_gemischt = [], [], []
    for name in ("ring100_halb", "ring100_gleich"):
        zelle = regelzelle(name)
        for d, se in _listen_gegen_zufall(zelle):
            ring_prozent.append(100 * -d / zelle["neu"]["zufall"][0])
            ring_trennbar.append(-d / se)
        ring_gemischt += [abs(d) / se for d, se in _listen_gegen_zufall(zelle["umnummeriert"])]

    sat = [regelzelle("sat100_2.0"), regelzelle("sat100_2.4")]
    prozent, trennbar = [], []
    for zelle in sat:
        mittel = zelle["neu"]["zufall"][0]
        for block in (zelle, zelle["umnummeriert"]):
            for d, se in _listen_gegen_zufall(block):
                prozent.append(100 * -d / mittel)
                trennbar.append(-d / se)
    dicht = regelzelle("sat100_2.4")
    teurere = {max(("vor", "rueck"), key=lambda liste: mittelwerte[liste][0])
               for mittelwerte in (dicht["neu"], dicht["umnummeriert"])}
    return {
        "faktorzeilen_max_se": max(in_se),
        "ring_prozent": max(ring_prozent),
        "ring_trennbar_se": min(ring_trennbar),
        "ring_gemischt_se": max(ring_gemischt),
        "sat100_prozent": max(prozent),
        "sat100_trennbar_se": max(trennbar),
        "sat100_teurere_liste_wechselt": len(teurere) == 2,
    }
