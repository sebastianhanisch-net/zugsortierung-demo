"""Werte der Engine lesbar machen (gleiche Datei in den Such-Demos der Linie).

Der Rechenkern zählt in Hundertsteln eines Bauern, immer aus Sicht der Seite am Zug. Werte nahe 30.000 bedeuten ein erzwungenes Matt:
30.000 minus die Zahl der Halbzüge bis dahin."""

from __future__ import annotations

MATT = 30000
MATT_GRENZE = 29000


def ist_matt(wert: int) -> bool:
    return abs(wert) >= MATT_GRENZE


def matt_in(wert: int) -> int:
    """Zahl der Züge der mattsetzenden Seite (positiv: die Seite am Zug setzt matt, negativ: sie wird mattgesetzt)."""
    halbzuege = MATT - abs(wert)
    zuege = (halbzuege + 1) // 2
    return zuege if wert > 0 else -zuege


def wert_text(wert: int) -> str:
    """"+3,2", "0,0", "Matt in 2", "matt in 1 (verloren)"."""
    if ist_matt(wert):
        n = matt_in(wert)
        return f"Matt in {n}" if n > 0 else f"wird in {-n} matt" if n < 0 else "matt"
    if wert == 0:
        return "0,0"
    return f"{wert / 100:+.1f}".replace(".", ",")


def zahl(n: int) -> str:
    """Ganze Zahl mit Tausenderpunkten, deutsch."""
    return f"{n:,}".replace(",", ".")
