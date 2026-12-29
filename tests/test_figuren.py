"""Figuren: die zwölf Lichess-Dateien sind da, jede steht am richtigen Feld, und das PDF zeichnet sie."""

import base64
from pathlib import Path

from schach_brett import brett, figur_datei, lies_fen, mitte
from schach_pdf import bericht

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def test_zwoelf_figuren_und_lizenz():
    for figur in "KQRBNPkqrbnp":
        assert figur_datei(figur).read_text(encoding="utf-8").startswith("<svg")
    lizenz = (figur_datei("K").parent / "LICENSE.txt").read_text(encoding="utf-8")
    assert "Colin M.L. Burnett" in lizenz and "BSD" in lizenz


def test_jede_figur_steht_als_bild_auf_ihrem_feld():
    bilder = brett(START).layout.images
    assert len(bilder) == 32
    gesehen = {}
    for b in bilder:
        inhalt = base64.b64decode(b.source.split(",", 1)[1])
        gesehen[(b.x + 0.5, b.y - 0.5)] = inhalt
    for feld, figur in lies_fen(START).items():
        assert gesehen[mitte(feld)] == figur_datei(figur).read_bytes(), feld


def test_pdf_mit_figuren():
    pdf = bericht("Titel", START, ["Zeile"], [], [])
    assert pdf.startswith(b"%PDF") and len(pdf) > 5000
