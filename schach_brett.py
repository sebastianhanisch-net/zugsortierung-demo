"""Schachbrett als Plotly-Figur und deutsche Zugschreibweise (gleiche Datei in allen Schach-Demos der Linie).

Die Figuren sind SVG-Bilder aus dem Ordner `figuren/`, keine Schriftzeichen: Unicode-Schachfiguren sehen je nach Gerät anders aus und
erscheinen teils als Emoji. Felder heißen wie im Schach ("e4"), Züge kommen vom Rechenkern als "e2e4" (bei Umwandlung "e7e8q")."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

import plotly.graph_objects as go

HELL = "#f0d9b5"
DUNKEL = "#b58863"
WAHL = "#f6e27a"
LETZTER = "#cdd26a"
PFEIL = "#1f6fb2"
BUCHSTABEN = {"k": "K", "q": "D", "r": "T", "b": "L", "n": "S", "p": ""}

# ---------- Stellung lesen ----------


def lies_fen(fen: str) -> dict[str, str]:
    """Feld -> Figurenbuchstabe aus der FEN (Großbuchstabe = Weiß)."""
    figuren = {}
    for i, reihe in enumerate(fen.split()[0].split("/")):
        linie = 0
        for zeichen in reihe:
            if zeichen.isdigit():
                linie += int(zeichen)
            else:
                figuren[f"{'abcdefgh'[linie]}{8 - i}"] = zeichen
                linie += 1
    return figuren


def am_zug(fen: str) -> str:
    return "Weiß" if fen.split()[1] == "w" else "Schwarz"


def notation(fen: str, zug: str) -> str:
    """Kurze deutsche Schreibweise eines Zugs in der Stellung `fen`, z. B. "Sg1–f3", "Dd2×d5", "0-0", "b7–b8D"."""
    figuren = lies_fen(fen)
    von, nach, umwandlung = zug[:2], zug[2:4], zug[4:]
    figur = figuren.get(von, "p").lower()
    if figur == "k" and abs(ord(nach[0]) - ord(von[0])) == 2:
        return "0-0" if nach[0] == "g" else "0-0-0"
    schlaegt = nach in figuren or (figur == "p" and von[0] != nach[0])
    text = f"{BUCHSTABEN[figur]}{von}{'×' if schlaegt else '–'}{nach}"
    return text + BUCHSTABEN[umwandlung] if umwandlung else text


def zug_ausfuehren(figuren: dict[str, str], zug: str) -> dict[str, str]:
    """Wendet einen legalen Zug auf die Figurenliste an (für die Anzeige von Varianten)."""
    neu = dict(figuren)
    von, nach, umwandlung = zug[:2], zug[2:4], zug[4:]
    figur = neu.pop(von)
    if figur.lower() == "p" and von[0] != nach[0] and nach not in neu:
        neu.pop(nach[0] + von[1], None)  # en passant
    if figur.lower() == "k" and abs(ord(nach[0]) - ord(von[0])) == 2:
        alt, turm = ("h", "f") if nach[0] == "g" else ("a", "d")
        neu[turm + von[1]] = neu.pop(alt + von[1])
    if umwandlung:
        figur = umwandlung.upper() if figur.isupper() else umwandlung
    neu[nach] = figur
    return neu


def variante_text(fen: str, zuege: list[str]) -> list[str]:
    """Schreibweise einer ganzen Zugfolge ab `fen`."""
    figuren = lies_fen(fen)
    seite = fen.split()[1]
    out = []
    for zug in zuege:
        out.append(notation(_fen_aus(figuren, seite), zug))
        figuren = zug_ausfuehren(figuren, zug)
        seite = "b" if seite == "w" else "w"
    return out


def _fen_aus(figuren: dict[str, str], seite: str) -> str:
    reihen = []
    for r in range(8, 0, -1):
        reihe, leer = "", 0
        for linie in "abcdefgh":
            f = figuren.get(f"{linie}{r}")
            if f is None:
                leer += 1
                continue
            reihe += (str(leer) if leer else "") + f
            leer = 0
        reihen.append(reihe + (str(leer) if leer else ""))
    return "/".join(reihen) + f" {seite}"


def figuren_nach(fen: str, zuege: list[str]) -> str:
    """FEN (nur Brett und Zugrecht) nach der Zugfolge."""
    figuren, seite = lies_fen(fen), fen.split()[1]
    for zug in zuege:
        figuren = zug_ausfuehren(figuren, zug)
        seite = "b" if seite == "w" else "w"
    return _fen_aus(figuren, seite)


# ---------- Figuren: Satz „cburnett“ von Colin M.L. Burnett, der Standard auf Lichess (Lizenz in figuren/LICENSE.txt) ----------

FIGUREN = Path(__file__).resolve().parent / "figuren"


def figur_datei(figur: str) -> Path:
    """SVG-Datei zum FEN-Buchstaben: "N" -> figuren/wN.svg, "q" -> figuren/bQ.svg."""
    return FIGUREN / f"{'w' if figur.isupper() else 'b'}{figur.upper()}.svg"


@lru_cache(maxsize=None)
def _bild(figur: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(figur_datei(figur).read_bytes()).decode("ascii")


def mitte(feld: str, gedreht: bool = False) -> tuple[float, float]:
    x, y = "abcdefgh".index(feld[0]) + 0.5, int(feld[1]) - 0.5
    return (8 - x, 8 - y) if gedreht else (x, y)


def brett(fen: str, *, wahl: str | None = None, ziele: tuple = (), letzter: str | None = None, pfeile: tuple = (), klickbar: bool = False,
          hoehe: int = 460) -> go.Figure:
    """Brett mit Figuren. `ziele`: Felder mit Punkt; `letzter`: Zug "e2e4", dessen Felder eingefärbt werden; `pfeile`: Züge als Pfeile."""
    figuren = lies_fen(fen)
    formen = []
    for linie in range(8):
        for reihe in range(8):
            feld = f"{'abcdefgh'[linie]}{reihe + 1}"
            farbe = HELL if (linie + reihe) % 2 else DUNKEL
            if letzter and feld in (letzter[:2], letzter[2:4]):
                farbe = LETZTER
            if feld == wahl:
                farbe = WAHL
            formen.append(dict(type="rect", x0=linie, y0=reihe, x1=linie + 1, y1=reihe + 1, fillcolor=farbe, line=dict(width=0), layer="below"))
    for feld in ziele:
        x, y = mitte(feld)
        if feld in figuren:
            formen.append(dict(type="circle", x0=x - 0.46, y0=y - 0.46, x1=x + 0.46, y1=y + 0.46, line=dict(color=PFEIL, width=4), layer="above"))
        else:
            formen.append(dict(type="circle", x0=x - 0.13, y0=y - 0.13, x1=x + 0.13, y1=y + 0.13, fillcolor=PFEIL, line=dict(width=0), opacity=0.75, layer="above"))

    felder = [f"{linie}{reihe}" for reihe in range(1, 9) for linie in "abcdefgh"]
    unsichtbar = dict(marker=dict(opacity=0.001))
    fig = go.Figure(go.Scatter(
        x=[mitte(f)[0] for f in felder], y=[mitte(f)[1] for f in felder], mode="markers", customdata=felder,
        marker=dict(size=38, symbol="square", opacity=0.001, color="#000000"), selected=unsichtbar, unselected=unsichtbar,
        hovertemplate="%{customdata}<extra></extra>", showlegend=False,
    ))
    for nr, zug in enumerate(pfeile, start=1):
        (x0, y0), (x1, y1) = mitte(zug[:2]), mitte(zug[2:4])
        fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y", axref="x", ayref="y", showarrow=True, arrowhead=3, arrowsize=1,
                           arrowwidth=4, arrowcolor=PFEIL, opacity=0.8, text="")
        if len(pfeile) > 1:
            fig.add_annotation(x=(x0 + x1) / 2, y=(y0 + y1) / 2, text=str(nr), showarrow=False, font=dict(color="#ffffff", size=13),
                               bgcolor=PFEIL, borderpad=2)
    for feld, figur in figuren.items():
        x, y = mitte(feld)
        # über den Feldern, unter Zielringen und Pfeilen
        fig.add_layout_image(source=_bild(figur), xref="x", yref="y", x=x - 0.5, y=y + 0.5, sizex=1, sizey=1, xanchor="left", yanchor="top",
                             sizing="contain", layer="above")
    fig.update_layout(
        shapes=formen, height=hoehe, margin=dict(l=24, r=8, t=8, b=24), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        dragmode=False, clickmode="event+select" if klickbar else "none",
        # fester Bereich 0..8; bei wenig Platz schrumpft die Zeichenfläche, nicht der Bereich (constrain="domain")
        xaxis=dict(range=[0, 8], tickvals=[i + 0.5 for i in range(8)], ticktext=list("abcdefgh"), showgrid=False, zeroline=False, fixedrange=True,
                   scaleanchor="y", scaleratio=1, constrain="domain", ticks=""),
        yaxis=dict(range=[0, 8], tickvals=[i + 0.5 for i in range(8)], ticktext=list("12345678"), showgrid=False, zeroline=False, fixedrange=True,
                   constrain="domain", ticks=""),
    )
    return fig
