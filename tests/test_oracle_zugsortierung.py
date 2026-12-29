"""Orakel: Bei fester Tiefe ohne Tabelle und ohne Beschneiden ändert die Zugreihenfolge den Wert nicht.

1. Der Rechenkern gegen volles Minimax in Python (schach_ref.py, ohne jedes Abschneiden, unabhängig geschrieben), für jede Kombination der
   Stufen, mit und ohne schrittweises Vertiefen.
2. Ein eigenes Alpha-Beta in Python mit Zufallsreihenfolgen (SplitMix64) liefert immer den Wert des vollen Minimax; die Knotenzahl schwankt.
3. Die Reihenfolge der Schlagzüge gegen eine eigene Sortierung „wertvollstes Opfer, billigster Schläger“."""

import itertools

import pytest
import schachkern

import zos_algorithm as A
import zos_constants as C
import schach_ref as R

STUFEN = list(itertools.product((False, True), repeat=3))
ART = {"p": 1, "n": 2, "b": 3, "r": 4, "q": 5, "k": 6}


class SplitMix64:
    """SplitMix64 nach Steele, Lea und Flood (2014)."""

    def __init__(self, seed):
        self.x = seed

    def naechste(self):
        self.x = (self.x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
        z = self.x
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
        return z ^ (z >> 31)

    def mische(self, liste):
        for i in range(len(liste) - 1, 0, -1):
            j = self.naechste() % (i + 1)
            liste[i], liste[j] = liste[j], liste[i]


def alpha_beta(st, tiefe, alpha, beta, zufall, knoten, ply=0, verlauf=()):
    """Negamax mit Alpha-Beta und zufälliger Zugreihenfolge; am Rand die Ruhesuche der Referenz."""
    knoten[0] += 1
    if ply > 0 and R._remis(st, verlauf):
        return 0
    if tiefe <= 0:
        return R.ruhesuche_begrenzt(st, alpha, beta, ply)
    zuege = R.legale(st)
    if not zuege:
        return -R.MATT + ply if R.im_schach(st) else 0
    zufall.mische(zuege)
    davor = verlauf + (st.schluessel(),)
    best = -R.MATT
    for _, neu in zuege:
        wert = -alpha_beta(neu, tiefe - 1, -beta, -alpha, zufall, knoten, ply + 1, davor)
        best = max(best, wert)
        alpha = max(alpha, wert)
        if alpha >= beta:
            break
    return best


def _pruefen(fen, tiefe):
    st = R.Stellung.aus_fen(fen)
    werte = R.wurzelwerte(st, tiefe, qs="begrenzt")
    bester = max(werte.values())
    for (schlag, killer, history), vertiefen in itertools.product(STUFEN, (True, False)):
        ergebnis = schachkern.suche(fen, A.einstellung(schlag, killer, history, False, vertiefen), tiefe)
        assert ergebnis["wert"] == bester, (fen, tiefe, schlag, killer, history, vertiefen)
        assert werte[ergebnis["zug"]] == bester, (fen, tiefe, schlag, killer, history, vertiefen)  # auch der Zug ist gleich gut


# Ausgewählt nach der Laufzeit des vollen Aufzählens in Python; die übrigen Stellungen der App prüft der Test nicht in dieser Weise.
@pytest.mark.parametrize("stellung,tiefe", [("drei", 1), ("drei", 2), ("endspiel", 1), ("endspiel", 2), ("endspiel", 3),
                                             ("start", 1), ("start", 2), ("angriff", 1), ("mittelspiel", 1)])
def test_wert_gleich_minimax_in_jeder_reihenfolge(stellung, tiefe):
    _pruefen(C.STELLUNGEN[stellung][1], tiefe)


def _zufallsstellungen(anzahl=6, seed=11):
    zufall = SplitMix64(seed)
    out = []
    while len(out) < anzahl:
        fen = C.STELLUNGEN[("drei", "endspiel")[zufall.naechste() % 2]][1]
        for _ in range(2 + zufall.naechste() % 10):
            stand = schachkern.stand(fen)
            if stand["ende"]:
                break
            legal = sorted(stand["legal"])
            fen = schachkern.stand(fen, [legal[zufall.naechste() % len(legal)]])["fen"]
        if not schachkern.stand(fen)["ende"]:
            out.append(fen)
    return out


def test_zufaellige_stellungen():
    for fen in _zufallsstellungen():
        for tiefe in (1, 2):
            _pruefen(fen, tiefe)


@pytest.mark.parametrize("stellung,tiefe", [("drei", 2), ("endspiel", 2), ("start", 2)])
def test_zufallsreihenfolgen_aendern_den_wert_nicht_aber_die_knoten(stellung, tiefe):
    st = R.Stellung.aus_fen(C.STELLUNGEN[stellung][1])
    soll = R.minimax(st, tiefe, qs="begrenzt")
    knoten = []
    for seed in range(12):
        zaehler = [0]
        assert alpha_beta(st, tiefe, -R.MATT, R.MATT, SplitMix64(seed), zaehler) == soll, seed
        knoten.append(zaehler[0])
    assert len(set(knoten)) > 1
    assert soll == schachkern.suche(C.STELLUNGEN[stellung][1], "qs,order,eval=mat", tiefe)["wert"]


def _schlaege(st):
    """{UCI: (Wert des Opfers, Wert der Umwandlung, Art des Schlägers)} für Schlagzüge und Umwandlungen."""
    out = {}
    for zug, _ in R.legale(st):
        von, nach, umw, art = zug
        if nach in st.brett or art == "ep" or umw:
            opfer = R.WERT["p"] if art == "ep" else R.WERT[st.brett[nach].lower()] if nach in st.brett else 0
            out[R.uci(zug)] = (opfer, R.WERT[umw] if umw else 0, ART[st.brett[von].lower()])
    return out


@pytest.mark.parametrize("fen", [C.STELLUNGEN["drei"][1], C.STELLUNGEN["eroeffnung"][1], C.STELLUNGEN["angriff"][1], C.ZWOELF[1],
                                 C.ZWOELF[7], "1n5k/P7/8/8/8/8/8/6K1 w - - 0 1"])
def test_schlagzuege_wertvollstes_opfer_billigster_schlaeger_zuerst(fen):
    soll = _schlaege(R.Stellung.aus_fen(fen))
    zeilen = schachkern.protokoll(fen, "qs,sort_schlag,direkt,eval=mat", 1)["zeilen"]
    erste = zeilen[:len(soll)]
    assert {z["zug"] for z in erste} == set(soll) and all(z["grund"] == "schlagzug" for z in erste)
    schluessel = [16 * opfer + umw - art for opfer, umw, art in (soll[z["zug"]] for z in erste)]
    assert schluessel == sorted(schluessel, reverse=True)
    assert all(z["grund"] == "erzeugung" for z in zeilen[len(soll):])


def test_von_hand_drei_schlagzuege():
    zeilen = schachkern.protokoll(C.STELLUNGEN["drei"][1], "qs,sort_schlag,direkt,eval=mat", 2)["zeilen"]
    # Turm mit dem Bauern, Turm mit der Dame, Läufer mit dem Bauern
    assert [z["zug"] for z in zeilen[:3]] == ["d4c5", "c1c5", "d4e5"]
