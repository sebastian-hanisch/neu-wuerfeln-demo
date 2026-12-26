"""Neu würfeln, bis es passt - interaktive Konzept-Demo (Lokalitätslemma und das Verfahren von Moser und Tardos)
Sebastian Hanisch - Operations Research und Machine Learning

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

from dataclasses import replace

import pandas as pd
import streamlit as st

import nwu_algorithm as A
import nwu_constants as C
import nwu_daten as D
import nwu_evaluation as ev
import nwu_formulas as F
import nwu_pdf_export as P
import nwu_visualization as V
from nwu_layout import dunkles_design, kopf_css
from nwu_presets import (
    bounds,
    budget_anpassen,
    budget_optionen,
    init_session_state_defaults,
    load_permalink_settings,
    merke,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
    wert_von,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Neu würfeln, bis es passt – Sebastian Hanisch", layout="wide")


def nur_relevant(e: ev.Einstellung) -> ev.Einstellung:
    """Felder, die für diese Familie nichts ändern, auf den Standard setzen (gleicher Eintrag im Zwischenspeicher)."""
    standard = ev.Einstellung()
    if e.familie != "ring":
        e = replace(e, ring_m=standard.ring_m, vorzeichen=standard.vorzeichen)
    if e.familie != "sat":
        e = replace(e, sat_n=standard.sat_n, sat_mn=standard.sat_mn, budget=standard.budget)
    return e


@st.cache_data(show_spinner=False, max_entries=24)
def _lauf(e: ev.Einstellung):
    lauf = ev.hauptlauf(e)
    fehler = [ev.pruefe_ergebnis(lauf.formel, x) for x in (lauf.neu, lauf.zufallslauf)]
    return lauf, [f for f in fehler if f]


@st.cache_data(show_spinner=False, max_entries=24)
def _ohne_zufall(e: ev.Einstellung):
    return ev.ohne_zufall(ev.formel(e))


@st.cache_data(show_spinner=False, max_entries=48)
def _versuch(familie: str, f):
    return ev.versuch(familie, f)


@st.cache_data(show_spinner=False, max_entries=48)
def _leiter(familie: str, f):
    return ev.leiter(familie, f)


@st.cache_data(show_spinner=False, max_entries=48)
def _messung(f, regel: str, seed: int):
    return ev.messe(f, regel, seed)


def zeige_verdikte(zeilen):
    for art, text in zeilen:
        getattr(st, art)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in nwu_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎲 Neu würfeln, bis es passt")
st.markdown(
    """
Gesucht ist eine Belegung, die lauter **Klauseln** erfüllt (jede verlangt: „wenigstens eine dieser Forderungen gilt“). Man würfelt alle Werte und würfelt dann **nur die verletzten Klauseln neu**, bis alle erfüllt sind (**Neuziehen**, englisch Resampling; Verfahren von Moser und Tardos). Unter der Bedingung des **Lokalitätslemmas** (englisch Lovász Local Lemma) gibt es eine Lösung; Moser und Tardos sagen darunter auch zu, wie viele Neuziehungen ihr Verfahren im Mittel höchstens braucht. Die Seite zeigt, wie viel diese Zusage verspricht, ob es sie je nach Form der Bedingung überhaupt gibt und wo sie endet. Alle Formeln sind ausgedacht.

**Wie kommt man an das heran, was der Zufall zusagt, und wie weit reicht die Zusage? Und was legt die Zusage nicht fest?**

Auf der Seite „Ein Weg je Auftrag“ dieser Reihe zählen die Zusagen über alle Gassen zusammen. Hier betrifft die Voraussetzung nur jedes Ereignis und seine Nachbarn; gezeigt wird das an anderen Aufgaben, nicht an den Gassen.

Weiter unten: die Abschnitte **⚖️ Ginge es auch ohne Zufall?**, **📏 Wie viel verspricht die Zusage?**, **🧱 Jenseits der Bedingung**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/neu-wuerfeln-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Viele Ja-Nein-Entscheidungen sollen so fallen, dass alle Bedingungen zugleich gelten. Jede Bedingung sagt: Wenigstens eine dieser Forderungen ist erfüllt. Man würfelt zuerst alles und danach nur die Entscheidungen einer **verletzten** Bedingung neu, bis keine mehr verletzt ist. Hängt jede Bedingung nur mit wenigen anderen zusammen, gemessen daran, wie selten sie scheitert, dann gibt es eine Lösung, und die Zahl der Neuwürfe ist **im Mittel** begrenzt.

Die Zusage gilt für den Durchschnitt, nicht für jeden einzelnen Lauf, und ohne diese Voraussetzung sagt der Satz nichts. Die Formeln hier sind ausgedacht. Auf den gemessenen Beispielen mit dieser Voraussetzung kommen auch einfachere Verfahren ans Ziel.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/neu-wuerfeln-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert Neu würfeln", expanded=True):
    st.markdown(
        """
1. **Würfeln:** Jede Variable bekommt „wahr“ oder „falsch“, unabhängig und **fair** (fair heißt auf dieser Seite: beide Werte mit Wahrscheinlichkeit ½).
2. **Schlechtes Ereignis:** Eine Klausel mit k Variablen ist **verletzt**, wenn keine ihrer k Forderungen gilt. Vor dem Würfeln passiert das mit Wahrscheinlichkeit p = 1/2^k.
3. **Neuziehen:** Solange eine Klausel verletzt ist, wählt man eine verletzte und würfelt ihre k Variablen neu. Das repariert sie meist, kann aber **Nachbarn zerbrechen**, die eine dieser Variablen benutzen.
4. **Zusage:** Hat jedes schlechte Ereignis wenige Nachbarn im Verhältnis zu 1/p, ist die Zahl der Neuziehungen **im Mittel** begrenzt, bei jeder Wahlregel. Als Nachbarn zählt man entweder alle mit gemeinsamer Variable oder nur die, **die sich wirklich in die Quere kommen können**: Die eine Klausel verlangt eine Variable wahr, die andere verlangt sie falsch (Fachwort: **Konfliktgraph**, englisch lopsidependency graph).

Zum Vergleich: **alles neu würfeln** (Verwerfen, englisch rejection sampling) würfelt immer alle n Werte neu, bis ein Versuch passt.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider; zum Teilen einfach kopieren.")

load_permalink_settings()
init_session_state_defaults()
budget_anpassen()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Formel**")
    familie = st.selectbox("Familie", list(C.FAMILIEN), format_func=C.FAMILIEN.get, key="familie_select",
                           help="Ring: Klauseln im Kreis. k = 3 und k = 5: jede Variable kommt gleich oft vor. Zufalls-3-SAT: Klauseln ganz zufällig.")
    if familie == "ring":
        seed_widget("ring_m_slider")
        ring_m = st.slider("Klauseln m im Ring", *bounds("ring_m_slider"), key="ring_m_slider",
                           help="Jede Klausel teilt eine Variable mit jeder ihrer zwei Nachbarinnen; die dritte ist nur ihre eigene.")
        merke("ring_m_slider", ring_m)
        seed_widget("vorzeichen_radio")
        vorzeichen = st.radio("Vorzeichen an den gemeinsamen Variablen", list(C.VORZEICHEN_NAMEN), format_func=C.VORZEICHEN_NAMEN.get,
                              key="vorzeichen_radio",
                              help="Entgegengesetzt: Nachbarinnen können nie beide verletzt sein. Gleich: Sie kommen sich nie in die Quere.")
        merke("vorzeichen_radio", vorzeichen)
    else:
        ring_m, vorzeichen = wert_von("ring_m_slider"), wert_von("vorzeichen_radio")
        if familie in C.FESTE_GROESSE:
            n_fest, k_fest, vk = C.FESTE_GROESSE[familie]
            st.caption(f"Feste Größe: n = {n_fest} Variablen, m = {n_fest * vk // k_fest} Klauseln.")
    st.markdown("**Verfahren**")
    regel = st.radio("Auswahlregel: welche verletzte Klausel?", list(C.REGEL_NAMEN), format_func=C.REGEL_NAMEN.get, key="regel_radio",
                     help="Die Zusage gilt für jede Regel. „Liste vorwärts“ nimmt die verletzte Klausel mit der kleinsten Nummer.")
    seed = st.number_input("Zufalls-Seed (Formel und Läufe)", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)
    st.header("🧱 Zufalls-3-SAT")
    st.caption("Wirkt im Abschnitt „Jenseits der Bedingung“, bei der Familie Zufalls-3-SAT auch oben.")
    sat_n = st.select_slider("Variablen n (3-SAT)", list(C.SAT_N), key="sat_n_select")
    budget_anpassen()
    sat_mn = st.select_slider("Klauseln je Variable m/n", list(C.SAT_DICHTEN), key="sat_mn_select",
                              format_func=lambda x: ev.zahl(x, 1))
    budget = st.select_slider("Budget (Schritte, Vielfaches von m)", list(budget_optionen(sat_n)), key="budget_select",
                              help="1000·m gibt es nur bei n unter 1600.")

sync_query_params({"familie_select": familie, "ring_m_slider": int(ring_m), "vorzeichen_radio": vorzeichen, "regel_radio": regel,
                   "seed_input": int(seed), "sat_n_select": int(sat_n), "sat_mn_select": float(sat_mn), "budget_select": int(budget)})

einstellung = ev.Einstellung(familie, int(ring_m), vorzeichen, regel, int(seed), int(sat_n), float(sat_mn), int(budget))
kern = nur_relevant(einstellung)

with st.spinner("Rechne die Läufe ..."):
    lauf, laeufe_fehler = _lauf(kern)
    ohne = _ohne_zufall(kern)
f = lauf.formel
versuch = _versuch(familie, f)
leiter = _leiter(familie, f)
messung = None
if familie != "sat":
    with st.spinner(f"Messe {ev.ganz(C.LEITER_LAEUFE)} Läufe je Verfahren ..."):
        messung = _messung(f, regel, einstellung.seed)
for fehler in laeufe_fehler:
    st.error(f"Programmfehler: {fehler}")
if ohne.zuordnung and ohne.zuordnung_rest:
    st.error("Programmfehler: Die Zuordnung erfüllt die Formel nicht.")
if messung is not None:
    start_fehler = ev.startpruefung(f.m, f.k, messung)
    if start_fehler or messung.ungeloest:
        st.error(f"Programmfehler: {start_fehler or 'Läufe ohne Lösung innerhalb der Bedingung'}")

# --- Hauptbild ----------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Das Blatt und die kaputten Stellen")
neu = lauf.neu
m1, m2, m3, m4 = st.columns(4)
m1.metric("Neuziehungen in diesem Lauf", ev.ganz(neu.schritte))
m2.metric("gezogene Werte", ev.ganz(neu.gezogen), help=f"{f.n} Werte beim Start und {f.k} je Neuziehung.")
m3.metric("anfangs verletzt", f"{ev.ganz(neu.anfangs_verletzt)} von {ev.ganz(f.m)}")
union = f.m * 2.0**-f.k
m4.metric("Union Bound m · p", ev.zahl(union),
          help="Union Bound: Man zählt die Wahrscheinlichkeiten aller schlechten Ereignisse zusammen. Unter 1 gibt es sicher eine Lösung.")

st.markdown("**Zum Vergleich: alles neu würfeln (ein Versuch zieht alle n Werte)**")
if versuch.art == "keine":
    st.caption("Für eine einzelne Zufalls-3-SAT-Formel zeigt die Seite hier keine Wahrscheinlichkeit (Begründung in der Kernfrage unten).")
else:
    a1, a2, a3 = st.columns(3)
    zusatz = "exakt" if versuch.art == "exakt" else "genähert"
    a1.metric(f"ein Versuch erfüllt alles ({zusatz})", ev.gross(versuch.p))
    a2.metric(f"Versuche im Mittel ({zusatz})", ev.gross(1 / versuch.p))
    a3.metric(f"gezogene Werte im Mittel ({zusatz})", ev.gross(f.n / versuch.p))
    if familie == "ring":
        st.caption("Exakt für jede Vorzeichenwahl, über eine 2×2-Übertragungsmatrix.")
    elif familie == "k3":
        st.caption("Exakt gezählt (Einschluss und Ausschluss über die 20 Klauseln).")
    else:
        v5 = D.familien()["k5_naeherung"]
        st.caption(f"Näherung (1 − p)^m, richtig nur bei unabhängigen Ereignissen. Auf {v5['formeln']} gemessenen Formeln (je rund "
                   f"{ev.ganz(round(v5['versuche_je_formel'], -4))} Versuche) lag der gemessene Anteil beim "
                   f"{ev.zahl(v5['verhaeltnis']['min'])}- bis {ev.zahl(v5['verhaeltnis']['max'])}-Fachen davon.")

spur_laenge = len(neu.spur)
if spur_laenge:
    schluessel = f"schritt_{hash((kern, spur_laenge))}"
    t = st.slider(f"Schritt (0 = Start, höchstens {ev.ganz(spur_laenge)})", 0, spur_laenge, min(1, spur_laenge), key=schluessel)
else:
    t = 0
    st.info("Dieser Lauf war schon nach dem ersten Würfeln fertig: keine einzige Neuziehung.")
verletzt = A.zustand_nach(neu, t)
schritt = neu.spur[t - 1] if t else None
gewaehlt = schritt.klausel if schritt else None
zerbrochen = set(schritt.zerbrochen) if schritt else set()
if familie == "ring":
    bild = V.build_ring(f.m, verletzt, gewaehlt, zerbrochen, F.ring_konfliktstellen(f.m, vorzeichen, einstellung.seed))
else:
    bild = V.build_kacheln(f.m, verletzt, gewaehlt, zerbrochen)
st.plotly_chart(bild, width="stretch", key="blatt_chart")
if schritt:
    text = (f"Schritt {ev.ganz(t)}: Klausel {schritt.klausel + 1} wurde neu gewürfelt ({f.k} Werte gezogen, {len(schritt.gekippt)} geändert). "
            + (f"Dabei neu zerbrochen: {', '.join(str(j + 1) for j in schritt.zerbrochen)}." if schritt.zerbrochen
               else "Dabei ging keine andere Klausel neu kaputt."))
else:
    text = "Start: alle Werte frisch gewürfelt."
text += f" Jetzt verletzt: {ev.ganz(len(verletzt))}."
if neu.schritte > spur_laenge:
    text += f" Der Regler zeigt die ersten {ev.ganz(C.SPUR_GRENZE)} Schritte; die Zähler oben nennen den ganzen Lauf."
st.caption(text)
if familie == "ring":
    st.caption("Durchgezogene Verbindung: die beiden Nachbarinnen können nie zugleich verletzt sein und kommen sich in die Quere "
               "(Konfliktgraph). Gepunktet: Sie teilen nur eine Variable mit gleichem Vorzeichen.")
else:
    st.caption("Eine Kachel je Klausel, zeilenweise nach Nummern; rot: verletzt, Raute: gerade zerbrochen, Rahmen: eben neu gewürfelt.")
st.caption(ev.satz_auswahlregel())

# --- Kernfrage (E1) -------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Alles neu würfeln oder nur die kaputten Stellen?")
if familie == "sat":
    e_neuziehungen, e_art = None, "keine"
elif leiter.extremal and leiter.sprossen["shearer"].status == "da":
    e_neuziehungen, e_art = leiter.sprossen["shearer"].wert, "exakt"
else:
    e_neuziehungen, e_art = messung.mittel, "gemessen"
e1 = ev.E1(familie, f.n, f.m, f.k, versuch.art, versuch.p, e_neuziehungen, e_art, neu.schritte, neu.geloest, neu.rest, lauf.budget,
           ev.zusage_satz(leiter))
e1_zeilen = ev.verdikt_e1(e1)
zeige_verdikte(e1_zeilen)
pdf_platz = st.container()

# --- Ohne Zufall (E2) ----------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("⚖️ Ginge es auch ohne Zufall?")
st.caption("Anders als bei den Gassen auf der Seite „Ein Weg je Auftrag“ ist die Zahl der verletzten Klauseln hier selbst das, was klein "
           "werden soll. Alle Verfahren rechnen auf derselben Formel; die beiden Zufallsverfahren starten mit derselben Belegung.")
floor = f.m >> f.k
tafel = pd.DataFrame(
    [
        ["Feste Zuordnung (ohne Zufall)", "0" if ohne.zuordnung else "keine Zuordnung",
         "ein Matching Klausel gegen Variable", "Lösung, sobald es eine Zuordnung gibt"],
        ["Ein Durchgang bedingter Erwartungswerte", ev.ganz(ohne.durchgang_rest), f"{ev.ganz(f.n)} Festlegungen",
         f"höchstens {ev.ganz(floor)} verletzt (Schätzer am Start {ev.zahl(f.m * 2.0 ** -f.k)})"],
        ["Zufallslauf (eine Variable kippen)", ev.ganz(lauf.zufallslauf.rest), f"{ev.ganz(lauf.zufallslauf.schritte)} Schritte",
         "keine aus dem Lemma"],
        ["Neuwürfeln (Moser und Tardos)", ev.ganz(neu.rest), f"{ev.ganz(neu.schritte)} Neuziehungen",
         "Mittel der Neuziehungen, nur unter der Bedingung"],
    ],
    columns=["Verfahren", "am Ende verletzt", "Aufwand in diesem Lauf", "Was ist zugesagt?"],
)
st.dataframe(tafel, width="stretch", hide_index=True)
st.caption("Bedingte Erwartung: Die Variablen werden nach Nummern auf den Wert festgelegt, bei dem im Mittel weniger Klauseln verletzt "
           "blieben; bei Gleichstand „wahr“. Aus dem Schätzer folgt für den einen Durchgang: höchstens ⌊m·p⌋ verletzte Klauseln, eine "
           "Lösung also, wenn m·p unter 1 liegt. Die Faustform mit e allein sagt sie ihm nicht zu: "
           f"Auf einer eigens gebauten Formel mit {D.familien()['gegenbeispiel']['m']} Klauseln, die diese Faustform erfüllt, "
           "lässt er in einer dazu gewählten Reihenfolge eine Klausel verletzt (nach Nummern löst er auch diese).")
e2_zeilen = ev.verdikt_e2(ev.e2_daten(kern, lauf, ohne, messung), D.weniger_schritte_prozent())
zeige_verdikte(e2_zeilen)

# --- Wie viel verspricht die Zusage? (E3) -------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("📏 Wie viel verspricht die Zusage?")
st.markdown("Jede Sprosse ist eine **Schranke für die mittlere Zahl der Neuziehungen**; fehlende Sprossen stehen als „keine Zusage“ da. "
            f"Wo die Seite dazu misst, sind es fest {ev.ganz(C.LEITER_LAEUFE)} Läufe mit der gewählten Auswahlregel.")
st.markdown(
    """
| Name | Was ist das? (p: Wahrscheinlichkeit, eine Klausel zu verletzen; d: größte Zahl von Nachbarn) |
|---|---|
| Faustform e · p · (d+1) ≤ 1 | schnelle Probe mit e ≈ 2,72; sie sagt ja oder nein und ist keine eigene Sprosse |
| x-Form | Satz 1.2 rechnet mit einer Hilfszahl x zwischen 0 und 1 je Klausel; hier ist x = 1/(d+1) für alle gleich, ohne e abzuschätzen |
| kleinstes x | jede Klausel bekommt ihr eigenes, kleinstmögliches x; Nachbarn sind Klauseln mit gemeinsamer Variable |
| Konfliktgraph | kleinstes x, aber Nachbarn sind nur Klauseln, die sich in die Quere kommen (Satz 6.1) |
| Shearer-Schranke | ohne Hilfszahlen, nach Shearers Bedingung aus dem ganzen Netz gemeinsamer Variablen; die Seite rechnet sie nur für Ring, Block und k = 3 |
"""
)
block_an = st.toggle("Statt der Formel der Seitenleiste den Block zeigen (alle Klauseln auf denselben 3 Variablen)", key="block_toggle")
if block_an:
    if "block_g" not in st.session_state:
        st.session_state["block_g"] = st.session_state.get("_kept_block_g", C.BLOCK_G_DEFAULT)
    g = st.slider("Zahl der Klauseln g im Block", C.BLOCK_G_MIN, C.BLOCK_G_MAX, key="block_g",
                  help="Verschiedene verbotene Muster auf denselben Variablen; bei g = 8 bleibt keine Lösung.")
    st.session_state["_kept_block_g"] = g
    l_formel = F.block(g, C.BLOCK_K)
    l_leiter = _leiter("block", l_formel)
    l_messung = None if l_leiter.unmoeglich else _messung(l_formel, regel, einstellung.seed)
else:
    l_formel, l_leiter, l_messung = f, leiter, messung
st.caption(f"p = 1/2^{l_leiter.k}, größte Zahl von Nachbarn d = {l_leiter.d} (gemeinsame Variable). Faustform e · p · (d+1) = "
           f"{ev.zahl(ev.e_wert(l_leiter.k, l_leiter.d), 3)}: " + ("erfüllt." if l_leiter.e_gilt else "nicht erfüllt."))
e3 = ev.E3(l_leiter, None if l_messung is None else l_messung.mittel, None if l_messung is None else l_messung.se)
zeilen_leiter = V.leiter_zeilen(l_leiter, e3.mittel, e3.se)
st.plotly_chart(V.build_leiter(zeilen_leiter), width="stretch", key="leiter_chart")
if l_messung is not None:
    st.caption("Der Balken ±2 Standardfehler gilt punktweise (rund 95 %). Die Zusagen gelten für den Mittelwert über die Würfe bei "
               "fester Formel, nicht je Lauf.")
elif not block_an:
    st.caption("Für Zufalls-3-SAT misst die Seite hier kein Mittel, weil 2 000 Läufe auf den größeren Formeln zu lange dauern würden. "
               "Was einzelne Läufe leisten, zeigt „Jenseits der Bedingung“.")
e3_zeilen = ev.verdikt_e3(e3)
zeige_verdikte(e3_zeilen)
if l_messung is not None:
    marken = {}
    z = ev.zusage_satz(l_leiter)
    if z is not None:
        marken["Zusage (Satz 1.2/6.1)"] = z
    marken["Mittel"] = l_messung.mittel
    st.plotly_chart(V.build_verteilung(l_messung.schritte, marken), width="stretch", key="verteilung_chart")
    if z is not None:
        anteil = float((l_messung.schritte > z).mean()) * 100
        st.caption(f"Einzelläufe über der kleinsten Zusage aus Satz 1.2 oder 6.1: {ev.zahl(anteil, 1)} % der {ev.ganz(C.LEITER_LAEUFE)} "
                   f"Läufe, größter Lauf {ev.ganz(int(l_messung.schritte.max()))}.")

st.markdown("**Eingefrorene Messung: Wie viel verspricht die Zusage auf größeren Formeln?** "
            "(je 20 Formeln, je 40 000 Läufe, zufällige Wahl)")
faktor_tabelle = pd.DataFrame(
    [[f"k = {z['k']}, {z['vorkommen']} Vorkommen (m = {ev.ganz(z['m'])})", f"{ev.zahl(z['neu']['zufall'][0], 3)} ± {ev.zahl(z['neu_se'], 3)}",
      ev.zahl(z["faktor_x_form"]), ev.zahl(z["faktor_x_je"]), ev.zahl(z["faktor_konflikt"], 3)]
     for z in D.faktoren() if z["n"] != 200],
    columns=["Formeln", "gemessene Neuziehungen", "x-Form / gemessen", "kleinstes x / gemessen", "Konfliktgraph / gemessen"],
)
st.dataframe(faktor_tabelle, width="stretch", hide_index=True)
ring_lo, ring_hi = D.ring_x_form_faktoren()
st.caption("Die Faktoren gelten nur für diese Formeln. Moser und Tardos sagen selbst (§7), dass die Schranke von Satz 1.2 bei "
           "abhängigen Ereignissen nicht erreicht wird. Anderswo kann der Abstand ein anderer sein: Am Ring (m = 100) liegt die x-Form "
           f"beim {ev.zahl(ring_lo, 1)}- bis {ev.zahl(ring_hi, 1)}-Fachen des gemessenen Mittels.")
st.markdown("**Unter der Bedingung ohne Zufall finden?** (je 20 Formeln; Zufallsläufe je 40 000)")
lo, hi = D.weniger_schritte_prozent()
ohne_tabelle = pd.DataFrame(
    [[f"k = {z['k']}, {z['vorkommen']} Vorkommen (m = {ev.ganz(z['m'])})",
      f"{z['ohne_zufall']['zuordnung_moeglich']} von 20" if z["m"] <= z["n"] else "unmöglich (m > n)",
      f"{z['ohne_zufall']['durchgang_nummern_wahr']} von 20 und {z['ohne_zufall']['durchgang_folgen_wahr']} von 100",
      f"höchstens {z['ohne_zufall']['zugesagt_hoechstens']} verletzt",
      f"{ev.zahl(z['lauf'][0])} / {ev.zahl(z['neu']['zufall'][0])}"]
     for z in D.faktoren() if z["n"] != 200],
    columns=["Formeln", "Zuordnung löst", "ein Durchgang löst (Nummern; 5 Zufallsfolgen je Formel)", "ihm zugesagt",
             "Schritte Zufallslauf / Neuwürfeln"],
)
st.dataframe(ohne_tabelle, width="stretch", hide_index=True)
st.caption(f"In diesen vier Zeilen brauchte der Zufallslauf im Mittel {ev.zahl(lo, 1)} bis {ev.zahl(hi, 1)} % weniger Schritte (in der "
           "Zeichengröße n = 200 ebenso). Die Gleichstandsregel „falsch“ statt „wahr“ änderte an den Zahlen „gelöst“ nichts. "
           "Eine Lösung sagt der Schätzer dem einen Durchgang auf diesen Formeln nicht zu (m·p liegt über 1).")

# --- Jenseits der Bedingung (E4) ---------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🧱 Jenseits der Bedingung")
wand_daten = {n: D.wand(n) for n in C.SAT_N}
grenze100 = wand_daten[100]["grenzen"]["konflikt"]["max"]
st.markdown(f"**In diesem Raster (m/n ab 2,0) gibt es in keiner Zelle eine Zusage aus Satz 1.2 oder 6.1** (je 20 Formeln gerechnet; "
            f"Shearer nicht gerechnet). Auf denselben Formeln lag die Grenze je Formel bei n = 100 höchstens bei m/n = "
            f"{ev.zahl(grenze100)} (Konfliktgraph).")
st.plotly_chart(V.build_wand(wand_daten, int(budget), int(sat_n), float(sat_mn)), width="stretch", key="wand_chart")
st.caption(f"Zufalls-3-SAT, je 20 Formeln, ein Lauf je Formel, Wahl zufällig; gelöst heißt: innerhalb von {ev.ganz(budget)} · m "
           "Schritten. Dick: das gewählte n. Ob die ungelösten Formeln erfüllbar sind, ist nicht geprüft. In diesem Raster lag die "
           "Wand bei größerem n weiter links und bei größerem Budget weiter rechts. Wohin sie für noch größere n läuft, ist hier nicht "
           "gemessen.")
zelle = D.wandzelle(int(sat_n), float(sat_mn))
e4_zeile = ev.verdikt_e4(ev.zelle_bei(zelle, int(budget)))
zeige_verdikte([e4_zeile])
andere = D.wand(400)["andere_formeln"]
if zelle is not None:
    st.caption(f"Zum Vergleich in dieser Zelle: Ein Durchgang bedingter Erwartungswerte (nach Nummern) löste {zelle['durchgang']['wahr']} von 20, "
               f"bis zu 100 Durchgänge (die weiteren in Zufallsreihenfolge) {zelle['bis_100_durchgaenge']['wahr']} von 20 (Gleichstand „wahr“; mit "
               f"„falsch“ {zelle['durchgang']['falsch']} und {zelle['bis_100_durchgaenge']['falsch']}). Die Zellzahlen gelten für diese "
               f"20 Formeln: Auf {andere['formeln']} anderen (n = 400, m/n = 2,7, 100 · m) löste Neuwürfeln {andere['neu']}, der "
               f"Zufallslauf {andere['lauf']}.")

wand_schluessel = (int(sat_n), float(sat_mn), int(budget), int(seed), regel)
if st.button("▷ Diese Formel jetzt rechnen", key="wand_rechnen",
             help="Rechnet Neuwürfeln und Zufallslauf auf der Formel mit den Werten der Seitenleiste und dem Zufalls-Seed."):
    st.session_state["wand_live"] = wand_schluessel
if st.session_state.get("wand_live") == wand_schluessel:
    sat_e = nur_relevant(replace(einstellung, familie="sat"))
    with st.spinner("Rechne diese Formel (an der Grenze mit 1000 · m über eine Million Schritte je Verfahren) ..."):
        sat_lauf, sat_fehler = _lauf(sat_e)
    for fehler in sat_fehler:
        st.error(f"Programmfehler: {fehler}")
    st.plotly_chart(V.build_verlauf(sat_lauf.kurve_neu, sat_lauf.kurve_lauf), width="stretch", key="verlauf_chart")
    teile = []
    for name, e_ in (("Neuwürfeln", sat_lauf.neu), ("Zufallslauf", sat_lauf.zufallslauf)):
        teile.append(f"{name}: " + (f"gelöst nach {ev.ganz(e_.schritte)} Schritten" if e_.geloest else
                                    f"nach {ev.ganz(e_.schritte)} Schritten noch {ev.ganz(e_.rest)} Klauseln verletzt"))
    st.caption(f"Diese eine Formel (n = {ev.ganz(sat_n)}, m = {ev.ganz(sat_lauf.formel.m)}, Zufalls-Seed {seed}). " + "; ".join(teile)
               + ". Ein Abbruch heißt nicht „unlösbar“.")

# --- Grenzen --------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
- Die Zusage gilt für den **Mittelwert** über die Würfe bei fester Formel, **nicht je Lauf**.
- Außerhalb der jeweils benutzten Bedingung sagt der Satz **nichts**. Ein Abbruch heißt **nicht „unlösbar“**.
- Vorausgesetzt sind unabhängig gewürfelte Variablen und k verschiedene Variablen je Klausel.
- Die Faktoren zwischen Schranke und Messung gelten **nur für diese Formeln**.
- Eine Lösung sagt der Schätzer dem **einen Durchgang** bedingter Erwartungswerte erst zu, wenn m·p unter 1 liegt. Trotzdem löste er in der Messung jede der 80 Formeln mit k = 5, 7 und 9, bei denen m·p darüber liegt.
- Der noch einfachere **Zufallslauf** brauchte in den Messreihen innerhalb der Bedingung im Mittel weniger Schritte (allgemein ist das nicht so: Auf dem Block der Seite mit zwei Klauseln braucht er im Erwartungswert 3/8 Schritte, das Neuwürfeln 1/3) und löste jenseits der Bedingung in keiner gemessenen Kombination weniger Formeln als das Neuwürfeln. Was das Lemma hier liefert, ist eine **Zusage ohne Blick auf die Gesamtstruktur**, keine sonst unerreichbare Lösung.
- Der Zufallslauf ist hier nur die Kontrolle. Eine andere lokale Suche für SAT (probSAT) zeigt die Demo „Lokale Suche gegen CDCL“ des Portfolios.

Ob eine Lösung gefunden wird, war hier die Frage. Welche, sagt die Zusage nicht; die Seite „Welche Lösung bekommt man?“ zeigt das an einem kleinen Netz, auf dem man alle Lösungen zählen kann (dort ist die Bedingung des Lemmas nicht erfüllt).
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/neu-wuerfeln-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind unabhängig und fair gewürfelte Variablen und Klauseln mit je $k$ verschiedenen Variablen. Gesucht ist eine Belegung, die jede Klausel erfüllt.

| Symbol | Bedeutung |
|---|---|
| $n, m, k$ | Zahl der Variablen, der Klauseln, der Variablen je Klausel |
| $p$ | Wahrscheinlichkeit, dass eine Klausel beim Würfeln verletzt ist, hier $p = 2^{-k}$ |
| $\Gamma(A)$ | Nachbarn der Klausel $A$: andere Klauseln mit gemeinsamer Variable |
| $d$ | größte Zahl von Nachbarn |
| $x_A$ | Hilfszahl zwischen 0 und 1 je Klausel, aus der die Schranke entsteht |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/neu-wuerfeln-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Variablen, die unabhängig und fair gewürfelt werden, und Klauseln mit je $k$ verschiedenen Variablen. Gesucht ist eine Belegung, die jede Klausel erfüllt.

| Symbol | Bedeutung |
|---|---|
| $n, m, k$ | Variablen, Klauseln, Variablen je Klausel |
| $A$ | schlechtes Ereignis „Klausel verletzt“, $P(A) = p = 2^{-k}$ |
| $\Gamma(A)$ | Nachbarn von $A$: andere Klauseln mit gemeinsamer Variable (Konfliktgraph: nur mit einem entgegengesetzten Literal) |
| $d$ | größte Zahl von Nachbarn |
| $x_A$ | Hilfszahl in $(0,1)$ je Ereignis |

**Verfahren (Moser und Tardos, Algorithmus 1.1).** Alle Variablen würfeln. Solange ein $A$ eintritt: eines wählen (die Wahlregel ist beliebig) und seine $k$ Variablen neu würfeln.

**Satz 1.2.** Gibt es Zahlen $x_A \in (0,1)$ mit

$$p \le x_A \prod_{B \in \Gamma(A)} (1 - x_B) \quad \text{für alle } A,$$

so wird $A$ im Erwartungswert höchstens $x_A / (1 - x_A)$-mal neu gezogen, insgesamt also höchstens

$$\sum_A \frac{x_A}{1 - x_A}.$$

**Satz 6.1** sagt dasselbe mit dem Konfliktgraphen anstelle von $\Gamma$.

**Symmetrische Fassungen** (alle Ereignisse mit höchstens $d$ Nachbarn). Faustform (aus Satz 1.2 mit $x = 1/(d+1)$):

$$e \, p \, (d+1) \le 1.$$

Ohne $e$ abzuschätzen (x-Form), mit demselben $x$:

$$p \le \frac{d^d}{(d+1)^{d+1}}, \qquad \text{Schranke } \frac{m}{d} \text{ für } d \ge 1.$$

**Kleinste Hilfszahlen.** Die Iteration $x_A \leftarrow p / \prod_{B \in \Gamma(A)} (1 - x_B)$ ab 0 steigt monoton und bleibt unter jedem zulässigen Vektor; erreicht ein $x_A$ den Wert 1, gibt es keinen. Ohne Konvergenz bis zum Deckel meldet die Seite „nicht entschieden“.

**Shearer-Schranke (nach Kolipaka und Szegedy, zitiert bei Guo, Jerrum und Liu).** Mit dem Unabhängigkeitspolynom $Z(S) = \sum_{J \subseteq S \text{ unabhängig}} (-p)^{|J|}$ des Graphen der gemeinsamen Variablen und $q_\emptyset = Z(V)$, $q_{\{i\}} = p \, Z(V \setminus \Gamma^+(i))$ ($\Gamma^+(i)$ ist $i$ samt Nachbarn):

$$E[\text{Neuziehungen}] \le \sum_i \frac{q_{\{i\}}}{q_\emptyset},$$

sofern die Shearer-Bedingung gilt. Schließen sich je zwei benachbarte Ereignisse aus (extremal), ist diese Summe **gleich** dem Erwartungswert (dort Satz 13). Die Seite rechnet sie am Ring (Rekursion über Pfade), am Block und für k = 3 mit 20 Klauseln, sonst nicht.

**Ein Beispiel am Dreierring** mit entgegengesetzten Vorzeichen: Die x-Form mit $x = 1/3$ sagt höchstens $3/2$ Neuziehungen zu, das kleinste $x$ höchstens $3(\sqrt5 - 2) \approx 0{,}708$, die Shearer-Summe $3/5$; $3/5$ ist auch der exakte Erwartungswert.

**Bedingte Erwartungswerte.** Der Schätzer ist die erwartete Zahl verletzter Klauseln, wenn der Rest fair gewürfelt wird. Er steigt beim Festlegen nie; am Ende sind deshalb höchstens $\lfloor m p \rfloor$ Klauseln verletzt.

**Quellen.** Moser, Tardos: A constructive proof of the general Lovász Local Lemma, arXiv 0903.0544 (Algorithmus 1.1, Sätze 1.2 und 6.1, §7). Guo, Jerrum, Liu: Uniform sampling through the Lovász local lemma, arXiv 1611.01647 (Sätze 2, 4, 13, 14).
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)

# --- PDF-Export (nach der Kernfrage, erst auf Klick erzeugt) ------------------------------------------------------------------------------

with pdf_platz:
    pdf_schluessel = (kern, block_an, st.session_state.get("block_g") if block_an else None)
    if st.button("📄 PDF erstellen", key="pdf_erstellen"):
        einst = [("Familie", C.FAMILIEN[familie]), ("Auswahlregel", C.REGEL_NAMEN[regel]), ("Zufalls-Seed", str(einstellung.seed))]
        if familie == "ring":
            einst += [("Klauseln im Ring", str(f.m)), ("Vorzeichen", C.VORZEICHEN_NAMEN[vorzeichen])]
        if familie == "sat":
            einst += [("n", str(f.n)), ("m/n", ev.zahl(sat_mn, 1)), ("Budget", f"{budget} · m")]
        zahlen = [("Variablen / Klauseln", f"{f.n} / {f.m}"), ("Neuziehungen in diesem Lauf", ev.ganz(neu.schritte)),
                  ("gezogene Werte", ev.ganz(neu.gezogen)), ("Union Bound m · p", ev.zahl(union))]
        abschnitte = [("Alles neu würfeln oder nur die kaputten Stellen?", [t_ for _, t_ in e1_zeilen]),
                      ("Ginge es auch ohne Zufall?", [t_ for _, t_ in e2_zeilen]),
                      ("Wie viel verspricht die Zusage?" + (" (Block)" if block_an else ""), [t_ for _, t_ in e3_zeilen]),
                      ("Jenseits der Bedingung", [e4_zeile[1]])]
        leiter_text = [(z["name"], z["text"]) for z in zeilen_leiter]
        st.session_state["pdf_daten"] = (pdf_schluessel, P.baue_pdf(einst, zahlen, abschnitte, leiter_text))
    daten = st.session_state.get("pdf_daten")
    if daten and daten[0] == pdf_schluessel:
        st.download_button("⬇️ PDF herunterladen", daten[1], file_name="neu-wuerfeln.pdf", mime="application/pdf", key="pdf_laden")
