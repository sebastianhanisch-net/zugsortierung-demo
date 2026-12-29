"""Diagramm: wie viele Knoten jeder erste Zug in Prüfreihenfolge gekostet hat (Achsen gesperrt)."""

from __future__ import annotations

import plotly.graph_objects as go

FARBEN = {
    "tabelle": "#7b4fa6", "schlagzug": "#c0392b", "killer": "#d98c00", "history": "#1f6fb2", "erzeugung": "#8a8a8a",
}


def knoten_je_zug(namen: list[str], knoten: list[int], gruende: list[str], beschriftungen: dict[str, str]) -> go.Figure:
    """Balken in Prüfreihenfolge, Farbe nach dem Grund für den Platz. `beschriftungen`: Grund -> Name in der Legende."""
    fig = go.Figure()
    for grund, farbe in FARBEN.items():
        x = [i + 1 for i, g in enumerate(gruende) if g == grund]
        if not x:
            continue
        fig.add_trace(go.Bar(
            x=x, y=[knoten[i - 1] for i in x], name=beschriftungen[grund], marker_color=farbe,
            customdata=[namen[i - 1] for i in x], hovertemplate="Nr. %{x}, %{customdata}: %{y} Knoten<extra></extra>",
        ))
    fig.update_layout(height=280, margin=dict(l=8, r=8, t=8, b=8), separators=",.", bargap=0.15,
                      legend=dict(orientation="h", y=1.25), barmode="overlay")
    fig.update_xaxes(title="Zug in Prüfreihenfolge", fixedrange=True, range=[0.4, len(namen) + 0.6])
    fig.update_yaxes(title="Knoten", fixedrange=True, rangemode="tozero")
    return fig
