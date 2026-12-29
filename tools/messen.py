"""Rechnet die Messreihen der Demo vorab und schreibt sie nach messung/.

    python tools/messen.py                  # alles (auf einem Rechner mit 4 Threads: Größenordnung Stunde)
    python tools/messen.py stufen           # nur einzelne Teile: stufen, vertiefen, gleichheit, partien

1. stufen.json: Knoten über zwölf feste Stellungen für jede Kombination der Sortierstufen, Tiefe 4 und 5, mit den Schnitten beim
   ersten Zug.
2. vertiefen.json: schrittweises Vertiefen gegen „gleich die volle Tiefe“, Tiefe 2 bis 5.
3. gleichheit.json: an 200 Eröffnungsstellungen: liefert die Sortierung denselben Wert und denselben Zug?
4. partien.json: Partien mit gegen ohne Sortierung bei fester Knotenzahl je Zug, 200 Eröffnungen mit getauschten Farben;
   gespeichert wird je Eröffnung das Ergebnis beider Partien in halben Punkten der ersten Einstellung.

Es laufen höchstens `THREADS` Suchen oder Partien gleichzeitig.
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import schachkern  # noqa: E402

import zos_constants as C  # noqa: E402

ERGEBNIS = ROOT / "messung"
THREADS = 4


def zugfolgen() -> list[list[str]]:
    zeilen = (ERGEBNIS / "eroeffnungen_200.txt").read_text(encoding="utf-8").split("\n")
    return [z.split() for z in zeilen if z]


def eine_stufe(tiefe: int, schluessel: str, fen: str) -> dict:
    r = schachkern.suche(fen, C.einstellung_mess(schluessel), tiefe)
    s = r["statistik"]
    return {"knoten": r["knoten"], "wert": r["wert"], "zug": r["zug"], "schnitte": s["schnitte"], "erste": s["schnitte_erster"]}


def stufen(tiefen=C.STUFEN_TIEFEN) -> list[dict]:
    aufgaben = [(t, k, i) for t in tiefen for k, _, _ in C.STUFEN_MESSUNG for i in range(len(C.ZWOELF))]

    def lauf(a):
        t, k, i = a
        beginn = time.time()
        e = eine_stufe(t, k, C.ZWOELF[i])
        if time.time() - beginn > 20:
            print(f"  Tiefe {t} {k} Stellung {i}: {e['knoten']} Knoten, {time.time() - beginn:.0f} s", flush=True)
        return e

    with ThreadPoolExecutor(THREADS) as pool:
        erg = dict(zip(aufgaben, pool.map(lauf, aufgaben)))
    out = []
    for t in tiefen:
        for k, _, _ in C.STUFEN_MESSUNG:
            zeile = {"tiefe": t, "stufe": k}
            for feld in ("knoten", "wert", "zug", "schnitte", "erste"):
                zeile[feld] = [erg[(t, k, i)][feld] for i in range(len(C.ZWOELF))]
            out.append(zeile)
    return out


def vertiefen(tiefen=C.VERTIEFEN_TIEFEN) -> list[dict]:
    aufgaben = [(t, k, d, i) for t in tiefen for k in C.VERTIEFEN_STUFEN for d in (False, True) for i in range(len(C.ZWOELF))]

    def lauf(a):
        t, k, d, i = a
        r = schachkern.suche(C.ZWOELF[i], C.einstellung_mess(k, d), t)
        return r["knoten"], r["wert"]

    with ThreadPoolExecutor(THREADS) as pool:
        erg = dict(zip(aufgaben, pool.map(lauf, aufgaben)))
    out = []
    for t in tiefen:
        for k in C.VERTIEFEN_STUFEN:
            zeile = {"tiefe": t, "stufe": k}
            for d, name in ((False, "schrittweise"), (True, "direkt")):
                zeile[name] = [erg[(t, k, d, i)][0] for i in range(len(C.ZWOELF))]
                zeile[f"wert_{name}"] = [erg[(t, k, d, i)][1] for i in range(len(C.ZWOELF))]
            out.append(zeile)
    return out


def eroeffnungsstellungen() -> list[str]:
    return [schachkern.stand(C.START, z)["fen"] for z in zugfolgen()]


def gleichheit_stellung(fen: str, tiefe: int) -> dict:
    erg = {k: schachkern.suche(fen, C.einstellung_mess(k), tiefe) for k in ("keine", "alle", "alle_tt")}
    return {
        "wert_alle": erg["alle"]["wert"] == erg["keine"]["wert"], "zug_alle": erg["alle"]["zug"] == erg["keine"]["zug"],
        "wert_tt": erg["alle_tt"]["wert"] == erg["keine"]["wert"], "zug_tt": erg["alle_tt"]["zug"] == erg["keine"]["zug"],
        "knoten_keine": erg["keine"]["knoten"], "knoten_alle": erg["alle"]["knoten"], "knoten_tt": erg["alle_tt"]["knoten"],
    }


def gleichheit(tiefen=C.GLEICHHEIT_TIEFEN) -> list[dict]:
    fens = eroeffnungsstellungen()
    out = []
    with ThreadPoolExecutor(THREADS) as pool:
        for t in tiefen:
            erg = list(pool.map(lambda f: gleichheit_stellung(f, t), fens))
            out.append({"tiefe": t, "stellungen": len(fens), **{feld: sum(e[feld] for e in erg) for feld in erg[0]}})
    return out


def partien(duell: dict, eroeffnungen: list[list[str]], threads: int) -> list[str]:
    paare = schachkern.duell(duell["a"], duell["b"], eroeffnungen, duell["knoten"], threads)
    return [f"{x}{y}" for x, y in paare]


def alle_partien() -> list[dict]:
    out = []
    for duell in C.DUELLE:
        beginn = time.time()
        out.append({**duell, "paare": partien(duell, zugfolgen(), THREADS)})
        print(duell["name"], f"{time.time() - beginn:.0f} s", flush=True)
    return out


def schreibe(name: str, daten) -> None:
    text = json.dumps(daten, ensure_ascii=False, separators=(",", ":")).replace('},{', '},\n{')
    (ERGEBNIS / name).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(name, "geschrieben", flush=True)


TEILE = {"partien": alle_partien, "vertiefen": vertiefen, "gleichheit": gleichheit, "stufen": stufen}

if __name__ == "__main__":
    for teil in sys.argv[1:] or list(TEILE):
        beginn = time.time()
        schreibe(f"{teil}.json", TEILE[teil]())
        print(teil, f"fertig nach {time.time() - beginn:.0f} s", flush=True)
