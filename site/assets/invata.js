/* monitor.accessinfo.ro/invata/: alegerea localității, întrebările, testul și fișa de lecție (conținutul e în civic.js). */
(function () {
  "use strict";
  var JUD = "", C = window.Civic, $ = function (i) { return document.getElementById(i); }, q = $("q"), sug = $("sug"), L = [], SEL = -1, GAS = [], D = null, ADR = "";
  function norm(s) { return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function get(f) { return fetch("../judete/" + f + "?v=" + Math.floor(Date.now() / 6e5), { credentials: "same-origin" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  function arata() {
    var s = D ? null : C.aSaptamanii(null), H = location.hash.replace(/^#cv-/, "");
    var A = C.S.slice(); if (D) A.sort(function (a, b) { return (b.l(D) ? 1 : 0) - (a.l(D) ? 1 : 0); });   // întâi cele cu exemplu de aici
    $("lista").innerHTML = A.map(function (x, i) { return C.fisa(x, D, H && C.S.some(function (y) { return y.k === H; }) ? x.k === H : D ? i === 0 : x === s); }).join("");
    C.pornesteTest($("ts"), D);
  }
  /* localitățile cu monitor complet: hotărârile, procesele-verbale și ședințele de acolo, mai noi decât fișa națională */
  function complet(R) {
    if (R.inrolat === undefined) return fetch("../uat/index.json", { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (d) {   // înrolat de curând: lista monitoarelor publice
      R.inrolat = ((d.uat || []).filter(function (u) { return norm(u.nume) === norm(R.nume) && norm(u.judet).replace(/ /g, "-") === JUD; })[0] || {}).slug || ""; return complet(R);
    }).catch(function () { return R; });
    if (!R.inrolat) return R;
    var b = R.inrolat === "radauti" ? "../date.php?f=" : "../uat/" + R.inrolat + "/date/";
    function ia(f) { return fetch(b + f, { credentials: "same-origin" }).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }); }
    return Promise.all([ia("liste.json"), ia("sedinte.json")]).then(function (d) {
      var L = d[0] || {}, S = d[1] || {};
      if ((L.hcl || []).length) R.hcl = L.hcl.map(function (h) { return [h.nr, h.an, h.data, h.titlu, h.pagina || h.pdf]; });
      if ((L.pv || []).length) R.pv = L.pv.map(function (p) { return [p.data, p.titlu, p.pagina || p.pdf]; });
      if ((L.proiecte || []).length) R.proiecte = L.proiecte.map(function (p) { return [p.postat, p.titlu, p.pagina || p.pdf]; });
      if ((S.urmatoare || []).length) R.sedinte = S.urmatoare.map(function (x) { return [x.data, x.ora, "", x.pagina]; });
      return R;
    });
  }
  function incarca(j, l, nume) {
    JUD = j; $("st").textContent = "Se încarcă..."; $("foaie").hidden = true;
    get(j + "/date/loc/" + l + ".json").then(complet).then(function (R) {
      D = C.date(R); ADR = "monitor.accessinfo.ro/judete/" + j + "/" + l + "/"; q.value = D.nume;
      try { localStorage.setItem("invata", JSON.stringify([j, l])); } catch (e) { /* fără stocare */ }
      history.replaceState(null, "", "?judet=" + j + "&loc=" + l + location.hash);
      $("st").innerHTML = (D.H.length ? "Exemplele de mai jos sunt din " + esc(D.nume) + "." : "Pentru " + esc(D.nume) + " nu avem încă hotărâri recente cu subiectul clar, așa că vezi mai mult regulile.") + ' <a href="../judete/' + j + "/" + l + '/">Deschide pagina localității</a>';
      $("te-h").textContent = "Cât știi despre consiliul local din " + D.nume + "?"; $("fb").disabled = false; $("fb").textContent = "Deschide fișa pentru " + D.nume;
      document.title = "Cum se hotărăște " + D.la + "? | AccessInfo"; arata();
      if (location.hash) { var e = document.querySelector(location.hash.replace(/[^#\w-]/g, "")); if (e) e.scrollIntoView(); }
    }, function () { $("st").textContent = "Nu am găsit datele pentru " + (nume || "această localitate") + ". Încearcă alta."; });
  }
  function inchide() { sug.hidden = true; q.setAttribute("aria-expanded", "false"); q.removeAttribute("aria-activedescendant"); SEL = -1; }
  function cauta() {
    var t = norm(q.value); if (t.length < 2) { inchide(); return; }
    GAS = L.filter(function (x) { return x.n.indexOf(t) === 0 || x.n.indexOf(" " + t) >= 0; }).sort(function (a, b) { return (a.n === t ? 0 : 1) - (b.n === t ? 0 : 1) || (a.n.indexOf(t) === 0 ? 0 : 1) - (b.n.indexOf(t) === 0 ? 0 : 1) || b.v - a.v; }).slice(0, 8);
    SEL = -1; sug.innerHTML = GAS.map(function (x, i) { return '<li role="option" id="s' + i + '" data-i="' + i + '" aria-selected="false">' + esc(x.nume) + "<small>" + esc(x.jn) + "</small></li>"; }).join("");
    sug.hidden = !GAS.length; q.setAttribute("aria-expanded", GAS.length ? "true" : "false");
  }
  function alege(i) { var x = GAS[i]; if (!x) return; inchide(); incarca(x.j, x.s, x.nume); }
  q.addEventListener("input", cauta); q.addEventListener("focus", function () { q.select(); });
  q.addEventListener("keydown", function (e) {
    if (e.key === "Escape") inchide();
    else if (e.key === "Enter") { e.preventDefault(); alege(SEL < 0 ? 0 : SEL); }
    else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && GAS.length && !sug.hidden) {
      e.preventDefault(); SEL = (SEL + (e.key === "ArrowDown" ? 1 : -1) + GAS.length) % GAS.length; q.setAttribute("aria-activedescendant", "s" + SEL);
      Array.prototype.forEach.call(sug.children, function (c, i) { c.setAttribute("aria-selected", i === SEL ? "true" : "false"); });
    }
  });
  sug.addEventListener("mousedown", function (e) { var l = e.target.closest("li"); if (l) { e.preventDefault(); alege(+l.getAttribute("data-i")); } });
  q.addEventListener("blur", function () { setTimeout(inchide, 150); });
  $("fb").addEventListener("click", function () {
    if (!D) return; var f = $("foaie"); f.innerHTML = '<p class="tp"><button type="button" id="tip">Tipărește sau salvează PDF</button></p>' + C.lectie(D, ADR); f.hidden = false; f.scrollIntoView({ block: "start" });
    $("tip").onclick = function () { window.print(); };
  });
  arata();
  get("localitati.json").then(function (T) { T.forEach(function (j) { j[2].forEach(function (u) { L.push({ j: j[0], jn: j[1], nume: u[0], s: u[1], v: u[3], n: norm(u[0]) }); }); }); if (document.activeElement === q) cauta(); });
  var P = new URLSearchParams(location.search), ok = function (s) { return /^[a-z0-9-]{2,60}$/.test(s || ""); }, a = [P.get("judet"), P.get("loc")];
  if (!ok(a[1])) try { a = JSON.parse(localStorage.getItem("invata") || "[]"); } catch (e) { a = []; }
  if (ok(a[0]) && ok(a[1])) incarca(a[0], a[1]);
})();
