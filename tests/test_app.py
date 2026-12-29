"""AppTest: Standard, jedes Preset, jede Stellung, jeder Knopf, Ziehen, Spielende, Permalink."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import zos_algorithm as A
import zos_constants as C
from schach_brett import notation
from schach_wert import wert_text

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**adresse) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in adresse.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    return at


def _werte(at):
    return {m.label: m.value for m in at.metric}


def _zugliste(at):
    return next(d.value for d in at.dataframe if "Vorrang" in d.value.columns)


def test_start_zeigt_knoten_mit_und_ohne_sortierung():
    at = _app()
    w = _werte(at)
    mit, ohne = (int(w[k].replace(".", "")) for k in ("Knoten mit Ihrer Auswahl", "Knoten ohne Sortierstufen"))
    assert mit < ohne
    assert any("genügen" in s.value for s in at.success)
    tabelle = _zugliste(at)
    assert tabelle["Vorrang"].iloc[0] == "vorige Tiefe" and "Schlagzug" in set(tabelle["Vorrang"])
    assert list(tabelle["Nr."]) == list(range(1, len(tabelle) + 1))


def test_ohne_stufen_ist_der_vergleichsfall():
    at = _app()
    at.sidebar.button(key="preset_Dieselbe Stellung unsortiert").click().run()
    w = _werte(at)
    assert w["Knoten mit Ihrer Auswahl"] == w["Knoten ohne Sortierstufen"]
    assert any("Vergleichsfall" in i.value for i in at.info)


def test_grenze_history_allein_warnt():
    at = _app()
    at.sidebar.button(key="preset_Grenze: History allein").click().run()
    assert any("schadet" in w.value for w in at.warning)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_jede_stellung_laeuft(stellung):
    at = _app()
    at.sidebar.selectbox(key="stellung_select").set_value(stellung).run()
    assert not at.exception


@pytest.mark.parametrize("tiefe", [C.TIEFE_MIN, C.TIEFE_MAX])
def test_tiefe_an_den_grenzen(tiefe):
    assert _app(tiefe=str(tiefe), pos="endspiel", tt="1")


@pytest.mark.parametrize("schalter", ["schlag_toggle", "killer_toggle", "history_toggle", "tt_toggle", "vertiefen_toggle"])
def test_jeder_schalter_laeuft(schalter):
    at = _app()
    regler = at.sidebar.toggle(key=schalter)
    regler.set_value(not regler.value).run()
    assert not at.exception


def test_mit_tabelle_heisst_der_erste_zug_tabellenzug():
    at = _app(tt="1")
    assert _zugliste(at)["Vorrang"].iloc[0] == "Tabellenzug"


def test_jeder_knopf_im_hauptbereich_laeuft():
    anzahl = len(_app().main.button)
    for i in range(anzahl):
        at = _app()
        if at.main.button[i].disabled:
            continue
        at.main.button[i].click().run()
        assert not at.exception


def test_engine_zieht_und_zurueck():
    at = _app()
    at.button(key="zos_engine").click().run()
    assert any("Gespielt:" in c.value for c in at.caption)
    at.button(key="zos_zurueck").click().run()
    assert not any("Gespielt:" in c.value for c in at.caption)


def test_eigener_zug():
    at = _app(pos="drei", tiefe="2")
    wahl = at.main.selectbox[0]
    wahl.set_value("d4c5").run()
    at.button(key="zos_ziehen").click().run()
    assert any("d4×c5" in c.value for c in at.caption) and not at.exception


def test_die_suche_kennt_die_gespielten_zuege():
    """Nach dieser Folge kann Schwarz eine frühere Stellung wiederholen (remis); aus der Stellung allein ist das nicht zu sehen."""
    folge = ("c1a1", "c5a5", "a1c1", "a5c5", "c1a1")
    fen = A.stand("drei", folge)["fen"]
    einst = A.einstellung(True, True, True, False, True)
    mit, ohne = A.suche(C.STELLUNGEN["drei"][1], einst, 2, folge), A.suche(fen, einst, 2)
    assert mit["wert"] == 0 and ohne["wert"] < 0 and mit["zug"] != ohne["zug"]
    at = _app(pos="drei", tiefe="2")
    at.session_state["zos_zuege"] = list(folge)
    at.run()
    assert not at.exception and any(notation(fen, mit["zug"]) in m.value for m in at.markdown if "würde spielen" in m.value)
    assert _werte(at)["Erwarteter Wert"] == wert_text(0)
    # Die Zugliste rechnet mit derselben Vorgeschichte wie das Ergebnis oben: der wiederholende Zug steht dort mit Remis.
    zeilen = A.protokoll(C.STELLUNGEN["drei"][1], einst, 2, folge)["zeilen"]
    assert dict(zip((z["zug"] for z in zeilen), A.ergebnis_je_zeile(zeilen)))[mit["zug"]][1] == 0


def test_bis_zum_spielende():
    at = _app(pos="drei", tiefe="1")
    for _ in range(80):
        if not at.metric:
            break
        at.button(key="zos_engine").click().run()
        assert not at.exception
    assert not at.metric and any("remis" in i.value or "Schachmatt" in i.value for i in at.info)
    at.button(key="zos_vorn").click().run()
    assert at.metric


def test_permalink_begrenzt_und_uebergeht_unsinn():
    at = _app(tiefe="99", pos="gibtsnicht", killer="vielleicht", history="0")
    assert at.sidebar.slider(key="tiefe_slider").value == C.TIEFE_MAX
    assert at.sidebar.selectbox(key="stellung_select").value == "angriff"  # unbekannte Stellung: Standardwert
    assert at.sidebar.toggle(key="killer_toggle").value is True
    assert at.sidebar.toggle(key="history_toggle").value is False


def test_modul_frisch_vor_und_nach_den_hilfsimporten():
    import ast
    from pathlib import Path

    app = Path(APP)
    importe, aufrufe = [], []
    for k in ast.parse(app.read_bytes()).body:
        if isinstance(k, ast.Expr) and ast.unparse(k.value) == "modul_frisch.aktualisieren(__file__)":
            aufrufe.append(k.lineno)
        elif isinstance(k, (ast.Import, ast.ImportFrom)):
            namen = [a.name for a in k.names] if isinstance(k, ast.Import) else [k.module]
            if any(n != "modul_frisch" and (app.parent / f"{n}.py").is_file() for n in namen):
                importe.append((k.lineno, k.end_lineno))
    assert importe and aufrufe and min(aufrufe) < importe[0][0] and max(aufrufe) > importe[-1][1]
