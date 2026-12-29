"""Unabhängige Referenz in Python, nur für die Tests (gleiche Datei in allen Schach-Demos der Linie).

Bewusst anders gebaut als der Rechenkern: Brett als Wörterbuch {(Linie, Reihe): Figur}, jeder Zug erzeugt eine neue Stellung, Angriffe werden
Figur für Figur geprüft. Damit prüfen die Tests den Rechenkern gegen einen zweiten Rechenweg, nicht gegen sich selbst. Enthält auch volles
Minimax mit Materialzählung, die Ruhesuche (ohne jedes Abschneiden, dazu eine schnellere mit Alpha-Beta für volle Stellungen) und
einen Mattlöser."""

from __future__ import annotations

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
MATT = 30000
WERT = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 0}
_GERADE = ((1, 0), (-1, 0), (0, 1), (0, -1))
_SCHRAEG = ((1, 1), (1, -1), (-1, 1), (-1, -1))
_SPRUNG = ((1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2))


def name(feld):
    return "abcdefgh"[feld[0]] + str(feld[1] + 1)


def feld_von(text):
    return "abcdefgh".index(text[0]), int(text[1]) - 1


class Stellung:
    __slots__ = ("brett", "weiss", "rechte", "ep", "halb")

    def __init__(self, brett, weiss, rechte, ep, halb):
        self.brett, self.weiss, self.rechte, self.ep, self.halb = brett, weiss, rechte, ep, halb

    @classmethod
    def aus_fen(cls, fen):
        teile = fen.split()
        brett = {}
        for i, reihe in enumerate(teile[0].split("/")):
            x = 0
            for z in reihe:
                if z.isdigit():
                    x += int(z)
                else:
                    brett[(x, 7 - i)] = z
                    x += 1
        ep = feld_von(teile[3]) if len(teile) > 3 and teile[3] != "-" else None
        halb = int(teile[4]) if len(teile) > 4 else 0
        return cls(brett, teile[1] == "w", teile[2] if len(teile) > 2 else "-", ep, halb)

    def schluessel(self):
        return tuple(sorted(self.brett.items())), self.weiss, self.rechte, self.ep


def eigene(figur, weiss):
    return figur.isupper() == weiss


def frei(brett, von, nach):
    dx = (nach[0] > von[0]) - (nach[0] < von[0])
    dy = (nach[1] > von[1]) - (nach[1] < von[1])
    x, y = von[0] + dx, von[1] + dy
    while (x, y) != nach:
        if (x, y) in brett:
            return False
        x, y = x + dx, y + dy
    return True


def angegriffen(brett, ziel, von_weiss):
    for feld, figur in brett.items():
        if not eigene(figur, von_weiss) or feld == ziel:
            continue
        art = figur.lower()
        dx, dy = ziel[0] - feld[0], ziel[1] - feld[1]
        if art == "p":
            if dy == (1 if von_weiss else -1) and abs(dx) == 1:
                return True
        elif art == "n":
            if sorted((abs(dx), abs(dy))) == [1, 2]:
                return True
        elif art == "k":
            if max(abs(dx), abs(dy)) == 1:
                return True
        else:
            gerade = dx == 0 or dy == 0
            schraeg = abs(dx) == abs(dy)
            if ((art in "rq" and gerade) or (art in "bq" and schraeg)) and frei(brett, feld, ziel):
                return True
    return False


def koenig(brett, weiss):
    ziel = "K" if weiss else "k"
    return next((f for f, p in brett.items() if p == ziel), None)


def im_schach(st, weiss=None):
    weiss = st.weiss if weiss is None else weiss
    feld = koenig(st.brett, weiss)
    return feld is not None and angegriffen(st.brett, feld, not weiss)


def pseudo(st, rochade=True, en_passant=True):
    """Züge als (von, nach, Umwandlung, Art)."""
    b = st.brett
    if koenig(b, st.weiss) is None:
        return []
    out = []
    vor, start, letzte = (1, 1, 7) if st.weiss else (-1, 6, 0)
    for feld, figur in list(b.items()):
        if not eigene(figur, st.weiss):
            continue
        art = figur.lower()
        x, y = feld
        if art == "p":
            ziel = (x, y + vor)
            if ziel not in b:
                out += [(feld, ziel, u, "") for u in "qrbn"] if ziel[1] == letzte else [(feld, ziel, "", "")]
                zwei = (x, y + 2 * vor)
                if y == start and zwei not in b:
                    out.append((feld, zwei, "", "doppel"))
            for dx in (-1, 1):
                ziel = (x + dx, y + vor)
                if not (0 <= ziel[0] < 8 and 0 <= ziel[1] < 8):
                    continue
                if ziel in b and not eigene(b[ziel], st.weiss):
                    out += [(feld, ziel, u, "") for u in "qrbn"] if ziel[1] == letzte else [(feld, ziel, "", "")]
                elif ziel == st.ep and en_passant:
                    out.append((feld, ziel, "", "ep"))
        elif art in "nk":
            for dx, dy in (_SPRUNG if art == "n" else _GERADE + _SCHRAEG):
                ziel = (x + dx, y + dy)
                if 0 <= ziel[0] < 8 and 0 <= ziel[1] < 8 and (ziel not in b or not eigene(b[ziel], st.weiss)):
                    out.append((feld, ziel, "", ""))
            if art == "k":
                out += _rochaden(st, feld, rochade)
        else:
            richtungen = _GERADE if art == "r" else _SCHRAEG if art == "b" else _GERADE + _SCHRAEG
            for dx, dy in richtungen:
                ziel = (x + dx, y + dy)
                while 0 <= ziel[0] < 8 and 0 <= ziel[1] < 8:
                    if ziel in b:
                        if not eigene(b[ziel], st.weiss):
                            out.append((feld, ziel, "", ""))
                        break
                    out.append((feld, ziel, "", ""))
                    ziel = (ziel[0] + dx, ziel[1] + dy)
    return out


def _rochaden(st, feld, pruefen):
    b, reihe = st.brett, 0 if st.weiss else 7
    if feld != (4, reihe):
        return []
    out = []
    turm = "R" if st.weiss else "r"
    for recht, turm_x, leer, weg, ziel_x in (("K", 7, (5, 6), 5, 6), ("Q", 0, (1, 2, 3), 3, 2)):
        if (recht if st.weiss else recht.lower()) not in st.rechte or b.get((turm_x, reihe)) != turm:
            continue
        if any((x, reihe) in b for x in leer):
            continue
        if pruefen and (angegriffen(b, (4, reihe), not st.weiss) or angegriffen(b, (weg, reihe), not st.weiss)):
            continue
        out.append(((4, reihe), (ziel_x, reihe), "", "rochade"))
    return out


_ECKEN = {(4, 0): "KQ", (7, 0): "K", (0, 0): "Q", (4, 7): "kq", (7, 7): "k", (0, 7): "q"}


def ziehe(st, zug):
    von, nach, umw, art = zug
    b = dict(st.brett)
    figur = b.pop(von)
    schlag = nach in b
    if art == "ep":
        b.pop((nach[0], von[1]), None)
        schlag = True
    if art == "rochade":
        turm_von, turm_nach = ((7, von[1]), (5, von[1])) if nach[0] == 6 else ((0, von[1]), (3, von[1]))
        b[turm_nach] = b.pop(turm_von)
    b[nach] = (umw.upper() if st.weiss else umw) if umw else figur
    rechte = "".join(c for c in st.rechte if c not in _ECKEN.get(von, "") + _ECKEN.get(nach, "")) or "-"
    ep = None
    if art == "doppel":
        gegner = "p" if st.weiss else "P"
        if any(b.get((nach[0] + d, nach[1])) == gegner for d in (-1, 1)):
            ep = (von[0], (von[1] + nach[1]) // 2)
    halb = 0 if schlag or figur.lower() == "p" else st.halb + 1
    return Stellung(b, not st.weiss, rechte, ep, halb)


def legale(st, fesselung=True, rochade=True, en_passant=True):
    """(Zug, Folgestellung) für jeden erlaubten Zug. `fesselung=False`: steht der König nicht im Schach, darf auch eine gefesselte Figur ziehen."""
    schach = im_schach(st)
    out = []
    for zug in pseudo(st, rochade, en_passant):
        neu = ziehe(st, zug)
        ungeprueft = not fesselung and st.brett[zug[0]].lower() != "k" and not schach
        if ungeprueft or not im_schach(neu, st.weiss):
            out.append((zug, neu))
    return out


def uci(zug):
    return name(zug[0]) + name(zug[1]) + zug[2]


def perft(st, tiefe, **regeln):
    if tiefe == 0:
        return 1
    return sum(perft(neu, tiefe - 1, **regeln) for _, neu in legale(st, **regeln))


# ---------- Suche mit Materialzählung ----------


def material(st):
    """Aus Sicht der Seite am Zug."""
    weiss = sum(WERT[f.lower()] if f.isupper() else -WERT[f.lower()] for f in st.brett.values())
    return weiss if st.weiss else -weiss


def zu_wenig_material(st):
    leicht = 0
    for f in st.brett.values():
        if f.lower() in "prq":
            return False
        leicht += f.lower() in "nb"
    return leicht <= 1


def _remis(st, verlauf):
    # Matt geht der 50-Züge-Regel vor.
    if st.halb >= 100 and not (im_schach(st) and not legale(st)):
        return True
    if zu_wenig_material(st):
        return True
    s = st.schluessel()
    return any(verlauf[-k] == s for k in range(2, min(len(verlauf), st.halb) + 1, 2))


def ruhesuche(st, ply=0):
    """Alle Schlagfolgen (und Damenumwandlungen) bis zum Ende, „Stehenbleiben“ erlaubt, im Schach alle Züge. Ohne Abschneiden."""
    schach = im_schach(st)
    if ply >= 60:
        return material(st)
    best = None if schach else material(st)
    zuege = legale(st)
    for zug, neu in zuege:
        von, nach, umw, art = zug
        if not schach and not (nach in st.brett or art == "ep" or umw == "q"):
            continue
        if not schach and umw and umw != "q":
            continue
        wert = -ruhesuche(neu, ply + 1)
        if best is None or wert > best:
            best = wert
    if best is None:
        return -MATT + ply
    return best


def ruhesuche_begrenzt(st, alpha=-MATT, beta=MATT, ply=0):
    """Derselbe Wert wie `ruhesuche`, solange er im Fenster liegt: mit Alpha-Beta und den wertvollsten Opfern zuerst, für volle Stellungen."""
    schach = im_schach(st)
    if ply >= 60:
        return material(st)
    best = None
    if not schach:
        best = material(st)
        if best >= beta:
            return best
        alpha = max(alpha, best)
    zuege = legale(st)
    if schach and not zuege:
        return -MATT + ply
    if not schach:
        zuege = [(z, neu) for z, neu in zuege if z[2] == "q" or (z[2] == "" and (z[1] in st.brett or z[3] == "ep"))]
    zuege.sort(key=lambda paar: -WERT[st.brett.get(paar[0][1], "p").lower()])
    for _, neu in zuege:
        wert = -ruhesuche_begrenzt(neu, -beta, -alpha, ply + 1)
        if best is None or wert > best:
            best = wert
        alpha = max(alpha, wert)
        if alpha >= beta:
            break
    return best


def minimax(st, tiefe, qs=False, ply=0, verlauf=()):
    """Volles Minimax mit Materialzählung; am Rand optional die Ruhesuche."""
    if ply > 0 and _remis(st, verlauf):
        return 0
    if tiefe <= 0:
        if not qs:
            return material(st)
        return ruhesuche_begrenzt(st, ply=ply) if qs == "begrenzt" else ruhesuche(st, ply)
    zuege = legale(st)
    if not zuege:
        return -MATT + ply if im_schach(st) else 0
    davor = verlauf + (st.schluessel(),)
    return max(-minimax(neu, tiefe - 1, qs, ply + 1, davor) for _, neu in zuege)


def wurzelwerte(st, tiefe, qs=False):
    """{Zug: Wert} für jeden ersten Zug."""
    davor = (st.schluessel(),)
    return {uci(z): -minimax(neu, tiefe - 1, qs, 1, davor) for z, neu in legale(st)}


def mattzug(st, zuege_bis_matt):
    """Alle ersten Züge, die in höchstens `zuege_bis_matt` eigenen Zügen matt erzwingen."""

    def matt(s, n):
        return any(erzwingt(neu, n) for _, neu in legale(s))

    def erzwingt(s, n):
        antworten = legale(s)
        if not antworten:
            return im_schach(s)
        return n > 1 and all(matt(neu, n - 1) for _, neu in antworten)

    return [uci(z) for z, neu in legale(st) if erzwingt(neu, zuege_bis_matt)]
