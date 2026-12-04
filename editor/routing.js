/*
 * Routing: rechtwinklige Linien zwischen Kästen.
 *
 * Weiss nichts über Prozesse oder Schritte. Eingabe sind Kästen (Rechtecke)
 * und Verbindungen mit der Seite, an der sie aus- und eintreten; Ausgabe sind
 * Punktfolgen nur aus senkrechten und waagrechten Abschnitten, die nie durch
 * einen Kasten gehen, und Plätze für Beschriftungen, die nichts überdecken.
 *
 *   1. Anschlüsse: je Kastenseite verteilt, jeder möglichst genau gegenüber
 *      seiner Gegenstelle — liegt sie gegenüber, wird die Linie gerade.
 *   2. Raster: Linien an den Kastenrändern (mit Abstand), mehrere Spuren in den
 *      Lücken zwischen Kästen und aussen herum.
 *   3. Suche: A* je Verbindung; Kosten = Länge + Knicke + belegte Spuren +
 *      Kreuzungen. Spätere Verbindungen weichen früheren aus.
 *   4. Beschriftung: neben dem längsten Abschnitt, frei von Kästen und
 *      anderen Beschriftungen.
 *
 * Im Browser als `Routing`, in Node über `require`.
 */
(function (ausgabe) {
  "use strict";
  const RICHTUNG = {rechts: [1, 0], links: [-1, 0], unten: [0, 1], oben: [0, -1]};
  const NAMEN = ["rechts", "links", "unten", "oben"];
  const r1 = v => Math.round(v * 2) / 2;

  function verteileAnschluesse(kanten, box, abstand, spur) {
    // Je (Kasten, Seite) die Anschlüsse. Wunschlage: die Mitte des Bereichs, den beide
    // Kästen auf dieser Achse gemeinsam haben — so wählen beide Enden dieselbe Höhe
    // und die Linie wird gerade; ohne gemeinsamen Bereich die Mitte der Gegenstelle.
    const gruppen = new Map(), ergebnis = new Map();
    const merke = (k, ende, kasten, seite, gegen) => {
      const schluessel = kasten.id + "|" + seite;
      if (!gruppen.has(schluessel)) gruppen.set(schluessel, {kasten, seite, eintraege: []});
      const waagrecht = seite === "oben" || seite === "unten";
      const [a1, a2, b1, b2] = waagrecht ? [kasten.x, kasten.x + kasten.w, gegen.x, gegen.x + gegen.w] : [kasten.y, kasten.y + kasten.h, gegen.y, gegen.y + gegen.h];
      const lo = Math.max(a1, b1), hi = Math.min(a2, b2);
      const wunsch = hi > lo ? (lo + hi) / 2 : (b1 + b2) / 2;
      gruppen.get(schluessel).eintraege.push({k, ende, wunsch});
    };
    for (const k of kanten) {
      merke(k, "von", box.get(k.von), k.vonSeite, box.get(k.nach));
      merke(k, "nach", box.get(k.nach), k.nachSeite, box.get(k.von));
    }
    for (const {kasten: b, seite, eintraege} of gruppen.values()) {
      const waagrecht = seite === "oben" || seite === "unten";
      const anfang = waagrecht ? b.x : b.y, laenge = waagrecht ? b.w : b.h;
      const rand = Math.min(12, laenge / 4), lo = anfang + rand, hi = anfang + laenge - rand;
      const mitte = anfang + laenge / 2, n = eintraege.length;
      // Abstand zwischen Anschlüssen: mindestens anderthalb Spuren, bei Platz gleichmässig über die Seite
      const luecke = Math.min(Math.max(spur * 1.5, (hi - lo) / (n + 1)), (hi - lo) / Math.max(1, n - 1));
      // Ein einzelner Anschluss ohne Gegenstelle in Reichweite sitzt mittig; sonst der Wunsch
      eintraege.sort((a, b2) => a.wunsch - b2.wunsch);
      let lage = eintraege.map(e => Math.min(hi, Math.max(lo, n === 1 && (e.wunsch < lo || e.wunsch > hi) ? mitte : e.wunsch)));
      for (let i = 1; i < n; i++) lage[i] = Math.max(lage[i], lage[i - 1] + luecke);
      const ueber = lage[n - 1] - hi;
      if (ueber > 0) lage = lage.map(v => v - ueber);
      for (let i = n - 2; i >= 0; i--) lage[i] = Math.min(lage[i], lage[i + 1] - luecke);
      lage = lage.map(v => r1(Math.max(lo, v)));
      eintraege.forEach((e, i) => {
        const [dx, dy] = RICHTUNG[seite];
        const p = waagrecht ? [lage[i], seite === "oben" ? b.y : b.y + b.h] : [seite === "links" ? b.x : b.x + b.w, lage[i]];
        ergebnis.set(e.k.id + "|" + e.ende, {punkt: p, stich: [r1(p[0] + dx * abstand), r1(p[1] + dy * abstand)], seite});
      });
    }
    return ergebnis;
  }

  function rasterLinien(kaesten, anschluesse, abstand, spur, achse) {
    const werte = new Set();
    const lo = k => achse === "x" ? k.x : k.y, groesse = k => achse === "x" ? k.w : k.h;
    for (const k of kaesten) { werte.add(r1(lo(k) - abstand)); werte.add(r1(lo(k) + groesse(k) + abstand)); }
    for (const a of anschluesse.values()) werte.add(achse === "x" ? a.stich[0] : a.stich[1]);
    // Spuren in den Lücken zwischen Kastenrändern
    const raender = [...new Set(kaesten.flatMap(k => [lo(k), lo(k) + groesse(k)]))].sort((a, b) => a - b);
    for (let i = 0; i + 1 < raender.length; i++) {
      const a = raender[i] + abstand, b = raender[i + 1] - abstand;
      if (b - a < 2) continue;
      const mitte = (a + b) / 2;
      werte.add(r1(mitte));
      for (let j = 1; j <= 3; j++) for (const v of [mitte - j * spur, mitte + j * spur]) if (v > a && v < b) werte.add(r1(v));
    }
    // aussen herum
    const min = Math.min(...kaesten.map(lo)) - abstand, max = Math.max(...kaesten.map(k => lo(k) + groesse(k))) + abstand;
    for (let j = 1; j <= 4; j++) { werte.add(r1(min - j * spur)); werte.add(r1(max + j * spur)); }
    return [...werte].sort((a, b) => a - b);
  }

  class Haufen {
    constructor() { this.a = []; }
    push(e) { const a = this.a; a.push(e); let i = a.length - 1; while (i) { const p = (i - 1) >> 1; if (a[p][0] <= a[i][0]) break; [a[p], a[i]] = [a[i], a[p]]; i = p; } }
    pop() {
      const a = this.a, oben = a[0], letzt = a.pop();
      if (a.length) { a[0] = letzt; let i = 0; for (;;) { const l = 2 * i + 1, r = l + 1; let m = i;
        if (l < a.length && a[l][0] < a[m][0]) m = l; if (r < a.length && a[r][0] < a[m][0]) m = r;
        if (m === i) break; [a[m], a[i]] = [a[i], a[m]]; i = m; } }
      return oben;
    }
    get size() { return this.a.length; }
  }

  function vereinfache(punkte) {
    const p = punkte.filter((q, i) => i === 0 || q[0] !== punkte[i - 1][0] || q[1] !== punkte[i - 1][1]);
    return p.filter((q, i) => i === 0 || i === p.length - 1 ||
      !((p[i - 1][0] === q[0] && q[0] === p[i + 1][0]) || (p[i - 1][1] === q[1] && q[1] === p[i + 1][1])));
  }

  function route({kaesten, kanten, abstand = 12, spur = 8, knick = 40, belegt = 3, kreuz = 30}) {
    const box = new Map(kaesten.map(k => [k.id, k]));
    kanten = kanten.filter(k => box.has(k.von) && box.has(k.nach));
    const anschl = verteileAnschluesse(kanten, box, abstand, spur);
    const xs = rasterLinien(kaesten, anschl, abstand, spur, "x"), ys = rasterLinien(kaesten, anschl, abstand, spur, "y");
    const nx = xs.length, ny = ys.length, xi = new Map(xs.map((v, i) => [v, i])), yi = new Map(ys.map((v, i) => [v, i]));
    // Im Kasten (mit Abstand) ist kein Weg; die Ränder bei genau „abstand“ sind frei
    const innen = (x, y) => kaesten.some(b => x > b.x - abstand + 0.25 && x < b.x + b.w + abstand - 0.25 && y > b.y - abstand + 0.25 && y < b.y + b.h + abstand - 0.25);
    const gesperrt = new Uint8Array(nx * ny);
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) gesperrt[j * nx + i] = innen(xs[i], ys[j]) ? 1 : 0;
    const frei = (i1, j1, i2, j2) => !innen((xs[i1] + xs[i2]) / 2, (ys[j1] + ys[j2]) / 2);
    const genutzt = new Map(), punktNutzung = new Map();   // Abschnitt -> Zahl, Punkt -> "h"/"v"
    const abschnitt = (a, b) => a < b ? a + ">" + b : b + ">" + a;
    const wege = {}, schilder = {}, notfall = [];

    for (const k of kanten) {
      const A = anschl.get(k.id + "|von"), Z = anschl.get(k.id + "|nach");
      const s = (yi.get(A.stich[1]) ?? -1) * nx + (xi.get(A.stich[0]) ?? -1), z = (yi.get(Z.stich[1]) ?? -1) * nx + (xi.get(Z.stich[0]) ?? -1);
      const richtungStart = NAMEN.indexOf(A.seite), richtungZiel = NAMEN.indexOf({rechts: "links", links: "rechts", unten: "oben", oben: "unten"}[Z.seite]);
      const g = new Map(), vor = new Map(), offen = new Haufen();
      const h = n => Math.abs(xs[n % nx] - Z.stich[0]) + Math.abs(ys[(n / nx) | 0] - Z.stich[1]);
      let bester = null;
      if (s >= 0 && z >= 0) {
        const st = s * 4 + richtungStart;
        g.set(st, 0); offen.push([h(s), st]);
        while (offen.size) {
          const [f, zust] = offen.pop();
          if (bester && f >= bester[0]) break;
          const n = zust >> 2, r = zust & 3, gn = g.get(zust);
          if (f > gn + h(n) + 1e-9) continue;
          if (n === z) { const gesamt = gn + (r === richtungZiel ? 0 : knick); if (!bester || gesamt < bester[0]) bester = [gesamt, zust]; continue; }
          const i = n % nx, j = (n / nx) | 0;
          for (let r2 = 0; r2 < 4; r2++) {
            const [dx, dy] = RICHTUNG[NAMEN[r2]], i2 = i + dx, j2 = j + dy;
            if (i2 < 0 || j2 < 0 || i2 >= nx || j2 >= ny) continue;
            const m = j2 * nx + i2;
            if ((gesperrt[m] && m !== z) || !frei(i, j, i2, j2)) continue;
            const laenge = Math.abs(xs[i2] - xs[i]) + Math.abs(ys[j2] - ys[j]);
            const quer = punktNutzung.get(m), waag = dx !== 0;
            let kosten = laenge + (r2 !== r ? knick : 0) + (genutzt.get(abschnitt(n, m)) || 0) * belegt * laenge;
            if (quer && quer !== (waag ? "h" : "v") && m !== z) kosten += kreuz;
            const z2 = m * 4 + r2, g2 = gn + kosten;
            if (g2 < (g.get(z2) ?? Infinity)) { g.set(z2, g2); vor.set(z2, zust); offen.push([g2 + h(m), z2]); }
          }
        }
      }
      let punkte;
      if (bester) {
        const kette = [];
        for (let zust = bester[1]; zust !== undefined; zust = vor.get(zust)) kette.push(zust >> 2);
        kette.reverse();
        for (let t = 0; t + 1 < kette.length; t++) {
          const a = kette[t], b = kette[t + 1];
          genutzt.set(abschnitt(a, b), (genutzt.get(abschnitt(a, b)) || 0) + 1);
          const art = a % nx === b % nx ? "v" : "h";
          for (const p of [a, b]) if (!punktNutzung.has(p)) punktNutzung.set(p, art);
        }
        punkte = vereinfache([A.punkt, ...kette.map(n => [xs[n % nx], ys[(n / nx) | 0]]), Z.punkt]);
      } else {
        // Kein freier Weg (Kästen überlappen): rechtwinklig über die Stiche, damit überhaupt etwas steht
        notfall.push(k.id);
        punkte = vereinfache([A.punkt, A.stich, [Z.stich[0], A.stich[1]], Z.stich, Z.punkt]);
      }
      wege[k.id] = punkte;
    }

    // Beschriftungen: neben dem längsten Abschnitt, nicht über Kästen oder anderen Beschriftungen
    const belegtRect = [];
    const ueberlappt = (a, b, rand) => a.x < b.x + b.w + rand && a.x + a.w + rand > b.x && a.y < b.y + b.h + rand && a.y + a.h + rand > b.y;
    for (const k of kanten) {
      if (!k.schild) continue;
      const p = wege[k.id], w = k.schild.w, hh = k.schild.h, kandidaten = [];
      // je Abschnitt Mitte, dann weiter aussen; je Lage beide Seiten der Linie
      for (let t = 0; t + 1 < p.length; t++) {
        const [x1, y1] = p[t], [x2, y2] = p[t + 1], laenge = Math.abs(x2 - x1) + Math.abs(y2 - y1);
        [0.5, 0.25, 0.75].forEach((anteil, rang) => {
          const guete = laenge - rang * 0.1;
          if (x1 === x2) { const m = y1 + (y2 - y1) * anteil; kandidaten.push([guete, {x: x1 + 4, y: m - hh / 2}], [guete, {x: x1 - w - 4, y: m - hh / 2}]); }
          else { const m = x1 + (x2 - x1) * anteil; kandidaten.push([guete, {x: m - w / 2, y: y1 - hh - 3}], [guete, {x: m - w / 2, y: y1 + 3}]); }
        });
      }
      kandidaten.sort((a, b) => b[0] - a[0]);
      const passt = c => ![...kaesten, ...belegtRect].some(b => ueberlappt({...c, w, h: hh}, b, 2));
      const wahl = (kandidaten.find(([, c]) => passt(c)) || kandidaten[0] || [0, {x: p[0][0], y: p[0][1]}])[1];
      schilder[k.id] = {x: r1(wahl.x), y: r1(wahl.y), w, h: hh};
      belegtRect.push(schilder[k.id]);
    }

    const alle = [...Object.values(wege).flat(), ...kaesten.flatMap(b => [[b.x, b.y], [b.x + b.w, b.y + b.h]]),
                  ...Object.values(schilder).flatMap(s => [[s.x, s.y], [s.x + s.w, s.y + s.h]])];
    const rahmen = {x0: Math.min(...alle.map(p => p[0])), y0: Math.min(...alle.map(p => p[1])),
                    x1: Math.max(...alle.map(p => p[0])), y1: Math.max(...alle.map(p => p[1]))};
    return {wege, schilder, rahmen, notfall};
  }

  ausgabe.route = route;
  ausgabe.vereinfache = vereinfache;
})(typeof module !== "undefined" && module.exports ? module.exports : (globalThis.Routing = {}));
