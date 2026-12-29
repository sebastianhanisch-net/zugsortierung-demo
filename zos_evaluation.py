"""Kennzahlen und Verdikte (reine Funktionen) sowie das Lesen und Zusammenfassen der vorab gerechneten Messreihen."""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path

import zos_constants as C
from schach_wert import wert_text, zahl

MESSUNG = Path(__file__).resolve().parent / "messung"

GRUND_NAMEN = {"tabelle": "vorige Tiefe", "schlagzug": "Schlagzug", "killer": "Killerzug", "history": "History", "erzeugung": "kein Vorrang"}


def lade(name: str) -> list[dict]:
    return json.loads((MESSUNG / name).read_text(encoding="utf-8"))


def komma(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


# ---------- Protokoll eines Knotens ----------


def grund_namen(tt: bool) -> dict[str, str]:
    """Namen der Gründe; der zuerst geprüfte Zug kommt mit Tabelle aus der Tabelle, sonst aus der vorigen Tiefe."""
    return {**GRUND_NAMEN, "tabelle": "Tabellenzug" if tt else "vorige Tiefe"}


def ergebnis_text(art: str, wert: int) -> str:
    return wert_text(wert) if art == "wert" else f"höchstens {wert_text(wert)}"


def anteil_erster(statistik: dict) -> float | None:
    """Anteil der Schnitte, die schon der erste geprüfte Zug ausgelöst hat; None, wenn es keinen Schnitt gab."""
    if not statistik["schnitte"]:
        return None
    return statistik["schnitte_erster"] / statistik["schnitte"]


def prozent(anteil: float | None) -> str:
    return "–" if anteil is None else f"{komma(100 * anteil)} %"


# ---------- Verdikte zur Stellung ----------


def verdikt(knoten: int, referenz: int, aktiv: bool, wert: int, wert_ref: int, zug: str, zug_ref: str, tt: bool) -> tuple[str, str]:
    """(Art, Text) zur Kernfrage. `aktiv`: mindestens eine Sortierstufe ist an; `referenz`: Knoten ohne Sortierstufen bei sonst gleichen
    Einstellungen; `zug`/`zug_ref`: Schreibweise des gewählten Zugs mit und ohne Sortierung."""
    if not aktiv:
        return "info", (f"Keine Sortierstufe ist an: Die Suche braucht {zahl(knoten)} Knoten. Das ist der Vergleichsfall; schalten Sie Stufen "
                        "in der Seitenleiste ein.")
    if wert != wert_ref:
        return "warning", (f"Der Wert ist hier mit Sortierung ein anderer ({wert_text(wert)} statt {wert_text(wert_ref)}). "
                           + ("Mit Tabelle ist das möglich: Sie verwendet Ergebnisse aus früheren Stellungen der Suche wieder, und welche darin "
                              "stehen, hängt an der Reihenfolge." if tt else "Ohne Tabelle darf das nicht vorkommen."))
    if zug == zug_ref:
        zug_satz = f"Auch der gewählte Zug ist derselbe ({zug})."
    else:
        zug_satz = (f"Gewählt wird {zug} statt {zug_ref}; beide sind {wert_text(wert)} wert. Bei Gleichstand gewinnt der Zug, der zuerst "
                    "geprüft wurde.")
    faktor = referenz / knoten
    if faktor >= 1.05:
        return "success", (f"Mit dieser Sortierung genügen {zahl(knoten)} Knoten statt {zahl(referenz)} (Faktor {komma(faktor)}), bei "
                           f"demselben Wert {wert_text(wert)}. {zug_satz}")
    if faktor <= 0.95:
        return "warning", (f"Diese Auswahl braucht {zahl(knoten)} Knoten, ganz ohne Sortierstufen wären es {zahl(referenz)}: Hier schadet die "
                           f"Reihenfolge. Der Wert bleibt {wert_text(wert)}. {zug_satz}")
    return "info", (f"Hier ändert die Sortierung wenig: {zahl(knoten)} statt {zahl(referenz)} Knoten, Wert {wert_text(wert)}. {zug_satz}")


def verdikt_vertiefen(schrittweise: int, direkt: int, tiefe: int) -> tuple[str, str]:
    """Kosten oder Nutzen des schrittweisen Vertiefens in dieser Stellung, bei den gewählten Stufen."""
    if tiefe == 1:
        return "info", "Bei Tiefe 1 gibt es nichts zu vertiefen: Beide Wege sind derselbe."
    if schrittweise >= 1.05 * direkt:
        return "info", (f"Schrittweises Vertiefen kostet hier: {zahl(schrittweise)} Knoten, gleich in Tiefe {tiefe} wären es {zahl(direkt)} "
                        f"({komma(schrittweise / direkt, 2)}-fach).")
    if schrittweise <= 0.95 * direkt:
        return "success", (f"Schrittweises Vertiefen spart hier: {zahl(schrittweise)} Knoten, gleich in Tiefe {tiefe} wären es {zahl(direkt)} "
                           f"({komma(schrittweise / direkt, 2)}-fach), obwohl die flacheren Tiefen mitgezählt sind.")
    return "info", f"Schrittweise ({zahl(schrittweise)} Knoten) und gleich in Tiefe {tiefe} ({zahl(direkt)}) kosten hier etwa gleich viel."


# ---------- Messreihe „Stufen“ ----------


def stufen_zeilen(daten: list[dict], tiefe: int) -> dict[str, dict]:
    """Je Stufe: Summe der Knoten, Median-Faktor gegen „keine Sortierung“ und Anteil der Schnitte beim ersten Zug."""
    je = {z["stufe"]: z for z in daten if z["tiefe"] == tiefe}
    basis = je["keine"]["knoten"]
    out = {}
    for schluessel, _, _ in C.STUFEN_MESSUNG:
        z = je[schluessel]
        faktoren = [b / k for b, k in zip(basis, z["knoten"])]
        schnitte = sum(z["schnitte"])
        out[schluessel] = {
            "summe": sum(z["knoten"]), "median": statistics.median(faktoren), "anteil": sum(z["erste"]) / schnitte,
            "mehr": sum(f < 1 for f in faktoren), "groesste": max(z["knoten"]) / sum(z["knoten"]),
        }
    return out


def werte_gleich(daten: list[dict], tiefe: int) -> tuple[int, int]:
    """(Zahl der Stellungen×Stufen ohne Tabelle mit demselben Wert wie ohne Sortierung, Gesamtzahl)."""
    je = {z["stufe"]: z for z in daten if z["tiefe"] == tiefe}
    basis = je["keine"]["wert"]
    paare = [(a, b) for k, z in je.items() if k not in ("keine", "alle_tt") for a, b in zip(basis, z["wert"])]
    return sum(a == b for a, b in paare), len(paare)


def verdikt_stufen(zeilen: dict[str, dict], tiefe: int) -> tuple[str, str]:
    keine, schlag, killer, history = (zeilen[k] for k in ("keine", "schlag", "killer", "history"))
    mit_history, alle, ohne_schlag = zeilen["schlag_history"], zeilen["alle"], zeilen["killer_history"]
    return "info", (f"Am meisten bringt bei Tiefe {tiefe} die Schlagzug-Stufe: allein Faktor {komma(schlag['median'], 2)} (Median über die "
                    f"zwölf Stellungen), Killerzüge allein {komma(killer['median'], 2)}, History allein {komma(history['median'], 2)}, alle drei "
                    f"{komma(alle['median'], 2)}. Neben Schlagzügen und History bringen die Killerzüge wenig "
                    f"({komma(mit_history['median'], 2)} ohne sie). Killer und History ohne Schlagzug-Stufe haben zwar einen Median von "
                    f"{komma(ohne_schlag['median'], 2)}, in der Summe aber {komma(ohne_schlag['summe'] / keine['summe'], 1)}-mal so viele Knoten "
                    f"wie ganz ohne Sortierung; {komma(100 * ohne_schlag['groesste'], 0)} % davon fallen in einer einzigen Stellung an.")


# ---------- Messreihe „schrittweises Vertiefen“ ----------


def vertiefen_zeilen(daten: list[dict]) -> list[dict]:
    """Je Tiefe und Stufe: Knoten schrittweise geteilt durch Knoten direkt (Summe über die zwölf Stellungen) und die Zahl der
    Stellungen, in denen schrittweises Vertiefen weniger Knoten braucht."""
    out = []
    for tiefe in C.VERTIEFEN_TIEFEN:
        zeile = {"tiefe": tiefe}
        for z in daten:
            if z["tiefe"] == tiefe:
                zeile[z["stufe"]] = sum(z["schrittweise"]) / sum(z["direkt"])
                zeile[f"{z['stufe']}_spart"] = sum(a < b for a, b in zip(z["schrittweise"], z["direkt"]))
                zeile[f"{z['stufe']}_gleich"] = sum(a == b for a, b in zip(z["wert_schrittweise"], z["wert_direkt"]))
        out.append(zeile)
    return out


def mehr_oder_weniger(x: float) -> str:
    if x >= 1.005:
        return f"{komma(100 * (x - 1), 0)} % mehr Knoten"
    if x <= 0.995:
        return f"{komma(100 * (1 - x), 0)} % weniger Knoten"
    return "gleich viele Knoten"


def verdikt_vertiefen_mess(zeilen: list[dict]) -> tuple[str, str]:
    z = zeilen[-1]
    return "info", (f"Bei Tiefe {z['tiefe']} braucht schrittweises Vertiefen gegenüber der direkten Suche (Summe über die zwölf Stellungen) "
                    f"mit allen drei Stufen {mehr_oder_weniger(z['alle'])} (Ersparnis nur in {z['alle_spart']} von 12 Stellungen), mit Tabelle "
                    f"dazu {mehr_oder_weniger(z['alle_tt'])} (Ersparnis in {z['alle_tt_spart']} von 12). Ohne Sortierung sind es "
                    f"{mehr_oder_weniger(z['keine'])}, obwohl es nur in {z['keine_spart']} von 12 Stellungen spart: Die Summe hängt an wenigen "
                    "großen Stellungen.")


# ---------- Partien ----------


def bilanz(paare: list[str]) -> dict:
    """Siege, Remis, Niederlagen und Elo-Unterschied aus Sicht der ersten Einstellung. Jedes Paar sind zwei Partien derselben Eröffnung mit
    getauschten Farben, je in halben Punkten; der Fehlerbereich (95 %) rechnet mit dem Mittel je Paar."""
    ergebnisse = [(int(p[0]), int(p[1])) for p in paare]
    alle = [x for p in ergebnisse for x in p]
    mittel = [(a + b) / 4 for a, b in ergebnisse]
    n = len(mittel)
    m = sum(mittel) / n
    se = math.sqrt(sum((x - m) ** 2 for x in mittel) / (n - 1) / n)

    def elo(s: float) -> float:
        return -400 * math.log10(1 / min(0.999, max(0.001, s)) - 1)

    return {
        "partien": len(alle), "siege": alle.count(2), "remis": alle.count(1), "niederlagen": alle.count(0),
        "elo": elo(m), "von": elo(m - 1.96 * se), "bis": elo(m + 1.96 * se),
    }


def verdikt_partien(duelle: list[dict]) -> tuple[str, str]:
    material, voll, ohne_kuerzen = (bilanz(d["paare"]) for d in duelle)
    return "success", (f"Mit {zahl(duelle[0]['knoten'])} Knoten je Zug bringt die Sortierung in der Materialsuche {material['elo']:+.0f} Elo, "
                       f"in der vollen Engine {voll['elo']:+.0f}. Nimmt man dort das Kürzen später Züge und das Beschneiden heraus (das Kürzen und ein "
                       f"Teil des Beschneidens gehen nach dem Platz eines Zugs in der Liste), sind es {ohne_kuerzen['elo']:+.0f}: Ein Teil des großen "
                       "Vorsprungs hängt an ihnen.")
