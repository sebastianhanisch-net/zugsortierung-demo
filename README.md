# Zugsortierung: den richtigen Zug zuerst probieren – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-zugsortierung-demo.streamlit.app/)**

Stück der Reihe **Schachengine** („Konzepte“) für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Reihe baut eine
kleine Engine Stück für Stück auf. Hier geht es darum, die Ruhesuche billiger zu machen, ohne ihren Wert zu ändern.

## Warum dieses Problem

Die Suche kann ganze Zweige weglassen, sobald klar ist, dass sie nichts ändern (Alpha-Beta). Wie viel sie weglässt, hängt an der Reihenfolge der Züge.
**Kernfrage:** Wie viel spart es, den richtigen Zug zuerst zu probieren?

## Modell

Dieselbe Suche wie in der Ruhesuche: Materialzählung mit Ruhesuche. Die drei Stufen (Punkte 2 bis 4) ändern nur die Reihenfolge der Züge in der
Hauptsuche:

1. der beste Zug der vorigen Tiefe (an der Ausgangsstellung), mit Tabelle der für diese Stellung gemerkte Zug,
2. Schlagzüge: wertvollstes Opfer zuerst, bei gleichem Opfer der billigste Schläger,
3. Killerzüge: bis zu zwei stille Züge je Abstand zur Ausgangsstellung, die schon einen Abbruch ausgelöst haben (ältere Stufe),
4. History: stille Züge nach einem Zähler je Figur und Zielfeld.

Die Tabelle und das Vertiefen ändern mehr als die Reihenfolge: Die Tabelle verwendet Ergebnisse wieder, das Vertiefen fügt flachere Durchläufe
hinzu.

Dazu **schrittweises Vertiefen** (erst Tiefe 1, dann 2 und so weiter). Die Schlagzüge innerhalb der Ruhesuche werden in jeder Einstellung nach dem Wert
des Opfers sortiert; die Schalter wirken auf die Suche darüber.

## Methodik

- **Rechenkern** `schachkern` in Rust, derselbe wie in den anderen Stücken; die Zugliste mit dem Grund je Zug kommt aus seinem Protokoll.
- **Zweiter Rechenweg** in Python (`tests/schach_ref.py`): volles Minimax mit Ruhesuche, nur für die Tests.

## Befunde (gemessen)

Alle Knotenzahlen: Materialzählung mit Ruhesuche, schrittweises Vertiefen, zwölf feste Stellungen (vier bekannte Teststellungen, acht erspielte
Eröffnungen). „Faktor“ ist „wie viel mal weniger Knoten als ohne Sortierung“, als Median über die zwölf Stellungen; „1. Zug“ ist der Anteil der
Abbrüche der Hauptsuche, die schon der erste probierte Zug ausgelöst hat (Summe über die Stellungen).

**Welche Stufe bringt wie viel?** Tiefe 5 (Faktor auch bei Tiefe 4):

| Stufen | Knoten (Summe) | Faktor Tiefe 5 | Faktor Tiefe 4 | 1. Zug |
|---|---|---|---|---|
| keine Sortierung | 51.966.173 | 1,00 | 1,00 | 32,2 % |
| nur Schlagzüge | 1.398.706 | 3,50 | 2,04 | 82,6 % |
| nur Killerzüge | 63.077.055 | 1,42 | 1,35 | 49,8 % |
| nur History | 247.972.214 | 1,17 | 1,03 | 29,4 % |
| Schlagzüge + Killer | 1.296.505 | 4,36 | 2,62 | 83,5 % |
| Schlagzüge + History | 1.154.625 | 4,56 | 2,87 | 84,8 % |
| Killer + History | 167.128.262 | 1,36 | 1,24 | 44,4 % |
| alle drei | 1.173.862 | 4,67 | 2,75 | 84,0 % |
| alle drei + Tabelle | 592.755 | 7,11 | 3,43 | 87,8 % |

- Die Schlagzug-Stufe trägt am meisten. Neben Schlagzügen und History bringen die Killerzüge wenig (Faktor 4,67 gegen 4,56; in der Summe sogar etwas mehr
  Knoten).
- Killer und History **ohne** Schlagzug-Stufe rücken stille Züge vor die Schlagzüge. Der Median bleibt über 1, aber in der Summe braucht die Suche dann
  mehr Knoten als ganz ohne Sortierung (bei „Killer + History“ 3,2-mal so viele, davon 96 % in einer vollen Mittelspielstellung, „Kiwipete“).
- Über die Summe ist der Vorteil aller drei Stufen viel größer (44-mal) als im Median (4,67): Wenige große Stellungen bestimmen die Summe.

**Ändert die Sortierung das Ergebnis?** Den Wert nicht: In allen 84 Vergleichen ohne Tabelle bei Tiefe 5 (zwölf Stellungen, sieben Stufenkombinationen)
ist er gleich. Den **Zug** manchmal: An 200 Eröffnungsstellungen (Tiefe 4) war der Wert in 200 gleich, der Zug nur in 172; bei Gleichstand gewinnt, wer
zuerst geprüft wird. Bei Tiefe 3 sind es 200 und 174. Knoten über diese 200 Stellungen bei Tiefe 4: 5.757.600 ohne, 1.379.430 mit den drei Stufen.

**Lohnt es, erst flacher zu suchen?** Knoten beim schrittweisen Vertiefen geteilt durch Knoten der direkten Suche (Summe über die zwölf Stellungen;
in Klammern, in wie vielen Stellungen Vertiefen spart):

| Tiefe | unsortiert | drei Stufen | drei Stufen + Tabelle |
|---|---|---|---|
| 2 | 1,06 (3 von 12) | 1,25 (0 von 12) | 1,25 (0 von 12) |
| 3 | 0,32 (4 von 12) | 1,25 (0 von 12) | 1,16 (3 von 12) |
| 4 | 0,72 (5 von 12) | 1,08 (2 von 12) | 0,84 (4 von 12) |
| 5 | 0,61 (4 von 12) | 1,24 (1 von 12) | 0,77 (8 von 12) |

Ohne Tabelle kostet das Vertiefen mit den drei Stufen hier also Knoten. Mit Tabelle spart es bei Tiefe 4 und 5 in der Summe, aber nicht in jeder
Stellung. Der Wert war in allen diesen Vergleichen derselbe wie bei der direkten Suche. In den Partien unten braucht man das Vertiefen ohnehin:
Bricht die Suche an der Knotengrenze ab, gilt der Zug der letzten fertigen Tiefe.

**Was bringt die Sortierung im Spiel?** Je 200 Eröffnungen mit getauschten Farben (400 Partien), 8.000 Knoten je Zug für beide Seiten. Elo-Unterschied
aus Sicht der Seite mit Sortierung, mit 95-%-Bereich:

| Vergleich | Siege / Remis / Niederlagen | Elo |
|---|---|---|
| Materialsuche mit gegen ohne | 60 / 327 / 13 | +41 (+27 bis +55) |
| Volle Engine mit gegen ohne | 319 / 44 / 37 | +305 (+266 bis +351) |
| Ohne Kürzen und Beschneiden | 264 / 59 / 77 | +176 (+143 bis +212) |

„Volle Engine“ heißt: mit allen Suchtechniken der Reihe und der Bewertung von Hand, ohne gelernte Gewichte und Netz. Die unsortierte Seite behält
dort den Zug aus der Tabelle.
Die dritte Zeile ist dieselbe Engine ohne das Kürzen später Züge und ohne Beschneiden; das Kürzen und ein Teil des Beschneidens gehen nach dem Platz
eines Zugs in der Liste, und ohne sie ist der Vorsprung der Sortierung kleiner. Die Elo-Zahlen vergleichen zwei Einstellungen derselben Engine bei
dieser Knotenzahl; über die Spielstärke gegen Menschen oder andere Programme sagen sie nichts.

**Zum Nachrechnen:** In `6k1/8/8/2r1b3/3P4/8/8/2Q3K1 w` gibt es drei Schlagzüge. Die Schlagzug-Stufe ordnet sie d4×c5 (Turm, mit dem Bauern),
Dc1×c5 (Turm, mit der Dame), d4×e5 (Läufer, mit dem Bauern).

Alle Messreihen erzeugt `python tools/messen.py` (höchstens vier Suchen gleichzeitig); `tests/test_claims.py` prüft die Zahlen.

## Ehrliche Grenzen

- Die Knotenzahlen gelten für die Materialbewertung mit Ruhesuche, diese zwölf Stellungen und diese Tiefen; die Partien für 8.000 Knoten je Zug.
- Die Sortierung schaut nicht nach, ob sich ein Schlagzug lohnt (ein gedeckter Bauer zählt wie ein ungedeckter). Den Abtauschwert dafür zeigt das
  Stück „Beschneiden“.
- Mit Tabelle darf der Wert vom unsortierten abweichen, weil sie Ergebnisse wiederverwendet; in diesen Messungen ist es nicht vorgekommen.

## Verifikation

- **Orakel:** Bei fester Tiefe ohne Tabelle liefern alle Kombinationen der Stufen, mit und ohne Vertiefen, denselben Wert wie volles Minimax in Python,
  und der gewählte Zug ist dort gleich gut. Geprüft an ausgewählten Stellungen der App bis Tiefe 3 und an zufällig erspielten bis Tiefe 2
  (`tests/test_oracle_zugsortierung.py`). Dazu ein eigenes Alpha-Beta mit Zufallsreihenfolgen (SplitMix64) und
  die Reihenfolge der Schlagzüge gegen eine eigene Sortierung.
- **Zahlen:** Die schnellen Teile der Messreihen werden im Test neu gerechnet, die teuren stichprobenweise, einige Partien neu gespielt.
- **Oberfläche:** AppTest für jede Stellung, jedes Preset, jeden Schalter und Knopf, Spielen bis zum Ende und den Permalink.

## Quellen

- T. A. Marsland, *A Review of Game-Tree Pruning*, ICCA Journal 9(1), 1986: bei bester Reihenfolge nur der kleinste Baum (Knuth und Moore),
  Killer- und History-Heuristik (nach J. Schaeffer 1983), schrittweises Vertiefen.
- [Stockfish, movepick.cpp](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/movepick.cpp): Züge in
  Stufen (Tabellenzug, gute Schlagzüge, gute stille Züge, schlechte), mehrere History-Tabellen. Killerzüge und „Countermove“ gibt es dort nicht mehr; in
  Version 16.1 standen beide noch in dieser Datei, in 17 nicht mehr.
- Schachfiguren: Satz „cburnett“ von Colin M.L. Burnett, der Standard auf Lichess, genutzt unter BSD-Lizenz
  ([figuren/LICENSE.txt](figuren/LICENSE.txt)).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `zos_algorithm.py` | Anbindung an den Rechenkern, Zugliste |
| `zos_constants.py` | Stellungen, Regler, Presets, Messkonfigurationen |
| `zos_evaluation.py` | Verdikte, Zusammenfassung der Messreihen, Elo-Rechnung |
| `zos_presets.py`, `zos_layout.py`, `zos_visualization.py` | Permalink und Presets, fester Kopf, Diagramm |
| `schach_brett.py`, `schach_pdf.py`, `schach_wert.py` | Brett, Zugschreibweise, PDF, Werte als Text |
| `tools/messen.py`, `messung/` | Messreihen und ihre Ergebnisse |
| `figuren/` | die zwölf Figuren als SVG, mit Lizenz |
| `modul_frisch.py` | lädt geänderte Hilfsmodule in der Cloud neu |
| `tests/` | Tests, darin `schach_ref.py` als zweiter Rechenweg |

## Bewusst nicht umgesetzt

Abtauschwert für die Sortierung, weitere History-Tabellen, Countermove und eigene Stellungen als FEN. Die volle Mittelspielstellung „Kiwipete“ steht nur in
den Messungen: Mit History allein braucht sie dort schon bei Tiefe 4 12.507.149 Knoten, zu viel für die App.

## Lokal ausführen

Der Rechenkern kommt unter Linux (x86_64) als fertiges Wheel aus `requirements.txt`. Unter Windows und macOS vorher aus den Quellen des Kerns bauen
(Rust und maturin nötig).

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und Rust.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
