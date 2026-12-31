/* monitor.accessinfo.ro/invata/: întrebările, testul și fișa de lecție pentru localitatea aleasă (conținutul e în civic.js, alegerea în alege.js). */
(function () {
  "use strict";
  var C = window.Civic, $ = function (i) { return document.getElementById(i); }, D = null, ADR = "";
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function arata() {
    var s = D ? null : C.aSaptamanii(null), H = location.hash.replace(/^#cv-/, "");
    var A = C.S.slice(); if (D) A.sort(function (a, b) { return (b.l(D) ? 1 : 0) - (a.l(D) ? 1 : 0); });   // întâi cele cu exemplu de aici
    $("lista").innerHTML = A.map(function (x, i) { return C.fisa(x, D, H && C.S.some(function (y) { return y.k === H; }) ? x.k === H : D ? i === 0 : x === s); }).join("");
    C.pornesteTest($("ts"), D);
  }
  $("fb").addEventListener("click", function () {
    if (!D) return; var f = $("foaie"); f.innerHTML = '<p class="tp"><button type="button" id="tip">Tipărește sau salvează PDF</button></p>' + C.lectie(D, ADR); f.hidden = false; f.scrollIntoView({ block: "start" });
    $("tip").onclick = function () { window.print(); };
  });
  arata();
  var Tm = window.Termeni;
  if (Tm) {   // cuvintele grele, toate la un loc
    $("cu-l").innerHTML = Tm.lista();
    $("cu-q").addEventListener("input", function () { var q = Tm.simplu(this.value).trim(), n = 0; Array.prototype.forEach.call(document.querySelectorAll(".cu-i"), function (d) { d.hidden = !!q && d.getAttribute("data-c").indexOf(q) < 0; if (!d.hidden) n++; }); $("cu-g").hidden = n > 0; });
    if (/^#cu(vinte$|-)/.test(location.hash)) { var tinta = document.getElementById(location.hash.slice(1)); if (tinta) tinta.scrollIntoView(); }
  }
  window.Alege.porneste(function (R, j, l) {
    D = C.date(R); ADR = "monitor.accessinfo.ro/judete/" + j + "/" + l + "/"; $("foaie").hidden = true;
    $("st").innerHTML = (D.H.length ? "Exemplele de mai jos sunt din " + esc(D.nume) + "." : "Pentru " + esc(D.nume) + " nu avem încă hotărâri recente cu subiectul clar, așa că vezi mai mult regulile.") + ' <a href="../localitatea-mea/?judet=' + j + "&amp;loc=" + l + '">Anul localității și cele cinci misiuni</a>';
    $("te-h").textContent = "Cât știi despre consiliul local din " + D.nume + "?"; $("fb").disabled = false; $("fb").textContent = "Deschide fișa pentru " + D.nume;
    document.title = "Cum se hotărăște " + D.la + "? | AccessInfo"; arata();
  });
})();
