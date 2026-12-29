"""PDF-Bericht mit Brett, Einstellungen und Tabelle (gleiche Datei in allen Schach-Demos der Linie)."""

from __future__ import annotations

from fpdf import FPDF

from schach_brett import figur_datei, lies_fen

_ERSATZ = {"–": "-", "—": "-", "„": '"', "“": '"', "”": '"', "’": "'", "…": "...", "→": "->", "≥": ">=", "≤": "<=", "−": "-"}


def klartext(text: str) -> str:
    """Die eingebauten PDF-Schriften kennen nur Latin-1."""
    for alt, neu in _ERSATZ.items():
        text = text.replace(alt, neu)
    return text.encode("latin-1", "replace").decode("latin-1")


def bericht(titel: str, fen: str, zeilen: list[str], kopf: list[str], tabelle: list[list[str]]) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.multi_cell(0, 8, klartext(titel), new_x="LMARGIN", new_y="NEXT")
    _brett(pdf, fen, x=12, y=pdf.get_y() + 3, kante=8)
    pdf.set_y(pdf.get_y() + 8 * 8 + 12)
    pdf.set_font("Helvetica", "", 10)
    for zeile in zeilen:
        pdf.multi_cell(0, 5.5, klartext(zeile), new_x="LMARGIN", new_y="NEXT")
    if tabelle:
        pdf.ln(3)
        breite = 186 / len(kopf)
        pdf.set_font("Helvetica", "B", 9)
        for eintrag in kopf:
            pdf.cell(breite, 6, klartext(eintrag), border=1)
        pdf.ln()
        pdf.set_font("Helvetica", "", 9)
        for reihe in tabelle:
            for eintrag in reihe:
                pdf.cell(breite, 5.5, klartext(str(eintrag)), border=1)
            pdf.ln()
    pdf.set_font("Helvetica", "I", 8)
    pdf.ln(3)
    pdf.multi_cell(0, 4.5, klartext("Sebastian Hanisch – https://sebastianhanisch.net"), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def _brett(pdf: FPDF, fen: str, x: float, y: float, kante: float) -> None:
    """Brett mit denselben Figuren wie am Bildschirm."""
    figuren = lies_fen(fen)
    for linie in range(8):
        for reihe in range(8):
            px, py = x + linie * kante, y + (7 - reihe) * kante
            pdf.set_fill_color(*((240, 217, 181) if (linie + reihe) % 2 else (181, 136, 99)))
            pdf.rect(px, py, kante, kante, style="F")
            figur = figuren.get(f"{'abcdefgh'[linie]}{reihe + 1}")
            if figur is None:
                continue
            pdf.set_fill_color(0, 0, 0)  # SVG-Pfade ohne Angabe sind schwarz; fpdf2 nähme sonst die Feldfarbe
            pdf.image(str(figur_datei(figur)), x=px, y=py, w=kante, h=kante)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 8)
    for i in range(8):
        pdf.set_xy(x + i * kante, y + 8 * kante)
        pdf.cell(kante, 4, "abcdefgh"[i], align="C")
        pdf.set_xy(x - 4, y + (7 - i) * kante)
        pdf.cell(4, kante, str(i + 1), align="C")
