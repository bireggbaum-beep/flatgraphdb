"""
Prozesslogik: was aus Schritten, Pfeilen und Material folgt — an einer Stelle.

Regeln (04.12.2026 mit dem Anwender festgelegt; schlank, damit ein Mensch
einfach modellieren kann, und eindeutig auswertbar):

 1. Ein Schritt gehört zu genau einem Prozess.
 2. „Führt zu Nachfolger“ gibt es nur innerhalb eines Prozesses; Verzweigen
    und Zusammenführen sind erlaubt.
 3. Prozesse hängen nur über Material zusammen: Output des einen ist Input
    des anderen.
 4. Was ein Schritt ist, sagt sein Schritttyp (Warten ist ein Schritt vom Typ
    Lagerung). Am Pfeil gibt es nur: Rückführung ja oder nein.
 5. Was gegen 1–4 verstösst, ist ein Befund, keine stille Annahme: Pfeil in
    einen anderen Prozess, Kreis ohne Rückführung, Schritt ohne oder in
    mehreren Prozessen. Hinweise: Rückführung ohne Kreis, mehrere Starts,
    Schritt ohne jede Verbindung.
 6. Herkunft und Verwendung laufen nur über Material; zu einem beteiligten
    Prozess gehören alle seine Schritte. Die Stufe zählt Prozesse, nicht
    Schritte (0 = das Material selbst, 1 = Input des Prozesses, der es macht).

Eingabeliste eines Ablaufs (eine Zeile je Schritt, in Reihenfolge): die
nächste Zeile ist Nachfolger, ausser „–“ steht in der Zelle; weitere
Nachfolger aus demselben Prozess mit Namen; „zurück: Name“ ist eine
Rückführung. Ein Pfeil zu einer früheren Zeile ohne „zurück:“ ist ein Fehler.

Ohne Datenbank: Eingabe ist ein `Graph` aus einfachen Werten, damit sich jede
Regel für sich prüfen lässt (tests/test_prozesslogik.py).
"""
from collections import deque
from dataclasses import dataclass, field

LEER = ("–", "-")
ZURUECK = ("zurück:", "zurueck:")


@dataclass
class Graph:
    schritte: dict                      # Schritt -> {"name", "id"}
    prozess_von: dict                   # Schritt -> [Prozess]
    pfeile: list                        # (von, nach, rückführung)
    inputs: dict                        # Schritt -> [Material]
    outputs: dict                       # Schritt -> [Material]
    materialien: dict = field(default_factory=dict)   # Material -> {"name", …}
    prozesse: dict = field(default_factory=dict)      # Prozess -> {"name"}

    def name(self, ref):
        for teil in (self.schritte, self.materialien, self.prozesse):
            if ref in teil:
                return teil[ref].get("name") or ref
        return ref

    def schritte_von(self, prozess):
        return [s for s in self.schritte if prozess in self.prozess_von.get(s, [])]

    def erzeuger(self):
        e = {}
        for s, ms in self.outputs.items():
            for m in ms:
                e.setdefault(m, []).append(s)
        return e

    def verbraucher(self):
        v = {}
        for s, ms in self.inputs.items():
            for m in ms:
                v.setdefault(m, []).append(s)
        return v


def _befund(art, text, refs):
    return {"art": art, "text": text, "refs": list(refs)}


def ablauf(g, prozess):
    """Ablauf eines Prozesses: Reihenfolge, Ebene, Start, Ende, Pfeile,
    Zu- und Abfluss über Material, Befunde."""
    eigene = g.schritte_von(prozess)
    menge = set(eigene)
    schluessel = lambda s: (str(g.schritte[s].get("id") or ""), g.name(s).casefold(), s)
    befunde, pfeile = [], []
    vor, nach = {s: [] for s in menge}, {s: [] for s in menge}
    for v, z, rueck in g.pfeile:
        if v in menge and z in menge:
            pfeile.append((v, z, bool(rueck)))
            if not rueck:
                nach[v].append(z)
                vor[z].append(v)
        elif v in menge or z in menge:
            befunde.append(_befund("fehler", f"„{g.name(v)}“ → „{g.name(z)}“ verbindet zwei Prozesse; "
                                             f"Prozesse hängen über Material zusammen.", (v, z)))
    for s in sorted(eigene, key=schluessel):
        if len(set(g.prozess_von.get(s, []))) > 1:
            befunde.append(_befund("fehler", f"„{g.name(s)}“ gehört zu mehreren Prozessen.", (s,)))

    # Reihenfolge: ohne Rückführungen; bei Gleichstand nach ID, dann Name
    rest = {s: len(vor[s]) for s in menge}
    bereit = sorted((s for s in menge if not rest[s]), key=schluessel)
    folge, platz = [], set()
    while len(folge) < len(menge):
        if not bereit:
            # Kreis ohne Rückführung: melden und am kleinsten Schlüssel weitermachen
            kreis = sorted((s for s in menge if s not in platz), key=schluessel)
            befunde.append(_befund("fehler", "Kreis ohne Rückführung: " + ", ".join(f"„{g.name(s)}“" for s in kreis)
                                   + ". Den Pfeil zurück als Rückführung markieren.", kreis))
            bereit = [kreis[0]]
        s = bereit.pop(0)
        if s in platz:
            continue
        folge.append(s)
        platz.add(s)
        for z in sorted(nach[s], key=schluessel):
            rest[z] -= 1
            if rest[z] <= 0 and z not in platz and z not in bereit:
                bereit.append(z)
        bereit.sort(key=schluessel)
    stelle = {s: i for i, s in enumerate(folge)}
    ebene = {}
    for s in folge:
        frueher = [ebene[v] for v in vor[s] if stelle[v] < stelle[s]]
        ebene[s] = max(frueher) + 1 if frueher else 0
    start = [s for s in folge if not vor[s]]
    ende = [s for s in folge if not nach[s]]

    # Rückführung ohne Kreis: das Ziel erreicht den Ausgang nicht vorwärts
    def erreicht(a, b):
        gesehen, offen = {a}, [a]
        while offen:
            x = offen.pop()
            if x == b:
                return True
            for y in nach[x]:
                if y not in gesehen:
                    gesehen.add(y)
                    offen.append(y)
        return False
    for v, z, rueck in pfeile:
        if rueck and not erreicht(z, v):
            befunde.append(_befund("hinweis", f"Rückführung „{g.name(v)}“ → „{g.name(z)}“ führt nicht zurück.", (v, z)))
    if len(start) > 1:
        befunde.append(_befund("hinweis", f"{len(start)} Starts: " + ", ".join(f"„{g.name(s)}“" for s in start) + ".", start))
    if len(menge) > 1:
        verbunden = {x for v, z, _ in pfeile for x in (v, z)}
        for s in folge:
            if s not in verbunden:
                befunde.append(_befund("hinweis", f"„{g.name(s)}“ hat keinen Vorgänger und keinen Nachfolger.", (s,)))

    # Zu- und Abfluss: Material aus anderen Prozessen herein, eigenes hinaus
    erz, verb = g.erzeuger(), g.verbraucher()
    zufluss, abfluss = [], []
    for s in folge:
        for m in g.inputs.get(s, []):
            for p in sorted({p for e in erz.get(m, []) if e not in menge for p in g.prozess_von.get(e, [])}):
                zufluss.append({"material": m, "prozess": p, "schritt": s})
        for m in g.outputs.get(s, []):
            for p in sorted({p for c in verb.get(m, []) if c not in menge for p in g.prozess_von.get(c, [])}):
                abfluss.append({"material": m, "prozess": p, "schritt": s})
    return {"folge": folge, "ebene": ebene, "start": start, "ende": ende, "pfeile": pfeile,
            "zufluss": zufluss, "abfluss": abfluss, "befunde": befunde}


# --- Eingabeliste ----------------------------------------------------------

def nachfolger_zellen(g, ab):
    """Zu `ablauf(...)` die Zelle „Nachfolger“ je Zeile, so dass `pfeile_aus_liste`
    genau dieselben Pfeile ergibt."""
    folge = ab["folge"]
    stelle = {s: i for i, s in enumerate(folge)}
    zellen = []
    for i, s in enumerate(folge):
        naechste = folge[i + 1] if i + 1 < len(folge) else None
        aus = sorted(((z, r) for v, z, r in ab["pfeile"] if v == s), key=lambda x: stelle[x[0]])
        teile = [] if naechste is None or (naechste, False) in aus else ["–"]
        teile += [("zurück: " if r else "") + g.name(z) for z, r in aus if r or z != naechste]
        zellen.append("; ".join(teile))
    return zellen


def pfeile_aus_liste(namen, zellen):
    """Eingabeliste -> (Pfeile als (Zeile, Zeile, Rückführung), Fehler als (Zeile, Text)).
    Zeilen zählen ab 0, Fehlermeldungen ab 1."""
    fehler, index = [], {}
    for i, n in enumerate(namen):
        k = n.strip().casefold()
        if k in index:
            fehler.append((i + 1, f"„{n}“ steht mehrfach in der Liste (Zeilen {index[k] + 1}, {i + 1})."))
        index.setdefault(k, i)
    pfeile = []
    for i, zelle in enumerate(zellen):
        eintraege = [w.strip() for w in (zelle or "").split(";") if w.strip()]
        if i + 1 < len(namen) and not any(w in LEER for w in eintraege):
            pfeile.append((i, i + 1, False))
        for w in eintraege:
            if w in LEER:
                continue
            rueck = w.casefold().startswith(ZURUECK)
            name = w.split(":", 1)[1].strip() if rueck else w
            j = index.get(name.casefold())
            if j is None:
                fehler.append((i + 1, f"Nachfolger „{name}“ steht nicht in dieser Liste; Nachfolger gibt es nur im selben Prozess."))
            elif j == i:
                fehler.append((i + 1, f"„{name}“ kann nicht sein eigener Nachfolger sein."))
            elif j < i and not rueck:
                fehler.append((i + 1, f"„{name}“ steht weiter oben: als „zurück: {name}“ eintragen oder die Zeilen umstellen."))
            elif j > i and rueck:
                fehler.append((i + 1, f"„zurück: {name}“ zeigt nach unten; eine Rückführung führt zu einer früheren Zeile."))
            else:
                pfeile.append((i, j, rueck))
    return sorted(set(pfeile)), fehler


# --- Materialfluss ---------------------------------------------------------

def _prozesse_von_schritt(g, s):
    # Ein Schritt ohne Prozess (Befund) zählt für sich allein
    return g.prozess_von.get(s) or [("schritt", s)]


def _schritte_eines(g, p):
    return [p[1]] if isinstance(p, tuple) else g.schritte_von(p)


def herkunft(g, start):
    """Woraus `start` entsteht: {Material oder Schritt: Stufe}. `start` ist ein
    Material, ein Schritt oder ein Prozess."""
    erz = g.erzeuger()
    stufe, gesehen_p, offen = {}, set(), deque()
    if start in g.materialien:
        stufe[start] = 0
        offen.extend((p, 0) for e in erz.get(start, []) for p in _prozesse_von_schritt(g, e))
    elif start in g.schritte:
        offen.extend((p, 0) for p in _prozesse_von_schritt(g, start))
    else:
        offen.append((start, 0))
    while offen:
        p, s = offen.popleft()
        if p in gesehen_p:
            continue
        gesehen_p.add(p)
        for schritt in _schritte_eines(g, p):
            stufe.setdefault(schritt, s)
            for m in g.inputs.get(schritt, []):
                if m not in stufe:
                    stufe[m] = s + 1
                    offen.extend((q, s + 1) for e in erz.get(m, []) for q in _prozesse_von_schritt(g, e))
    return stufe


def verwendung(g, start):
    """Wohin `start` geht: {Material oder Schritt: Stufe}, spiegelbildlich zu `herkunft`."""
    verb = g.verbraucher()
    stufe, gesehen_p, offen = {}, set(), deque()
    if start in g.materialien:
        stufe[start] = 0
        offen.extend((p, 0) for c in verb.get(start, []) for p in _prozesse_von_schritt(g, c))
    elif start in g.schritte:
        offen.extend((p, 0) for p in _prozesse_von_schritt(g, start))
    else:
        offen.append((start, 0))
    while offen:
        p, s = offen.popleft()
        if p in gesehen_p:
            continue
        gesehen_p.add(p)
        for schritt in _schritte_eines(g, p):
            stufe.setdefault(schritt, s)
            for m in g.outputs.get(schritt, []):
                if m not in stufe:
                    stufe[m] = s + 1
                    offen.extend((q, s + 1) for c in verb.get(m, []) for q in _prozesse_von_schritt(g, c))
    return stufe


def produkte(g, ist_produkt):
    """Endprodukte: Materialien vom Produkttyp, die in keinen Schritt mehr eingehen."""
    verb = g.verbraucher()
    return sorted(m for m, d in g.materialien.items() if ist_produkt(d) and not verb.get(m))


def komponenten(g, produkt):
    """Was direkt in das Produkt eingeht: Stufe 1 der Herkunft."""
    return sorted(m for m, s in herkunft(g, produkt).items() if s == 1 and m in g.materialien)


def material_luecken(g, ist_blatt):
    """Materialien, die kein Schritt erzeugt und die weder Rohstoff noch
    Zukaufteil sind: dort bricht die Herkunft ab."""
    erz = g.erzeuger()
    return {m: "wird von keinem Schritt erzeugt (weder Rohstoff noch Zukaufteil)"
            for m, d in g.materialien.items() if not erz.get(m) and not ist_blatt(d)}


def schritt_befunde(g):
    """Schritte ohne Prozess oder in mehreren (Regel 1)."""
    ergebnis = {}
    for s in g.schritte:
        n = len(set(g.prozess_von.get(s, [])))
        if n == 0:
            ergebnis[s] = "gehört zu keinem Prozess"
        elif n > 1:
            ergebnis[s] = "gehört zu mehreren Prozessen"
    return ergebnis
