/* Logoul Monitor Local (1.01.2027): fiecare cifră e o casă. Numărul e viu: câte hotărâri noi am găsit în ultimele șapte zile.
   Fără număr (site oprit, favicon, tipar): două case lipite, care fac litera m; ușa luminată e locul unde s-a hotărât ceva. */
(function () {
  "use strict";
  // o casă: pereți de la y la 46, vârful la 1; colțurile ușor rotunjite
  function casa(x, w, cls) { var m = x + w / 2; return '<path class="' + cls + '" d="M' + x + " 15.500Q" + x + " 14 " + (x + 1.3) + " 13.100L" + (m - 1.5) + " 1.900Q" + m + " .800 " + (m + 1.5) + " 1.900L" + (x + w - 1.3) + " 13.100Q" + (x + w) + " 14 " + (x + w) + " 15.500V43.500Q" + (x + w) + " 46 " + (x + w - 2.5) + " 46H" + (x + 2.5) + "Q" + x + " 46 " + x + ' 43.500Z"/>'; }
  function cifre(n) {
    var s = String(Math.round(n)), w = 29, g = 3, L = s.length * (w + g) - g;
    return '<svg class="lg" viewBox="0 0 ' + L + ' 46.500" aria-hidden="true">' + s.split("").map(function (c, i) { var u = i === s.length - 1; return casa(i * (w + g), w, u ? "lu" : "lc") + '<text class="' + (u ? "tu" : "tc") + '" x="' + (i * (w + g) + w / 2) + '" y="39.200">' + c + "</text>"; }).join("") + "</svg>";
  }
  var M = '<svg class="lg" viewBox="0 0 53 46.500" aria-hidden="true"><path class="lc" d="M0 15.500Q0 14 1.300 13.100L12.200 2Q13.500 .800 14.800 2L26.500 13.600L38.200 2Q39.500 .800 40.800 2L51.700 13.100Q53 14 53 15.500V43.500Q53 46 50.500 46H44.500V29Q44.500 24 39.500 24T34.500 29V46H18.500V29Q18.500 24 13.500 24T8.500 29V46H2.500Q0 46 0 43.500Z"/><path class="lu" d="M44.500 46V29Q44.500 24 39.500 24T34.500 29V46Z"/></svg>';
  // logoul întreg: semnul, numele și rândul care spune ce e numărul
  function intreg(n) { return (n ? cifre(n) : M) + "<span><b>Monitor Local</b><small>" + (n ? (n === 1 ? "hotărâre nouă" : "hotărâri noi") + " în 7 zile" : "ce se hotărăște la tine") + "</small></span>"; }
  window.Logo = { cifre: cifre, semn: M, intreg: intreg };
})();
