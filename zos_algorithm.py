"""Suche und Protokoll der Zugreihenfolge über den Rechenkern `schachkern` (Rust)."""

from __future__ import annotations

import schachkern

import zos_constants as C


def einstellung(schlag: bool, killer: bool, history: bool, tt: bool, vertiefen: bool) -> str:
    """Einstellungswörter des Kerns zu den Schaltern der App."""
    woerter = ["qs"]
    woerter += [C.STUFEN_WOERTER[n] for n, an in (("schlag", schlag), ("killer", killer), ("history", history)) if an]
    if tt:
        woerter.append("tt")
    if not vertiefen:
        woerter.append("direkt")
    woerter.append("eval=mat")
    return ",".join(woerter)


def stand(stellung: str, zuege: tuple = ()) -> dict:
    return schachkern.stand(C.STELLUNGEN[stellung][1], list(zuege))


def suche(fen: str, einst: str, tiefe: int, zuege: tuple = ()) -> dict:
    """`zuege`: seit `fen` gespielte Züge. Die Suche sieht damit, welche Stellungen schon da waren (Wiederholung zählt als Remis)."""
    return schachkern.suche(fen, einst, tiefe, 0, list(zuege))


def protokoll(fen: str, einst: str, tiefe: int, zuege: tuple = ()) -> dict:
    """Die Züge der Wurzel in der Reihenfolge, in der die letzte Tiefe sie geprüft hat. `zuege`: wie bei `suche`."""
    return schachkern.protokoll(fen, einst, tiefe, 0, zuege=list(zuege))


def ergebnis_je_zeile(zeilen: list[dict]) -> list[tuple[str, int]]:
    """Zu jeder Zeile ("wert", w) oder ("höchstens", w).

    An der Wurzel ist das Fenster nach oben offen. Liegt das Ergebnis eines späteren Zugs nicht über dem bisher Besten (alpha),
    hat die Suche nur gezeigt, dass er nicht besser ist: w ist dann eine obere Schranke, nicht sein genauer Wert."""
    out = []
    for i, z in enumerate(zeilen):
        _, alpha, _, wert = z["versuche"][-1]
        out.append(("wert", wert) if i == 0 or wert > alpha else ("höchstens", wert))
    return out
