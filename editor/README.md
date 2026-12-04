# Graph-Editor

Objekte anlegen, verknüpfen und erkunden. Nur Standardbibliothek.

    python editor/editor.py            # http://127.0.0.1:8765/
    python editor/editor.py --bestand ~/meine_daten --port 9000

Der Bestand liegt in `editor/bestand/` (nicht im Git). Dunkles Design.

**Startseite ist der Fertigungsatlas** (`atlas.html`, dunkles Desktop-Design:
dichte Tabelle, Werkzeug- und Statusleiste, Kontextmenü, verschiebbare
Bereiche): links Primär (Organisation: Plant ›
Equipment, Ort: Raum › Equipment, Prozesse: Prozess › Schritt, oder ein beliebiges Objekt), oben Sekundär
(welcher Typ als Zeilen), in der Mitte die Tabelle mit eigenen und abgeleiteten
Spalten, rechts die Eigenschaften (Kopfkarte, Reiter Eigenschaften |
Beziehungen | Notiz) zum Pflegen und Zuordnen. Tabellenlayouts sind
Varianten je Typ und liegen beim Bestand (`layouts.json`). **Produkte:**
Endprodukt ▸ Komponenten links; bei einem Material als Bereich **Herkunft |
Verwendung** entlang des Materialflusses (`Editor.fluss`: Input/Output der
Schritte und Ablauf ohne Schleifen, Einstellungen unter `fluss` in
`regeln.json`). **Import:** eine
Tabelle aus Sheets oder Excel einfügen (＋ Neu ▾ oder Strg V auf der Seite),
Spalten zuordnen, prüfen, übernehmen — Schlüssel ist die ID, alles oder nichts
(`Editor.importieren`); die Zuordnung je Spaltenname merkt sich `importe.json`. Bedienung und
Beispiele: `ANWENDUNG.md`.

Was zu einem Objekt gehört, rechnet der Server aus dem Modell
(`Editor.bereich`): alle erlaubten Wege bis drei Schritte (Software erreicht
so über das gesteuerte Equipment Schritt und Prozess), jeder Schritt ein
flatgraph-`get_connected`. Die abgeleiteten Spalten (`spalten`) nehmen je
Zieltyp den kürzesten Weg. **Ablauf** eines Prozesses: `Editor.ablauf` und
`ablauf_speichern` (Liste mit Probelauf, alles oder nichts). Die Linien im
Ablauf führt `editor/routing.js`, eine kleine Routing-Engine ohne Wissen über
Prozesse: Kästen und Verbindungen mit Austritts- und Eintrittsseite hinein,
rechtwinklige Linien (nie durch einen Kasten, gerade wo die Kästen sich
gegenüberstehen, parallele Linien auf getrennten Spuren) und freie Plätze für
Beschriftungen heraus. Test: `node tests/test_routing.js`.
Was aus Schritten, Pfeilen und Material folgt — Reihenfolge, Start und Ende,
Befunde, Nachbarprozesse, Herkunft und Verwendung, die Eingabeliste —
entscheidet `editor/prozesslogik.py` nach sechs Regeln (siehe `ANWENDUNG.md`),
ohne Datenbank und für sich getestet: `python tests/test_prozesslogik.py`.
Editor und Oberfläche rechnen das nicht selbst nach. Gleich kurze Wege mit verschiedener Beziehung (Material als
Input und als Output) werden getrennte Spalten.

**Datenmodell:** `editor/modell.json` (JSON-Schema mit `*Node`-Typen und
`Edge_*`-Definitionen) gibt Typen, Felder, Auswahlwerte, deutsche Bezeichnungen
(`title`) und **die erlaubten Beziehungen zwischen den Typen** vor. Referenz ist
`editor/datenmodell.pdf`; `tests/test_editor.py` vergleicht die 22 Typpaare und
die Attribute wörtlich damit. **Eine bewusste Abweichung** (28.10.2026): der Raum
hängt am Equipment („Equipment steht in Raum“ statt „Plant steht in Raum“), wie
in SAP; die Räume einer Plant ergeben sich über ihre Equipments. Ergänzt (04.12.2026):
**Qualifizierungsstatus** am Equipment (PROD / INIT). Führend ist SAP; das Feld
wird per Import übernommen, Datum und Intervall bewusst nicht, solange es dafür
keine führende Quelle gibt — sonst würde der Atlas selbst zur Quelle. Geändert
(04.12.2026): der **Schritttyp** (Fertigung, Prüfung/IPC, Lagerung, Freigabe)
steht am Prozessschritt, am Pfeil zum Nachfolger nur noch Rückführung ja oder
nein; Nachfolger gibt es nur im selben Prozess, Prozesse hängen über Material
zusammen (Regeln in `ANWENDUNG.md`). Ältere Bestände stellt
`python editor/editor.py --bestand … --umstellen` einmalig um. Fehlende Pflichtfelder erscheinen als Lücke (rotes
„!“, Filter „Datenqualität“), erzwungen werden sie beim Anlegen nicht.
Auswahlfelder nehmen nur Werte aus dem Modell; „Einheit“ eines Parameters ist
Auswahl **oder** freier Text. Die **ID** (Feld `…ID`, aus SAP) ist je Typ
eindeutig: eine schon vergebene ID wird beim Anlegen, Ändern und Import
abgelehnt. Gleicher Name mit anderer ID ist ein anderes Objekt (zwei „Waage“).
Ein **Feld, das das Modell für den Typ nicht kennt**, wird abgelehnt (freie
Angaben gehören in die Notiz); ein altes freies Feld lässt sich noch leeren.
Mit `--locker` gilt das nicht.

**Streng:** Eine Verknüpfung gibt es nur, wenn das Modell das Typpaar kennt.
Zwischen zwei Typen mit genau einer Beziehung ergänzt der Editor Art **und**
Richtung selbst; bei mehreren fragt er, bei keiner lehnt er mit einer Erklärung
ab („Zwischen Plant und Material gibt es im Modell keine Beziehung“). Pflicht-
attribute einer Beziehung (zum Beispiel der Typ des Prozessschritts) werden
beim Verknüpfen verlangt. Wer ohne diese Prüfung arbeiten will:
`--locker`; ohne Modell: `--modell keins`.

## Regelwerk und Beispiel

- Das Regelwerk **ist das Modell**: jede `Edge_*`-Definition ist ein Paar
  „Typ –Beziehung→ Typ“ (Equipment *ist Teil von* Plant, Parameter *gehört zu*
  Prozessschritt, …). Es steuert die strenge Prüfung, die Wege „nach Regelwerk“
  und die Warnung ⚠ am Verknüpfungs-Chip bei Altdaten (Filter „Gegen das
  Regelwerk“, Menü ⋯ → Regelwerk anzeigen).
- `editor/regeln.json` ist **nur Einstellung**, keine Paare: `nicht_durchlaufen`
  (Dokument, Medium, Software) sind Ziele, aber keine Zwischenschritte;
  `nur_einzeln` („führt zu Nachfolger“) wird nicht mit weiteren Schritten
  verkettet; `grob` („Plant führt aus Prozess“) gilt nur, wenn es keinen gleich
  kurzen feinen Weg gibt — am Prozess beteiligt ist ein Equipment, das einen
  seiner Schritte ausführt; `kontext` (Raum, Plant, Prozess, Prozessschritt)
  erscheint in der Tabelle ab Werk als Spalte, auch zwei Schritte entfernt;
  `spaltenwahl` (`{"Material": ["Prozessschritt", "Prozess"]}`) nennt je Typ die
  Zieltypen, deren abgeleitete Spalten der Dialog „Spalten wählen …“ direkt anbietet —
  die übrigen kommen vom Server mit `weitere` und stehen zugeklappt darunter
  (Inhalt, Standardlayout und Inspektor ändern sich nicht); Typen ohne Eintrag
  zeigen alle. Facetten aus abgeleiteten Spalten (für Produkt, Stufe) markiert
  der Server mit `facette`; `produktbaum()` liefert je Produkt `zukauf`
  (Blatt-Material nach `fluss.blatt`).
- `steckbrief` (Plant, Raum, Prozess, Prozessschritt, Dokument): zu diesen Typen
  stehen die Beziehungen des Bereichs in der Adresszeile neben dem Bereich, neben
  seinen eigenen Feldern (`Editor.steckbrief`, kommt mit der Tabelle).
- `python editor/beispiel.py --bestand editor/bestand_beispiel` baut einen
  Beispielbestand: Fertigung eines Teststreifens über Chemlabor, Siebdruck
  (Ag/Carbon), Dispensieren, Trocknungen, Montage auf anderer Plant und QC
  (194 Objekte, 334 Verknüpfungen, zwei Produkte: Teststreifen und ein Blutgasanalysator aus O2-Sensor, Glukose-Sensor und Zukaufteilen, mit absichtlichen Lücken: Equipment ohne
  Dokument, Parameter ohne Equipment, Mikroskop ohne Kategorie).

Test: `python tests/test_editor.py`
