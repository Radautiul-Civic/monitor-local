/* Peisajul fiecărei localități, desenat în pagină: relieful după altitudine, case și biserici după regiune, orașul mai înalt decât comuna.
   Același sat arată mereu la fel (numele lui e sămânța), dar cerul, zăpada și ferestrele se schimbă cu vremea și cu ora. */
(function () {
  "use strict";
  var W = 1200, H = 300, NEG = "#3b4148";
  var ARDEAL = "alba arad bihor bistrita-nasaud brasov caras-severin cluj covasna harghita hunedoara mures salaj satu-mare sibiu timis maramures".split(" ");
  var MUNTE = "brasov covasna harghita neamt suceava maramures bistrita-nasaud hunedoara alba gorj sibiu".split(" "), CAMPIE = "braila calarasi ialomita galati teleorman giurgiu olt dolj ilfov constanta tulcea timis arad satu-mare buzau".split(" ");
  var MARE = "constanta mangalia eforie navodari techirghiol costinesti corbu limanu 23-august tuzla agigea".split(" "), DELTA = "sulina crisan sfantu-gheorghe c-a-rosetti chilia-veche maliuc pardina ceatalchioi".split(" ");
  function peisaj(o) {   // {judet, loc, tip, alt, cod, ora}
    var s = 7, i, t = o.judet + "/" + o.loc; for (i = 0; i < t.length; i++) s = (s * 31 + t.charCodeAt(i)) >>> 0;
    function R() { s = (s + 0x6d2b79f5) >>> 0; var x = Math.imul(s ^ (s >>> 15), 1 | s); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; }
    function ri(a, b) { return Math.round(a + R() * (b - a)); }
    function din(L) { return L[Math.floor(R() * L.length)]; }
    var c = o.cod, nins = c >= 71 && c <= 77 || c === 85 || c === 86, ploua = c >= 51 && c <= 67 || c >= 80 && c <= 82 || c >= 95, noros = nins || ploua || c === 3 || c >= 45 && c <= 48, amurg = !noros && (o.ora >= 16 && o.ora < 21 || o.ora >= 5 && o.ora < 8), seara = o.ora >= 17 || o.ora < 7;
    var CER = nins ? "#e3ebf3" : noros ? "#d5e0ea" : amurg ? "#f7e3d2" : "#dcebf8", GEAM = seara ? "#f4c14f" : "#3d6a99", G = nins ? ["#edf3f3", "#dfeaea", "#cddede"] : ["#cfe5d6", "#a9d3ba", "#7dba97"], ACOP = ["#c0583a", "#a94f35", "#7a4e3a", "#8c4a35"];
    var rel = o.alt != null ? (o.alt > 520 ? "munte" : o.alt > 210 ? "deal" : "campie") : MUNTE.indexOf(o.judet) >= 0 ? "munte" : CAMPIE.indexOf(o.judet) >= 0 ? "campie" : "deal", mare = o.judet === "constanta" && MARE.indexOf(o.loc) >= 0, delta = o.judet === "tulcea" && DELTA.indexOf(o.loc) >= 0;
    if (mare || delta) rel = "campie";
    var h = "";
    function r(x, y, w, hh, f, e) { return '<rect x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + w.toFixed(1) + '" height="' + hh.toFixed(1) + '" fill="' + f + '"' + (e || "") + "/>"; }
    function p(d, f, e) { return '<path d="' + d + '" fill="' + f + '"' + (e || "") + "/>"; }
    function nor(x, y, k) { return '<g fill="#fff" opacity=".9"><ellipse cx="' + x + '" cy="' + y + '" rx="' + 34 * k + '" ry="' + 13 * k + '"/><ellipse cx="' + (x + 22 * k) + '" cy="' + (y - 9 * k) + '" rx="' + 24 * k + '" ry="' + 14 * k + '"/><ellipse cx="' + (x - 18 * k) + '" cy="' + (y - 5 * k) + '" rx="' + 18 * k + '" ry="' + 11 * k + '"/></g>'; }
    function acoperis(x, y, w, hh, f) { return p("M" + (x - 5) + " " + (y + 1) + " L" + (x + w / 2) + " " + (y - hh) + " L" + (x + w + 5) + " " + (y + 1) + " Z", f) + (nins ? p("M" + (x + w * .14 - 3) + " " + (y - hh * .3) + " L" + (x + w / 2) + " " + (y - hh - 1) + " L" + (x + w * .86 + 3) + " " + (y - hh * .3) + " Q" + (x + w / 2) + " " + (y - hh * .46) + " " + (x + w * .14 - 3) + " " + (y - hh * .3) + " Z", "#fff") : ""); }
    function brad(x, y, hh) { var w = hh * .42; return p("M" + x + " " + (y - hh) + " l" + w * .55 + " " + hh * .55 + " h" + -w * .25 + " l" + w * .4 + " " + hh * .45 + " h" + -w * 1.4 + " l" + w * .4 + " " + -hh * .45 + " h" + -w * .25 + " Z", nins ? din(["#5b8a78", "#6b9787"]) : din(["#2f6b4f", "#3a7a5a", "#285e45"])) + (nins ? p("M" + x + " " + (y - hh) + " l" + w * .3 + " " + hh * .3 + " h" + -w * .6 + " Z", "#fff") : ""); }
    function copac(x, y, k) { return r(x - 2, y - 4, 4, k + 4, "#7a4e3a") + '<circle cx="' + x + '" cy="' + (y - k * .4).toFixed(1) + '" r="' + k + '" fill="' + (nins ? "#dbe7e6" : din(["#5a9e7a", "#4f9170", "#6aaa86"])) + '"/>'; }
    function casa(x, y, w) {
      var hh = ri(25, 31), z = din(["#fffaf0", "#f6e3b4", "#f3d3c2", "#dbe7f0", "#fffaf0", "#e5eed8"]), k = r(x, y - hh, w, hh, z) + acoperis(x, y - hh, w, w * .42, din(ACOP));
      if (R() < .45) k = r(x + w * .7, y - hh - w * .36, 6, 14, "#9a5a45") + k;
      return k + r(x + w * .2, y - hh + 9, 8, 10, GEAM) + r(x + w * .62, y - hh + 9, 8, 10, GEAM);
    }
    function etaj(x, y, w, hh) {   // casă de oraș, cu etaje
      var z = din(["#f3d27a", "#efc4b4", "#c9dcef", "#cfe0bd", "#f0dcc0", "#e8dff0"]), k = r(x, y - hh, w, hh, z) + r(x - 2, y - hh - 4, w + 4, 6, "#fffaf0"), n = Math.floor(w / 18), e, a;
      if (nins) k += r(x - 2, y - hh - 8, w + 4, 5, "#fff", ' rx="2"');
      for (e = 0; e < Math.floor(hh / 27); e++) for (a = 0; a < n; a++) k += r(x + (a + .5) * w / n - 4, y - hh + 11 + e * 27, 8, 14, seara && R() < .35 ? "#6d86a3" : GEAM, ' rx="' + (e ? 1 : 4) + '"');
      return k;
    }
    function cruce(x, y) { return p("M" + x + " " + y + " v-14 M" + (x - 5) + " " + (y - 9) + " h10", "none", ' stroke="#c9a24a" stroke-width="2.4" stroke-linecap="round"'); }
    function bisericaArdeal(x, y, k) { return r(x + 30, y - 46 * k, 92, 46 * k, "#fffaf0") + acoperis(x + 30, y - 46 * k, 92, 30, "#a94f35") + [48, 72, 96].map(function (a) { return r(x + a, y - 34 * k, 8, 22, GEAM, ' rx="4"'); }).join("") + r(x, y - 84 * k, 34, 84 * k, "#f6efdf") + p("M" + (x - 5) + " " + (y - 84 * k + 1) + " L" + (x + 17) + " " + (y - 84 * k - 50) + " L" + (x + 39) + " " + (y - 84 * k + 1) + " Z", "#8c4a35") + cruce(x + 17, y - 84 * k - 49) + '<circle cx="' + (x + 17) + '" cy="' + (y - 84 * k + 18) + '" r="9" fill="#fff" stroke="#c9a24a" stroke-width="2"/>' + r(x + 11, y - 24, 13, 24, "#6b4a36", ' rx="6"'); }
    function turla(x, y, w) { return r(x - w / 2, y - 30, w, 31, "#fffaf0") + r(x - 3, y - 23, 6, 15, GEAM, ' rx="3"') + p("M" + (x - w / 2 - 4) + " " + (y - 29) + " Q" + (x - w / 2 - 5) + " " + (y - 45) + " " + x + " " + (y - 56) + " Q" + (x + w / 2 + 5) + " " + (y - 45) + " " + (x + w / 2 + 4) + " " + (y - 29) + " Z", "#6f7f8c") + cruce(x, y - 55); }
    function bisericaRas(x, y, k) { var w = 128; return turla(x + 34, y - 58 * k, 22) + turla(x + 84, y - 58 * k, 28) + r(x, y - 44 * k, w, 44 * k, "#fffaf0") + p("M" + (x - 9) + " " + (y - 44 * k + 2) + " L" + (x + 14) + " " + (y - 66 * k) + " L" + (x + w - 14) + " " + (y - 66 * k) + " L" + (x + w + 9) + " " + (y - 44 * k + 2) + " Z", nins ? "#f4f7f9" : "#7a4e3a") + [38, 64, 90].map(function (a) { return r(x + a, y - 32 * k, 8, 20, GEAM, ' rx="4"'); }).join("") + r(x + 11, y - 25, 14, 25, "#6b4a36", ' rx="7"') + r(x, y - 5, w, 5, "#d9cdb4"); }
    function primarie(x, y, k) {
      var w = 150, hh = 64 * k, a, q = r(x + w / 2 - 17, y - hh - 52, 34, 54, "#f0e2c4") + p("M" + (x + w / 2 - 22) + " " + (y - hh - 51) + " L" + (x + w / 2) + " " + (y - hh - 86) + " L" + (x + w / 2 + 22) + " " + (y - hh - 51) + " Z", "#6f7f8c") + '<circle cx="' + (x + w / 2) + '" cy="' + (y - hh - 32) + '" r="10" fill="#fff" stroke="#c9a24a" stroke-width="2"/>' + p("M" + (x + w / 2) + " " + (y - hh - 32) + " v-6 m0 6 l5 2", "none", ' stroke="' + NEG + '" stroke-width="2" stroke-linecap="round"');
      q += r(x, y - hh, w, hh, "#f4e8cf") + p("M" + (x - 5) + " " + (y - hh + 1) + " L" + (x + 14) + " " + (y - hh - 18) + " L" + (x + w - 14) + " " + (y - hh - 18) + " L" + (x + w + 5) + " " + (y - hh + 1) + " Z", nins ? "#f4f7f9" : "#6f7f8c") + r(x, y - hh / 2 - 1, w, 3, "#fffaf0");
      for (a = 0; a < 7; a++) if (a !== 3) q += r(x + 9 + a * 20, y - hh + 10, 9, 17, GEAM, ' rx="4"') + r(x + 9 + a * 20, y - hh / 2 + 9, 9, 15, GEAM);
      return q + r(x + w / 2 - 6, y - hh + 10, 12, 17, GEAM, ' rx="5"') + r(x + w / 2 - 9, y - 26, 18, 26, "#6b4a36", ' rx="8"') + ["#2b5ea8", "#f2c230", "#cf3a33"].map(function (f, n) { return r(x + w / 2 + 12 + n * 5, y - hh / 2 - 8, 5, 10, f); }).join("");
    }
    function unda(y, a, f) { var x, d = "M0 " + H + " L0 " + (y + ri(-a, a)); for (x = 200; x <= W; x += 200) d += " S" + (x - 100) + " " + (y + ri(-a, a)) + " " + x + " " + (y + ri(-a, a)); return p(d + " L" + W + " " + H + " Z", f); }
    // cerul
    if (!noros) h += '<circle cx="' + (860 + ri(0, 180)) + '" cy="' + (amurg ? 112 : 58) + '" r="30" fill="' + (amurg ? "#fbc27a" : "#fdeab4") + '"/>';
    if (c !== 0 || c == null) for (i = 0; i < (noros ? 6 : 3); i++) h += nor(Math.round(150 + i * (noros ? 180 : 380) + ri(-40, 60)), ri(34, 74), +(0.8 + R() * .5).toFixed(2));
    // relieful
    if (rel === "munte") { var x, y, d = "M0 " + H + " L0 190", V = []; for (x = 0; x < W; x += ri(150, 210)) { y = ri(82, 128); V.push([x + 85, y]); d += " L" + (x + 85) + " " + y + " L" + (x + 175) + " " + ri(160, 185); } h += p(d + " L" + W + " 180 L" + W + " " + H + " Z", nins ? "#cbd9e2" : "#b5cdd6") + V.map(function (v) { return p("M" + v[0] + " " + v[1] + " l22 24 l-12 -3 l-9 8 l-9 -7 l-13 4 Z", "#fff", ' opacity=".95"'); }).join(""); h += unda(196, 14, G[1]); for (i = 0; i < 30; i++) h += brad(ri(0, W), 224 + ri(-14, 8), ri(26, 44)); h += unda(228, 6, G[2]); }
    else if (rel === "deal") { h += unda(168, 22, G[0]) + unda(202, 16, G[1]); for (i = 0; i < 9; i++) h += copac(ri(20, W - 20), 218 + ri(-8, 8), ri(8, 12)); h += unda(232, 6, G[2]); }
    else { h += unda(216, 4, mare || delta ? "#9cc6e6" : G[0]); if (mare || delta) { h += r(0, 216, W, 90, "#9cc6e6"); for (i = 0; i < 12; i++) h += r(ri(0, 1100), 222 + i % 4 * 5, ri(50, 130), 2.4, "#fff", ' rx="1.2" opacity=".7"'); h += p("M" + (i = ri(80, 180)) + " 226 h44 l-8 11 h-28 Z M" + (i + 20) + " 224 v-34 l20 30 Z", "#fff", ' stroke="#c0583a" stroke-width="2" stroke-linejoin="round"') + unda(243, 3, mare ? "#ecd9ac" : G[1]); } else { h += unda(230, 3, nins ? G[1] : "#ecd28a") + unda(241, 2, G[1]); for (i = 0; i < 10; i++) { var px = ri(10, W - 10), ph = ri(38, 58); h += r(px - 1.5, 236, 3, 8, "#7a4e3a") + '<ellipse cx="' + px + '" cy="' + (238 - ph / 2) + '" rx="' + (ph * .16).toFixed(1) + '" ry="' + ph / 2 + '" fill="' + (nins ? "#dbe7e6" : "#6aaa86") + '"/>'; } } }
    // așezarea
    var Y = 264, oras = o.tip && o.tip !== "comună", mun = o.tip === "municipiu" || o.tip === "sector", mij = ri(520, 600), ard = ARDEAL.indexOf(o.judet) >= 0, bis = ard ? bisericaArdeal : bisericaRas, x2;
    if (!oras) for (i = 0; i < 9; i++) h += casa(ri(20, W - 70), Y - ri(14, 20), ri(32, 38));
    h += oras ? "" : unda(256, 3, G[1]);
    var st = 26, dr;
    if (oras) {
      for (x2 = 30; x2 < W - 60;) { var w2 = ri(56, 88), hh2 = ri(mun ? 74 : 52, mun ? 112 : 80); if (x2 + w2 < mij - 150 || x2 > mij + 215) { h += R() < (mun ? .88 : .66) ? etaj(x2, Y, w2, hh2) : casa(x2 + 6, Y, 46); } else if (x2 < mij - 150) { x2 = mij + 216; continue; } x2 += w2 + ri(2, 16); }
      h += bis(mij - 145, Y, 1.05) + primarie(mij + 40, Y, 1.1);
    } else {
      dr = mij + (ard ? 132 : 142); h += bis(mij, Y, 1);
      for (x2 = st; x2 < W - 50;) { var w3 = ri(42, 54); if (x2 + w3 < mij - 14 || x2 > dr) { h += R() < .72 ? casa(x2, Y, w3) : copac(x2 + 18, Y - 16, ri(12, 17)); } x2 += w3 + ri(14, 34); }
    }
    for (i = 0; i < 9; i++) { x2 = ri(0, W); if (x2 < mij - (oras ? 160 : 12) || x2 > mij + (oras ? 220 : 150)) h += rel === "munte" ? brad(x2, Y + 4, ri(30, 48)) : copac(x2, Y - 8, ri(9, 13)); }
    h += r(0, Y, W, H - Y, nins ? "#f2f5f6" : oras ? "#d8d0c0" : "#c5dcb9") + (oras ? "" : p("M0 292 Q300 276 600 288 T1200 282 L1200 292 Q900 298 600 297 T0 300 Z", nins ? "#e1e8ea" : "#e3d6b8"));
    return { cer: CER, svg: '<svg class="pz" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="xMidYMax slice" aria-hidden="true">' + h + "</svg>" };
  }
  // ninsoarea și ploaia de azi, peste ilustrație (se opresc la „mișcare redusă”)
  function efect(c) {
    var nins = c >= 71 && c <= 77 || c === 85 || c === 86, ploua = c >= 51 && c <= 67 || c >= 80 && c <= 82 || c >= 95; if (!nins && !ploua) return "";
    var h = "", i; for (i = 0; i < 34; i++) h += '<i style="left:' + (i * 2.97 + i * 37 % 3).toFixed(1) + "%;animation-delay:-" + (i * 0.731 % (nins ? 9 : 1.4)).toFixed(2) + "s;animation-duration:" + (nins ? 7 + i % 5 : 1.1 + i % 4 * .12).toFixed(2) + 's"></i>';
    return '<div class="cade ' + (nins ? "zap" : "plo") + '" aria-hidden="true">' + h + "</div>";
  }
  window.Peisaj = { desen: peisaj, efect: efect };
})();
