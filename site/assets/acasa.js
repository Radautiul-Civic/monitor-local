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
  (function () { var z = ZILE[acum.getDay()].replace(/^./, function (c) { return c.toUpperCase(); }), d = acum.getDate() + " " + LUNI[acum.getMonth()] + " " + acum.getFullYear(); $("sal").innerHTML = z + "<br>" + d; $("sal2").textContent = z + ", " + d; })();

  // ---------- căutarea localității ----------
  var LOC = null, NUMEJ = {}, q = $("q"), sug = $("sug"), ales = -1, gasite = [];
  var pL = get("judete/localitati.json").then(function (T) {
    LOC = []; T.forEach(function (j) { NUMEJ[j[0]] = j[1]; j[2].forEach(function (u) { LOC.push({ n: u[0], s: u[1], j: j[0], jn: j[1], t: u[2], a: u[3], k: cheie(u[0]) }); }); LOC.push({ n: j[0] === "bucuresti" ? "București" : "Județul " + j[1], s: "", j: j[0], jn: j[1], t: "J", a: 1e6, k: cheie(j[1]) }); });
    mea(); var c = new URLSearchParams(location.search).get("cauta"); if (c) { q.value = c; setTimeout(function () { cauta(); q.focus(); }, 0); }
    return LOC;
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
    R.innerHTML = (u ? '<a href="' + leg(u) + '">' + esc(u.n) + " (a mea)</a>" : "") + M.map(function (x) { return '<a href="' + leg(x) + '">' + esc(x.n) + "</a>"; }).join("") + '<a href="https://bucuresti.accessinfo.ro/">București</a>';
  }

  // ---------- azi în România ----------
  var curat = window.Titlu.curat;   // assets/titlu.js
  var INROL = {}, pU = get("uat/index.json").then(function (R) { (R.uat || []).forEach(function (u) { INROL[cheie(u.judet + " " + u.nume)] = 1; }); }).catch(function () {});   // orașele cu monitor complet au alte adrese pentru hotărâri
  get("judete/azi.json").then(function (A) {
    return Promise.all([pL, pU]).then(function () {
      var T = A.total || {}, S = (A.sedinte || []).filter(function (x) { return x[0] >= AZI; });
      function jn(j) { return j === "bucuresti" ? "București" : NUMEJ[j] || j; }
      $("azi").hidden = false;
      var Z = window.Ziar, D = (A.decizii || []).map(function (x) { var t = curat(x[6], x[4]); return t && { t: t, d: x[0], nr: x[4], an: x[5], j: x[1], s: x[2], n: x[3], l: x[1] + "/" + x[2], u: x[7], x: x }; }).filter(Boolean), F = Z.alege(D, AZI, 4), n7 = T.hotarari7 || 0;
      function pag(h) { return INROL[cheie(jn(h.j) + " " + h.n)] ? url(h.u) : adresa(h.j, h.s) + (h.j === "bucuresti" ? "" : "#h/" + h.nr + "-" + h.an); }
      function mie(n, u, m) { return n === 1 ? "1 " + u : nr(n) + (n % 100 > 19 || n % 100 === 0 ? " de " : " ") + m; }
      function inte(t) { var T_ = window.Termeni, K = T_ ? T_.gaseste(t, 1) : []; return T_ ? T_.L.filter(function (x) { return x.k === K[0]; })[0] : null; }
      var galb = S.length ? [ "În zilele următoare", mie(S.length, "ședință", "ședințe"), "anunțate de consilii locale. Sunt publice, poți merge.", "#a-sed", "Vezi unde"] : n7 ? ["În ultimele șapte zile", mie(n7, "hotărâre", "hotărâri"), "găsite pe site-urile primăriilor din toată țara.", RAD + "hotarari/", "Caută în ele"] : null;
      if (F.length) $("a-fata").innerHTML = (function (h) { var t = h.n + ": " + Z.titlu(h.t, h.n), x = inte(h.t); return '<h2 class="' + (t.length <= 48 ? "l1" : t.length <= 84 ? "l2" : "l3") + '"><a href="' + pag(h) + '">' + esc(t) + '</a></h2><div class="fata-c"><div class="art"><p>Consiliul local din ' + esc(h.n) + ", " + (h.j === "bucuresti" ? "București" : "județul " + esc(jn(h.j))) + ", a votat hotărârea " + cand(h.d).replace(/^(\d)/, "pe $1") + ". Are numărul " + h.nr + ".</p>" + (x ? "<p><b>" + esc((x.s || x.n).replace(/^./, function (c) { return c.toLocaleUpperCase("ro"); })) + ".</b> " + esc(x.r) + "</p>" : "<p>Titlul întreg: „" + esc(h.t.replace(/["„”]/g, "’")) + "”.</p>") + '<p>La tine ce s-a hotărât? <a href="#q">Caută-ți localitatea</a></p></div>' + (galb ? '<div class="galb"><p class="g1">' + galb[0] + '</p><p class="g2 mare">' + galb[1] + '</p><p class="g3">' + galb[2] + '</p><a class="btn3" href="' + galb[3] + '">' + galb[4] + "</a></div>" : "") + "</div>"; })(F[0]) +
        (F.length > 1 ? '<div class="trei">' + F.slice(1).map(function (h) { var x = inte(h.t); return '<article><h3><a href="' + pag(h) + '">' + esc(h.n + ": " + Z.titlu(h.t, h.n)) + "</a></h3><p>" + (x ? "<b>" + esc((x.s || x.n).replace(/^./, function (c) { return c.toLocaleUpperCase("ro"); })) + ".</b> " + esc(x.r) : "Detaliile sunt în document.") + '</p><p><a class="lk" href="' + adresa(h.j, h.s) + '">' + esc(h.n) + ", " + esc(jn(h.j)) + "</a>, " + cand(h.d) + "</p></article>"; }).join("") + "</div>" : "");
      $("a-sed").innerHTML = S.length ? '<h2 class="mare">Se întrunesc consiliile</h2><div class="urm">' + S.slice(0, 6).map(function (x) { var d = dt(x[0]); return '<a class="sed" href="' + adresa(x[2], x[3]) + '"><span class="foaie"><span style="display:block;border:2px solid #fff;border-radius:5px;padding:7px 2px 3px"><b>' + d.getDate() + "</b><i>" + LUNI[d.getMonth()].slice(0, 3) + ".</i></span></span><span><strong>" + esc(x[4]) + "</strong>" + esc(jn(x[2])) + ", " + (x[0] === AZI ? "azi" : cand(x[0]) === "mâine" ? "mâine" : ZILE[d.getDay()]) + (x[1] ? ", ora " + esc(x[1]) : "") + "</span></a>"; }).join("") + "</div>" : ""; if (!S.length) $("a-sed").remove();
      var R_ = D.filter(function (h) { return F.indexOf(h) < 0; }), cate = 8;
      function dec() {
        $("a-dec").innerHTML = '<ul class="dl">' + R_.slice(0, cate).map(function (h) { return '<li><a class="ti" href="' + pag(h) + '">' + esc(Z.titlu(h.t, h.n)) + '</a><span><a class="lo" href="' + adresa(h.j, h.s) + '">' + esc(h.n) + "</a>, " + esc(jn(h.j)) + ", " + cand(h.d) + "</span></li>"; }).join("") + "</ul>";
        $("a-mai").hidden = cate >= R_.length;
      }
      dec(); $("a-mai").addEventListener("click", function () { cate += 10; dec(); });
      var L = A.stiri || [];
      if (!L.length) { $("a-sti").remove(); return; }
      $("a-rol").innerHTML = L.map(function (x) { return '<a class="sti" href="' + url(x[6]) + '" rel="noopener nofollow" target="_blank"><b>' + esc(x[4]) + "</b><span><em>" + esc(x[3]) + "</em>, " + esc(x[5]) + ", " + cand(x[0]) + "</span></a>"; }).join("");
      deruleaza($("a-rol"), $("a-op"));
    });
  }).catch(function () {});
  // ---------- temele lunii (judete/teme.json) ----------
  get("judete/teme.json").then(function (T) {
    var Te = window.Teme, L = (T.teme || []).filter(function (x) { return x.n30 && Te.T[x.k]; }).sort(function (a, b) { return b.n30 - a.n30; }).slice(0, 8); if (L.length < 4) return;
    function de(n) { var r = n % 100; return n >= 20 && (r === 0 || r >= 20) ? " de" : ""; }
    $("tem").hidden = false; $("tem-n").textContent = "Hotărârile din ultimele 30 de zile, pe teme.";
    $("tem-l").innerHTML = L.map(function (x) { return '<a class="tm" href="' + RAD + "hotarari/?tema=" + x.k + '"><b>' + esc(Te.nume(x.k)) + "</b><span>" + nr(x.n30) + '</span><u><s style="width:' + Math.max(3, Math.round(x.n30 / L[0].n30 * 100)) + '%"></s></u></a>'; }).join("");
  }).catch(function () {});
  function deruleaza(r, b) {   // ca în paginile localităților: încet, cu pauză sub maus, la tastatură și din buton
    var lat = window.matchMedia("(min-width: 1px)"), merge = !window.matchMedia("(prefers-reduced-motion: reduce)").matches, sta = false, poz = 0, t0 = 0, copie = null;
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
    document.getElementById("par-h").textContent = n === 1 ? "Un proiect așteaptă părerea ta" : nr(n) + (n % 100 > 19 || n % 100 === 0 ? " de" : "") + " proiecte așteaptă părerea ta"; if (R[0][0]) document.getElementById("par-p").textContent = "primul termen: " + dt(R[0][0]).getDate() + " " + LUNI[dt(R[0][0]).getMonth()] + ", " + R[0][3];
  }).catch(function () {});
  // taxele pe anul următor: din noiembrie până în aprilie
  (function () { var d = new Date(), l = d.getMonth(), e = document.getElementById("tax"); if (!e) return; e.hidden = l > 3 && l < 10; document.getElementById("tax-an").textContent = d.getFullYear() + (l > 3 ? 1 : 0); })();
})();
