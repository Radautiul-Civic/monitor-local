/* Prima pagină națională: căutarea în toate localitățile și „Azi în România” (judete/azi.json, scris de monitor_colector/national.py). */
(function () {
  "use strict";
  var RAD = document.body.getAttribute("data-rad") || "", $ = function (i) { return document.getElementById(i); };
  var LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie"], ZILE = ["duminică", "luni", "marți", "miercuri", "joi", "vineri", "sâmbătă"];
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : "#"; }
  function cheie(s) { return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); }
  function get(f) { return fetch(RAD + f + "?v=" + Math.floor(Date.now() / 6e5), { credentials: "same-origin" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  function tine(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function doi(n) { return (n < 10 ? "0" : "") + n; }
  function iso(d) { return d.getFullYear() + "-" + doi(d.getMonth() + 1) + "-" + doi(d.getDate()); }
  var acum = new Date(), AZI = iso(acum);
  function dt(s) { var p = String(s).slice(0, 10).split("-"); return new Date(+p[0], p[1] - 1, +p[2]); }
  function cand(s) { var n = Math.round((dt(AZI) - dt(s)) / 864e5), d = dt(s); return n === 0 ? "azi" : n === 1 ? "ieri" : n === -1 ? "mâine" : n > 1 && n < 7 ? "acum " + n + " zile" : d.getDate() + " " + LUNI[d.getMonth()]; }
  function nr(n) { return Number(n || 0).toLocaleString("ro-RO"); }
  function adresa(j, s) { return j === "bucuresti" && /^sectorul-\d$/.test(s) ? "https://sector" + s.slice(-1) + ".accessinfo.ro/" : j === "bucuresti" && s === "bucuresti" ? "https://bucuresti.accessinfo.ro/" : "https://" + encodeURIComponent(j) + ".accessinfo.ro/" + encodeURIComponent(s) + "/"; }
  var h = acum.getHours(); $("sal").textContent = (h < 11 ? "Bună dimineața" : h < 18 ? "Bună ziua" : "Bună seara") + "! Azi e " + ZILE[acum.getDay()] + ", " + acum.getDate() + " " + LUNI[acum.getMonth()];

  // ---------- căutarea localității ----------
  var LOC = null, NUMEJ = {}, q = $("q"), sug = $("sug"), ales = -1, gasite = [];
  var pL = get("judete/localitati.json").then(function (T) {
    LOC = []; T.forEach(function (j) { NUMEJ[j[0]] = j[1]; j[2].forEach(function (u) { LOC.push({ n: u[0], s: u[1], j: j[0], jn: j[1], t: u[2], a: u[3], k: cheie(u[0]) }); }); LOC.push({ n: j[0] === "bucuresti" ? "București" : "Județul " + j[1], s: "", j: j[0], jn: j[1], t: "J", a: 1e6, k: cheie(j[1]) }); });
    mea(); return LOC;
  }).catch(function () { return null; });
  var TIP = { m: "municipiu", o: "oraș", c: "comună", s: "sector", J: "tot județul" };
  function leg(u) { return u.s ? adresa(u.j, u.s) : "https://" + u.j + ".accessinfo.ro/"; }
  function cauta() {
    var c = cheie(q.value).replace(/^(comuna|orasul|municipiul|primaria|judetul)\s+/, ""), P = c.split(" "); ales = -1;
    if (!LOC || c.length < 2) { sug.hidden = true; q.setAttribute("aria-expanded", "false"); return; }
    gasite = LOC.map(function (u) {
      var p = u.k === c ? 0 : u.k.indexOf(c) === 0 ? 1 : (" " + u.k).indexOf(" " + c) >= 0 ? 2 : P.length > 1 && P.every(function (x) { return (" " + u.k + " " + cheie(u.jn)).indexOf(" " + x) >= 0; }) ? 2 : 9; return [p, u];
    }).filter(function (x) { return x[0] < 9; }).sort(function (a, b) { return a[0] - b[0] || b[1].a - a[1].a; }).slice(0, 8).map(function (x) { return x[1]; });
    sug.innerHTML = gasite.length ? gasite.map(function (u, i) { return '<li role="option" id="s' + i + '"><a href="' + leg(u) + '" tabindex="-1"><b>' + esc(u.n) + "</b><span>" + TIP[u.t] + (u.s && u.j !== "bucuresti" ? ", " + esc(u.jn) : "") + "</span></a></li>"; }).join("") : '<li class="gol">Nu găsesc localitatea. Încearcă fără prescurtări.</li>';
    sug.hidden = false; q.setAttribute("aria-expanded", "true");
  }
  q.addEventListener("input", cauta); q.addEventListener("focus", function () { pL.then(cauta); });
  q.addEventListener("keydown", function (e) {
    var L = sug.querySelectorAll("li[role]"); if (e.key === "Escape") { sug.hidden = true; return; }
    if ((e.key === "ArrowDown" || e.key === "ArrowUp") && L.length) { e.preventDefault(); ales = (ales + (e.key === "ArrowDown" ? 1 : -1) + L.length) % L.length; Array.prototype.forEach.call(L, function (x, i) { x.className = i === ales ? "al" : ""; }); q.setAttribute("aria-activedescendant", "s" + ales); }
  });
  function mergi(u) { if (u && u.s) tine("a-mea-ro", u.j + "/" + u.s); }
  $("cf").addEventListener("submit", function (e) { e.preventDefault(); pL.then(function () { cauta(); var u = gasite[Math.max(0, ales)]; if (u) { mergi(u); location.href = leg(u); } }); });
  sug.addEventListener("click", function (e) { var li = e.target.closest("li[role]"); if (li) mergi(gasite[+li.id.slice(1)]); });
  document.addEventListener("click", function (e) { if (!e.target.closest("#cf")) sug.hidden = true; });
  function mea() {   // ultima localitate aleasă, ținută doar în browserul tău
    var v = tine("a-mea-ro"), u = v && LOC.filter(function (x) { return x.j + "/" + x.s === v; })[0], R = $("rep"); if (!R) return;
    var M = LOC.filter(function (x) { return x.t === "m"; }).sort(function (a, b) { return b.a - a.a; }).slice(0, u ? 4 : 5);
    R.innerHTML = (u ? '<a class="mea" href="' + leg(u) + '">★ ' + esc(u.n) + "</a>" : "") + M.map(function (x) { return '<a href="' + leg(x) + '">' + esc(x.n) + "</a>"; }).join("") + '<a href="https://bucuresti.accessinfo.ro/">București</a>';
  }

  // ---------- azi în România ----------
  var curat = window.Titlu.curat;   // assets/titlu.js
  get("judete/azi.json").then(function (A) {
    return pL.then(function () {
      var T = A.total || {}, S = (A.sedinte || []).filter(function (x) { return x[0] >= AZI; });
      function jn(j) { return j === "bucuresti" ? "București" : NUMEJ[j] || j; }
      $("azi").hidden = false;
      $("a-kpi").innerHTML = [[T.hotarari7, "hotărâri adoptate în ultimele 7 zile"], [S.length || T.sedinte, "ședințe anunțate"], [T.stiri, "știri locale în ultima săptămână"], [3180, "comune, orașe și municipii"]].filter(function (k) { return k[0]; }).map(function (k) { return "<div><b>" + nr(k[0]) + "</b><span>" + k[1] + "</span></div>"; }).join("");
      $("a-sed").innerHTML = S.length ? '<h3>Se întrunesc consiliile</h3><div class="urm">' + S.slice(0, 6).map(function (x) { var d = dt(x[0]); return '<a class="sed" href="' + adresa(x[2], x[3]) + '"><span class="foaie"><i>' + LUNI[d.getMonth()].slice(0, 3).toUpperCase() + "</i><b>" + d.getDate() + "</b></span><span><strong>" + esc(x[4]) + "</strong><small>" + esc(jn(x[2])) + " · " + (x[0] === AZI ? "azi" : cand(x[0]) === "mâine" ? "mâine" : ZILE[d.getDay()]) + (x[1] ? ", ora " + esc(x[1]) : "") + "</small></span></a>"; }).join("") + "</div>" : "";
      var D = (A.decizii || []).filter(function (x) { return curat(x[6], x[4]); }), cate = 8;
      function dec() {
        $("a-dec").innerHTML = D.slice(0, cate).map(function (x) { var c = (x[1].length * 5 + x[1].charCodeAt(1)) % 6 + 1; return '<div class="dz" style="--t:var(--t' + c + ");--i:var(--i" + c + ')"><span class="cn"><a class="lo" href="' + adresa(x[1], x[2]) + '">' + esc(x[3]) + "</a><span>" + esc(jn(x[1])) + "</span><span>" + cand(x[0]) + '</span></span><a class="ti" href="' + url(x[7]) + '" rel="noopener nofollow" target="_blank">' + esc(curat(x[6], x[4])) + "</a></div>"; }).join("");
        $("a-mai").hidden = cate >= D.length;
      }
      dec(); $("a-mai").addEventListener("click", function () { cate += 10; dec(); });
      var L = A.stiri || [];
      if (!L.length) { $("a-sti").remove(); $("a-duo").style.gridTemplateColumns = "minmax(0,1fr)"; return; }
      $("a-rol").innerHTML = L.map(function (x) { return '<a class="sti" href="' + url(x[6]) + '" rel="noopener nofollow" target="_blank"><b>' + esc(x[4]) + "</b><span><em>" + esc(x[3]) + "</em> · " + esc(x[5]) + " · " + cand(x[0]) + "</span></a>"; }).join("");
      deruleaza($("a-rol"), $("a-op"));
    });
  }).catch(function () {});
  // ---------- temele lunii (judete/teme.json) ----------
  get("judete/teme.json").then(function (T) {
    var Te = window.Teme, L = (T.teme || []).filter(function (x) { return x.n30 && Te.T[x.k]; }).sort(function (a, b) { return b.n30 - a.n30; }).slice(0, 8); if (L.length < 4) return;
    function de(n) { var r = n % 100; return n >= 20 && (r === 0 || r >= 20) ? " de" : ""; }
    $("tem").hidden = false; $("tem-n").textContent = "Hotărârile din ultimele 30 de zile, pe teme.";
    $("tem-l").innerHTML = L.map(function (x) { return '<a class="tm" style="' + Te.culoare(x.k) + '" href="' + RAD + "hotarari/?tema=" + x.k + '"><i>' + Te.desen(x.k) + "</i><span><b>" + esc(Te.nume(x.k)) + "</b><small>" + nr(x.n30) + de(x.n30) + " hotărâri</small></span><u><s style=\"width:" + Math.max(3, Math.round(x.n30 / L[0].n30 * 100)) + '%"></s></u></a>'; }).join("");
  }).catch(function () {});
  function deruleaza(r, b) {   // ca în paginile localităților: încet, cu pauză sub maus, la tastatură și din buton
    var lat = window.matchMedia("(min-width: 901px)"), merge = !window.matchMedia("(prefers-reduced-motion: reduce)").matches, sta = false, poz = 0, t0 = 0, copie = null;
    function pune() {
      if (lat.matches && !copie && r.scrollHeight > r.clientHeight + 40) { copie = document.createElement("div"); copie.setAttribute("aria-hidden", "true"); copie.innerHTML = r.innerHTML; Array.prototype.forEach.call(copie.querySelectorAll("a"), function (x) { x.tabIndex = -1; }); r.appendChild(copie); }
      if (!lat.matches && copie) { copie.remove(); copie = null; } b.hidden = !copie; b.textContent = merge ? "Oprește" : "Derulează";
    }
    ["mouseenter", "focusin", "touchstart"].forEach(function (e) { r.addEventListener(e, function () { sta = true; }, { passive: true }); }); ["mouseleave", "focusout"].forEach(function (e) { r.addEventListener(e, function () { sta = false; }); });
    b.addEventListener("click", function () { merge = !merge; sta = false; pune(); }); if (lat.addEventListener) lat.addEventListener("change", pune); pune();
    (function pas(t) { if (copie && merge && !sta && !document.hidden) { if (Math.abs(r.scrollTop - poz) > 3) poz = r.scrollTop; var i = copie.offsetTop - r.firstChild.offsetTop; poz += Math.min(60, (t || 0) - (t0 || t || 0)) * 0.022; if (poz >= i) poz -= i; r.scrollTop = poz; } else poz = r.scrollTop; t0 = t; requestAnimationFrame(pas); })();
  }
  // proiectele care primesc acum propuneri (judete/propuneri.json); fără date, rămâne textul general
  if (document.getElementById("par-p")) get("judete/propuneri.json").then(function (T) {
    var R = T.r.filter(function (x) { return !x[0] || x[0] >= AZI; }), n = R.length; if (!n) return;
    document.getElementById("par-p").innerHTML = (n === 1 ? "<b>Un proiect primește</b>" : "<b>" + nr(n) + (n % 100 > 19 || n % 100 === 0 ? " de" : "") + " proiecte primesc</b>") + " acum propuneri de la locuitori." + (R[0][0] ? " Primul termen: <b>" + dt(R[0][0]).getDate() + " " + LUNI[dt(R[0][0]).getMonth()] + "</b>, în " + esc(R[0][3]) + "." : "") + " Vezi la ce mai poți scrie și până când.";
  }).catch(function () {});
  // taxele pe anul următor: din noiembrie până în aprilie
  (function () { var d = new Date(), l = d.getMonth(), e = document.getElementById("tax"); if (!e) return; e.hidden = l > 3 && l < 10; document.getElementById("tax-an").textContent = d.getFullYear() + (l > 3 ? 1 : 0); })();
})();
