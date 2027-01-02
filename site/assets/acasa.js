/* Prima pagină națională: căutarea în toate localitățile și cele mai noi hotărâri (judete/azi.json, scris de monitor_colector/national.py). */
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
  if ($("incepe")) $("incepe").addEventListener("click", function (e) { e.preventDefault(); q.scrollIntoView({ block: "center" }); q.focus({ preventScroll: true }); });   // „Începe cu localitatea ta”, din ghid
  function mergi(u) { if (u && u.s) tine("a-mea-ro", u.j + "/" + u.s); }
  $("cf").addEventListener("submit", function (e) { e.preventDefault(); pL.then(function () { cauta(); var u = gasite[Math.max(0, ales)]; if (u) { mergi(u); location.href = leg(u); } }); });
  sug.addEventListener("click", function (e) { var li = e.target.closest("li[role]"); if (li) mergi(gasite[+li.id.slice(1)]); });
  document.addEventListener("click", function (e) { if (!e.target.closest("#cf")) sug.hidden = true; });
  function mea() {   // ultima localitate aleasă, ținută doar în browserul tău
    var v = tine("a-mea-ro"), u = v && LOC.filter(function (x) { return x.j + "/" + x.s === v; })[0], R = $("rep"); if (!R) return;
    var M = LOC.filter(function (x) { return x.t === "m"; }).sort(function (a, b) { return b.a - a.a; }).slice(0, u ? 4 : 5);
    R.innerHTML = (u ? '<a href="' + leg(u) + '">' + esc(u.n) + " (a mea)</a>" : "") + M.map(function (x) { return '<a href="' + leg(x) + '">' + esc(x.n) + "</a>"; }).join("") + '<a href="https://bucuresti.accessinfo.ro/">București</a>';
  }

  // ---------- hotărârile noi din toată țara ----------
  var curat = window.Titlu.curat;   // assets/titlu.js
  get("judete/azi.json").then(function (A) {
    return pL.then(function () {
      var T = A.total || {}, S = (A.sedinte || []).filter(function (x) { return x[0] >= AZI; });
      function jn(j) { return j === "bucuresti" ? "București" : NUMEJ[j] || j; }
            var Z = window.Ziar, D = (A.decizii || []).map(function (x) { var t = curat(x[6], x[4]); return t && /^\d{4}-(0[1-9]|1[0-2])-/.test(x[0]) && { t: t, d: x[0], nr: x[4], an: x[5], j: x[1], s: x[2], n: x[3], l: x[1] + "/" + x[2], u: x[7], x: x }; }).filter(Boolean), F = Z.alege(D, AZI, 7);
      function pag(h) { return adresa(h.j, h.s) + "#h/" + h.nr + "-" + h.an; }
      function mie(n, u, m) { return n === 1 ? "1 " + u : nr(n) + (n % 100 > 19 || n % 100 === 0 ? " de " : " ") + m; }
      function inte(t) { var T_ = window.Termeni, K = T_ ? T_.gaseste(t, 1) : []; return T_ ? T_.L.filter(function (x) { return x.k === K[0]; })[0] : null; }
      function MareInt(t) { return String(t).replace(/^./, function (c) { return c.toLocaleUpperCase("ro"); }); }
      if (D.length) $("a-alte").hidden = false; if (F.length) $("azi").hidden = false;
      // ce scrie în document (esential.json), pentru județele celor mai noi hotărâri; cea care spune ceva concret trece în față
      var ES = {}, JF = F.map(function (h) { return h.j; }).filter(function (j, i, L) { return L.indexOf(j) === i; });
      function es(h) { return (ES[h.j] || {})[h.s + "/" + h.nr + "-" + h.an]; }
      function inFata() {
        if (!F.length) return; var i = Z.inFata(F, es); if (i) F.unshift(F.splice(i, 1)[0]);
        var h = F[0], x = inte(Z.titlu(h.t, h.n)) || inte(h.t), a = pag(h), d = dt(h.d);
        $("a-fata").innerHTML = Z.fata({ et: "Hotărâre nouă din țară", t: h.n + ": " + Z.titlu(h.t, h.n), a: a, brut: h.t, e: es(h), nr: "Hotărârea nr. " + h.nr + " din " + d.getDate() + " " + LUNI[d.getMonth()] + " " + h.d.slice(0, 4) + ", Consiliul Local " + esc(h.n) + (h.j === "bucuresti" ? "" : ", județul " + esc(jn(h.j))),
          ins: "<p>" + (x ? "<b>" + esc(MareInt(x.s || x.n)) + ".</b> " + esc(x.r) : esc(Z.inseamna(h.t))) + "</p>", face: '<p>Vezi dacă s-a votat ceva la fel și la tine.</p><p class="ac"><a href="#q">Caută localitatea ta</a></p>' });
      }
      $("a-sed").innerHTML = S.length ? '<h2 class="mare">Ședințe anunțate</h2><p class="sub">Sunt publice, poți merge.</p><div class="urm" style="grid-template-columns:minmax(0,1fr)">' + S.slice(0, 5).map(function (x) { var d = dt(x[0]); return '<a class="sed" href="' + adresa(x[2], x[3]) + '#consiliul"><span class="foaie"><span style="display:block;border:2px solid #fff;border-radius:5px;padding:7px 2px 3px"><b>' + d.getDate() + "</b><i>" + LUNI[d.getMonth()].slice(0, 3) + ".</i></span></span><span><strong>" + esc(x[4]) + "</strong>" + esc(jn(x[2])) + ", " + (x[0] === AZI ? "azi" : cand(x[0]) === "mâine" ? "mâine" : ZILE[d.getDay()]) + (x[1] ? ", ora " + esc(x[1]) : "") + "</span></a>"; }).join("") + "</div>" : '<h2 class="mare">Ședințele sunt publice</h2><p class="sub">Nu am găsit ședințe anunțate pentru zilele următoare. Le vezi aici și în pagina localității tale când primăriile le anunță.</p>';
      var R_ = [], cate = 6;
      function dec() {
        $("a-dec").innerHTML = '<ul class="hl">' + R_.slice(0, cate).map(function (h) { var x = inte(Z.titlu(h.t, h.n)), d = dt(h.d), k = window.Teme.din(h.t)[0]; return '<li><a class="r" href="' + pag(h) + '"><span class="foi"><u>' + d.getDate() + "</u><i>" + LUNI[d.getMonth()].slice(0, 3) + ".</i></span><span><b>" + esc(h.n) + ": " + esc(Z.titlu(h.t, h.n)) + "</b><small>" + (h.j === "bucuresti" ? "București" : "Județul " + esc(jn(h.j))) + ". " + (es(h) ? "„" + Z.marcat(es(h).q[0].replace(/["„”“]/g, "’")) + "”" : x ? esc(x.r) : k ? esc(Z.inseamna(h.t)) : "Hotărârea " + h.nr + ".") + "</small></span></a></li>"; }).join("") + "</ul>";
        $("a-mai").hidden = cate >= R_.length;
      }
      Promise.all(JF.map(function (j) { return get("judete/" + j + "/date/esential.json").then(function (e) { ES[j] = e; }, function () {}); })).then(function () {
        inFata(); R_ = F.slice(1).concat(D.filter(function (h) { return F.indexOf(h) < 0; })); dec();
      }); $("a-mai").addEventListener("click", function () { cate += 10; dec(); });
      var L = A.stiri || [];
      if (!L.length) return; $("a-sti").hidden = false;
      $("a-rol").innerHTML = L.slice(0, 40).map(function (x, i) { return '<a class="sti" href="' + url(x[6]) + '" rel="noopener nofollow" target="_blank"' + (i > 5 ? " hidden" : "") + "><b>" + esc(x[4]) + "</b><span><em>" + esc(x[3]) + "</em>, " + esc(x[5]) + ", " + cand(x[0]) + "</span></a>"; }).join("");
      $("a-op").hidden = L.length < 7; $("a-op").addEventListener("click", function () { Array.prototype.forEach.call($("a-rol").children, function (x) { x.hidden = false; }); $("a-op").remove(); });
    });
  }).catch(function () {});
  // ---------- temele, cu numărul din ultimele 30 de zile (judete/teme.json) ----------
  get("judete/teme.json").then(function (T) {
    var N = {}; (T.teme || []).forEach(function (x) { N[x.k] = x.n30; });
    Array.prototype.forEach.call(document.querySelectorAll(".tm"), function (a) { var n = N[a.getAttribute("data-k")]; if (RAD) a.href = RAD + a.getAttribute("href"); if (n) a.lastChild.textContent = n === 1 ? "o hotărâre" : nr(n) + (n % 100 > 19 || n % 100 === 0 ? " de" : "") + " hotărâri"; });
  }).catch(function () {});
  // proiectele care primesc acum propuneri (judete/propuneri.json); fără date, rămâne textul general
  if (document.getElementById("par-p")) get("judete/propuneri.json").then(function (T) {
    var R = T.r.filter(function (x) { return !x[0] || x[0] >= AZI; }), n = R.length; if (!n) return;
    document.getElementById("par-h").textContent = n === 1 ? "Un proiect așteaptă părerea ta" : nr(n) + (n % 100 > 19 || n % 100 === 0 ? " de" : "") + " proiecte așteaptă părerea ta"; if (R[0][0]) document.getElementById("par-p").textContent = "primul termen: " + dt(R[0][0]).getDate() + " " + LUNI[dt(R[0][0]).getMonth()] + ", " + R[0][3];
  }).catch(function () {});
  // taxele pe anul următor: din noiembrie până în aprilie
  (function () { var d = new Date(), l = d.getMonth(), e = document.getElementById("tax"); if (!e) return; e.hidden = l > 3 && l < 10; document.getElementById("tax-an").textContent = d.getFullYear() + (l > 3 ? 1 : 0); })();
})();
