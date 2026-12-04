"""
Tests der Prozesslogik (editor/prozesslogik.py) an kleinen, von Hand gebauten
Abläufen — ohne Datenbank, jede Regel für sich.

    python tests/test_prozesslogik.py

Gegenprobe: PROZESSLOGIK_DATEI=kopie.py python tests/test_prozesslogik.py
"""
import importlib.util
import os
import sys

pfad = os.environ.get("PROZESSLOGIK_DATEI", os.path.join(os.path.dirname(__file__), "..", "editor", "prozesslogik.py"))
_spec = importlib.util.spec_from_file_location("prozesslogik_pruefling", pfad)
pl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pl)

ergebnisse = []


def check(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok or not detail else "  " + str(detail)))


def graph(schritte, pfeile=(), inputs=None, outputs=None, materialien=None):
    """schritte: {Name: Prozess oder [Prozesse]}; Pfeile (von, nach[, rück])."""
    return pl.Graph(
        schritte={s: {"name": s, "id": f"ID-{i:02d}"} for i, s in enumerate(schritte)},
        prozess_von={s: ([p] if isinstance(p, str) else list(p)) for s, p in schritte.items()},
        pfeile=[(v, z, bool(r[0]) if r else False) for v, z, *r in pfeile],
        inputs=inputs or {}, outputs=outputs or {},
        materialien={m: {"name": m, "typ": t} for m, t in (materialien or {}).items()},
        prozesse={p: {"name": p} for ps in schritte.values() for p in ([ps] if isinstance(ps, str) else ps)})


arten = lambda ab, art: [b for b in ab["befunde"] if b["art"] == art]

# --- Ablauf -----------------------------------------------------------------
g = graph({"a": "P", "b": "P", "c": "P"}, [("a", "b"), ("b", "c")])
ab = pl.ablauf(g, "P")
check("Linear: Reihenfolge, Ebenen, ein Start, ein Ende, keine Befunde",
      ab["folge"] == ["a", "b", "c"] and [ab["ebene"][s] for s in "abc"] == [0, 1, 2]
      and ab["start"] == ["a"] and ab["ende"] == ["c"] and ab["befunde"] == [], ab)

g = graph({"a": "P", "b": "P", "c": "P", "d": "P"}, [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")])
ab = pl.ablauf(g, "P")
check("Raute: Verzweigen und Zusammenführen, die Zusammenführung liegt eine Ebene unter beiden Zweigen",
      ab["folge"] == ["a", "b", "c", "d"] and ab["ebene"]["d"] == 2 and ab["ebene"]["b"] == ab["ebene"]["c"] == 1
      and ab["start"] == ["a"] and ab["ende"] == ["d"] and ab["befunde"] == [], ab)

g = graph({"a": "P", "b": "P", "c": "P"}, [("a", "b"), ("b", "c"), ("c", "a", True)])
ab = pl.ablauf(g, "P")
check("Rückführung: zählt nicht für Reihenfolge, Start und Ende, kein Befund",
      ab["folge"] == ["a", "b", "c"] and ab["start"] == ["a"] and ab["ende"] == ["c"] and ab["befunde"] == [], ab)

g = graph({"a": "P", "b": "P"}, [("a", "b"), ("b", "a")])
ab = pl.ablauf(g, "P")
check("Kreis ohne Rückführung: ein Fehler, die Reihenfolge enthält trotzdem jeden Schritt einmal",
      len(arten(ab, "fehler")) == 1 and "Kreis" in arten(ab, "fehler")[0]["text"] and sorted(ab["folge"]) == ["a", "b"], ab)

g = graph({"a": "P", "b": "P", "c": "P"}, [("a", "b"), ("b", "c"), ("a", "c", True)])
ab = pl.ablauf(g, "P")
check("Rückführung, die vorwärts zeigt: ein Hinweis",
      any("führt nicht zurück" in b["text"] for b in arten(ab, "hinweis")), ab["befunde"])

g = graph({"a": "P", "b": "P", "x": "Q"}, [("a", "b"), ("b", "x")])
ab = pl.ablauf(g, "P")
check("Pfeil in einen anderen Prozess: ein Fehler, er zählt nicht als Nachfolger (b bleibt Ende)",
      len(arten(ab, "fehler")) == 1 and "verbindet zwei Prozesse" in arten(ab, "fehler")[0]["text"]
      and ab["ende"] == ["b"] and ab["pfeile"] == [("a", "b", False)], ab)

g = graph({"a": "P", "b": ["P", "Q"], "c": []}, [("a", "b")])
check("Schritt in mehreren Prozessen: Fehler im Ablauf; ohne Prozess: Befund am Schritt",
      any("mehreren Prozessen" in b["text"] for b in arten(pl.ablauf(g, "P"), "fehler"))
      and pl.schritt_befunde(g) == {"b": "gehört zu mehreren Prozessen", "c": "gehört zu keinem Prozess"})

g = graph({"a": "P", "b": "P", "c": "P", "d": "P"}, [("a", "c"), ("b", "c")])
ab = pl.ablauf(g, "P")
check("Hinweise: mehrere Starts und ein Schritt ohne jede Verbindung",
      any("2 Starts" in b["text"] or "3 Starts" in b["text"] for b in arten(ab, "hinweis"))
      and any("„d“" in b["text"] and "keinen Vorgänger" in b["text"] for b in arten(ab, "hinweis")), ab["befunde"])

g = graph({"a": "P", "b": "P"}, [])
g.schritte["a"]["id"], g.schritte["b"]["id"] = "ID-2", "ID-1"
check("Gleichstand: entschieden wird nach ID, nicht nach Reihenfolge der Eingabe", pl.ablauf(g, "P")["folge"] == ["b", "a"])

g = graph({"x": "P1", "y": "P2", "z": "P2"}, [("y", "z")], inputs={"y": ["m"]}, outputs={"x": ["m"], "z": ["n"]},
          materialien={"m": "WIP", "n": "WIP"})
check("Zu- und Abfluss über Material: m kommt aus P1 an Schritt y; P1 gibt m an P2 ab",
      pl.ablauf(g, "P2")["zufluss"] == [{"material": "m", "prozess": "P1", "schritt": "y"}]
      and pl.ablauf(g, "P1")["abfluss"] == [{"material": "m", "prozess": "P2", "schritt": "x"}])

# --- Eingabeliste -------------------------------------------------------------
def rundlauf(g, prozess):
    ab = pl.ablauf(g, prozess)
    zellen = pl.nachfolger_zellen(g, ab)
    pfeile, fehler = pl.pfeile_aus_liste([g.name(s) for s in ab["folge"]], zellen)
    stelle = {s: i for i, s in enumerate(ab["folge"])}
    return sorted((stelle[v], stelle[z], r) for v, z, r in ab["pfeile"]) == pfeile and not fehler, zellen


for name_, g in [("linear", graph({"a": "P", "b": "P", "c": "P"}, [("a", "b"), ("b", "c")])),
                 ("Raute", graph({"a": "P", "b": "P", "c": "P", "d": "P"}, [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")])),
                 ("Rückführung", graph({"a": "P", "b": "P", "c": "P"}, [("a", "b"), ("b", "c"), ("c", "a", True)])),
                 ("Ende ohne Kette", graph({"a": "P", "b": "P", "c": "P"}, [("a", "c")]))]:
    ok, zellen = rundlauf(g, "P")
    check(f"Liste: der Ablauf ({name_}) als Liste und zurück ergibt dieselben Pfeile", ok, zellen)

pf, fe = pl.pfeile_aus_liste(["a", "b", "c"], ["", "", ""])
check("Liste: leere Zellen — jede Zeile führt zur nächsten", pf == [(0, 1, False), (1, 2, False)] and not fe, pf)
pf, fe = pl.pfeile_aus_liste(["a", "b", "c", "neu"], ["", "", "", ""])
check("Liste: eine angefügte Zeile hängt sich an die letzte", (2, 3, False) in pf, pf)
pf, fe = pl.pfeile_aus_liste(["a", "b", "c", "d"], ["c", "–; d", "", ""])
check("Liste: „–“ trennt von der nächsten Zeile, weitere Nachfolger mit Namen",
      pf == [(0, 1, False), (0, 2, False), (1, 3, False), (2, 3, False)] and not fe, pf)
pf, fe = pl.pfeile_aus_liste(["a", "b", "c"], ["", "", "zurück: a"])
check("Liste: „zurück: Name“ ist eine Rückführung", (2, 0, True) in pf and not fe, pf)
for zellen, erwartet in [(["x", "", ""], "nicht in dieser Liste"), (["", "a", ""], "weiter oben"),
                         (["zurück: c", "", ""], "nach unten"), (["a", "", ""], "eigener Nachfolger")]:
    _, fe = pl.pfeile_aus_liste(["a", "b", "c"], zellen)
    check(f"Liste: Fehler mit Zeile, wenn {erwartet}", fe and fe[0][0] in (1, 2) and erwartet in fe[0][1], fe)
_, fe = pl.pfeile_aus_liste(["a", "b", "A"], ["", "", ""])
check("Liste: doppelter Name (Gross/klein egal) ist ein Fehler", fe and "mehrfach" in fe[0][1], fe)

# --- Materialfluss --------------------------------------------------------------
# Endprodukt aus k1 (eigener Prozess aus Rohstoff r) und k2 (Zukauf); u ist ein Hilfsschritt ohne Material
g = graph({"e1": "End", "e2": "End", "k1a": "K", "k1b": "K", "u": "K", "x": "Sonst"},
          [("e1", "e2"), ("k1a", "k1b")],
          inputs={"e1": ["k1", "k2"], "k1a": ["r"]}, outputs={"e2": ["prod"], "k1b": ["k1"], "x": ["fremd"]},
          materialien={"prod": "Finished Medical Device", "k1": "Sub-Assembly", "k2": "Component / Purchased Part",
                       "r": "Raw Material", "fremd": "Finished Good", "wip": "Work in Progress (WIP) / Intermediate Product"})
hk = pl.herkunft(g, "prod")
check("Herkunft: Stufen zählen Prozesse (Produkt 0, Komponenten 1, Rohstoff 2)",
      (hk["prod"], hk["k1"], hk["k2"], hk["r"]) == (0, 1, 1, 2), hk)
check("Herkunft: zum beteiligten Prozess gehören alle seine Schritte, auch ohne Material (u)",
      {"e1", "e2", "k1a", "k1b", "u"} <= set(hk) and "x" not in hk and "fremd" not in hk, sorted(hk))
check("Herkunft: von einem Schritt oder einem Prozess aus wie vom Material",
      set(pl.herkunft(g, "e1")) - {"prod"} == set(hk) - {"prod"} and set(pl.herkunft(g, "End")) == set(pl.herkunft(g, "e1")))
check("Produkte und Komponenten: Endprodukte gehen nirgends mehr ein; Komponenten sind Stufe 1",
      pl.produkte(g, lambda d: d["typ"] in ("Finished Good", "Finished Medical Device")) == ["fremd", "prod"]
      and pl.komponenten(g, "prod") == ["k1", "k2"])
check("Lücke: ein Zwischenprodukt ohne erzeugenden Schritt, nicht aber Rohstoff oder Zukaufteil",
      pl.material_luecken(g, lambda d: d["typ"] in ("Raw Material", "Component / Purchased Part")).keys() == {"wip"})

g = graph({"p": "Pool", "a": "A", "b": "B", "e": "End", "z": "Z"}, [],
          inputs={"a": ["pool"], "b": ["pool"], "e": ["la"], "z": ["anderes"]},
          outputs={"p": ["pool"], "a": ["la"], "b": ["lb"], "e": ["prod"]},
          materialien={m: "x" for m in ("pool", "la", "lb", "prod", "anderes")})
vw = pl.verwendung(g, "pool")
check("Verwendung: ein gemeinsames Zwischenprodukt geht in beide Lösungen und weiter ins Produkt",
      {m for m in vw if m in g.materialien} == {"pool", "la", "lb", "prod"} and "z" not in vw
      and (vw["pool"], vw["la"], vw["lb"], vw["prod"]) == (0, 1, 1, 2), vw)

g = graph({"a": "P", "b": "P"}, [], inputs={"a": ["m"]}, outputs={"b": ["m"]}, materialien={"m": "x"})
check("Robust: ein Prozess, der sein eigenes Material wieder verbraucht, endet (kein Kreislauf)",
      set(pl.herkunft(g, "m")) == {"m", "a", "b"} and set(pl.verwendung(g, "m")) == {"m", "a", "b"}
      and pl.verwendung(g, "m")["m"] == 0 and pl.herkunft(g, "m")["m"] == 0)

bestanden = sum(ergebnisse)
print(f"\n{bestanden}/{len(ergebnisse)} Checks bestanden")
sys.exit(0 if bestanden == len(ergebnisse) else 1)
