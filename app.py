"""Zugsortierung: den richtigen Zug zuerst probieren - interaktive Konzepte-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Dieselbe Suche (Materialzählung mit Ruhesuche), nur die Reihenfolge der Züge wechselt: Zugliste mit dem Grund je Zug, Knoten mit und ohne
Sortierung, schrittweises Vertiefen und Partien. Rechenkern: `schachkern` (Rust).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import zos_algorithm as A
import zos_constants as C
import zos_evaluation as E
from schach_brett import am_zug, brett, notation, variante_text
from schach_pdf import bericht
from schach_wert import wert_text, zahl
from zos_layout import dunkles_design, kopf_css
from zos_presets import bounds, init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params
from zos_visualization import knoten_je_zug

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Zugsortierung – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="Suche …", max_entries=400)
def _suche(start_fen, einst, tiefe, zuege):
    return A.suche(start_fen, einst, tiefe, zuege)


@st.cache_data(show_spinner="Zugliste …", max_entries=200)
def _protokoll(start_fen, einst, tiefe, zuege):
    return A.protokoll(start_fen, einst, tiefe, zuege)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in zos_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🔀 Zugsortierung: der beste Zug zuerst")
st.markdown(
    """
Die Suche einer Schachengine kann ganze Zweige weglassen, sobald klar ist, dass sie nichts ändern (**Alpha-Beta**). Wie viel sie weglässt, hängt
an der **Reihenfolge**: Kommt der gute Zug früh, ist der Rest schnell erledigt. Hier sortiert die Engine die Züge in Stufen. Schalten Sie sie
einzeln ein und zählen Sie die **Knoten**, die angesehenen Stellungen. Weiter unten: drei Experimente, **🚧 Was die Sortierung nicht kann** und die
**📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die Zugsortierung", expanded=True):
    st.markdown(
        """
Gesucht wird wie in der [Ruhesuche](https://sebastianhanisch-ruhesuche-demo.streamlit.app/): Material zählen, am Rand die Schlagzüge zu Ende
rechnen. Die drei Stufen (Punkte 2 bis 4) ändern nur, **in welcher Reihenfolge** die Züge einer Stellung probiert werden:

1. **Bester Zug der vorigen Tiefe** (an der Ausgangsstellung), mit Tabelle der **gemerkte Zug** dieser Stellung.
2. **Schlagzüge:** wertvollstes Opfer zuerst, bei gleichem Opfer der billigste Schläger.
3. **Killerzüge** (ältere Stufe): bis zu zwei stille Züge (kein Schlag, keine Umwandlung), die in einer anderen Stellung gleich weit von der
   Ausgangsstellung schon zum Abbruch geführt haben.
4. **History:** die übrigen stillen Züge, sortiert nach einem Zähler je Figur und Zielfeld. Er wächst, wenn ein solcher Zug einen Abbruch
   auslöst; Abbrüche, unter denen noch viel zu rechnen war (nahe an der Ausgangsstellung), zählen mehr.

**Schrittweises Vertiefen** heißt: erst Tiefe 1, dann 2 und so weiter bis zur gewählten Tiefe. Jeder Durchgang liefert den Zug, den der nächste
zuerst probiert, und füllt die Zähler. Die Tabelle und das Vertiefen ändern mehr als die Reihenfolge: Die Tabelle verwendet Ergebnisse wieder,
das Vertiefen fügt flachere Durchläufe hinzu.

Die Schlagzüge der **Ruhesuche** selbst werden in jeder Einstellung nach dem Wert des Opfers sortiert; die Schalter wirken auf die Suche darüber.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Stellung, Tiefe und Schalter wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    stellung = st.selectbox("Stellung", list(C.STELLUNGEN), format_func=lambda k: C.STELLUNGEN[k][0], key="stellung_select")
    tiefe = st.slider("Suchtiefe (Halbzüge)", *bounds("tiefe_slider"), key="tiefe_slider",
                      help="So viele Züge hintereinander rechnet die Hauptsuche. Ein Halbzug ist ein Zug einer Seite.")
    st.markdown("**Stufen der Sortierung**")
    schlag = st.toggle("Schlagzüge zuerst", key="schlag_toggle", help="Wertvollstes Opfer zuerst, bei gleichem Opfer der billigste Schläger.")
    killer = st.toggle("Killerzüge", key="killer_toggle", help="Ältere Stufe: stille Züge, die anderswo, gleich weit vom Start, zum Abbruch führten.")
    history = st.toggle("History", key="history_toggle", help="Stille Züge, geordnet danach, wie oft und wie tief sie schon zum Abbruch führten.")
    tt = st.toggle("Tabelle (gemerkter Zug)", key="tt_toggle",
                   help="Die Engine merkt sich je Stellung den besten Zug und das Ergebnis. Beides wirkt: Der Zug kommt zuerst, und ein "
                        "passendes Ergebnis wird wiederverwendet (mehr im Stück „Stellungen merken“).")
    st.markdown("**Ablauf**")
    vertiefen = st.toggle("Schrittweises Vertiefen", key="vertiefen_toggle", help="Erst Tiefe 1, dann 2 und so weiter. Aus: gleich die volle Tiefe.")

sync_query_params({"stellung_select": stellung, "tiefe_slider": int(tiefe), "schlag_toggle": bool(schlag), "killer_toggle": bool(killer),
                   "history_toggle": bool(history), "tt_toggle": bool(tt), "vertiefen_toggle": bool(vertiefen)})
tiefe = int(tiefe)
aktiv = schlag or killer or history

if st.session_state.get("zos_fuer") != stellung:
    st.session_state["zos_fuer"] = stellung
    st.session_state["zos_zuege"] = []
zuege = tuple(st.session_state.setdefault("zos_zuege", []))

start_fen = C.STELLUNGEN[stellung][1]
stand = A.stand(stellung, zuege)
fen = stand["fen"]
legal = stand["legal"]
ende = stand["ende"]

einst = A.einstellung(schlag, killer, history, tt, vertiefen)
lauf = None
if not ende:
    lauf = _suche(start_fen, einst, tiefe, zuege)
    liste = _protokoll(start_fen, einst, tiefe, zuege)
    referenz = _suche(start_fen, A.einstellung(False, False, False, tt, vertiefen), tiefe, zuege)


def _ziehen(zug):
    st.session_state["zos_zuege"] = [*st.session_state["zos_zuege"], zug]


def _zurueck(alle):
    st.session_state["zos_zuege"] = [] if alle else st.session_state["zos_zuege"][:-1]


# --- Brett ---------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ♞ Brett")
links, rechts = st.columns([3, 2])
with links:
    erste_drei = tuple(z["zug"] for z in liste["zeilen"][:3]) if lauf else ()
    st.plotly_chart(brett(fen, letzter=zuege[-1] if zuege else None, pfeile=erste_drei), width="stretch", key="zos_brett",
                    config={"displayModeBar": False})
    st.caption("Pfeile: die ersten drei Züge in der Reihenfolge, in der sie in der letzten Tiefe geprüft werden (1, 2, 3).")
with rechts:
    st.markdown(f"**Am Zug:** {am_zug(fen)}" + (" · **Schach!**" if stand["schach"] else ""))
    if ende:
        st.info({
            "matt": "**Schachmatt.**",
            "patt": "**Patt** – remis.",
            "50": "**50-Züge-Regel** – remis.",
            "dreifach": "**Dreimal dieselbe Stellung** – remis.",
            "material": "**Zu wenig Material** – remis.",
        }[ende])
    else:
        zug = lauf["zug"]
        st.markdown(f"**Die Engine würde spielen:** {notation(fen, zug)}")
        st.button("Engine zieht diesen Zug", on_click=_ziehen, args=(zug,), width="stretch", key="zos_engine", type="primary")
        eigener = st.selectbox("Oder selbst ziehen", sorted(legal), format_func=lambda z: notation(fen, z), key=f"zos_zugwahl_{stellung}_{len(zuege)}")
        st.button("Ziehen", on_click=_ziehen, args=(eigener,), width="stretch", key="zos_ziehen")
    b1, b2 = st.columns(2)
    b1.button("Zug zurück", on_click=_zurueck, args=(False,), disabled=not zuege, width="stretch", key="zos_zurueck")
    b2.button("Von vorn", on_click=_zurueck, args=(True,), disabled=not zuege, width="stretch", key="zos_vorn")
    if zuege:
        st.caption("Gespielt: " + " · ".join(variante_text(start_fen, list(zuege))))

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown(f"## 🎯 Knoten bei Tiefe {tiefe}")
if ende:
    st.info("Die Partie ist zu Ende; „Zug zurück“ oder „Von vorn“ setzt die Suche fort.")
else:
    namen = E.grund_namen(tt)
    k1, k2, k3 = st.columns(3)
    k1.metric("Knoten mit Ihrer Auswahl", zahl(lauf["knoten"]))
    k2.metric("Knoten ohne Sortierstufen", zahl(referenz["knoten"]), help="Schlagzüge, Killer und History aus, Tabelle und Vertiefen wie gewählt.")
    k3.metric("Abbrüche beim ersten Zug", E.prozent(E.anteil_erster(lauf["statistik"])),
              help="Anteil der Abbrüche in der Hauptsuche, die schon der zuerst probierte Zug ausgelöst hat.")
    w1, w2 = st.columns(2)
    w1.metric("Bester Zug", notation(fen, lauf["zug"]))
    w2.metric("Erwarteter Wert", wert_text(lauf["wert"]))

    st.markdown("### 📋 Züge in Prüfreihenfolge")
    zeilen = liste["zeilen"]
    ergebnisse = A.ergebnis_je_zeile(zeilen)
    tabelle = [{"Nr.": i + 1, "Zug": notation(fen, z["zug"]), "Vorrang": namen[z["grund"]], "Ergebnis": E.ergebnis_text(art, wert),
                "Knoten": zahl(z["knoten"])} for i, (z, (art, wert)) in enumerate(zip(zeilen, ergebnisse))]
    st.dataframe(tabelle, hide_index=True, width="stretch", height=min(420, 36 * len(tabelle) + 38))
    st.caption("„Vorrang“: warum der Zug an diesem Platz steht; „kein Vorrang“ heißt Reihenfolge der Zugerzeugung. „höchstens“: Die Suche hat nur "
               "gezeigt, dass der Zug nicht besser ist als der bis dahin beste. „Knoten“: nur die letzte Tiefe, oben sind alle Tiefen gezählt.")
    st.plotly_chart(
        knoten_je_zug([t["Zug"] for t in tabelle], [z["knoten"] for z in zeilen], [z["grund"] for z in zeilen], namen),
        width="stretch", key="zos_knoten", config={"displayModeBar": False},
    )

    pdf_zeilen = [f"Stellung: {C.STELLUNGEN[stellung][0]}", f"FEN: {fen}", f"Tiefe: {tiefe}",
                  f"Schlagzüge: {'an' if schlag else 'aus'}, Killer: {'an' if killer else 'aus'}, History: {'an' if history else 'aus'}, "
                  f"Tabelle: {'an' if tt else 'aus'}, Vertiefen: {'an' if vertiefen else 'aus'}",
                  f"Bester Zug: {notation(fen, lauf['zug'])}, Wert {wert_text(lauf['wert'])}",
                  f"Knoten: {zahl(lauf['knoten'])}; ohne Sortierstufen: {zahl(referenz['knoten'])}"]
    st.download_button(
        "📄 Zugliste als PDF",
        data=lambda: bericht("Zugsortierung", fen, pdf_zeilen, ["Nr.", "Zug", "Vorrang", "Ergebnis", "Knoten"],
                             [[str(t["Nr."]), t["Zug"], t["Vorrang"], t["Ergebnis"], t["Knoten"]] for t in tabelle]),
        file_name="zugsortierung.pdf", mime="application/pdf", key="zos_pdf",
    )

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie viel spart der richtige Zug zuerst?")
if ende:
    st.info("Am Ende einer Partie gibt es nichts zu suchen.")
else:
    art, text = E.verdikt(lauf["knoten"], referenz["knoten"], aktiv, lauf["wert"], referenz["wert"], notation(fen, lauf["zug"]),
                          notation(fen, referenz["zug"]), tt)
    getattr(st, art)(text)
    anderer = _suche(start_fen, A.einstellung(schlag, killer, history, tt, not vertiefen), tiefe, zuege)
    schrittweise, direkt = (lauf, anderer) if vertiefen else (anderer, lauf)
    art, text = E.verdikt_vertiefen(schrittweise["knoten"], direkt["knoten"], tiefe)
    getattr(st, art)(text)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment: Welche Stufe bringt wie viel?")
stufen = E.lade("stufen.json")
tief = max(C.STUFEN_TIEFEN)
flach = min(C.STUFEN_TIEFEN)
zeilen_tief, zeilen_flach = E.stufen_zeilen(stufen, tief), E.stufen_zeilen(stufen, flach)
st.caption("Knoten über zwölf feste Stellungen, mit schrittweisem Vertiefen; vorab gerechnet (tools/messen.py).")
st.dataframe(
    [{"Stufen": name, "Knoten": zahl(zeilen_tief[k]["summe"]), f"Faktor T{tief}": E.komma(zeilen_tief[k]["median"], 2),
      f"Faktor T{flach}": E.komma(zeilen_flach[k]["median"], 2), "1. Zug": E.prozent(zeilen_tief[k]["anteil"])} for k, name, _ in C.STUFEN_MESSUNG],
    hide_index=True, width="stretch",
)
st.caption(f"„Knoten“: Summe über die Stellungen bei Tiefe {tief}. „Faktor“: wie viel mal weniger Knoten als ohne Sortierung, Median über die "
           f"Stellungen, bei Tiefe {tief} und {flach}. „1. Zug“: Anteil der Abbrüche (Tiefe {tief}) beim ersten probierten Zug.")
art, text = E.verdikt_stufen(zeilen_tief, tief)
getattr(st, art)(text)
gleich, von = E.werte_gleich(stufen, tief)
g = E.lade("gleichheit.json")[-1]
st.caption(f"Der Wert ohne Tabelle stimmt bei Tiefe {tief} in {gleich} von {von} Vergleichen (Stellung und Stufen) mit dem unsortierten überein. "
           f"An {g['stellungen']} Eröffnungsstellungen (Tiefe {g['tiefe']}, alle drei Stufen): gleicher Wert in {g['wert_alle']}, gleicher Zug in "
           f"{g['zug_alle']}; in den übrigen ist es ein anderer, gleich bewerteter Zug.")

st.subheader("🔬 Experiment: Lohnt es, erst flacher zu suchen?")
vz = E.vertiefen_zeilen(E.lade("vertiefen.json"))
st.caption("Knoten beim schrittweisen Vertiefen (alle Tiefen gezählt) geteilt durch Knoten bei direkter Suche in der Zieltiefe; vorab "
           "gerechnet (tools/messen.py).")
st.dataframe(
    [{"Tiefe": z["tiefe"], **{kopf: f"{E.komma(z[k], 2)} ({z[f'{k}_spart']} von 12)" for k, kopf in
                              (("keine", "Unsortiert"), ("alle", "Drei Stufen"), ("alle_tt", "Mit Tabelle"))}} for z in vz],
    hide_index=True, width="stretch",
)
st.caption("Erste Zahl: Verhältnis der Summen über die zwölf Stellungen, unter 1 spart das Vertiefen. In Klammern: in wie vielen Stellungen es "
           "spart. „Mit Tabelle“: drei Stufen und Tabelle.")
art, text = E.verdikt_vertiefen_mess(vz)
getattr(st, art)(text)
st.caption("Bei fester Knotenzahl je Zug, wie in den Partien unten, hat das Vertiefen noch einen Zweck: Bricht die Suche ab, gilt der Zug "
           "der letzten fertigen Tiefe.")

st.subheader("🔬 Experiment: Was bringt die Sortierung im Spiel?")
duelle = E.lade("partien.json")
st.caption("Je 200 Eröffnungen mit getauschten Farben (400 Partien), feste Knotenzahl je Zug für beide Seiten; vorab gerechnet (tools/messen.py).")
tabelle = []
for d in duelle:
    b = E.bilanz(d["paare"])
    tabelle.append({"Engine": d["name"], "Elo": f"{b['elo']:+.0f}", "95-%-Bereich": f"{b['von']:+.0f} bis {b['bis']:+.0f}",
                    "S / R / N": f"{b['siege']} / {b['remis']} / {b['niederlagen']}"})
st.dataframe(tabelle, hide_index=True, width="stretch")
st.caption(f"Jeweils mit gegen ohne Sortierung, {zahl(duelle[0]['knoten'])} Knoten je Zug; S / R / N: Siege, Remis, Niederlagen der Seite mit "
           "Sortierung. „Volle Engine“: mit allen Suchtechniken der Reihe und der Bewertung von Hand; die dritte Zeile ist sie "
           "ohne das Kürzen später Züge und ohne Beschneiden. "
           "Dort behält auch die unsortierte Seite den Zug aus der Tabelle. Unterschiede zwischen zwei Einstellungen "
           "derselben Engine, keine Angabe zur Spielstärke gegen Menschen oder andere Programme.")
art, text = E.verdikt_partien(duelle)
getattr(st, art)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Was die Sortierung nicht kann")
st.markdown(
    """
| Grenze | Was passiert | Wer setzt an |
|---|---|---|
| **Kein besserer Wert** | Ohne Tabelle ändert die Reihenfolge den Wert bei fester Tiefe nicht; bei Gleichstand kann ein anderer Zug gewinnen | tiefer suchen |
| **Stufen ohne Schlagzüge** | Killer oder History allein rücken stille Züge vor die Schlagzüge (Preset „Grenze: History allein“) | Schlagzugstufe dazu |
| **Grobe Rangfolge** | Ein gedeckter Bauer zählt für die Reihenfolge wie ein ungedeckter; ob der Abtausch sich lohnt, prüft diese Sortierung nicht | Abtauschwert (Stück **Beschneiden**) |
| **Doppelte Arbeit** | Ohne Tabelle kann dieselbe Stellung, auf zwei Wegen erreicht, noch einmal gerechnet werden | Stück **Stellungen merken** |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Alpha-Beta** (Negamax): Der Wert einer Stellung $s$ im Fenster $(\alpha, \beta)$ ist der beste Wert $-V(z(s))$ über die Züge $z$; sobald ein Zug
$\ge \beta$ liefert, bricht die Suche ab. Gegeben: Stellung, Tiefe $D$, Materialbewertung mit Ruhesuche. Gesucht: Wert und Zug.

Bei bester Reihenfolge in jeder Stellung besucht die Suche nur den **kleinsten Baum** (Knuth und Moore), bei $W$ Zügen je Stellung mit
$$W^{\lceil D/2 \rceil} + W^{\lfloor D/2 \rfloor} - 1$$
Endstellungen statt $W^D$. Die Sortierung nähert sich dem an: Schlüssel je Zug $k(z)$, absteigend sortiert, bei Gleichstand bleibt die
Erzeugungsreihenfolge:

| Zug | Schlüssel |
|---|---|
| gemerkter bzw. voriger bester Zug | über allen |
| Schlagzug oder Umwandlung | $100\,000\,000 + 16 \cdot \text{Wert(Opfer)} + \text{Wert(Umwandlung)} - \text{Art(Schläger)}$ |
| Killer 1, Killer 2 | $90\,000\,000$, $80\,000\,000$ |
| übrige stille Züge | $h(\text{Figur}, \text{Zielfeld})$: wächst um $\text{Resttiefe}^2$, wenn der Zug einen Abbruch auslöst |

Art(Schläger): Bauer 1, Springer 2, Läufer 3, Turm 4, Dame 5, König 6. Ohne die Schlagzug-Stufe haben Schlagzüge den Schlüssel 0; ohne die
Killer-Stufe zählt für Killerzüge der History-Zähler, sofern er an ist. Stille Züge ohne beides haben den Schlüssel 0.

**Stockfish** ([movepick.cpp](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/movepick.cpp)) wählt
die Züge in Stufen: Zug aus der Tabelle, gute Schlagzüge, gute stille Züge, dann die schlechten, geordnet mit mehreren History-Tabellen. **Killerzüge**
und den verwandten „Countermove“ gibt es dort nicht mehr; in Version 16.1 standen beide noch in dieser Datei, in 17 nicht mehr.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
