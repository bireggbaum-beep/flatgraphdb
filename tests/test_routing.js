/*
 * Tests der Routing-Engine (editor/routing.js): rechtwinklig, nie durch einen
 * Kasten, gerade wo es geht, Anschlüsse verteilt, parallele Linien getrennt,
 * Beschriftungen frei.
 *
 *     node tests/test_routing.js
 *
 * Gegenprobe: ROUTING_DATEI=kopie.js node tests/test_routing.js
 */
"use strict";
const pfad = require("path");
const R = require(process.env.ROUTING_DATEI ? pfad.resolve(process.env.ROUTING_DATEI) : pfad.join(__dirname, "..", "editor", "routing.js"));

const ergebnisse = [];
function check(name, ok, detail) {
  ergebnisse.push(!!ok);
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${ok || detail === undefined ? "" : "  " + detail}`);
}
const kasten = (id, x, y, w = 200, h = 80) => ({id, x, y, w, h});
const abschnitte = p => p.slice(1).map((q, i) => [p[i], q]);
const rechtwinklig = p => abschnitte(p).every(([a, b]) => a[0] === b[0] || a[1] === b[1]);
const knicke = p => Math.max(0, p.length - 2);
// Schneidet ein Abschnitt das Innere eines Kastens?
const schneidet = ([a, b], k) => {
  const x1 = Math.min(a[0], b[0]), x2 = Math.max(a[0], b[0]), y1 = Math.min(a[1], b[1]), y2 = Math.max(a[1], b[1]);
  return x2 > k.x && x1 < k.x + k.w && y2 > k.y && y1 < k.y + k.h && !(x1 === x2 && (x1 <= k.x || x1 >= k.x + k.w)) && !(y1 === y2 && (y1 <= k.y || y1 >= k.y + k.h));
};
// Innere Abschnitte (ohne den Stich aus dem eigenen Kasten heraus)
const durchKasten = (p, kaesten) => abschnitte(p).some(s => kaesten.some(k => schneidet(s, k)));

// 1. Gleiche Spalte: gerade
{
  const K = [kasten("a", 0, 0), kasten("b", 0, 150)];
  const w = R.route({kaesten: K, kanten: [{id: "1", von: "a", nach: "b", vonSeite: "unten", nachSeite: "oben"}]}).wege["1"];
  check("Gerade: zwei Kästen übereinander sind eine senkrechte Linie aus zwei Punkten",
        w.length === 2 && w[0][0] === w[1][0] && w[0][1] === 80 && w[1][1] === 150, JSON.stringify(w));
}
// 2. Versetzt: rechtwinklig, höchstens zwei Knicke, Endpunkte auf der richtigen Seite
{
  const K = [kasten("a", 0, 0), kasten("b", 300, 200)];
  const w = R.route({kaesten: K, kanten: [{id: "1", von: "a", nach: "b", vonSeite: "unten", nachSeite: "oben"}]}).wege["1"];
  check("Versetzt: nur senkrechte und waagrechte Abschnitte, höchstens zwei Knicke", rechtwinklig(w) && knicke(w) <= 2, JSON.stringify(w));
  check("Versetzt: Anfang auf der Unterkante von a, Ende auf der Oberkante von b",
        w[0][1] === 80 && w[0][0] > 0 && w[0][0] < 200 && w.at(-1)[1] === 200 && w.at(-1)[0] > 300 && w.at(-1)[0] < 500, JSON.stringify(w));
}
// 3. Hindernis dazwischen
{
  const K = [kasten("a", 0, 0), kasten("m", 0, 150), kasten("c", 0, 300)];
  const w = R.route({kaesten: K, kanten: [{id: "1", von: "a", nach: "c", vonSeite: "unten", nachSeite: "oben"}]}).wege["1"];
  check("Hindernis: die Linie geht um den Kasten dazwischen herum, nicht hindurch", rechtwinklig(w) && !durchKasten(w, [K[1]]), JSON.stringify(w));
}
// 4. Rückführung links herum
{
  const K = [kasten("a", 0, 0), kasten("b", 0, 150), kasten("c", 0, 300)];
  const w = R.route({kaesten: K, kanten: [{id: "1", von: "c", nach: "a", vonSeite: "links", nachSeite: "links"}]}).wege["1"];
  check("Rückführung: links an allen Kästen vorbei, durch keinen hindurch",
        rechtwinklig(w) && !durchKasten(w.slice(1, -1), K) && Math.min(...w.map(p => p[0])) < 0 && knicke(w) === 2, JSON.stringify(w));
}
// 5. Waagrecht ausgerichtet: gerade
{
  // verschieden hoch und nicht mittig: beide Enden treffen sich in der Mitte des gemeinsamen Bereichs
  const K = [kasten("a", 0, 0), kasten("f", 400, 40, 200, 80)];
  const w = R.route({kaesten: K, kanten: [{id: "1", von: "f", nach: "a", vonSeite: "links", nachSeite: "rechts"}]}).wege["1"];
  check("Gerade: halb versetzte Nachbarn treffen sich in der Mitte ihres gemeinsamen Bereichs, eine waagrechte Linie",
        w.length === 2 && w[0][1] === w[1][1] && w[0][1] === 60, JSON.stringify(w));
}
// 6. Mehrere Anschlüsse an einer Seite
{
  const K = [kasten("z", 0, 0, 200, 90), kasten("p", 400, 0, 200, 40), kasten("q", 400, 60, 200, 40), kasten("r", 400, 120, 200, 40)];
  const kanten = ["r", "p", "q"].map(v => ({id: v, von: v, nach: "z", vonSeite: "links", nachSeite: "rechts"}));
  const erg = R.route({kaesten: K, kanten}), enden = kanten.map(k => erg.wege[k.id].at(-1));
  const ys = enden.map(e => e[1]).sort((a, b) => a - b);
  check("Anschlüsse: drei Linien an derselben Seite enden an verschiedenen Punkten mit Abstand",
        enden.every(e => e[0] === 200) && ys[1] - ys[0] >= 6 && ys[2] - ys[1] >= 6, JSON.stringify(enden));
  check("Anschlüsse: die Reihenfolge folgt der Lage der Gegenstellen (keine Kreuzung)",
        erg.wege.p.at(-1)[1] < erg.wege.q.at(-1)[1] && erg.wege.q.at(-1)[1] < erg.wege.r.at(-1)[1]);
}
// 7. Parallele Linien teilen sich keine Spur
{
  const K = [kasten("a", 0, 0), kasten("b", 0, 120), kasten("d", 400, 240), kasten("e", 400, 360)];
  const erg = R.route({kaesten: K, kanten: [{id: "1", von: "a", nach: "d", vonSeite: "rechts", nachSeite: "links"},
                                            {id: "2", von: "b", nach: "e", vonSeite: "rechts", nachSeite: "links"}]});
  const deckt = (s, t) => {
    const [a, b] = s, [c, d] = t;
    if (a[0] === b[0] && c[0] === d[0] && a[0] === c[0]) return Math.min(Math.max(a[1], b[1]), Math.max(c[1], d[1])) - Math.max(Math.min(a[1], b[1]), Math.min(c[1], d[1])) > 0;
    if (a[1] === b[1] && c[1] === d[1] && a[1] === c[1]) return Math.min(Math.max(a[0], b[0]), Math.max(c[0], d[0])) - Math.max(Math.min(a[0], b[0]), Math.min(c[0], d[0])) > 0;
    return false;
  };
  const geteilt = abschnitte(erg.wege["1"]).some(s => abschnitte(erg.wege["2"]).some(t => deckt(s, t)));
  check("Parallel: zwei Linien durch dieselbe Lücke laufen auf getrennten Spuren", !geteilt, JSON.stringify(erg.wege));
}
// 8. Beschriftungen
{
  // ein Kasten rechts neben der Linie: dort ist kein Platz für das Schild
  const K = [kasten("a", 0, 0), kasten("b", 0, 150), kasten("c", 300, 150), kasten("n", 122, 92, 60, 50)];
  const erg = R.route({kaesten: K, kanten: [{id: "1", von: "a", nach: "b", vonSeite: "unten", nachSeite: "oben", schild: {w: 70, h: 16}},
                                            {id: "2", von: "a", nach: "c", vonSeite: "unten", nachSeite: "oben", schild: {w: 70, h: 16}}]});
  const s1 = erg.schilder["1"], s2 = erg.schilder["2"];
  const ueber = (a, b) => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
  check("Beschriftung: liegt über keinem Kasten", ![s1, s2].some(s => K.some(k => ueber(s, k))), JSON.stringify([s1, s2]));
  check("Beschriftung: zwei Schilder überdecken sich nicht", !ueber(s1, s2), JSON.stringify([s1, s2]));
  // zwei Beziehungen zwischen denselben Kästen: ihre Schilder wollen an dieselbe Stelle
  const K2 = [kasten("a", 0, 0), kasten("b", 0, 200)];
  const e2 = R.route({kaesten: K2, kanten: [1, 2].map(i => ({id: String(i), von: "a", nach: "b", vonSeite: "unten", nachSeite: "oben", schild: {w: 70, h: 16}}))});
  check("Beschriftung: an zwei eng parallelen Linien weicht das zweite Schild aus", !ueber(e2.schilder["1"], e2.schilder["2"]), JSON.stringify(e2.schilder));
}
// 9. Gleiche Eingabe, gleiches Ergebnis
{
  const K = [kasten("a", 0, 0), kasten("b", 250, 140), kasten("c", 0, 280)];
  const kanten = [{id: "1", von: "a", nach: "b", vonSeite: "unten", nachSeite: "oben"}, {id: "2", von: "b", nach: "c", vonSeite: "unten", nachSeite: "oben"},
                  {id: "3", von: "c", nach: "a", vonSeite: "links", nachSeite: "links"}];
  check("Deterministisch: zwei Läufe liefern dieselben Linien",
        JSON.stringify(R.route({kaesten: K, kanten}).wege) === JSON.stringify(R.route({kaesten: K, kanten}).wege));
}
// 10. Robust: überlappende Kästen
{
  const K = [kasten("a", 0, 0), kasten("b", 50, 40)];
  let erg = null;
  try { erg = R.route({kaesten: K, kanten: [{id: "1", von: "a", nach: "b", vonSeite: "unten", nachSeite: "oben"}]}); } catch (e) { erg = null; }
  check("Robust: überlappende Kästen ergeben trotzdem eine rechtwinklige Linie statt eines Fehlers", erg && rechtwinklig(erg.wege["1"]), erg && JSON.stringify(erg.wege));
}
// 11. Unbekannte Kästen werden übergangen
{
  const erg = R.route({kaesten: [kasten("a", 0, 0)], kanten: [{id: "1", von: "a", nach: "fehlt", vonSeite: "unten", nachSeite: "oben"}]});
  check("Robust: eine Verbindung zu einem unbekannten Kasten wird übergangen", Object.keys(erg.wege).length === 0);
}

const bestanden = ergebnisse.filter(Boolean).length;
console.log(`\n${bestanden}/${ergebnisse.length} Checks bestanden`);
process.exit(bestanden === ergebnisse.length ? 0 : 1);
