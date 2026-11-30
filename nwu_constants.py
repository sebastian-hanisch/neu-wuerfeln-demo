"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

FAMILIEN = {"ring": "Ring", "k3": "k = 3, jede Variable 2-mal", "k5": "k = 5, jede Variable 3-mal", "sat": "Zufalls-3-SAT"}
VORZEICHEN_NAMEN = {"gegen": "entgegengesetzt", "halb": "halb und halb", "gleich": "gleich"}
REGEL_NAMEN = {"zufall": "zufällige Wahl", "vor": "Liste vorwärts", "rueck": "Liste rückwärts"}

# Ring: m Klauseln, 2m Variablen. Ein Lauf braucht im Mittel höchstens etwa 21 Neuziehungen (m = 100).
RING_M_MIN, RING_M_MAX, RING_M_DEFAULT = 3, 100, 100
# Feste Größen der beiden Familien mit beschränkten Vorkommen: (n, k, Vorkommen)
FESTE_GROESSE = {"k3": (30, 3, 2), "k5": (200, 5, 3)}

# Zufalls-3-SAT: größter Fall n = 1600, m/n = 3,6, Budget 100*m = 576 000 Schritte je Verfahren;
# bei n = 400 und Budget 1000*m bis 1,44 Millionen Schritte je Verfahren (nur dort erlaubt).
SAT_N = (100, 400, 1600)
SAT_N_DEFAULT = 400
SAT_DICHTEN = (2.0, 2.4, 2.7, 3.0, 3.3, 3.6)
SAT_DICHTE_DEFAULT = 2.7
BUDGETS = (10, 100, 1000)
BUDGET_DEFAULT = 100
BUDGET_OHNE_1000_AB_N = 1600   # 1000*m gibt es nur für n unter diesem Wert

SEED_MAX, SEED_DEFAULT = 999999, 1

LEITER_LAEUFE = 2000           # Läufe je Verfahren im Abschnitt „Zusage“ (fest)
BUDGET_FEST = 100_000          # Schrittgrenze außerhalb von Zufalls-3-SAT (innerhalb der Bedingung nie erreicht)
SPUR_GRENZE = 1000             # so viele Schritte zeigt der Schritt-Regler höchstens
BLOCK_K = 3
BLOCK_G_MIN, BLOCK_G_MAX, BLOCK_G_DEFAULT = 1, 8, 2
VERLAUF_PUNKTE = 1200          # Verlaufskurven werden auf so viele Punkte ausgedünnt

FARBE_ERFUELLT = "#9fc5bd"
FARBE_VERLETZT = "#c0392b"
FARBE_ZERBROCHEN = "#e69f00"
FARBE_KONFLIKT = "#8c4a2f"
FARBE_GLEICH = "rgba(130,130,130,0.55)"
FARBE_NEU = "#2F6B65"          # Neuwürfeln
FARBE_LAUF = "#4c78a8"         # Zufallslauf
FARBE_SCHRANKE = "#b38b2d"


def _preset(familie="ring", ring_m=RING_M_DEFAULT, vorzeichen="gegen", regel="zufall", seed=SEED_DEFAULT,
            sat_n=SAT_N_DEFAULT, sat_mn=SAT_DICHTE_DEFAULT, budget=BUDGET_DEFAULT):
    return {"familie": familie, "ring_m": ring_m, "vorzeichen": vorzeichen, "regel": regel, "seed": seed,
            "sat_n": sat_n, "sat_mn": sat_mn, "budget": budget}


# Regel, vor dem Rechnen festgelegt: jedes Preset hat den Zufalls-Seed 1 (Formel und Lauf), keine Auswahl nach dem Ergebnis.
# Familien und Größen sind nach den Messungen gewählt.
PRESETS = {
    "Ring mit Konflikten": _preset(),
    "Ring ohne Konflikte": _preset(vorzeichen="gleich"),
    "Nur die schärferen Formen": _preset(familie="k3"),
    "Kleiner Ring": _preset(ring_m=3),
    "Ohne Zusage": _preset(familie="sat", sat_n=400, sat_mn=2.7, budget=100),
}
PRESET_HELP = {
    "Ring mit Konflikten": "100 Klauseln im Kreis, an jeder gemeinsamen Variablen entgegengesetzte Vorzeichen. Zusage-Frage: Die Faustform mit e schweigt, andere Formen nicht.",
    "Ring ohne Konflikte": "Derselbe Kreis, aber gleiche Vorzeichen: Nachbarn können sich nicht in die Quere kommen.",
    "Nur die schärferen Formen": "k = 3, jede Variable in genau 2 Klauseln: Welche Form der Bedingung gibt überhaupt eine Zusage?",
    "Kleiner Ring": "Nur 3 Klauseln: Hier gelingt schon ein Versuch, alles neu zu würfeln, in mehr als der Hälfte der Fälle.",
    "Ohne Zusage": "Zufalls-3-SAT mit 400 Variablen und 2,7 Klauseln je Variable: keine Zusage, Budget 100·m.",
}
