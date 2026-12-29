"""Stellungen, Regler-Grenzen, Presets, Messkonfigurationen und Partie-Einstellungen der Demo „Zugsortierung“."""

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

# Schlüssel -> (Anzeigename, FEN)
STELLUNGEN = {
    "angriff": ("Offene Eröffnung", "r1b1kb1r/pppp1pp1/2n4n/4p1qp/1P3N2/2P3P1/P2PPP1P/RNBQKB1R w KQkq - 1 1"),
    "eroeffnung": ("Abtausch in der Eröffnung", "r2qkb1r/ppp2ppp/2n2n2/3pp1B1/2B1P1b1/3P1N2/PPP2PPP/RN1QK2R w KQkq - 0 1"),
    "mittelspiel": ("Ruhiges Mittelspiel", "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10"),
    "drei": ("Drei Schlagzüge (zum Nachrechnen)", "6k1/8/8/2r1b3/3P4/8/8/2Q3K1 w - - 0 1"),
    "start": ("Startstellung", START),
    "endspiel": ("Turmendspiel mit Bauern", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"),
}

# Zwölf feste Stellungen für die Messungen (dieselben wie in den anderen Stücken): vier bekannte Teststellungen, acht erspielte Eröffnungen.
ZWOELF = (
    START,
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
    STELLUNGEN["endspiel"][1],
    STELLUNGEN["mittelspiel"][1],
    "rnb1kbn1/pp1ppppr/1q6/7p/2pNP2P/5P2/PPPP2P1/RNBQKB1R w KQq - 3 1",
    "rnbqkbnr/1pppp3/p4p2/5Ppp/2P5/1P6/P2PP1PP/RNBQKBNR w KQkq - 0 1",
    "rnbqkbn1/ppp1p1pr/3p1p2/1P5p/8/P1P2N2/3PPPPP/RNBQKB1R w KQq - 0 1",
    "rn1qkbnr/pb1pppp1/2p4p/7Q/1pP1P2P/N7/PP1P1PP1/R1B1KBNR w KQkq - 2 1",
    "1rbqkbnr/ppp3pp/2n5/3ppp2/7P/1P4P1/P1PPPP1R/RNBQKBN1 w Qk - 1 1",
    "rnb1kbnr/pppp1pp1/4p2p/8/1P1q4/P2P2PN/2P1PP1P/RNBQKB1R w KQkq - 1 1",
    STELLUNGEN["angriff"][1],
    "rnbqkbnr/1p3pp1/p1ppp2p/7P/6P1/1PP5/P2PPP2/RNBQKBNR w KQkq - 0 1",
)

TIEFE_MIN, TIEFE_MAX, TIEFE_STANDARD = 1, 4, 4

# Grundeinstellung: Materialzählung mit Ruhesuche wie in der Ruhesuche-Demo; dazu die wählbaren Stufen.
STUFEN_WOERTER = {"schlag": "sort_schlag", "killer": "sort_killer", "history": "sort_history"}

# Messreihe „Stufen“: (Schlüssel, Anzeigename, zusätzliche Einstellungswörter)
STUFEN_MESSUNG = (
    ("keine", "keine Sortierung", ""),
    ("schlag", "nur Schlagzüge", "sort_schlag"),
    ("killer", "nur Killerzüge", "sort_killer"),
    ("history", "nur History", "sort_history"),
    ("schlag_killer", "Schlagzüge + Killer", "sort_schlag,sort_killer"),
    ("schlag_history", "Schlagzüge + History", "sort_schlag,sort_history"),
    ("killer_history", "Killer + History", "sort_killer,sort_history"),
    ("alle", "alle drei", "order"),
    ("alle_tt", "alle drei + Tabelle", "order,tt"),
)
STUFEN_TIEFEN = (4, 5)
VERTIEFEN_STUFEN = ("keine", "alle", "alle_tt")
VERTIEFEN_TIEFEN = (2, 3, 4, 5)
GLEICHHEIT_TIEFEN = (3, 4)


def einstellung_mess(schluessel: str, direkt: bool = False) -> str:
    woerter = next(w for k, _, w in STUFEN_MESSUNG if k == schluessel)
    return ",".join(x for x in ("qs", woerter, "direkt" if direkt else "", "eval=mat") if x)


VOLL = "qs,order,tt,pvs,asp,nmp,lmr,chk,prune,see,eval=full,ttbits=16"      # alle Suchtechniken der Reihe, Bewertung von Hand
OHNE_KUERZEN = "qs,order,tt,pvs,asp,nmp,chk,see,eval=full,ttbits=16"        # volle Engine ohne späte Züge kürzen und Beschneiden
DUELLE = (
    {"kurz": "material", "name": "Materialsuche", "a": "qs,order,eval=mat,ttbits=16", "b": "qs,eval=mat,ttbits=16", "knoten": 8000},
    {"kurz": "voll", "name": "Volle Engine", "a": VOLL, "b": VOLL.replace("order,", ""), "knoten": 8000},
    {"kurz": "ohne_kuerzen", "name": "Ohne Kürzen und Beschneiden", "a": OHNE_KUERZEN, "b": OHNE_KUERZEN.replace("order,", ""), "knoten": 8000},
)

PRESETS = {
    "Alle Stufen (Voreinstellung)": {"stellung": "angriff", "tiefe": 4, "schlag": True, "killer": True, "history": True, "tt": False, "vertiefen": True},
    "Dieselbe Stellung unsortiert": {"stellung": "angriff", "tiefe": 4, "schlag": False, "killer": False, "history": False, "tt": False, "vertiefen": True},
    "Drei Schlagzüge zum Nachrechnen": {"stellung": "drei", "tiefe": 2, "schlag": True, "killer": False, "history": False, "tt": False, "vertiefen": False},
    "Grenze: History allein": {"stellung": "mittelspiel", "tiefe": 4, "schlag": False, "killer": False, "history": True, "tt": False, "vertiefen": True},
    "Ohne schrittweises Vertiefen": {"stellung": "angriff", "tiefe": 4, "schlag": True, "killer": True, "history": True, "tt": False, "vertiefen": False},
}
PRESET_HELP = {
    "Alle Stufen (Voreinstellung)": "Schlagzüge, Killerzüge und History sortieren; die Suche vertieft schrittweise.",
    "Dieselbe Stellung unsortiert": "Alle drei Stufen aus: dieselbe Antwort, viel mehr Knoten.",
    "Drei Schlagzüge zum Nachrechnen": "Nur die Schlagzug-Stufe: wertvollstes Opfer zuerst, bei gleichem Opfer der billigste Schläger.",
    "Grenze: History allein": "Ohne die Schlagzug-Stufe stehen History-Züge vor den Schlagzügen: hier mehr Knoten als ganz ohne Sortierung.",
    "Ohne schrittweises Vertiefen": "Gleich die volle Tiefe: in dieser Stellung mehr Knoten als schrittweise.",
}
