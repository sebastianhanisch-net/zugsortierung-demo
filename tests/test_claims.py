"""Jede Zahl aus README, App und Preset-Hilfen wird hier geprüft.

Schnelle Messreihen werden neu gerechnet; bei den teuren (Tiefe 5 ohne Schlagzug-Stufe: einzeln Hunderte Millionen Knoten) ein fester Teil,
die Partien stichprobenweise. Alles Übrige wird gegen die gespeicherten Dateien in messung/ geprüft."""

from pathlib import Path

import pytest
import schachkern

import zos_algorithm as A
import zos_constants as C
import zos_evaluation as E
from tools import messen

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
STUFEN = E.lade("stufen.json")
OHNE_GROSSE = [i for i in range(len(C.ZWOELF)) if i != 1]        # ohne Kiwipete
SCHNELL_AUF_KIWIPETE = ("keine", "schlag", "alle", "alle_tt")


def _punkte(n):
    return f"{n:,}".replace(",", ".")


def _zeile(tiefe, stufe):
    return next(z for z in STUFEN if z["tiefe"] == tiefe and z["stufe"] == stufe)


def _neu_rechnen(tiefe, stufe, i):
    erwartet = _zeile(tiefe, stufe)
    erg = messen.eine_stufe(tiefe, stufe, C.ZWOELF[i])
    assert erg == {feld: erwartet[feld][i] for feld in ("knoten", "wert", "zug", "schnitte", "erste")}, (tiefe, stufe, i)


@pytest.mark.parametrize("stufe", [k for k, _, _ in C.STUFEN_MESSUNG])
def test_stufen_tiefe_4_neu_gerechnet(stufe):
    for i in OHNE_GROSSE:
        _neu_rechnen(4, stufe, i)
    if stufe in SCHNELL_AUF_KIWIPETE:
        _neu_rechnen(4, stufe, 1)


@pytest.mark.parametrize("stufe", ["schlag", "schlag_killer", "schlag_history", "alle", "alle_tt"])
def test_stufen_tiefe_5_mit_schlagzuegen_neu_gerechnet(stufe):
    for i in range(len(C.ZWOELF)):
        _neu_rechnen(5, stufe, i)


@pytest.mark.parametrize("stufe", ["keine", "killer", "history", "killer_history"])
def test_stufen_tiefe_5_ohne_schlagzuege_stichprobe(stufe):
    for i in (0, 2, 5):
        _neu_rechnen(5, stufe, i)


def test_stufen_tabelle_stimmt_mit_der_readme():
    tief, flach = E.stufen_zeilen(STUFEN, 5), E.stufen_zeilen(STUFEN, 4)
    for k, name, _ in C.STUFEN_MESSUNG:
        z = tief[k]
        zeile = (f"| {name} | {_punkte(z['summe'])} | {E.komma(z['median'], 2)} | {E.komma(flach[k]['median'], 2)} | "
                 f"{E.komma(100 * z['anteil'])} % |")
        assert zeile in README, zeile
    assert [E.komma(tief[k]["median"], 2) for k in ("schlag", "alle", "alle_tt")] == ["3,50", "4,67", "7,11"]
    assert tief["alle"]["summe"] == 1173862 and tief["keine"]["summe"] == 51966173


def test_befunde_zu_den_stufen():
    z = E.stufen_zeilen(STUFEN, 5)
    # Killerzüge neben Schlagzügen und History: in der Summe etwas mehr Knoten
    assert z["alle"]["summe"] > z["schlag_history"]["summe"]
    # Killer und History ohne Schlagzug-Stufe: Median über 1, Summe 3,2-mal so groß, 96 % in einer Stellung (Kiwipete)
    assert z["killer_history"]["median"] > 1
    assert E.komma(z["killer_history"]["summe"] / z["keine"]["summe"]) == "3,2"
    je = _zeile(5, "killer_history")["knoten"]
    assert je.index(max(je)) == 1 and round(100 * z["killer_history"]["groesste"]) == 96
    for k in ("killer", "history", "killer_history"):
        assert z[k]["summe"] > z["keine"]["summe"], k
    assert round(z["keine"]["summe"] / z["alle"]["summe"]) == 44 and "44-mal" in README


def test_kiwipete_ist_fuer_die_app_zu_teuer():
    assert _zeile(4, "history")["knoten"][1] == 12507149 and "12.507.149 Knoten" in README
    assert C.ZWOELF[1] not in [fen for _, fen in C.STELLUNGEN.values()]


def test_wert_ist_in_allen_84_vergleichen_gleich():
    assert E.werte_gleich(STUFEN, 5) == (84, 84) and "84 Vergleichen" in README
    assert _zeile(5, "alle_tt")["wert"] == _zeile(5, "keine")["wert"]  # „in diesen Messungen ist es nicht vorgekommen“
    assert _zeile(4, "alle_tt")["wert"] == _zeile(4, "keine")["wert"]


def test_gleichheit_an_200_stellungen_neu_gerechnet():
    gespeichert = E.lade("gleichheit.json")
    assert messen.gleichheit() == gespeichert
    drei, vier = gespeichert
    assert (drei["wert_alle"], drei["zug_alle"], vier["wert_alle"], vier["zug_alle"]) == (200, 174, 200, 172)
    assert vier["wert_tt"] == drei["wert_tt"] == 200
    assert (vier["knoten_keine"], vier["knoten_alle"]) == (5757600, 1379430)
    assert "der Zug nur in 172" in README and "200 und 174" in README and "5.757.600 ohne, 1.379.430 mit" in README


def test_vertiefen_tiefe_2_bis_4_neu_gerechnet():
    gespeichert = E.lade("vertiefen.json")
    assert messen.vertiefen((2, 3, 4)) == [z for z in gespeichert if z["tiefe"] < 5]


def test_vertiefen_tiefe_5_mit_stufen_neu_gerechnet():
    gespeichert = {z["stufe"]: z for z in E.lade("vertiefen.json") if z["tiefe"] == 5}
    for stufe in ("alle", "alle_tt"):
        for direkt, name in ((False, "schrittweise"), (True, "direkt")):
            erg = [schachkern.suche(f, C.einstellung_mess(stufe, direkt), 5) for f in C.ZWOELF]
            assert [e["knoten"] for e in erg] == gespeichert[stufe][name]
            assert [e["wert"] for e in erg] == gespeichert[stufe][f"wert_{name}"]


def test_vertiefen_tabelle_stimmt_mit_der_readme():
    for z in E.vertiefen_zeilen(E.lade("vertiefen.json")):
        zellen = [f"{E.komma(z[k], 2)} ({z[f'{k}_spart']} von 12)" for k in ("keine", "alle", "alle_tt")]
        zeile = f"| {z['tiefe']} | {' | '.join(zellen)} |"
        assert zeile in README, zeile
        assert z["keine_gleich"] == z["alle_gleich"] == z["alle_tt_gleich"] == 12


def test_partien_passen_zu_den_einstellungen_und_zur_readme():
    duelle = E.lade("partien.json")
    assert [{k: d[k] for k in ("kurz", "name", "a", "b", "knoten")} for d in duelle] == list(C.DUELLE)
    erwartet = [(60, 327, 13, 41, 27, 55), (319, 44, 37, 305, 266, 351), (264, 59, 77, 176, 143, 212)]
    namen = ["Materialsuche mit gegen ohne", "Volle Engine mit gegen ohne", "Ohne Kürzen und Beschneiden"]
    for d, soll, name in zip(duelle, erwartet, namen):
        assert len(d["paare"]) == 200
        b = E.bilanz(d["paare"])
        assert (b["siege"], b["remis"], b["niederlagen"], round(b["elo"]), round(b["von"]), round(b["bis"])) == soll
        zeile = f"| {name} | {b['siege']} / {b['remis']} / {b['niederlagen']} | {b['elo']:+.0f} ({b['von']:+.0f} bis {b['bis']:+.0f}) |"
        assert zeile in README, zeile


def test_die_unsortierte_volle_engine_behaelt_den_tabellenzug():
    for d in C.DUELLE:
        assert "order" not in d["b"] and "sort_" not in d["b"]
    assert "tt" in C.DUELLE[1]["b"].split(",")


@pytest.mark.parametrize("nummer", range(3))
def test_ein_teil_der_partien_liefert_beim_neuen_spielen_dasselbe(nummer):
    d = E.lade("partien.json")[nummer]
    assert messen.partien(d, messen.zugfolgen()[:6], 4) == d["paare"][:6]


def test_drei_schlagzuege_wie_in_der_readme():
    fen = C.STELLUNGEN["drei"][1]
    assert fen.rsplit(" ", 4)[0] in README
    zeilen = A.protokoll(fen, A.einstellung(True, False, False, False, False), 2)["zeilen"]
    assert [z["zug"] for z in zeilen[:3]] == ["d4c5", "c1c5", "d4e5"]


def _preset(name):
    p = C.PRESETS[name]
    fen = C.STELLUNGEN[p["stellung"]][1]
    einst = A.einstellung(p["schlag"], p["killer"], p["history"], p["tt"], p["vertiefen"])
    ohne = A.einstellung(False, False, False, p["tt"], p["vertiefen"])
    return A.suche(fen, einst, p["tiefe"]), A.suche(fen, ohne, p["tiefe"])


def test_die_presets_zeigen_was_ihre_hilfe_sagt():
    voll, ohne = _preset("Alle Stufen (Voreinstellung)")
    assert voll["knoten"] * 5 < ohne["knoten"] and voll["wert"] == ohne["wert"]
    unsortiert, _ = _preset("Dieselbe Stellung unsortiert")
    assert unsortiert["knoten"] == ohne["knoten"] and unsortiert["wert"] == voll["wert"]  # „dieselbe Antwort, viel mehr Knoten“
    assert unsortiert["zug"] == voll["zug"]
    history, keine = _preset("Grenze: History allein")
    assert history["knoten"] > keine["knoten"] and history["wert"] == keine["wert"]
    direkt, _ = _preset("Ohne schrittweises Vertiefen")
    assert direkt["knoten"] > voll["knoten"] and direkt["wert"] == voll["wert"]
    nachrechnen, sonst = _preset("Drei Schlagzüge zum Nachrechnen")
    assert nachrechnen["zug"] == "d4c5" and nachrechnen["knoten"] < sonst["knoten"]
