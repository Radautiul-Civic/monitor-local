/* Căutarea în hotărârile din toată țara (judete/cauta.json, judete/teme.json). Adresa paginii ține căutarea: ?q=&tema=&judet=&loc=&zile= */
(function () {
  "use strict";
  var RAD = document.body.getAttribute("data-rad") || "", $ = function (i) { return document.getElementById(i); }, Te = window.Teme, curat = window.Titlu.curat;
  var LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie"];
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : "#"; }
  function nr(n) { return Number(n || 0).toLocaleString("ro-RO"); }
  function de(n) { var r = n % 100; return n >= 20 && (r === 0 || r >= 20) ? " de" : ""; }
  function cheie(s) { return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  function get(f) { return fetch(RAD + f, { credentials: "same-origin" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  function zi(s) { var p = String(s).split("-"); return +p[2] + " " + LUNI[p[1] - 1] + " " + p[0]; }
  var NJ = { "consilii-judetene": "consilii județene", bucuresti: "București" }, S = {}, sar = 0, cer = 0, Tm = null, NL = {};
  function adresa(j, s) { return j === "bucuresti" && /^sectorul-\d$/.test(s) ? "https://sector" + s.slice(-1) + ".accessinfo.ro/" : j === "bucuresti" ? "https://bucuresti.accessinfo.ro/" : j === "consilii-judetene" ? "https://" + encodeURIComponent(s) + ".accessinfo.ro/consiliul-judetean/" : "https://" + encodeURIComponent(j) + ".accessinfo.ro/" + encodeURIComponent(s) + "/"; }

  function citeste() { var p = new URLSearchParams(location.search); S = {}; ["q", "tema", "judet", "loc", "zile"].forEach(function (k) { S[k] = (p.get(k) || "").trim(); }); if (S.tema && !Te.T[S.tema]) S.tema = ""; }
  function param() { var p = new URLSearchParams(); ["q", "tema", "judet", "loc", "zile"].forEach(function (k) { if (S[k]) p.set(k, S[k]); }); return p.toString(); }
  function pune(istoric) { var p = param(); if (istoric) history.pushState(null, "", p ? "?" + p : location.pathname); arata(); }

  function marcheaza(t) {   // cuvintele căutate, evidențiate (după începutul lor, fără diacritice)
    var C = cheie(S.q).split(/[^a-z0-9]+/).filter(function (c) { return c.length > 2 && !/^(din|pentru|privind)$/.test(c); }).map(function (c) { return c.length > 5 ? c.slice(0, c.length - 2) : c.length > 3 ? c.slice(0, c.length - 1) : c; });
    if (!C.length) return esc(t);
    return t.split(/([^0-9A-Za-zĂÂÎȘȚăâîșțŞŢşţ]+)/).map(function (w) { var k = cheie(w); return C.some(function (c) { return k.indexOf(c) === 0; }) ? "<mark>" + esc(w) + "</mark>" : esc(w); }).join("");
  }
  function rand(x) {
    var c = (x[1].length * 5 + x[1].charCodeAt(1)) % 6 + 1, t = curat(x[6], x[4]) || x[6];
    return '<article class="dz"><span class="cn"><a class="lo" style="background:var(--t' + c + ");color:var(--i" + c + ')" href="' + adresa(x[1], x[2]) + '">' + esc(x[3]) + "</a>" + (x[1] === "consilii-judetene" ? "" : "<span>" + esc(NJ[x[1]] || x[1]) + "</span>") + "<span>" + (x[4] ? "nr. " + x[4] + " din " : "") + zi(x[0]) + '</span></span><a class="ti" href="' + url(x[7]) + '" rel="noopener nofollow" target="_blank">' + marcheaza(t) + "</a>" + (window.Termeni ? window.Termeni.rand(t) : "") + "</article>";
  }
  function titlu(n, l) {
    var ce = [S.tema ? Te.nume(S.tema) : "", S.q ? "„" + S.q + "”" : ""].filter(Boolean).join(", ") || "Toate hotărârile";
    return esc(ce) + ": " + (n ? nr(n) + (n === 1 ? " hotărâre" : de(n) + " hotărâri") + (l > 1 ? " în " + nr(l) + de(l) + " localități" : "") : "nimic găsit");
  }
  function arata() {
    var activ = !!(S.q || S.tema || S.judet || S.loc || S.zile); $("q").value = S.q || ""; $("fj").value = S.judet || ""; $("fz").value = S.zile || "";
    Array.prototype.forEach.call(document.querySelectorAll("#tm .tm"), function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-k") === S.tema); });
    $("sr").hidden = !activ; document.body.classList.toggle("act", activ); if (!activ) { document.title = "Caută în hotărârile din toată țara | AccessInfo"; return; }
    sar = 0; cauta(true);
  }
  function cauta(nou) {
    var c = ++cer; if (nou) { $("rz-t").textContent = "Caut…"; $("mai").hidden = true; }
    get("judete/cauta.json?" + param() + (sar ? "&sar=" + sar : "")).then(function (A) {
      if (c !== cer) return;
      var L = A.r.map(rand).join("");
      if (nou) {
        $("rz-t").innerHTML = titlu(A.total, A.localitati) + (S.loc && A.r[0] ? " (" + esc(A.r[0][3]) + ")" : ""); document.title = $("rz-t").textContent + " | AccessInfo";
        $("rz").innerHTML = L || '<p class="gol">Nu am găsit nimic. Încearcă un cuvânt mai scurt sau alt județ. Unele primării publică hotărârile doar ca imagini scanate, fără titlu.</p>';
        var J = Object.keys(A.judete || {}).slice(0, 12), m = J.length ? A.judete[J[0]] : 1; $("lat").hidden = J.length < 2;
        $("pj").innerHTML = J.map(function (j) { return '<li><button type="button" data-j="' + esc(j) + '">' + esc(NJ[j] || j) + "<span>" + nr(A.judete[j]) + '</span><u><s style="width:' + Math.max(3, Math.round(A.judete[j] / m * 100)) + '%"></s></u></button></li>'; }).join("");
      } else $("rz").insertAdjacentHTML("beforeend", L);
      sar += A.r.length; $("mai").hidden = !A.r.length || sar >= A.total;
    }).catch(function () { if (c === cer) { $("rz-t").textContent = "Căutarea nu merge acum"; $("rz").innerHTML = '<p class="gol">Lista se actualizează. Încearcă din nou peste câteva minute.</p>'; $("mai").hidden = true; } });
  }
  function laRezultate() { $("sr").scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" }); }

  $("f").addEventListener("submit", function (e) { e.preventDefault(); S.q = $("q").value.trim(); S.loc = ""; pune(true); $("q").blur(); laRezultate(); });
  $("fj").addEventListener("change", function () { S.judet = this.value; S.loc = ""; S.q = $("q").value.trim(); pune(true); });
  $("fz").addEventListener("change", function () { S.zile = this.value; S.q = $("q").value.trim(); pune(true); });
  $("ster").addEventListener("click", function () { S = {}; pune(true); window.scrollTo(0, 0); });
  $("mai").addEventListener("click", function () { cauta(false); });
  document.querySelector(".inc").addEventListener("click", function (e) { if (e.target.tagName === "BUTTON") { S = { q: e.target.textContent, judet: S.judet, zile: "" }; pune(true); laRezultate(); } });
  $("tm").addEventListener("click", function (e) { var b = e.target.closest(".tm"); if (b) { var k = b.getAttribute("data-k"); S.tema = S.tema === k ? "" : k; S.loc = ""; pune(true); if (S.tema) laRezultate(); } });
  $("pj").addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) { S.judet = b.getAttribute("data-j"); S.loc = ""; pune(true); laRezultate(); } });
  window.addEventListener("popstate", function () { citeste(); arata(); });

  citeste();
  get("judete/localitati.json").catch(function () { return []; }).then(function (L) {
    L.forEach(function (j) { if (!NJ[j[0]]) NJ[j[0]] = j[1]; });
    $("fj").insertAdjacentHTML("beforeend", Object.keys(NJ).sort(function (a, b) { return NJ[a].localeCompare(NJ[b], "ro"); }).map(function (j) { return '<option value="' + esc(j) + '">' + esc(NJ[j].charAt(0).toUpperCase() + NJ[j].slice(1)) + "</option>"; }).join(""));
    arata();
  });
  get("judete/teme.json").then(function (T) {
    Tm = T; if (T.total) $("lead").textContent = "Caută în " + nr(T.total) + de(T.total) + " hotărâri din " + nr(T.localitati) + de(T.localitati) + " localități. Fiecare rezultat duce la documentul publicat de primărie.";
    var L = T.teme.filter(function (x) { return x.n && Te.T[x.k]; }).sort(function (a, b) { return b.n30 - a.n30 || b.n - a.n; }), m = Math.max(1, L.length ? L[0].n30 : 1);
    $("st-s").textContent = "Hotărârile din ultimele 30 de zile, pe teme.";
    $("tm").innerHTML = L.map(function (x) { return '<button type="button" class="tm" data-k="' + x.k + '" aria-pressed="' + (S.tema === x.k) + '" style="' + Te.culoare(x.k) + '"><i>' + Te.desen(x.k) + "</i><span><b>" + esc(Te.nume(x.k)) + "</b><small>" + nr(x.n30) + (x.n30 === 1 ? " hotărâre" : de(x.n30) + " hotărâri") + (x.loc30 > 1 ? ", " + nr(x.loc30) + de(x.loc30) + " localități" : "") + '</small></span><u><s style="width:' + Math.max(2, Math.round(x.n30 / m * 100)) + '%"></s></u></button>'; }).join("");
  }).catch(function () { $("st").hidden = true; });
})();
