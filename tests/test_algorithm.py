"""Anbindung an den Rechenkern, Zugliste und feste Stellungen."""

import itertools

import pytest
import schachkern

import zos_algorithm as A
import zos_constants as C
import zos_evaluation as E

SCHALTER = list(itertools.product((False, True), repeat=5))


def test_einstellung_baut_die_woerter_des_kerns():
    assert A.einstellung(False, False, False, False, True) == "qs,eval=mat"
    assert A.einstellung(True, True, True, True, False) == "qs,sort_schlag,sort_killer,sort_history,tt,direkt,eval=mat"
    for schalter in SCHALTER:
        schachkern.suche(C.START, A.einstellung(*schalter), 1)  # jede Kombination kennt der Kern


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_jede_stellung_ist_spielbar(stellung):
    assert A.stand(stellung)["ende"] is None


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_die_zugliste_hat_jeden_erlaubten_zug_genau_einmal(stellung):
    fen = C.STELLUNGEN[stellung][1]
    liste = A.protokoll(fen, A.einstellung(True, True, True, False, True), 3)
    zuege = [z["zug"] for z in liste["zeilen"]]
    assert sorted(zuege) == sorted(A.stand(stellung)["legal"])
    assert all(z["status"] == "gerechnet" for z in liste["zeilen"])  # an der Wurzel bricht nichts ab


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_protokoll_und_suche_rechnen_dasselbe(stellung):
    fen = C.STELLUNGEN[stellung][1]
    einst = A.einstellung(True, True, True, True, True)
    liste, lauf = A.protokoll(fen, einst, 3), A.suche(fen, einst, 3)
    assert liste["knoten"] == lauf["knoten"] and liste["wert"] == lauf["wert"]
    assert liste["statistik"] == lauf["statistik"]


def test_ergebnis_je_zeile_unterscheidet_wert_und_schranke():
    zeilen = [{"versuche": [(2, -32000, 32000, 50)]}, {"versuche": [(2, 50, 32000, 50)]}, {"versuche": [(2, 50, 32000, 80)]},
              {"versuche": [(2, 80, 32000, -20)]}]
    assert A.ergebnis_je_zeile(zeilen) == [("wert", 50), ("höchstens", 50), ("wert", 80), ("höchstens", -20)]


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_der_beste_zug_steht_mit_genauem_wert_in_der_liste(stellung):
    fen = C.STELLUNGEN[stellung][1]
    einst = A.einstellung(True, True, True, False, True)
    liste, lauf = A.protokoll(fen, einst, 3), A.suche(fen, einst, 3)
    ergebnisse = A.ergebnis_je_zeile(liste["zeilen"])
    genau = {z["zug"]: w for z, (art, w) in zip(liste["zeilen"], ergebnisse) if art == "wert"}
    assert genau[lauf["zug"]] == lauf["wert"] == max(genau.values())


def test_der_erste_grund_heisst_ohne_tabelle_vorige_tiefe():
    assert E.grund_namen(False)["tabelle"] == "vorige Tiefe" and E.grund_namen(True)["tabelle"] == "Tabellenzug"
    fen = C.STELLUNGEN["angriff"][1]
    assert A.protokoll(fen, A.einstellung(True, True, True, False, True), 3)["zeilen"][0]["grund"] == "tabelle"
    ohne = A.protokoll(fen, A.einstellung(True, True, True, False, False), 3)["zeilen"]
    assert all(z["grund"] != "tabelle" for z in ohne)  # ohne Vertiefen und ohne Tabelle gibt es keinen gemerkten Zug


def test_gruende_nur_bei_eingeschalteter_stufe():
    fen = C.STELLUNGEN["angriff"][1]
    for schlag, killer, history in itertools.product((False, True), repeat=3):
        gruende = {z["grund"] for z in A.protokoll(fen, A.einstellung(schlag, killer, history, False, True), 4)["zeilen"]}
        assert ("schlagzug" in gruende) <= schlag
        assert ("killer" in gruende) <= killer
        assert ("history" in gruende) <= history


def test_zwoelf_stellungen():
    assert len(set(C.ZWOELF)) == 12 and all(schachkern.stand(f)["ende"] is None for f in C.ZWOELF)
