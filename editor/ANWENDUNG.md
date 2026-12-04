# Anwendung: Fertigungsatlas

Objekte der Fertigung (Plant, Raum, Equipment, Prozess, Prozessschritt,
Parameter, Material, Dokument, Software, Medium) anlegen, zuordnen, pflegen und
als Tabelle nachschlagen. Alle Beispiele laufen auf dem Beispielbestand:

    python editor/beispiel.py --bestand editor/bestand_beispiel
    python editor/editor.py --bestand editor/bestand_beispiel   # http://127.0.0.1:8765/

## Das Prinzip: Primär → Sekundär → Tabelle

```
 Seitenleiste            Typ-Leiste über der Tabelle        rechts
 PRIMÄR: worum geht es   SEKUNDÄR: was soll ich sehen       DETAIL
 ─────────────────────   ────────────────────────────────   ─────────
 Produkte      Endprodukt ▸ Komponente
 Organisation  Plant ▸ Equipment   Equipment 5 · Prozessschritt 7 …   Inspektor
 Ort           Raum ▸ Equipment
 Prozesse      Prozess ▸ Schritt
 oder ein beliebiges Objekt („Als Bereich“) oder „Alle Objekte“
```

1. **Primär** wählen: links eine Plant, einen Raum, ein Equipment, einen Prozess, einen Schritt –
   oder „Alle Objekte“. Jedes andere Objekt wird Primär über **Als Bereich** in
   den Eigenschaften.
2. **Sekundär** wählen: über der Tabelle steht je Typ, wie viele Objekte zum
   Bereich gehören. Klick = diese Objekte als Zeilen.
3. Die **Tabelle** zeigt eigene Eigenschaften und **abgeleitete Spalten** (Plant,
   Raum, Prozess, Dokumente …). Rechts der **Inspektor** des gewählten Objekts.
   Neben dem Namen des Bereichs steht sein **Steckbrief**: ID, Auswahlfelder
   (ein leeres Pflichtfeld rot als „fehlt“), Plant, Raum, Prozess, Schritt und
   Dokumente. Er bleibt stehen, während man in der Tabelle weiterklickt; ein
   Klick darauf zeigt den Bereich wieder rechts. Was nicht mehr in die Zeile
   passt, läuft aus; der Tooltip zeigt alles.

Was „gehört zu“ heißt, ergibt sich aus dem Datenmodell, niemand muss es
pflegen: es gilt der kürzeste Weg über die erlaubten Beziehungen. Equipments
eines Raums sind die, die dort stehen (der Raum hängt wie in SAP am Equipment);
die Räume einer Plant ergeben sich über ihre Equipments; am Prozess beteiligt
ist ein Equipment, das einen seiner Schritte ausführt.

## Typische Fragen

| Frage | Primär | Sekundär | in der Tabelle |
|---|---|---|---|
| Liste aller Equipments der Linie 1 | Organisation › *Sensorfertigung Linie 1* | Equipment | – |
| Welche Equipments sind am Prozess beteiligt? | Prozesse › *Elektrodenfertigung* | Equipment | – |
| Welche Schritte hat der Prozess, in welcher Reihenfolge? | Prozesse › *Elektrodenfertigung* (aufklappen) | Prozessschritt | Reihenfolge steht links im Baum |
| CPPs im Prozess und wer sie regelt | Prozesse › *Elektrodenfertigung* | Parameter | Facette Klasse = CPP, Spalte Equipment |
| Equipments im Montageraum | Ort › *Montageraum* | Equipment | – |
| Materialien im Prozess | Prozesse › *Materialvorbereitung Reagenz* | Material | Spalten Input / Output am Schritt |
| Equipment ohne Dokument | Alle Objekte | Equipment | Gruppieren nach Dokument → „(keine)“ |
| Was hängt an diesem CPP? | – | – | Zeile anklicken: rechts stehen „Gehört zu“, Eigenschaften und Beziehungen |
| Was betrifft ein Ausfall von Gerät X? | X öffnen → **Als Bereich →** | Prozessschritt oder Prozess | – |
| Was betrifft eine Änderung an Software oder Medium? | z. B. *Dispenser-Steuerung* → Als Bereich → | Prozessschritt, Prozess, Parameter | auch über das gesteuerte bzw. versorgte Equipment |
| Welche Geräte sind noch nicht freigegeben (SAP INIT)? | Alle Objekte | Equipment | Facette Qualifizierungsstatus = INIT |
| Wie läuft der Prozess ab, wo sind die Prüfungen? | Prozesse › *Prozess* | Prozessschritt | **Ablauf** statt Tabelle |
| Welche Equipments braucht der Analysator, über alle Komponenten? | Produkte › *Blutgasanalysator BG-1* (Herkunft) | Equipment | Gruppieren nach Plant |
| Welche CPPs hat der O2-Sensor, Kalibrierung eingeschlossen? | Produkte › Analysator › *O2-Sensor* | Parameter | Facette Klasse = CPP |
| Alle Rohstoffe eines Produkts | Produkte › *Produkt* | Material | Facette Typ = Raw Material, sortiert nach Stufe |
| Wofür wird der Pool verwendet, was trifft eine Abweichung? | *Basislösung Pool* → Als Bereich → **Verwendung** | Material | Spalte „für Produkt“ |

## Produkte: Herkunft und Verwendung

Ein Produkt ist im Modell ein Material. Links unter **Produkte** stehen die
Endprodukte (Materialtyp Finished Good oder Finished Medical Device, das in
nichts mehr eingeht), darunter ihre Komponenten: was in die Endmontage eingeht.
Niemand pflegt dafür eine Stückliste – sie ergibt sich aus Input und Output der
Schritte. Zukaufteile und Rohstoffe (Material ohne Herkunft) stehen unter einem
aufgeklappten Produkt zusammengefasst in einem zugeklappten Eintrag
**Zukaufteile und Rohstoffe**; ist eines davon der Bereich, ist er offen.

Ist ein Material der Bereich, schaltet **Herkunft | Verwendung** um:

- **Herkunft** – woraus es entsteht: rückwärts über die Input-Materialien und
  über die Vorgänger im Ablauf, also auch Lagerung und Kalibrierung vor der
  Montage. Ohne Schleifen. Dazu, was nach der Herstellung ohne neue
  Materialnummer mit ihm geschieht (der O2-Sensor wird kalibriert und gelagert);
  die Montage, in die weitere Teile eingehen, gehört nicht mehr dazu.
- **Verwendung** – wohin es geht: vorwärts bis zu den Endprodukten. Ein
  gemeinsames Zwischenprodukt (der Pool für zwei Lösungen) erscheint in jeder
  Kette.

Die Material-Tabelle zeigt **für Produkt** und **Stufe** (0 = Endprodukt,
1 = geht direkt ein, 2 = in eine Komponente …); beide sind auch **Facetten**
über der Tabelle (eine Zeile mit zwei Produkten zählt bei beiden, „leer“ = in
kein Produkt). Ein neues Material gibt es nur,
wo die Materialnummer wechselt; ein reiner Zustandswechsel (kalibriert, frei)
bleibt dasselbe Material. Ein Material, das kein Schritt erzeugt und das weder
Rohstoff noch Zukaufteil ist, trägt ein rotes **!** – dort bricht die Herkunft ab.

## Prozessmodell: sechs Regeln

Damit ein Ablauf von Hand schnell erfasst und trotzdem eindeutig ausgewertet
wird, gilt (umgesetzt an einer Stelle: `editor/prozesslogik.py`):

1. Ein Schritt gehört zu **genau einem** Prozess.
2. „Führt zu Nachfolger“ gibt es **nur innerhalb eines Prozesses**; Verzweigen
   und Zusammenführen sind erlaubt.
3. Prozesse hängen **nur über Material** zusammen: Output des einen ist Input
   des anderen.
4. Was ein Schritt ist, sagt der **Schritttyp** (Fertigung, Prüfung/IPC,
   Lagerung, Freigabe). Warten ist ein Schritt vom Typ Lagerung. Am Pfeil gibt
   es nur **Rückführung** ja oder nein.
5. Was dagegen verstösst, ist ein **Befund**, keine stille Annahme: Pfeil in
   einen anderen Prozess, Kreis ohne Rückführung, Schritt ohne oder in
   mehreren Prozessen. Hinweise: mehrere Starts, Rückführung ohne Kreis,
   Schritt ohne jede Verbindung.
6. **Herkunft und Verwendung** laufen nur über Material; zu einem beteiligten
   Prozess gehören alle seine Schritte. Die Stufe zählt Prozesse.

Beispiel O2-Sensor: Die Kalibrierung ist ein Schritt im O2-Prozess (am
Kalibrierplatz ausgeführt). Nach der Dichtung laufen Kalibrierung und Lagerung
parallel, die Freigabe erzeugt den O2-Sensor, und die Endmontage nimmt ihn als
Input — so wartet sie auf die Freigabe, ohne Pfeil zwischen den Prozessen.

## Ablauf eines Prozesses

Ist ein Prozess der Bereich und sind Prozessschritte die Zeilen, schaltet
**Tabelle | Ablauf** auf ein Bild von oben nach unten um:

- Jede Karte ist ein Schritt mit **Schritttyp** (Farbe links: grau Fertigung,
  gelb Prüfung/IPC, blau Lagerung, grün Freigabe), Equipment, Input (⇢) und
  Output (⇠). **Start** und **Ende** sind markiert.
- Pfeile nur senkrecht und waagrecht, immer zwischen den Karten: durchgezogen
  der Ablauf, violett links herum **↺ Rückführung**.
- Rechts daneben, türkis gestrichelt: welches **Material aus einem anderen
  Prozess** hereinkommt und welches hinausgeht. Klick öffnet den Prozess.
- **Befunde** stehen über dem Bild (rot Fehler, gelb Hinweise). Am einzelnen
  Schritt zeigt ein rotes **!** einen Schritt ohne oder in mehreren Prozessen.

**Ablauf bearbeiten** öffnet den Ablauf als Liste, eine Zeile je Schritt in
Reihenfolge: Schritt, ID, Schritttyp, Equipment, Input, Output, weitere
Nachfolger. Mehrere Einträge mit „;“ trennen.

- Die **nächste Zeile ist Nachfolger.** Eine angefügte oder eingefügte Zeile
  hängt sich so von selbst in die Kette.
- **Weitere Nachfolger** nur aus derselben Liste, z. B. `Lagerung O2-Los`.
  **„–“** heisst: nicht zur nächsten Zeile weiter (parallele Zweige, z. B.
  `–; Freigabe O2-Los`). **`zurück: Name`** ist eine Rückführung zu einer
  früheren Zeile.
- **Aus Excel einfügen**: Zeilen in dieser Spaltenreihenfolge einfügen, eine
  Kopfzeile wird erkannt.
- **Prüfen** zeigt neu, geändert, mit angelegte Equipments und Materialien und
  die Befunde des neuen Ablaufs. Fehler (unbekannter Nachfolger, Pfeil nach
  oben ohne „zurück:“, doppelte Zeile) verhindern das Übernehmen. Erst
  **Übernehmen** schreibt, alles oder nichts.
- Equipment, Input, Output und Nachfolger einer Zeile werden **ersetzt**, nicht
  ergänzt. Ein Schritt, der nicht mehr in der Liste steht, bleibt bestehen und
  wird gemeldet.
- Ältere Bestände (Wartezeit oder Gate am Pfeil, Pfeile zwischen Prozessen)
  stellt `python editor/editor.py --bestand … --umstellen` einmalig um;
  Pfeile zwischen Prozessen bleiben und erscheinen als Befund.

## Pflegen

- **Anlegen:** ＋ Neu ▾ oder „＋ Raum anlegen“ / „＋ Prozess anlegen“ in der
  Seitenleiste. Ist ein Bereich gewählt, schlägt der Dialog die Verknüpfung
  gleich vor (neues Equipment in Plant X: „ist Teil von“).
- **Eigenschaften:** im Inspektor auf den Wert klicken. Pflichtfelder tragen *
  und zeigen „fehlt“, auch in der Tabelle.
- **Zuordnen:** im Inspektor unter *Beziehungen* stehen alle Beziehungen, die
  das Modell für diesen Typ kennt, auch leere. „＋ Plant“ → Namen tippen →
  Enter. Gibt es den Namen noch nicht, wird das Objekt angelegt. Pflichtattribute
  einer Beziehung (Typ eines Schrittübergangs) werden dabei abgefragt. × löst eine
  Beziehung (mit Rückgängig).
- **Mehrere auf einmal:** Häkchen setzen (oder Umschalt-Klick), dann *Zuordnen
  zu …*, *Feld setzen …* oder *Löschen* (mit Rückgängig).
- **IDs** (aus SAP) sind je Typ eindeutig. Eine schon vergebene ID wird
  abgelehnt, mit dem Objekt, das sie schon hat.

## Import aus SAP, Sheets, Excel

1. In Sheets oder Excel die Zeilen **mit Kopfzeile** markieren und kopieren.
2. Im Atlas **Strg V** (ausserhalb eines Eingabefelds) oder ＋ Neu ▾ → *Tabelle
   einfügen*. Typ wählen (Equipment, Raum, …).
3. Jede Spalte zuordnen: **ID** (Schlüssel, Pflicht), Name, ein Feld, oder eine
   **Beziehung** („Raum“ → *steht in Raum*, „Funktionsplatz“ → *ist Teil von
   Plant*). Spalten, die wie ein Feld oder ein Typ heissen, sind vorgeschlagen;
   eine einmal gewählte Zuordnung merkt sich der Atlas je Spaltenname.
4. **Prüfen** zeigt, was passiert: neu, geändert (mit den Feldern), unverändert,
   welche Räume oder Plants mit angelegt werden, und Fehler mit Zeilennummer.
5. **Übernehmen** – alles oder nichts. Solange es Fehler gibt (doppelte ID in der
   Tabelle, Wert, den das Modell nicht kennt), wird nichts übernommen.

Regeln: Gibt es die ID schon, wird das Objekt geändert, sonst angelegt. Eine
**leere Zelle ändert nichts**. Eine Beziehungsspalte **ersetzt** die bisherige
Zuordnung (ein Gerät, das in SAP umgezogen ist, steht danach nur im neuen
Raum). Ein Ziel wird über seine ID oder seinen Namen gefunden; mehrere Ziele in
einer Zelle mit „;“ trennen.

## Tabellenlayout (wie Layout-Varianten in SAP)

Pro Typ gibt es ein **Standard**-Layout aus dem Modell: alle Eigenschaften,
die direkten Beziehungen und der Ort- und Prozess-Kontext. Der Knopf
**Ansicht** oben trägt den Namen der Variante („Standard“); darüber **Spalten
wählen …** (ein- und ausblenden, ordnen). **Sortiert** wird per Klick auf den
Spaltenkopf, **gruppiert** über den Knopf *Gruppieren*. Beim Material stehen im Dialog nur die Spalten für Prozessschritt
und Prozess direkt; die übrigen (Dokument, Equipment, Medium, Parameter,
Software) liegen zugeklappt unter **Weitere Spalten** – angehakte bleiben
immer oben. **Als neue Variante speichern** legt die Einstellung beim
Bestand ab (`layouts.json`), damit alle Nutzer sie sehen. Eine Variante kann
**Vorgabe** für ihren Typ werden. Ein „*“ hinter dem Variantennamen heißt:
geändert, nicht gespeichert. Der Knopf **⤓ CSV** exportiert die Tabelle, wie sie
zu sehen ist.

## Bedienung wie am Desktop

- **Aufbau:** oben die Werkzeugleiste (Zurück/Vor, ＋ Neu ▾, Tabelle einfügen,
  Gruppieren, Ansicht, CSV, rechts Eigenschaften ein/aus; jeder Knopf sagt im
  Tooltip, was er tut), links der Baum (Abschnitte Produkte, Organisation, Ort,
  Prozesse lassen sich zuklappen), in der Mitte die Adresszeile (Bereich mit
  Steckbrief, Umschalter Tabelle | Ablauf bzw. Herkunft | Verwendung), darunter
  die Reiter je Typ mit Icon (ausgegraut: im Bereich nicht vorhanden; das
  Mausrad schiebt sie seitwärts, wenn sie nicht passen) und rechts davon
  **Filter**, dann die Tabelle, rechts die Eigenschaften, unten die Statusleiste
  (Bereich, Zeilen, Auswahl, aktive Filter, Datenstand).
- **Zurück/Vor:** jeder Bereichswechsel ist ein Schritt, wie im Browser (auch
  Alt+← / Alt+→). Ein Klick auf eine Zeile, ein anderer Typ oder eine andere
  Ansicht legt keinen Schritt an.
- **Filter:** der Knopf öffnet die Auswahlwerte der Spalten (Facetten); die Zahl
  am Knopf zählt die aktiven, auch wenn die Leiste zu ist.
- **Breiten ziehen:** die Trennlinien zwischen Baum, Tabelle und Eigenschaften;
  Spaltenbreiten am rechten Rand eines Spaltenkopfs. Gezogene Spaltenbreiten
  speichert eine Layout-Variante mit.
- **Rechtsklick** auf eine Zeile: Eigenschaften, Als Bereich, Zuordnen zu …,
  Feld setzen …, Kopieren, Löschen — für die ganze Auswahl, wenn die Zeile
  dazugehört. Rechtsklick im Baum oder auf eine Karte im Ablauf: Eigenschaften,
  Als Bereich.
- **Eigenschaften** rechts: oben eine **Kopfkarte** in der Farbe des Typs mit
  Name, Typ und ID, den Auswahlwerten als Marken (ein leeres Pflichtfeld rot als
  „… fehlt“), Lücken und wohin das Objekt gehört (Plant, Prozess …), dazu *Als
  Bereich* und ⋯. Darunter drei Reiter: **Eigenschaften** (Raster Feld | Wert),
  **Beziehungen** (die Zahl nennt die direkten; darunter, was über mehrere
  Schritte dazugehört) und **Notiz** (ein Punkt heißt: es gibt eine). Der
  gewählte Reiter bleibt beim Weiterklicken. Wechselt der Bereich, zeigen die
  Eigenschaften den Bereich selbst.
  Felder gibt es nur, wie das Modell sie vorsieht; was dort nicht hinpasst
  („qualifiziert bis 03/2027 laut Plan“), gehört in die **Notiz**. Ein früher
  frei angelegtes Feld bleibt sichtbar (ⓘ), lässt sich aber nur noch leeren.

## Tasten

| Taste | Wirkung |
|---|---|
| Strg K | Suche nach Name oder Nummer (Equipment-, Materialnummer …); Enter öffnet den ersten Treffer, bei einer genauen Nummer genau dieses Objekt |
| Alt+← / Alt+→ | voriger / nächster Bereich |
| ↑ ↓ (oder j k) | nächste Zeile |
| Enter | Eigenschaften einblenden |
| F2 | Umbenennen |
| Entf | Auswahl (oder die aktuelle Zeile) löschen, mit Rückgängig |
| Strg C | Auswahl als Tabelle kopieren, direkt in Excel einfügbar |
| Strg A | alle sichtbaren Zeilen auswählen |
| Strg V | (ausserhalb eines Eingabefelds) kopierte Tabelle importieren |
| Esc | Auswahl aufheben, dann Eigenschaften leeren |
