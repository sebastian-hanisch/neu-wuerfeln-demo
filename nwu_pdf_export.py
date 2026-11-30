"""PDF-Export (fpdf2, Kernschrift): Einstellung, Kennzahlen, Verdikte und die Leiter der Schranken."""

import re

from fpdf import FPDF
from fpdf.enums import XPos, YPos

# Die Kernschriften kennen nur Latin-1; diese Zeichen werden ersetzt (Umlaute, ·, ± und × bleiben).
ERSATZ = {"„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "–": "-", "—": "-", "…": "...", "≤": "<=", "≥": ">=",
          "→": "->", "≈": "~", "√": "Wurzel ", "−": "-", "**": ""}
_HOCHZAHL = re.compile("⁻?[⁰¹²³⁴⁵⁶⁷⁸⁹]+")
_ZIFFERN = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


def latin1(text: str) -> str:
    """Hochzahlen der Zehnerpotenzen als ^-7 schreiben, übrige Zeichen ersetzen."""
    text = _HOCHZAHL.sub(lambda t: "^" + t.group().translate(_ZIFFERN), text)
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.encode("latin-1", "replace").decode("latin-1")


def _absatz(pdf: FPDF, text: str, groesse: int = 10, fett: bool = False):
    pdf.set_font("Helvetica", "B" if fett else "", groesse)
    pdf.multi_cell(0, groesse * 0.5, latin1(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)


def baue_pdf(einstellung: list[tuple[str, str]], kennzahlen: list[tuple[str, str]], abschnitte: list[tuple[str, list[str]]],
             leiter: list[tuple[str, str]]) -> bytes:
    """`einstellung` und `kennzahlen` sind Paare (Name, Wert), `abschnitte` Paare (Überschrift, Zeilen)."""
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    _absatz(pdf, "Neu würfeln, bis es passt", 16, True)
    _absatz(pdf, "Ausgabe der interaktiven Demo; alle Formeln sind ausgedacht.")
    for titel, paare in (("Einstellung", einstellung), ("Kennzahlen", kennzahlen)):
        _absatz(pdf, titel, 12, True)
        for name, wert in paare:
            _absatz(pdf, f"{name}: {wert}")
    for titel, zeilen in abschnitte:
        _absatz(pdf, titel, 12, True)
        for zeile in zeilen:
            _absatz(pdf, zeile)
    _absatz(pdf, "Schranken für die mittlere Zahl der Neuziehungen", 12, True)
    for name, wert in leiter:
        _absatz(pdf, f"{name}: {wert}")
    _absatz(pdf, "Die Zusagen gelten für den Mittelwert über die Würfe bei fester Formel, nicht je Lauf.")
    return bytes(pdf.output())
