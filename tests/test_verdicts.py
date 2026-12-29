"""Jeder Zweig der Verdikte mit Werten von Hand; die Elo-Rechnung an einfachen Fällen."""

import pytest

import zos_evaluation as E


def test_ohne_aktive_stufe_ist_es_der_vergleichsfall():
    art, text = E.verdikt(1000, 1000, False, 0, 0, "a", "a", False)
    assert art == "info" and "1.000 Knoten" in text and "Vergleichsfall" in text


def test_sortierung_spart():
    art, text = E.verdikt(100, 1600, True, 120, 120, "Sb1–c3", "Sb1–c3", False)
    assert art == "success" and "genügen 100 Knoten statt 1.600 (Faktor 16,0)" in text and "derselbe (Sb1–c3)" in text


def test_bei_gleichstand_anderer_zug():
    art, text = E.verdikt(100, 200, True, 0, 0, "a2–a3", "b2–b3", False)
    assert art == "success" and "Gewählt wird a2–a3 statt b2–b3" in text and "0,0 wert" in text


def test_sortierung_schadet():
    art, text = E.verdikt(1500, 1000, True, 0, 0, "a", "a", False)
    assert art == "warning" and "schadet" in text and "1.500" in text


def test_kaum_unterschied():
    art, text = E.verdikt(1000, 1010, True, 0, 0, "a", "a", False)
    assert art == "info" and "wenig" in text


def test_anderer_wert_nur_mit_tabelle_erklaerbar():
    art, text = E.verdikt(100, 200, True, 50, 60, "a", "b", True)
    assert art == "warning" and "Tabelle" in text and "+0,5 statt +0,6" in text
    assert "nicht vorkommen" in E.verdikt(100, 200, True, 50, 60, "a", "b", False)[1]


def test_vertiefen():
    assert "nichts zu vertiefen" in E.verdikt_vertiefen(10, 10, 1)[1]
    art, text = E.verdikt_vertiefen(1500, 1000, 3)
    assert art == "info" and "kostet" in text and "1,50-fach" in text
    art, text = E.verdikt_vertiefen(500, 1000, 3)
    assert art == "success" and "spart" in text and "0,50-fach" in text
    assert "etwa gleich viel" in E.verdikt_vertiefen(1000, 1020, 3)[1]


def test_anteil_und_prozent():
    assert E.anteil_erster({"schnitte": 0, "schnitte_erster": 0}) is None and E.prozent(None) == "–"
    assert E.prozent(E.anteil_erster({"schnitte": 8, "schnitte_erster": 6})) == "75,0 %"


def test_ergebnis_text():
    assert E.ergebnis_text("wert", -320) == "-3,2" and E.ergebnis_text("höchstens", 100) == "höchstens +1,0"


def test_bilanz_zaehlt_partien():
    b = E.bilanz(["22", "11", "00", "21"])
    assert (b["partien"], b["siege"], b["remis"], b["niederlagen"]) == (8, 3, 3, 2)
    assert b["von"] < b["elo"] < b["bis"]


def test_bilanz_ausgeglichen_ist_null():
    assert E.bilanz(["20", "02", "11"])["elo"] == pytest.approx(0)


def test_verdikt_der_vertiefen_messung():
    zeile = {"tiefe": 5, "keine": 0.8, "keine_spart": 3, "alle": 1.2, "alle_spart": 1, "alle_tt": 1.0, "alle_tt_spart": 6}
    text = E.verdikt_vertiefen_mess([zeile])[1]
    assert "Bei Tiefe 5" in text and "20 % mehr Knoten" in text and "20 % weniger Knoten" in text and "gleich viele Knoten" in text
    assert "nur in 1 von 12" in text and "in 6 von 12" in text and "nur in 3 von 12" in text
