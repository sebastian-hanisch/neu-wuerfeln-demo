"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import math

import numpy as np
import plotly.graph_objects as go

import nwu_constants as C
import nwu_evaluation as ev


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.15),
                      plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


# ---- Hauptbild ---------------------------------------------------------------------------------------------------------------------

def ring_positionen(m: int) -> list[tuple[float, float]]:
    """Klausel i auf dem Kreis, Nummer 0 oben, im Uhrzeigersinn."""
    return [(math.sin(2 * math.pi * i / m), math.cos(2 * math.pi * i / m)) for i in range(m)]


def _marken(punkte, indizes, name, farbe, symbol, groesse, rand=None, hohl=False, klasse=go.Scatter):
    marker = dict(size=groesse, color="rgba(0,0,0,0)" if hohl else farbe, symbol=symbol)
    if rand:
        marker["line"] = dict(color=rand[0], width=rand[1])
    return klasse(x=[punkte[i][0] for i in indizes], y=[punkte[i][1] for i in indizes], mode="markers", name=name, marker=marker,
                  customdata=[i + 1 for i in indizes], hovertemplate=f"Klausel %{{customdata}}: {name}<extra></extra>")


def build_ring(m: int, verletzt: set, gewaehlt: int | None, zerbrochen: set, konfliktstellen: set):
    """Klauseln als Punkte im Kreis. Die Verbindung zwischen zwei Nachbarn ist durchgezogen, wenn sie sich als verletzte
    ausschließen (entgegengesetzte Vorzeichen), sonst gepunktet."""
    punkte = ring_positionen(m)
    fig = go.Figure()
    for konflikt, name, stil in ((True, "Nachbarn, die sich in die Quere kommen können", "solid"),
                                 (False, "Nachbarn mit gemeinsamer Variable ohne Konflikt", "dot")):
        xs, ys = [], []
        for i in range(m):
            j = (i + 1) % m
            if (j in konfliktstellen) == konflikt:
                xs += [punkte[i][0], punkte[j][0], None]
                ys += [punkte[i][1], punkte[j][1], None]
        if xs:
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name=name, hoverinfo="skip",
                                     line=dict(color=C.FARBE_KONFLIKT if konflikt else C.FARBE_GLEICH, width=2, dash=stil)))
    groesse = max(7, min(26, int(420 / max(m, 12))))
    erfuellt = [i for i in range(m) if i not in verletzt]
    rot = [i for i in range(m) if i in verletzt and i not in zerbrochen]
    fig.add_trace(_marken(punkte, erfuellt, "erfüllt", C.FARBE_ERFUELLT, "circle", groesse))
    fig.add_trace(_marken(punkte, rot, "verletzt", C.FARBE_VERLETZT, "circle", groesse + 2))
    fig.add_trace(_marken(punkte, sorted(zerbrochen), "gerade zerbrochen", C.FARBE_ZERBROCHEN, "diamond", groesse + 5))
    if gewaehlt is not None:
        fig.add_trace(_marken(punkte, [gewaehlt], "eben neu gewürfelt", "black", "circle", groesse + 12,
                              rand=("#222222", 3), hohl=True))
    # Rand über unsichtbare Eckpunkte, damit scaleanchor mit autorange auskommt
    fig.add_trace(go.Scatter(x=[-1.15, 1.15], y=[-1.15, 1.15], mode="markers", marker=dict(opacity=0), showlegend=False,
                             hoverinfo="skip"))
    _base(fig, 480)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    return fig


def kachel_spalten(m: int) -> int:
    return max(1, math.ceil(math.sqrt(2.2 * m)))


def build_kacheln(m: int, verletzt: set, gewaehlt: int | None, zerbrochen: set):
    """Klauseln als Kachelfeld, zeilenweise nach Nummern."""
    spalten = kachel_spalten(m)
    punkte = [(i % spalten, -(i // spalten)) for i in range(m)]
    fig = go.Figure()
    groesse = max(3, min(24, int(620 / spalten) - 1))
    erfuellt = [i for i in range(m) if i not in verletzt]
    rot = [i for i in range(m) if i in verletzt and i not in zerbrochen]
    klasse = go.Scattergl if m > 1000 else go.Scatter
    fig.add_trace(_marken(punkte, erfuellt, "erfüllt", C.FARBE_ERFUELLT, "square", groesse, klasse=klasse))
    fig.add_trace(_marken(punkte, rot, "verletzt", C.FARBE_VERLETZT, "square", groesse, klasse=klasse))
    fig.add_trace(_marken(punkte, sorted(zerbrochen), "gerade zerbrochen", C.FARBE_ZERBROCHEN, "diamond", groesse + 4, klasse=klasse))
    if gewaehlt is not None:
        fig.add_trace(_marken(punkte, [gewaehlt], "eben neu gewürfelt", "black", "square", groesse + 8,
                              rand=("#222222", 3), hohl=True, klasse=klasse))
    zeilen = math.ceil(m / spalten)
    _base(fig, max(220, min(520, 60 + zeilen * (groesse + 3))))
    fig.update_xaxes(visible=False, range=[-1, spalten])
    fig.update_yaxes(visible=False, range=[-zeilen, 1])
    return fig


# ---- Zusage ------------------------------------------------------------------------------------------------------------------------

STATUS_TEXT = {"keine": "keine Zusage", "offen": "nicht entschieden", "nicht_berechnet": "nicht berechnet",
               "entfaellt": "entfällt (keine Nachbarn)"}


def leiter_zeilen(leiter, mittel: float | None, se: float | None) -> list[dict]:
    """Eine Zeile je Sprosse (auch fehlende) und eine für das gemessene Mittel."""
    zeilen = []
    for form in ev.FORMEN:
        s = leiter.sprossen[form]
        zeilen.append({"name": ev.FORM_NAMEN[form], "wert": s.wert if s.status == "da" else None,
                       "text": ev.zahl(s.wert) if s.status == "da" else STATUS_TEXT[s.status], "fehler": None})
    if mittel is not None:
        zeilen.append({"name": "gemessenes Mittel (Balken ±2 Standardfehler)", "wert": mittel,
                       "text": f"{ev.zahl(mittel)} ± {ev.zahl(2 * se)}", "fehler": 2 * se})
    return zeilen


def build_leiter(zeilen: list[dict]):
    namen = [z["name"] for z in zeilen]
    farben = [C.FARBE_NEU if z["fehler"] is not None else C.FARBE_SCHRANKE for z in zeilen]
    fig = go.Figure(go.Bar(
        y=namen, x=[z["wert"] or 0 for z in zeilen], orientation="h", marker_color=farben,
        error_x=dict(type="data", array=[z["fehler"] or 0 for z in zeilen], visible=True, thickness=2),
        hovertemplate="%{y}: %{customdata}<extra></extra>", customdata=[z["text"] for z in zeilen]))
    groesste = max([z["wert"] or 0 for z in zeilen] + [1e-9])
    for z in zeilen:
        fig.add_annotation(x=(z["wert"] or 0) + (z["fehler"] or 0), y=z["name"], text=z["text"], showarrow=False, xanchor="left",
                           xshift=6, bgcolor="rgba(255,255,255,0.88)", font=dict(color="#222222"))
    _base(fig, 70 + 52 * len(zeilen))
    fig.update_layout(showlegend=False)
    fig.update_xaxes(title_text="Neuziehungen (Schranke für den Mittelwert bzw. Messung)", range=[0, groesste * 1.35])
    fig.update_yaxes(autorange="reversed", automargin=True)
    return fig


def build_verteilung(schritte, marken: dict[str, float]):
    """Häufigkeit der Neuziehungen je Einzellauf; senkrechte Linien für die genannten Werte."""
    werte = np.asarray(schritte)
    haeufig = np.bincount(werte)
    fig = go.Figure(go.Bar(x=list(range(len(haeufig))), y=haeufig.tolist(), marker_color=C.FARBE_NEU,
                           hovertemplate="%{x} Neuziehungen: %{y} Läufe<extra></extra>", name="Einzelläufe"))
    stil = ("solid", "dash")
    for i, (name, wert) in enumerate(marken.items()):
        fig.add_vline(x=wert, line=dict(color=C.FARBE_SCHRANKE if i == 0 else "#555555", dash=stil[i % 2], width=2),
                      annotation_text=f"{name}: {ev.zahl(wert)}", annotation_position="top right" if i == 0 else "top left",
                      annotation_bgcolor="rgba(255,255,255,0.88)", annotation_font_color="#222222")
    _base(fig, 300)
    rechts = max([len(haeufig)] + [w * 1.25 for w in marken.values()])
    fig.update_xaxes(title_text="Neuziehungen in einem Lauf", range=[-0.5, rechts])
    fig.update_yaxes(title_text="Läufe")
    fig.update_layout(showlegend=False)
    return fig


# ---- Wand ----------------------------------------------------------------------------------------------------------------------------

N_FARBEN = {100: "#6baed6", 400: "#2F6B65", 1600: "#8c4a2f"}


def wand_linien(daten_je_n: dict, budget: int) -> dict:
    """(n, art) -> Liste (m/n, gelöst) für alle gemessenen Zellen mit diesem Budget."""
    out = {}
    for n, daten in daten_je_n.items():
        for art in ("neu", "lauf"):
            punkte = []
            for z in daten["zellen"]:
                w = ev.zelle_bei(z, budget)
                if w is not None:
                    punkte.append((z["dichte"], w[0] if art == "neu" else w[1]))
            if punkte:
                out[(n, art)] = punkte
    return out


def build_wand(daten_je_n: dict, budget: int, n_wahl: int, dichte_wahl: float):
    fig = go.Figure()
    for (n, art), punkte in wand_linien(daten_je_n, budget).items():
        name = f"n = {n}, " + ("Neuwürfeln" if art == "neu" else "Zufallslauf")
        fig.add_trace(go.Scatter(x=[p[0] for p in punkte], y=[p[1] for p in punkte], mode="lines+markers", name=name,
                                 line=dict(color=N_FARBEN[n], width=4 if n == n_wahl else 2, dash="solid" if art == "neu" else "dash"),
                                 marker=dict(size=9 if n == n_wahl else 6),
                                 hovertemplate=f"{name}: %{{y}} von 20 bei m/n = %{{x}}<extra></extra>"))
    fig.add_vline(x=dichte_wahl, line=dict(color="#555555", width=1, dash="dot"))
    _base(fig, 380)
    fig.update_xaxes(title_text="Klauseln je Variable m/n", range=[1.9, 3.7], tickvals=list(C.SAT_DICHTEN))
    fig.update_yaxes(title_text=f"gelöst von 20 (Budget {budget} · m Schritte)", range=[-0.8, 20.8])
    return fig


def build_verlauf(kurve_neu, kurve_lauf):
    """Verletzte Klauseln über die Schritte (ausgedünnte Kurven), beide Verfahren ab derselben Startbelegung."""
    fig = go.Figure()
    for (xs, ys), name, farbe in ((kurve_neu, "Neuwürfeln", C.FARBE_NEU), (kurve_lauf, "Zufallslauf", C.FARBE_LAUF)):
        fig.add_trace(go.Scattergl(x=xs, y=ys, mode="lines", name=name, line=dict(color=farbe, width=1.5),
                                   hovertemplate=f"{name}, Schritt %{{x}}: %{{y}} verletzt<extra></extra>"))
    _base(fig, 320)
    fig.update_xaxes(title_text="Schritt (eine gewählte verletzte Klausel)")
    fig.update_yaxes(title_text="verletzte Klauseln", rangemode="tozero")
    return fig
