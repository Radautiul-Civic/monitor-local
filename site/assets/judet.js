/* Pagina unui județ (categorii: municipii, orașe, comune, clasament) și fișa unei localități fără monitor complet.
   Datele: date/judet.json și date/loc/<localitate>.json, scrise de monitor_colector/national.py. */
(function () {
  "use strict";
  var B = document.body, BAZA = B.getAttribute("data-baza"), JUD = B.getAttribute("data-judet"), NUME = B.getAttribute("data-nume"), LOC = B.getAttribute("data-loc"), app = document.getElementById("app");
  var CONS = B.getAttribute("data-cons") === "1", SUS = B.getAttribute("data-sus") || BAZA, TARA = JUD === "consilii-judetene", CAP = JUD === "bucuresti";
  var CLADIRE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 21h18M5 21V10M9.5 21V10M14.5 21V10M19 21V10M3 10h18L12 4z"/></svg>';
  var VER = "https://monitor.accessinfo.ro/verifica/?judet=" + encodeURIComponent(JUD), JN = JUD === "bucuresti" ? "București" : "județul " + NUME;
  var CULN = { A: "#1d6b45", B: "#4f9a6b", C: "#e0a91f", D: "#d9732e", E: "#a8322a" };
  var CULP = [[/PSD.*PNL|PNL.*PSD/, "#8d5a97"], [/^PSD/, "#d32f2f"], [/^PNL/, "#e0b000"], [/AUR/, "#1d4f91"], [/USR/, "#2b7fd6"], [/PMP/, "#5aa9e6"], [/UDMR/, "#2e7d32"], [/PUSL/, "#8e44ad"], [/Pro Rom/, "#6a3d9a"], [/S\.?O\.?S/, "#4e342e"], [/ndepend/, "#8a8f94"]];
  function culp(p) { for (var i = 0; i < CULP.length; i++) if (CULP[i][0].test(p)) return CULP[i][1]; return "#9a8f7a"; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : "#"; }
  function nr(n) { return Number(n || 0).toLocaleString("ro-RO"); }
  function zi(d) { return d ? d.split("-").reverse().join(".") : ""; }
  function cheie(s) { return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  function get(f) { return fetch(BAZA + "date/" + f + "?v=" + Math.floor(Date.now() / 6e5)).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  function pl(n, unu, multe) { return nr(n) + (n === 1 ? " " + unu : (n % 100 >= 20 || (n && n % 100 === 0) ? " de " : " ") + multe); }
  function ani(A) {
    var k = Object.keys(A || {}).map(Number).sort(), acum = new Date().getFullYear(); if (!k.length) return "";
    var v = k.map(function (a) { return A[a]; }).sort(function (x, y) { return x - y; }), med = v[Math.floor(v.length / 2)], a0 = Math.max(k[0], acum - 24), h = "";
    for (var a = a0; a <= acum; a++) { var n = A[a] || 0; h += '<i class="' + (!n ? "" : n < med / 4 ? "putin" : "da") + '" title="' + a + ": " + (n ? pl(n, "hotărâre", "hotărâri") : "nicio hotărâre găsită") + '"></i>'; }
    return '<div style="--i:var(--accent)"><div class="ani-s" role="img" aria-label="Anii cu hotărâri găsite, ' + a0 + " - " + acum + '">' + h + '</div><div class="ani-ax"><span>' + a0 + " → " + acum + "</span></div></div>";
  }
  // ---------- harta: conturul județului și localitățile (assets/harti, din datele geo-spatial.org / ANCPI) ----------
  var pH = TARA ? Promise.resolve(null) : fetch(BAZA + "assets/harti/" + JUD + ".json").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  function stema(cls) { return TARA ? "" : '<img class="' + cls + '" src="' + BAZA + "assets/embleme/" + JUD + '.png" alt="' + (CAP ? "Stema Capitalei" : "Stema județului " + esc(NUME)) + '" onerror="this.remove()">'; }
  // stemele localităților (assets/steme/<județ>.json: ce avem, cu autorul și licența; tools/embleme_uat.py)
  var STEME = {}, pS = TARA ? Promise.resolve() : fetch(BAZA + "assets/steme/" + JUD + ".json").then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }).then(function (d) { STEME = d || {}; });
  function stemaLoc(slug, cls, nume) {
    if (CAP) return '<img class="' + cls + '" loading="lazy" decoding="async" src="' + BAZA + 'assets/embleme/bucuresti.png" alt="' + (nume ? "Stema Municipiului București" : "") + '" onerror="this.remove()">';   // sectoarele folosesc stema Capitalei
    return STEME[slug] ? '<img class="' + cls + '" loading="lazy" decoding="async" src="' + BAZA + "assets/steme/" + JUD + "/" + esc(slug) + '.webp" alt="' + (nume ? "Stema: " + esc(nume) : "") + '" onerror="this.remove()">' : "";
  }
  function stemaSursa(slug) { var x = STEME[slug]; return x ? ' Stema: <a href="https://commons.wikimedia.org/wiki/File:' + encodeURIComponent(x[0].replace(/ /g, "_")) + '" rel="noopener">' + esc(x[1] || "Wikimedia Commons") + "</a>" + (x[2] ? " (" + esc(x[2]) + ")" : "") + "." : ""; }
  var ALB = ["#cfe0f3", "#9cc0e6", "#639ad3", "#2f71b5", "#174a86"], GRI = "#dcd8cc";
  function praguri(U) {   // cinci trepte, cu număr egal de localități în fiecare
    var v = U.map(function (u) { return u.hcl || 0; }).filter(Boolean).sort(function (a, b) { return a - b; });
    return v.length < 5 ? [] : [0.2, 0.4, 0.6, 0.8].map(function (q) { var x = v[Math.floor(q * v.length)]; return x >= 100 ? Math.round(x / 10) * 10 : x; });
  }
  function treapta(n, P) { var i = 0; while (i < P.length && n >= P[i]) i++; return ALB[P.length ? i : 2]; }
  function legaturaLoc(s) { return CAP ? "https://sector" + s.slice(-1) + ".accessinfo.ro/" : BAZA + esc(s) + "/"; }
  function harta(loc, H, U) {
    if (!loc || !H) { if (loc) loc.remove(); return; }
    var M = {}, P = praguri(U), mod = U.some(function (u) { return u.scor != null; }) ? "scor" : "hcl";
    U.forEach(function (u) { M[u.slug] = u; });
    function cul(u) { return mod === "scor" ? (u && u.scor != null ? CULN[u.nota] : GRI) : u && u.hcl ? treapta(u.hcl, P) : GRI; }
    function leg() {
      var L = mod === "scor" ? [["A", CULN.A], ["B", CULN.B], ["C", CULN.C], ["D", CULN.D], ["E", CULN.E]].map(function (x) { return [x[1], "nota " + x[0]]; }).concat([[GRI, "neverificat"]])
        : (P.length ? ALB.map(function (c, i) { return [c, i === 0 ? "sub " + nr(P[0]) : i === 4 ? "peste " + nr(P[3]) : nr(P[i - 1]) + " - " + nr(P[i])]; }) : [[ALB[2], "am găsit hotărâri"]]).concat([[GRI, "nu am găsit"]]);
      return '<ul class="leg2">' + L.map(function (x) { return '<li><i style="background:' + x[0] + '"></i>' + x[1] + "</li>"; }).join("") + "</ul>";
    }
    // numele municipiilor, apoi ale orașelor care încap fără să se suprapună
    var puse = [], nume = H.uat.filter(function (h) { var t = (M[h.s] || {}).tip; return t && t !== "comună"; }).sort(function (x, y) { return (M[y.s].tip === "municipiu") - (M[x.s].tip === "municipiu"); }).filter(function (h) {
      var m = M[h.s].tip !== "oraș", w = M[h.s].nume.length * (m ? 19 : 14.5) / 2 + 6, z = m ? 24 : 18;
      if (puse.some(function (p) { return Math.abs(p[0] - h.c[0]) < p[2] + w && Math.abs(p[1] - h.c[1]) < p[3] + z; })) return false;
      puse.push([h.c[0], h.c[1], w, z]); return true;
    });
    loc.innerHTML = '<div class="hz"><svg viewBox="-12 -12 ' + (H.l + 24) + " " + (H.h + 24) + '" role="img" aria-label="Harta localităților din ' + esc(JN) + '">' +
      H.uat.map(function (h) { return '<a href="' + legaturaLoc(h.s) + '" tabindex="-1" data-s="' + esc(h.s) + '"><path d="' + h.d + '"/></a>'; }).join("") + '<path class="ct" d="' + H.contur + '"/>' +
      nume.map(function (h) { return '<text x="' + h.c[0] + '" y="' + h.c[1] + '"' + (M[h.s].tip === "oraș" ? "" : ' class="' + (CAP ? "m s" : "m") + '"') + ">" + esc(M[h.s].nume) + "</text>"; }).join("") + "</svg></div>" +
      '<div class="hd"><h2>' + (CAP ? "Harta sectoarelor" : "Harta județului") + '</h2><div class="hm" role="group" aria-label="Ce arată culorile"><button type="button" data-m="scor">Transparența site-ului</button><button type="button" data-m="hcl">Hotărâri găsite</button></div><div id="hl"></div>' +
      '<div class="hi" id="hi"></div><p class="note hs">Limitele: <a href="https://geo-spatial.org/" rel="noopener">geo-spatial.org</a>, date ANCPI și INS, <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ro" rel="noopener">CC BY-SA 4.0</a>.</p></div>';
    var info = loc.querySelector("#hi");
    function gol() { info.innerHTML = '<p class="note" style="margin:0">Alege o localitate de pe hartă.</p>'; }
    function picteaza() {
      Array.prototype.forEach.call(loc.querySelectorAll("a[data-s]"), function (a) { a.firstChild.setAttribute("fill", cul(M[a.getAttribute("data-s")])); });
      Array.prototype.forEach.call(loc.querySelectorAll("[data-m]"), function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-m") === mod)); });
      loc.querySelector("#hl").innerHTML = leg();
    }
    function arata(s) {
      var u = M[s]; if (!u) return gol();
      info.innerHTML = "<b>" + esc(u.nume) + '</b><span class="note">' + esc(u.tip) + "</span><p>" + (u.hcl ? pl(u.hcl, "hotărâre găsită", "hotărâri găsite") : u.refuz ? "Site-ul nu ne-a lăsat să-l citim." : "Nu am găsit hotărâri.") + "<br>" + (u.scor != null ? "Transparență: " + u.scor + " din 100, nota " + esc(u.nota) : "Site neverificat") + '</p><a href="' + legaturaLoc(s) + '">Deschide pagina →</a>';
    }
    loc.addEventListener("click", function (e) {
      var b = e.target.closest("[data-m]"); if (b) { mod = b.getAttribute("data-m"); return picteaza(); }
      var a = e.target.closest("a[data-s]");   // pe telefon: prima atingere arată numele, a doua deschide pagina
      if (a && window.matchMedia("(hover: none)").matches && ales !== a) { e.preventDefault(); if (ales) ales.classList.remove("ales"); ales = a; a.classList.add("ales"); arata(a.getAttribute("data-s")); }
    });
    var ales = null;
    loc.addEventListener("mouseover", function (e) { var a = e.target.closest("a[data-s]"); if (a) arata(a.getAttribute("data-s")); });
    gol(); picteaza();
  }
  function reper(loc, H, slug) {   // harta mică din fișa localității: unde e în județ
    if (!loc) return; if (!H) return loc.remove();
    loc.innerHTML = "<h2>" + (slug ? "Unde se află" : "Județul") + '</h2><svg viewBox="-12 -12 ' + (H.l + 24) + " " + (H.h + 24) + '" role="img" aria-label="' + esc(JN) + '">' + H.uat.map(function (h) { return '<path class="' + (h.s === slug ? "ea" : "") + '" d="' + h.d + '"/>'; }).join("") + '<path class="ct" d="' + H.contur + '"/></svg>';
  }

  // consiliul județean (la București, primăria generală): banda distinctă din capul paginii județului
  function banda(c) {
    if (!c) return "";
    var u = c.r || {}, h = c.hcl;
    return '<a class="cj" href="' + (TARA ? "#" : CAP ? SUS : BAZA + "consiliul-judetean/") + '"><span class="st">' + CLADIRE + stema("stb") + "</span>" + '<span><span class="et">' + (CAP ? "Primăria Capitalei și Consiliul General" : "Administrația județului") + "</span><b>" + esc(c.nume) + '</b><span class="d">' +
      (h ? pl(h, "hotărâre găsită", "hotărâri găsite") : c.refuz ? "site-ul nu ne-a lăsat să-l citim automat" : "hotărârile urmează") + (c.primar ? " · " + (CAP ? "primar general" : "președinte") + ": " + esc(c.primar) + (c.partid ? " (" + esc(c.partid) + ")" : "") : "") + "</span></span>" +
      (c.scor != null ? '<span class="sc">' + c.scor + " · " + esc(c.nota) + "<small>transparență, din 100</small></span>" : "<span></span>") + "</a>";
  }
  function randCons(J) {   // rândul consiliului acestui județ, din lista tuturor consiliilor
    var u = ((J && J.uat) || []).filter(function (x) { return x.slug === JUD; })[0];
    return u && { nume: u.nume, hcl: u.hcl, refuz: u.refuz, primar: u.primar_2024, partid: u.partid_primar, scor: u.scor, nota: u.nota, loc: u.loc };
  }
  function scor(u) { return u.scor == null ? "" : '<span class="tsc ' + esc(u.nota) + '" title="Scorul de transparență al site-ului, din 100">' + u.scor + " · " + esc(u.nota) + "</span>"; }

  // ---------- piese comune ale paginilor (23.12.2026): ilustrația, știrile din lateral, calendarul, ultimele decizii ----------
  var LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie"], ZILE = ["duminică", "luni", "marți", "miercuri", "joi", "vineri", "sâmbătă"];
  function doi(n) { return (n < 10 ? "0" : "") + n; }
  function iso(d) { return d.getFullYear() + "-" + doi(d.getMonth() + 1) + "-" + doi(d.getDate()); }
  var AZI = iso(new Date());
  function dt(s) { var p = s.split("-"); return new Date(+p[0], p[1] - 1, +p[2]); }
  function ziText(s, cuZi) { var d = dt(s), an = d.getFullYear() !== new Date().getFullYear() ? " " + d.getFullYear() : ""; return (cuZi ? ZILE[d.getDay()] + ", " : "") + d.getDate() + " " + LUNI[d.getMonth()] + an; }
  function cand(s) { var n = Math.round((dt(AZI) - dt(s)) / 864e5); return n === 0 ? "azi" : n === 1 ? "ieri" : n === -1 ? "mâine" : n > 1 && n < 7 ? "acum " + n + " zile" : ziText(s); }
  var IC = { cal: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>', dec: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h8l4 4v14H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M9 12h6M9 16h6M14 3v5h5"/></svg>',
    sti: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h13v14H6a2 2 0 0 1-2-2z"/><path d="M17 9h3v8a2 2 0 0 1-2 2M7.5 9h6M7.5 13h6"/></svg>', pro: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H10l-5 4v-4H4z"/><path d="M8 9h8M8 12h5"/></svg>', nou: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l2.200 5.300L20 9l-4.300 3.800L17 19l-5-3.200L7 19l1.300-6.200L4 9l5.800-.700z"/></svg>', ani: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.500 2"/></svg>', loc: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.4"/></svg>' };
  function capS(ic, t, titlu, dr) { return '<div class="sec-h" style="--t:var(--t' + t + ");--i:var(--i" + t + ')"><span class="ic">' + IC[ic] + "</span><h2>" + titlu + "</h2>" + (dr || "") + "</div>"; }
  function panou(titlu, sub, st, des) {   // des: peisajul localității (assets/peisaj.js); fără el, ilustrația județului
    var h = new Date().getHours();
    return '<section class="panou"' + (des && des.cer ? ' style="background:' + des.cer + '"' : "") + ">" + (des && des.svg || '<img class="pz" src="' + BAZA + "assets/img/" + (des && des.img || "judete/" + esc(JUD)) + '.svg" alt="" onerror="this.style.visibility=\'hidden\'">') + (des && des.efect || "") + '<div class="sus2">' + (st || "") + '<div><p class="sal">' + (h < 11 ? "Bună dimineața" : h < 18 ? "Bună ziua" : "Bună seara") + "! Azi e " + ziText(AZI, true) + "</p><h1>" + esc(titlu) + "</h1>" + (sub ? '<p class="loc2">' + sub + "</p>" : "") + "</div></div></section>";
  }
  // ---------- „Azi, pe scurt”: ce te aduce înapoi mâine (vremea, următoarea ședință, ce a apărut de la ultima vizită) ----------
  function tine(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function vremea(c) {
    return c == null ? ["", "nor"] : c === 0 ? ["senin", "soare"] : c <= 2 ? ["parțial senin", "variabil"] : c === 3 ? ["înnorat", "nor"] : c <= 48 ? ["ceață", "ceata"] : c <= 57 ? ["burniță", "ploaie"] : c === 66 || c === 67 ? ["ploaie înghețată", "ploaie"] : c <= 65 ? ["ploaie", "ploaie"] : c <= 77 ? ["ninsoare", "zapada"] : c <= 82 ? ["averse", "ploaie"] : c <= 86 ? ["averse de ninsoare", "zapada"] : ["furtună", "furtuna"];
  }
  var NOR = '<path d="M14 34h21a8 8 0 0 0 1-16 12 12 0 0 0-23-2 9 9 0 0 0 1 18z" fill="#c3d0de" stroke="none"/>', SOARE = function (x, y, r) { return '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="#f5b83d"/>'; };
  var VIC = { soare: SOARE(24, 24, 11) + '<path d="M24 5v5M24 38v5M5 24h5M38 24h5M10.500 10.500l3.600 3.600M33.900 33.900l3.600 3.600M10.500 37.500l3.600-3.600M33.900 14.100l3.600-3.600" stroke="#f5b83d" stroke-width="3" stroke-linecap="round"/>', variabil: SOARE(33, 15, 9) + NOR, nor: NOR,
    ceata: NOR + '<path d="M9 39h28M14 44h20" stroke="#9aa9ba" stroke-width="2.600" stroke-linecap="round"/>', ploaie: NOR + '<path d="M17 38l-2 6M25 38l-2 6M33 38l-2 6" stroke="#3b82d6" stroke-width="2.800" stroke-linecap="round"/>',
    zapada: NOR + '<g fill="#6aa9e8"><circle cx="16" cy="40" r="2"/><circle cx="25" cy="43" r="2"/><circle cx="34" cy="40" r="2"/></g>', furtuna: NOR + '<path d="M26 33l-6 7h5l-2 7 8-9h-5l3-5z" fill="#f0a52b" stroke="none"/>' };
  function grade(n) { return String(n).replace("-", "\u2212") + "°"; }
  function vremeHtml(V, slug) {
    var i = V && (V.zile || []).indexOf(AZI), L = V && V.loc && V.loc[slug]; if (!L || i < 0 || !L[i] || L[i][1] == null) return "";
    var a = L[i], m = L[i + 1], x = vremea(a[0]), y = m && vremea(m[0]);
    return '<div class="az vr"><svg viewBox="0 0 48 48" aria-hidden="true">' + VIC[x[1]] + '</svg><div><small>Vremea azi</small><b>' + (a[2] === a[1] ? grade(a[1]) : grade(a[2]) + " / " + grade(a[1])) + "</b><span>" + x[0] + (a[3] >= 5 && x[1] === "ploaie" ? ", " + String(a[3]).replace(".", ",") + " mm de apă" : "") + "</span>" + (m && m[1] != null ? "<span>Mâine: " + grade(m[2]) + " / " + grade(m[1]) + ", " + y[0] + "</span>" : "") + "</div></div>";
  }
  // desenul localității: cel făcut de mână (Suceava), reperul reședinței de județ sau peisajul ei
  var DEMANA = { suceava: ["bilca", "campulung", "falticeni", "fratautiinoi", "fratautiivechi", "radauti", "suceava", "vatradornei"] };
  function desenLoc(R, J, V) {
    var i = V && (V.zile || []).indexOf(AZI), L = V && V.loc && V.loc[LOC], cod = L && L[i] ? L[i][0] : null, alt = V && V.alt ? V.alt[LOC] : null, ef = window.Peisaj ? window.Peisaj.efect(cod) : "", k = LOC.replace(/-moldovenesc$/, "").replace(/-/g, "");
    if ((DEMANA[JUD] || []).indexOf(k) >= 0) return { img: "orase/" + k, efect: ef };
    var M = ((J && J.uat) || []).filter(function (u) { return u.tip === "municipiu"; }).sort(function (a, b) { return (b.alegatori || 0) - (a.alegatori || 0); })[0];
    if (!window.Peisaj || M && M.slug === LOC) return { efect: ef };
    var d = window.Peisaj.desen({ judet: JUD, loc: LOC, tip: R.tip, alt: alt, cod: cod, ora: new Date().getHours() }); d.efect = ef; return d;
  }
  function plural(n, u, m) { return n ? pl(n, u, m) : ""; }
  function lista3(L) { L = L.filter(Boolean); return L.length > 1 ? L.slice(0, -1).join(", ") + " și " + L[L.length - 1] : L[0] || ""; }
  function deAcum(z) { return iso(new Date(Date.now() - z * 864e5)); }
  function aziHtml(R, EV, V, prim) {
    var viit = EV.filter(function (e) { return e.d >= AZI; }).sort(function (a, b) { return a.d < b.d ? -1 : 1; })[0], ult = EV.filter(function (e) { return e.d < AZI; }).sort(function (a, b) { return a.d < b.d ? 1 : -1; })[0], h = vremeHtml(V, LOC);
    if (viit) h += '<div class="az"><div class="foaie"><i>' + LUNI[dt(viit.d).getMonth()].slice(0, 3).toUpperCase() + "</i><b>" + dt(viit.d).getDate() + '</b></div><div><small>Următoarea ședință</small><b>' + (viit.d === AZI ? "Azi" : viit.d === deAcum(-1) ? "Mâine" : ZILE[dt(viit.d).getDay()].replace(/^./, function (c) { return c.toUpperCase(); })) + (viit.ora ? ", ora " + viit.ora : "") + '</b><button type="button" class="lk" id="ics">Pune în calendarul tău</button></div></div>';
    else if (ult) h += '<div class="az"><div class="foaie"><i>' + LUNI[dt(ult.d).getMonth()].slice(0, 3).toUpperCase() + "</i><b>" + dt(ult.d).getDate() + "</b></div><div><small>Ultima ședință</small><b>" + cand(ult.d).replace(/^./, function (c) { return c.toUpperCase(); }) + "</b><span>" + (ult.n ? pl(ult.n, "hotărâre adoptată", "hotărâri adoptate") : "consiliul s-a întrunit") + "</span></div></div>";
    // ce a apărut: adresele văzute data trecută se țin doar în browserul tău
    var cheia = "vazut:" + JUD + "/" + (LOC || ""), acum = [["h", (R.hcl || []).slice().sort(function (a, b) { return (b[2] || "") < (a[2] || "") ? -1 : 1; }).slice(0, 60).map(function (x) { return x[4]; })], ["p", (R.proiecte || []).slice(0, 60).map(function (x) { return x[2]; })], ["s", (R.stiri || []).slice(0, 60).map(function (x) { return x.u; })]], vechi = null;
    try { vechi = JSON.parse(tine(cheia) || "null"); } catch (e) {}
    function amp(u) { var h_ = 0, i; u = String(u); for (i = 0; i < u.length; i++) h_ = (h_ * 31 + u.charCodeAt(i)) | 0; return (h_ >>> 0).toString(36); }
    var N = {}; acum.forEach(function (x) { N[x[0]] = x[1].map(amp); });
    var revine = vechi && vechi.z && vechi.v, noi = function (k) { return revine ? N[k].filter(function (a) { return (vechi.v[k] || []).indexOf(a) < 0; }).length : 0; }, L30 = deAcum(30), n;
    n = revine ? [noi("h"), noi("p"), noi("s")] : [(R.hcl || []).filter(function (x) { return x[2] >= L30 && x[2] <= AZI; }).length, (R.proiecte || []).filter(function (x) { return x[0] >= L30 && x[0] <= AZI; }).length, (R.stiri || []).filter(function (x) { return String(x.d).slice(0, 10) >= L30; }).length];
    var t = lista3([plural(n[0], "hotărâre", "hotărâri"), plural(n[1], "proiect", "proiecte"), plural(n[2], "știre", "știri")]);
    if (t || revine) h += '<div class="az nou"><span class="ic">' + IC.nou + "</span><div><small>" + (revine ? "Nou de la ultima vizită, " + cand(vechi.z) : "În ultimele 30 de zile") + "</small><b>" + (t || "Nimic nou deocamdată") + "</b><span>" + (t ? "Le găsești mai jos." : "Verificăm site-ul " + (prim ? "primăriei" : "consiliului") + " în fiecare săptămână, iar știrile de patru ori pe zi.") + "</span></div></div>";
    if (!revine || vechi.z !== AZI) tine(cheia, JSON.stringify({ z: AZI, v: N }));   // în aceeași zi, noutățile rămân marcate
    return h ? '<section class="azs" aria-label="Azi, pe scurt"><h2 class="sr">Azi, pe scurt</h2>' + h + "</section>" : "";
  }
  function ics(e, nume, site) {
    var z = e.d.replace(/-/g, ""), o = (e.ora || "").replace(":", ""), dupa = iso(new Date(+dt(e.d) + 26 * 36e5)).replace(/-/g, ""), t = "Ședința consiliului local " + nume, h2 = o && doi(Math.min(23, +o.slice(0, 2) + 2)) + o.slice(2);
    var T = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AccessInfo//Calendar//RO", "BEGIN:VEVENT", "UID:" + z + "-" + JUD + "-" + LOC + "@accessinfo.ro", "DTSTAMP:" + new Date().toISOString().replace(/[-:]|\.\d+/g, ""), o ? "DTSTART:" + z + "T" + o + "00" : "DTSTART;VALUE=DATE:" + z, o ? "DTEND:" + z + "T" + h2 + "00" : "DTEND;VALUE=DATE:" + dupa, "SUMMARY:" + t.replace(/[,;\\]/g, "\\$&"), "URL:" + location.href.split("#")[0], "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([T], { type: "text/calendar;charset=utf-8" })); a.download = "sedinta " + e.d + ".ics"; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
  }
  // „În zilele acestea, în alți ani”: hotărâri din istoria localității, altele în fiecare zi
  function altadata(H) {
    var z = dt(AZI), an = z.getFullYear(), L = [];
    H.forEach(function (x) { if (!x[2] || +x[2].slice(0, 4) >= an) return; var d = dt(x[2]), t = curat(x[3], x[0], x[1]); if (!t) return; var k = Math.abs(Math.round((new Date(an, d.getMonth(), d.getDate()) - z) / 864e5)); if (k <= 5) L.push([k, an - d.getFullYear(), x, t]); });
    if (!L.length) return "";
    L.sort(function (a, b) { return a[0] - b[0] || b[1] - a[1] || a[2][0] - b[2][0]; }); var ani_ = {}, A = L.filter(function (x) { return !ani_[x[1]] && (ani_[x[1]] = 1); }).slice(0, 3).sort(function (a, b) { return a[1] - b[1]; });
    return '<section id="altadata">' + capS("ani", 6, "În zilele acestea, în alți ani") + '<div class="alt3">' + A.map(function (x) { return '<a href="' + url(x[2][4]) + '" rel="noopener nofollow" target="_blank"><b>' + (x[1] === 1 ? "Acum un an" : "Acum " + x[1] + (x[1] > 19 ? " de" : "") + " ani") + "</b><p>" + esc(x[3]) + "</p><small>" + ziText(x[2][2]) + "</small></a>"; }).join("") + "</div></section>";
  }
  function trimite() {
    var t = document.title.replace(" - AccessInfo", ""), u = location.href.split("#")[0];
    return '<div class="trim"><a class="btn2" href="https://wa.me/?text=' + encodeURIComponent("Ce se hotărăște la " + t + ": " + u) + '" rel="noopener" target="_blank">Trimite pe WhatsApp</a><button type="button" class="btn2" id="amea"></button></div>';
  }
  function aMea(R) {   // localitatea ta: pagina județului o arată prima
    var b = document.getElementById("amea"); if (!b) return; function x() { var e = tine("a-mea") === LOC; b.textContent = e ? "✓ E localitatea mea" : "E localitatea mea"; b.setAttribute("aria-pressed", String(e)); }
    b.addEventListener("click", function () { tine("a-mea", tine("a-mea") === LOC ? "" : LOC); x(); }); x();
  }
  // știrile: se derulează singure, încet; se opresc cât ești cu mausul sau cu tastatura pe ele și din buton
  function stiriHtml(L, nume, titlu) {
    if (!L || !L.length) return "";
    return '<aside class="stiri" id="stiri" aria-label="Știri">' + capS("sti", 5, titlu, '<button class="pauza" type="button" hidden>Oprește</button>') + '<div class="rol" tabindex="0" role="region" aria-label="Lista știrilor">' + L.map(function (x) {
      return '<a class="sti" href="' + url(x.u) + '" rel="noopener nofollow" target="_blank"><b>' + esc(x.t) + "</b><span>" + (nume && (x.l || []).length ? "<em>" + (x.l.length > 2 ? esc(nume[x.l[0]] || "") + " și alte " + (x.l.length - 1) : x.l.map(function (k) { return esc(nume[k] || ""); }).filter(Boolean).join(", ")) + "</em> · " : "") + esc(x.s || "") + " · " + cand(String(x.d).slice(0, 10)) + "</span></a>";
    }).join("") + '</div><p class="note">Titluri din presa locală. Articolul se deschide pe site-ul publicației.</p></aside>';
  }
  function stiriPorneste() {
    var a = document.getElementById("stiri"); if (!a) return;
    var r = a.querySelector(".rol"), b = a.querySelector(".pauza"), lat = window.matchMedia("(min-width: 981px)"), merge = !window.matchMedia("(prefers-reduced-motion: reduce)").matches, sta = false, poz = 0, t0 = 0, copie = null;
    function pune() {
      if (lat.matches && !copie && r.scrollHeight > r.clientHeight + 40) { copie = document.createElement("div"); copie.setAttribute("aria-hidden", "true"); copie.innerHTML = r.innerHTML; Array.prototype.forEach.call(copie.querySelectorAll("a"), function (x) { x.tabIndex = -1; }); r.appendChild(copie); }
      if (!lat.matches && copie) { copie.remove(); copie = null; }
      b.hidden = !copie; b.textContent = merge ? "Oprește" : "Derulează"; b.setAttribute("aria-label", merge ? "Oprește derularea știrilor" : "Pornește derularea știrilor");
    }
    function pas(t) {
      if (copie && merge && !sta && !document.hidden) {
        if (Math.abs(r.scrollTop - poz) > 3) poz = r.scrollTop;
        poz += Math.min(60, t - (t0 || t)) * 0.022; if (poz >= copie.offsetTop - r.firstChild.offsetTop) poz -= copie.offsetTop - r.firstChild.offsetTop;
        r.scrollTop = poz;
      } else poz = r.scrollTop;
      t0 = t; requestAnimationFrame(pas);
    }
    ["mouseenter", "focusin", "touchstart"].forEach(function (e) { r.addEventListener(e, function () { sta = true; }, { passive: true }); });
    ["mouseleave", "focusout"].forEach(function (e) { r.addEventListener(e, function () { sta = false; }); });
    b.addEventListener("click", function () { merge = !merge; sta = false; pune(); });
    if (lat.addEventListener) lat.addEventListener("change", pune);
    pune(); requestAnimationFrame(pas);
  }
  // calendarul: E = [{d, s, n, ora, u, pv}]; o zi cu hotărâri adoptate a fost zi de ședință
  function randSed(e, nume) {
    var viit = e.d >= AZI, ce = e.ora ? "ora " + e.ora : e.n ? pl(e.n, "hotărâre", "hotărâri") : viit ? "ședință anunțată" : "ședință", h = nume ? legaturaLoc(e.s) : url(e.u || e.pv || "");
    var c = "<span>" + (nume ? esc(nume[e.s] || e.s) : "Ședința consiliului") + "</span><small>" + ce + "</small>";
    return "<li>" + (h !== "#" ? '<a href="' + h + '"' + (nume ? "" : ' rel="noopener nofollow" target="_blank"') + ">" + c + "</a>" : "<span>" + c + "</span>") + "</li>";
  }
  function sedinteHtml(E, nume) {
    var V = E.filter(function (e) { return e.d >= AZI; }).sort(function (a, b) { return a.d < b.d ? -1 : a.d > b.d ? 1 : (a.ora || "99") < (b.ora || "99") ? -1 : 1; });
    if (!E.length) return "";
    return '<section id="calendar">' + capS("cal", 2, "Ședințele consiliului" + (nume && !TARA ? " local" : "")) + (V.length ? '<div class="urm">' + V.slice(0, 6).map(function (e) {
      var d = dt(e.d), h = nume ? legaturaLoc(e.s) : url(e.u || ""), corp = '<div class="foaie"><i>' + LUNI[d.getMonth()].slice(0, 3).toUpperCase() + "</i><b>" + d.getDate() + "</b></div><div><strong>" + (nume ? esc(nume[e.s] || e.s) : "Consiliul se întrunește") + "</strong><span>" + (e.d === AZI ? "azi" : e.d === iso(new Date(Date.now() + 864e5)) ? "mâine" : ZILE[d.getDay()]) + (e.ora ? ", ora " + e.ora : "") + "</span></div>";
      return h !== "#" ? '<a class="sed" href="' + h + '">' + corp + "</a>" : '<div class="sed">' + corp + "</div>";
    }).join("") + "</div>" : '<p class="note" style="margin:0">Nu am găsit ședințe anunțate pentru zilele următoare. Mai jos sunt cele ținute.</p>') + '<div class="calg"><div id="calm"></div><div class="zid" id="calz" aria-live="polite"></div></div></section>';
  }
  function calendar(E, nume) {
    var m = document.getElementById("calm"), z = document.getElementById("calz"); if (!m) return;
    var P = {}; E.forEach(function (e) { (P[e.d] = P[e.d] || []).push(e); });
    var K = Object.keys(P).sort(), trec = K.filter(function (d) { return d <= AZI; }), viit = K.filter(function (d) { return d >= AZI; }), ales = viit[0] || trec[trec.length - 1], luna = ales.slice(0, 7), min = K[0].slice(0, 7), max = [K[K.length - 1].slice(0, 7), AZI.slice(0, 7)].sort()[1];
    function muta(l, n) { var d = new Date(+l.slice(0, 4), +l.slice(5) - 1 + n, 1); return d.getFullYear() + "-" + doi(d.getMonth() + 1); }
    function deseneaza() {
      var a = +luna.slice(0, 4), l = +luna.slice(5) - 1, n = new Date(a, l + 1, 0).getDate(), gol = (new Date(a, l, 1).getDay() + 6) % 7, h = "<tr>" + new Array(gol + 1).join("<td></td>");
      for (var i = 1; i <= n; i++) {
        var d = luna + "-" + doi(i), L = P[d];
        h += '<td class="' + (d === AZI ? "azi" : "") + '">' + (L ? '<button type="button" data-d="' + d + '" class="' + (d >= AZI ? "viit" : "") + '" aria-pressed="' + (d === ales) + '" aria-label="' + ziText(d) + ", " + pl(L.length, "ședință", "ședințe") + '">' + i + (nume && L.length > 1 ? "<small>" + L.length + "</small>" : "") + "</button>" : "<span>" + i + "</span>") + "</td>";
        if ((gol + i) % 7 === 0 && i < n) h += "</tr><tr>";
      }
      m.innerHTML = '<div class="calc"><button type="button" data-n="-1" aria-label="Luna dinainte"' + (luna <= min ? " disabled" : "") + ">‹</button><b>" + LUNI[l] + " " + a + '</b><button type="button" data-n="1" aria-label="Luna următoare"' + (luna >= max ? " disabled" : "") + '>›</button></div><table class="cal"><thead><tr>' + ["lu", "ma", "mi", "jo", "vi", "sâ", "du"].map(function (x) { return "<th>" + x + "</th>"; }).join("") + "</tr></thead><tbody>" + h + "</tr></tbody></table>";
      var L2 = P[ales] || [];
      z.innerHTML = "<h3>" + ziText(ales, true).replace(/^./, function (c) { return c.toUpperCase(); }) + "</h3><ul>" + L2.slice().sort(function (x, y) { return (y.n || 0) - (x.n || 0); }).map(function (e) { return randSed(e, nume); }).join("") + "</ul>";
    }
    m.addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; if (b.dataset.n) luna = muta(luna, +b.dataset.n); else ales = b.dataset.d; var d = b.dataset; deseneaza(); var f = m.querySelector(d.n ? '[data-n="' + d.n + '"]' : '[data-d="' + d.d + '"]'); if (f) f.focus(); });
    deseneaza();
  }
  // deciziile: D = [[data, slug, nr, an, titlu, adresa]]
  var TEME = [["Bani și buget", /buget|rectific|excedent|credit|imprumut|cont\w* de executie|finantar/], ["Taxe", /impozit|\btax|tarif|scutir/], ["Străzi și lucrări", /strad|strazi|drum|trotuar|\bpod|parcar|iluminat|canaliz|\bapa\b|asfalt|modernizar|reabilit|investit|tehnico/], ["Școli", /scoal|scolar|gradinit|cres[ae]|liceu|invatamant|burs/], ["Terenuri și clădiri", /teren|imobil|concesi|inchiri|vanzar|licitat|domeni|patrimoni|dezmembr|apartament|locuint/], ["Urbanism", /urbanism|\bpuz\b|\bpud\b|\bpug\b/], ["Social și sănătate", /social|sanatat|spital|ajutor|asistent|indemniz/]];
  var curat = window.Titlu.curat;   // assets/titlu.js
  var faraNume = window.Titlu.faraNume;   // paginile județelor lansate se găsesc pe Google: numele rămân în documentul primăriei
  function cuvinte(t) { return window.Termeni ? window.Termeni.rand(t) : ""; }   // „Ce înseamnă”: cuvintele grele din titlu, explicate sub el (termeni.js)
  function deciziiHtml(titlu, nota) { return '<section id="decizii">' + capS("dec", 1, titlu) + (nota ? '<p class="note" style="margin:-4px 0 12px">' + nota + "</p>" : "") + '<div class="fil" role="group" aria-label="Alege tema"></div><div class="dec"></div><button class="alt-l" type="button" hidden></button></section>'; }
  function decizii(D, nume) {
    var S = document.getElementById("decizii"); if (!S) return; if (!D.length) return S.remove();
    var f = S.querySelector(".fil"), l = S.querySelector(".dec"), b = S.querySelector(".alt-l"), tema = -1, cate = 7;
    D = D.map(function (x) { return { x: x, t: curat(x[4], x[2], x[3]), k: cheie(x[4]) }; });
    if (nume) { var fara = D.filter(function (d) { return !d.t; }); D = D.filter(function (d) { return d.t; }).concat(fara);
      var v = {}, intai = [], apoi = []; D.forEach(function (d) { var k = d.x[1]; v[k] = (v[k] || 0) + 1; (v[k] <= 2 ? intai : apoi).push(d); }); D = intai.concat(apoi); }   // cel mult două de la aceeași localitate, ca să se vadă mai multe   // întâi cele al căror subiect se vede
    var T = TEME.map(function (t, i) { return [i, t[0], D.filter(function (d) { return t[1].test(d.k); }).length]; }).filter(function (t) { return t[2] > 1; });
    function arata() {
      f.innerHTML = T.length > 1 ? [[-1, "Toate"]].concat(T).map(function (t) { return '<button type="button" data-t="' + t[0] + '" aria-pressed="' + (t[0] === tema) + '">' + t[1] + "</button>"; }).join("") : ""; f.hidden = T.length < 2;
      var L = tema < 0 ? D : D.filter(function (d) { return TEME[tema][1].test(d.k); });
      l.innerHTML = L.slice(0, cate).map(function (d) {
        var x = d.x, c = (x[1].length * 7 + x[1].charCodeAt(0)) % 6 + 1;
        return '<article class="dz' + (d.t ? "" : " scurt") + '" style="--t:var(--t' + c + ");--i:var(--i" + c + ')"><a class="dz-a" href="' + url(x[5]) + '" rel="noopener nofollow" target="_blank"><span class="cn">' + (nume ? "<b>" + esc(nume[x[1]] || x[1]) + "</b>" : "") + "<span>Hotărârea " + x[2] + "/" + x[3] + "</span>" + (x[0] ? "<span>" + cand(x[0]) + "</span>" : "") + (d.t ? "" : "<span>subiectul e în document</span>") + "</span>" + (d.t ? "<p>" + esc(d.t) + "</p>" : "") + "</a>" + cuvinte(d.t) + "</article>";
      }).join("");
      b.hidden = L.length <= cate; b.textContent = "Arată mai multe decizii";
    }
    f.addEventListener("click", function (e) { var x = e.target.closest("button"); if (x) { tema = +x.dataset.t; cate = 7; arata(); } });
    b.addEventListener("click", function () { cate += 14; arata(); }); arata();
  }
  function proiecteHtml(P, nume) {
    var vazute = {};   // același proiect, urcat de două ori sau prins cu două forme ale adresei, apare o singură dată
    P = P.filter(function (x) { var k = [x[0], x[1], String(x[2]).toLowerCase().replace(/[^a-zăâîșț0-9]+/g, " ").trim()].join("|"); return vazute[k] ? false : (vazute[k] = true); });
    return !P.length ? "" : '<section id="proiecte">' + capS("pro", 3, "Proiecte publicate de curând") + '<ul class="lst">' + P.slice(0, 6).map(function (x) { return '<li><a href="' + url(x[3]) + '" rel="noopener nofollow" target="_blank"><b>' + cand(x[0]).replace(/^(\d+) (\S{3})\S*/, "$1 $2.") + "</b><span>" + esc(faraNume(x[2])) + (nume ? "<small>" + esc(nume[x[1]] || "") + "</small>" : "") + "</span></a>" + cuvinte(faraNume(x[2])) + "</li>"; }).join("") + "</ul></section>";
  }

  // cele cinci misiuni (monitor.accessinfo.ro/localitatea-mea/#misiuni): localitatea se alege chiar aici
  function pasaport() { try { return JSON.parse(localStorage.getItem("pasaport") || "{}") || {}; } catch (e) { return {}; } }
  function adrMisiuni(loc) { return "https://monitor.accessinfo.ro/localitatea-mea/?judet=" + encodeURIComponent(JUD) + "&loc=" + encodeURIComponent(loc) + "#misiuni"; }
  function misiuniHtml(U, mea) {
    var V = U.slice().sort(function (a, b) { return a.nume.localeCompare(b.nume, "ro"); });
    return '<section class="mis" id="misiuni"><div><h2>Cinci misiuni pentru ' + (CAP ? "sectorul tău" : "localitatea ta") + '</h2><p>Găsești o hotărâre, afli cine te reprezintă, mergi la o ședință. Câteva minute fiecare, fără cont.</p></div><form id="misf"><label for="misl">' + (CAP ? "Sectorul" : "Localitatea") + '</label><select id="misl" required><option value="">Alege din listă</option>' +
      V.map(function (u) { return '<option value="' + esc(u.slug) + '"' + (u.slug === mea ? " selected" : "") + ">" + esc(u.nume) + "</option>"; }).join("") + '</select><button>Începe</button></form></section>';
  }
  // banii atrași (monitor.accessinfo.ro/bani/): suma se pune după ce vin datele; fără date, cardul rămâne ascuns
  function baniHtml() { return '<a class="anl ban" id="bani" hidden></a>'; }
  function bani(slug, nume) {
    get("bani.json").then(function (B) {
      var L = slug ? [B[slug]] : Object.keys(B).map(function (k) { return B[k]; }), t = 0, n = 0, e = document.getElementById("bani"); L.forEach(function (x) { if (x) { t += x[0]; n += x[1]; } }); if (!e || !n) return;
      var m = t >= 1e9 ? [t / 1e9, "miliard", "miliarde"] : [t / 1e6, "milion", "milioane"], v = m[0] >= 100 ? nr(Math.round(m[0])) : String(Math.round(m[0] * 10) / 10).replace(".", ","), rot = /^\d+$/.test(v) && (+v % 100 > 19 || +v % 100 === 0) || /\./.test(v);
      e.href = "https://monitor.accessinfo.ro/bani/" + (slug ? "?judet=" + encodeURIComponent(JUD) + "&loc=" + encodeURIComponent(slug) : "");
      e.innerHTML = "<span><b>" + (t >= 1e5 ? v + (v === "1" ? " " + m[1] : (rot ? " de " : " ") + m[2]) + " de lei atrași din 2021 încoace" : "Din ce bani se construiește") + "</b><span>" + (slug ? "Vezi cele " + pl(n, "proiect", "proiecte") + " din " + esc(nume) + " și la ce programe mai putea cere primăria." : "Contractele primăriilor din județ prin PNRR, Anghel Saligny și fonduri europene. Alege localitatea și vezi ce se construiește.") + '</span></span><i aria-hidden="true">→</i>';
      if (slug && n === 1) e.querySelector("span span").textContent = "Vezi proiectul și la ce programe mai putea cere primăria."; e.hidden = false;
    }).catch(function () {});
  }
  // proiectele care primesc acum propuneri (monitor.accessinfo.ro/participa/); cardul apare doar când e ceva deschis
  function participaHtml() { return '<a class="anl ban" id="participa" hidden></a>'; }
  function participa(slug, nume) {
    var e = document.getElementById("participa"); if (!e) return;
    get("propuneri.json").then(function (T) {
      var V = [], L = T.loc || {}; Object.keys(L).forEach(function (k) { if (!slug || k === slug) L[k].forEach(function (x) { if (x[0] && x[0] >= AZI && !x[6]) V.push([x[0], k]); }); });
      if (!V.length) return; V.sort(); var k = V[0][1], u = slug || k;
      e.href = "https://monitor.accessinfo.ro/participa/" + (slug || V.every(function (x) { return x[1] === k; }) ? "?judet=" + encodeURIComponent(JUD) + "&loc=" + encodeURIComponent(u) : "#toate");
      e.innerHTML = "<span><b>" + (V.length === 1 ? "Un proiect așteaptă părerea ta" : pl(V.length, "proiect", "proiecte") + " așteaptă părerea ta") + "</b><span>" + (V.length === 1 ? "Propunerile se primesc până pe " : "Primul termen este ") + zi(V[0][0]) + ". Vezi " + (V.length === 1 ? "proiectul" : "proiectele") + (slug ? " din " + esc(nume) : "") + ' și trimite o propunere.</span></span><i aria-hidden="true">→</i>'; e.hidden = false;
    }).catch(function () {});
  }
  // taxele pe anul următor (monitor.accessinfo.ro/taxe/), din noiembrie până în aprilie; fără date, cardul rămâne ascuns
  function taxeHtml() { return '<a class="anl ban" id="taxe" hidden></a>'; }
  function taxe(slug, nume) {
    var l = new Date().getMonth(), e = document.getElementById("taxe"); if (!e || l > 3 && l < 10) return;
    get("taxe.json").then(function (T) {
      var x = slug && T.loc[slug], L = Object.keys(T.loc).map(function (k) { return T.loc[k]; }), v = L.filter(function (y) { return y.s === "votat"; }).length, h = x && x.h && x.h[0];
      if (slug ? !x : !v) return;
      e.href = "https://monitor.accessinfo.ro/taxe/" + (slug ? "?judet=" + encodeURIComponent(JUD) + "&loc=" + encodeURIComponent(slug) : "");
      e.innerHTML = "<span><b>" + (slug ? "Taxele pe " + T.an + (x.s === "votat" ? ": votate" : x.s === "proiect" ? ": am găsit proiectul" : "") : "Taxele pe " + T.an + ": cine a votat") + "</b><span>" +
        (slug ? (x.s === "votat" ? (h[0] ? "Hotărârea e din " + zi(h[0]) + ". " : "") + "Vezi documentul și ce să cauți în el." : x.s === "proiect" ? "Hotărârea votată nu am găsit-o încă. Vezi ce a publicat primăria." : "Ce știm până acum despre impozitele și taxele din " + esc(nume) + ".") : "Am găsit hotărârea la " + pl(v, "localitate", "localități") + " din " + nr(L.length) + ". Alege localitatea ta.") + '</span></span><i aria-hidden="true">→</i>';
      e.hidden = false;
    }).catch(function () {});
  }
  // ---------- pagina județului ----------
  var TIPURI = [["municipiu", "Municipii"], ["oraș", "Orașe"], ["comună", "Comune"], ["sector", "Sectoare"], ["consiliu județean", "Consilii județene"], ["primăria capitalei", "Primăria Capitalei"]], PAS = 60;
  function judet(J, JC, N, ST) {
    var U = J.uat || [], cu = U.filter(function (u) { return u.scor != null; }), med = cu.length ? Math.round(cu.reduce(function (s, u) { return s + u.scor; }, 0) / cu.length) : null;
    var total = U.reduce(function (s, u) { return s + (u.hcl || 0); }, 0), cat = TIPURI.map(function (t) { return [t[0], t[1], U.filter(function (u) { return u.tip === t[0]; })]; }).filter(function (t) { return t[2].length; });
    var titlu = TARA ? "Consiliile județene" : JUD === "bucuresti" ? "București" : JUD === "maramures" ? "Maramureș" : "Județul " + NUME, nume = {};
    U.forEach(function (u) { nume[u.slug] = u.nume; }); N = N || {}; var ED = N.sedinte || [], DD = N.decizii || [], lat = stiriHtml(ST, nume, "Știri din " + (TARA ? "țară" : "județ"));
    document.title = (TARA ? titlu : titlu + ": decizii, ședințe, știri") + " - AccessInfo";
    var mea = nume[tine("a-mea") || ""] && tine("a-mea"), mari = U.filter(function (u) { return u.tip !== "comună" && u.slug !== mea; }).sort(function (x, y) { return (y.alegatori || 0) - (x.alegatori || 0); }).slice(0, 7);
    app.innerHTML = panou(titlu, TARA ? "Ce hotărăsc consiliile județene și Consiliul General al Capitalei" : "Ce se hotărăște, când se întrunesc consiliile și ce e nou la tine în localitate", stema("ste")) +
      '<div class="cautare"><label for="q">' + (TARA ? "Caută județul tău" : "Caută localitatea ta") + '</label><input id="q" type="search" autocomplete="off" placeholder="Scrie numele" aria-controls="sug"><ul class="sug" id="sug" hidden></ul>' + (TARA ? "" : '<div class="repede" id="repede">' + (mea ? '<a class="mea" href="' + legaturaLoc(mea) + '">★ ' + esc(nume[mea]) + "</a>" : "") + mari.map(function (u) { return '<a href="' + legaturaLoc(u.slug) + '">' + esc(u.nume) + "</a>"; }).join("") + "</div>") + "</div>" + (TARA ? "" : participaHtml() + misiuniHtml(U, mea) + taxeHtml() + baniHtml()) +
      '<div class="doua"' + (lat ? "" : ' style="grid-template-columns:minmax(0,1fr)"') + '><div class="st1">' + sedinteHtml(ED, nume) + (DD.length ? deciziiHtml("Ultimele decizii") : "") + proiecteHtml(N.proiecte || [], nume) + (TARA ? "" : altiiHtml(JUD)) + "</div>" + lat + "</div>" +
      '<div class="lat">' + banda(randCons(JC)) + (TARA ? "" : '<section class="harta" id="harta"></section>') + '<div id="localitati">' + capS("loc", 4, TARA ? "Toate consiliile" : CAP ? "Sectoarele" : "Toate localitățile") + "</div>" +
      '<div class="tabs" role="tablist">' + cat.map(function (t) { return '<button type="button" role="tab" data-t="' + t[0] + '">' + t[1] + " <small>" + t[2].length + "</small></button>"; }).join("") +
      '<button type="button" role="tab" data-t="clasament">Clasamentul transparenței</button></div><div id="corp"></div>' +
      '<div class="kpi" style="margin:28px 0 0">' + [[nr(U.length), TARA ? "instituții" : "localități"], [nr(total), "hotărâri găsite"], [nr(cu.length), "site-uri verificate"], med == null ? null : [med, "scorul mediu, din 100"]].filter(Boolean)
        .map(function (k) { return "<div><b>" + k[0] + "</b><span>" + k[1] + "</span></div>"; }).join("") + "</div>" +
      '<p class="note" style="margin-top:22px">Actualizat la ' + zi(J.actualizat) + ". La fiecare localitate, un pătrățel e un an: plin, dacă am găsit hotărârile anului; deschis, doar câteva; gol, niciuna.</p></div>";
    if (ED.length) calendar(ED, nume); decizii(DD, nume); stiriPorneste(); if (!TARA) { participa("", ""); bani("", ""); if (!CAP) taxe("", ""); }
    var mf = document.getElementById("misf"); if (mf) mf.addEventListener("submit", function (e) { e.preventDefault(); var l = document.getElementById("misl").value; if (l) location.href = adrMisiuni(l); });
    if (location.hash === "#misiuni" && mf) document.getElementById("misiuni").scrollIntoView();
    pH.then(function (H) { harta(document.getElementById("harta"), H, U); });
    var corp = document.getElementById("corp"), q = document.getElementById("q"), tab = "", ord = "nume", arat = PAS;
    function legatura(u) { return TARA ? "https://" + esc(u.slug) + ".accessinfo.ro/" + (u.slug === "bucuresti" ? "" : "consiliul-judetean/") : BAZA + esc(u.slug) + "/"; }
    function card(u) {
      return '<a class="uat' + (u.hcl ? "" : " gol") + '" href="' + legatura(u) + '"><div class="corp"><div class="cap">' + (TARA ? '<img class="stc" loading="lazy" alt="" src="' + BAZA + "assets/embleme/" + esc(u.slug) + '.png">' : stemaLoc(u.slug, "stc")) + '<span class="nm"><b>' + esc(u.nume) + '</b><span class="t">' + esc(u.tip) + (u.inrolat ? " · monitor complet" : "") + "</span></span>" + scor(u) + "</div>" +
        (u.hcl ? '<div class="n">' + nr(u.hcl) + "<small>" + (u.hcl === 1 ? "hotărâre" : "hotărâri") + "</small></div>" + ani(u.ani) : "<p>" + (u.pierdut ? "La adresa primăriei apare acum altceva. Căutăm adresa nouă." : u.refuz ? "Site-ul nu ne-a lăsat să-l citim automat. Încercăm din nou săptămâna viitoare." : u.site ? (TARA ? "Nu am găsit hotărâri pe site." : "Nu am găsit hotărâri pe site-ul primăriei.") : TARA ? "Nu am găsit site-ul oficial." : "Nu am găsit site-ul oficial al primăriei.") + "</p>") + "</div></a>";
    }
    function lista(L) {
      L = L.slice().sort(ord === "scor" ? function (a, b) { return (b.scor == null ? -1 : b.scor) - (a.scor == null ? -1 : a.scor); } : ord === "hcl" ? function (a, b) { return (b.hcl || 0) - (a.hcl || 0); } : function (a, b) { return a.nume.localeCompare(b.nume, "ro"); });
      corp.innerHTML = (L.length > 6 ? '<div class="ord"><label for="ord">Ordonează după</label><select id="ord"><option value="nume">nume</option><option value="hcl">câte hotărâri am găsit</option><option value="scor">scorul de transparență</option></select></div>' : "") +
        (L.length ? '<div class="grid">' + L.slice(0, arat).map(card).join("") + "</div>" : '<p class="empty">Nicio localitate cu acest nume în ' + esc(JN) + ".</p>") + (L.length > arat ? '<button class="btn mai" type="button" id="mai" style="border:0;font:inherit;font-weight:700;cursor:pointer">Arată toate cele ' + L.length + "</button>" : "");
      var o = document.getElementById("ord"); if (o) { o.value = ord; o.addEventListener("change", function () { ord = o.value; arata(); }); }
      var m = document.getElementById("mai"); if (m) m.addEventListener("click", function () { arat = 1e4; arata(); });
    }
    function clasament() {
      var L = cu.slice().sort(function (a, b) { return b.scor - a.scor || a.nume.localeCompare(b.nume, "ro"); }), fara = U.length - L.length;
      corp.innerHTML = !L.length ? '<div class="gol2"><p style="margin:0">Site-urile din ' + esc(JN) + " nu au fost încă verificate.</p></div>" :
        '<p class="note" style="margin:0 0 12px">Cât publică fiecare ' + (TARA ? "consiliu" : "primărie") + ' din ce cere legea (Legea 544/2001, Legea 52/2003, Codul administrativ), verificat automat. „Nu am găsit” nu înseamnă sigur că documentul lipsește.' + (fara ? " " + pl(fara, "site nu a", "site-uri nu au") + " putut fi verificat" + (fara === 1 ? "" : "e") + " sau nu există." : "") + "</p>" +
        '<div class="cls">' + L.map(function (u, i) { return '<a href="' + VER + "#" + encodeURIComponent(u.slug) + '"><span class="l">' + (i + 1) + "</span><span><b>" + esc(u.nume) + '</b> <span class="note">' + esc(u.tip) + '</span></span><span class="bara"><i style="width:' + u.scor + "%;background:" + (CULN[u.nota] || "#888") + '"></i></span>' + scor(u) + "</a>"; }).join("") + "</div>";
    }
    function sugestii() {   // sub căutare: localitățile potrivite, cele care încep cu ce ai scris sunt primele
      var s = cheie(q.value).trim(), g = document.getElementById("sug"), rp = document.getElementById("repede"), L = !s ? [] : U.filter(function (u) { return cheie(u.nume).indexOf(s) >= 0; }).sort(function (x, y) { return cheie(x.nume).indexOf(s) - cheie(y.nume).indexOf(s) || (y.alegatori || 0) - (x.alegatori || 0); }).slice(0, 7);
      g.hidden = !s; if (rp) rp.hidden = !!s; if (rp) rp.style.display = s ? "none" : "";
      g.innerHTML = L.map(function (u) { return '<li><a href="' + legatura(u) + '">' + (TARA ? "" : stemaLoc(u.slug, "stc")) + esc(u.nume) + "<small>" + esc(u.tip) + (u.hcl ? ", " + pl(u.hcl, "hotărâre", "hotărâri") : "") + "</small></a></li>"; }).join("") || '<li class="note" style="padding:10px 12px">Nicio localitate cu acest nume în ' + esc(JN) + ".</li>";
    }
    q.addEventListener("keydown", function (e) { var a = document.querySelector("#sug a"); if (e.key === "Enter" && a) location.href = a.href; });
    function arata() {
      Array.prototype.forEach.call(document.querySelectorAll(".tabs button"), function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-t") === tab)); });
      if (tab === "clasament") return clasament();
      lista((cat.filter(function (t) { return t[0] === tab; })[0] || cat[0])[2]);
    }
    function din() { if (tab && /^#(decizii|calendar|localitati|stiri|proiecte|misiuni)$/.test(location.hash)) return; var h = cheie(decodeURIComponent(location.hash.slice(1))), A = { municipii: "municipiu", orase: "oraș", comune: "comună", sectoare: "sector", judetene: "consiliu județean", capitala: "primăria capitalei", clasament: "clasament" }; tab = A[h] || cat[0][0]; if (tab !== "clasament" && !cat.some(function (t) { return t[0] === tab; })) tab = cat[0][0]; arat = PAS; arata(); }
    document.querySelector(".tabs").addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return;
      var t = b.getAttribute("data-t"), h = { municipiu: "municipii", "oraș": "orase", "comună": "comune", sector: "sectoare", "consiliu județean": "judetene", "primăria capitalei": "capitala", clasament: "clasament" }[t];
      history.replaceState(null, "", "#" + h); din();
    });
    q.addEventListener("input", sugestii); window.addEventListener("hashchange", din); din();
  }

  // căutarea în hotărârile din toată țara (monitor.accessinfo.ro/hotarari/)
  function altiiHtml(judet) {
    var Te = window.Teme, A = "https://monitor.accessinfo.ro/hotarari/"; if (!Te) return "";
    return '<section class="altii"><h2>' + (judet ? "Caută în hotărâri" : "Cum au hotărât alții?") + "</h2><p>" + (judet ? "Toate primăriile din județ, într-un singur loc." : "Caută în hotărârile consiliilor locale din toată țara, ca să compari cu ce se decide la tine.") + '</p><form action="' + A + '" method="get" role="search"><label class="sr" for="alq">Ce cauți</label><input id="alq" name="q" type="search" maxlength="120" required placeholder="taxă de salubritate, parcări">' + (judet ? '<input type="hidden" name="judet" value="' + esc(judet) + '">' : "") + '<button>Caută</button></form><div class="al-t">' +
      ["taxe", "drumuri", "scoli", "salubritate", "terenuri", "investitii"].map(function (k) { return '<a style="' + Te.culoare(k) + '" href="' + A + "?tema=" + k + (judet ? "&amp;judet=" + encodeURIComponent(judet) : "") + '"><i>' + Te.desen(k, 18) + "</i>" + esc(Te.nume(k)) + "</a>"; }).join("") + "</div></section>";
  }
  // „Învață pe viu”: întrebarea săptămânii, cu exemplul de aici (civic.js); restul, testul și lecția sunt pe monitor.accessinfo.ro/invata/
  function civicHtml(R) {
    var C = window.Civic; if (!C) return ""; var D = C.date(R), A = "https://monitor.accessinfo.ro/invata/?judet=" + encodeURIComponent(JUD) + "&amp;loc=" + encodeURIComponent(LOC);
    return '<section class="cvsc" id="invata"><h2>Întrebarea săptămânii</h2><p>Cum se hotărăște, pas cu pas, la ' + esc(R.nume) + '.</p><div class="cvs">' + C.fisa(C.aSaptamanii(D), D, true) + '</div><p class="cv-n"><a href="' + A + '">Toate întrebările</a><a href="' + A + '#test">Fă testul despre consiliul tău</a><a href="' + A + '#scoala">Fișă pentru clasă</a></p></section>';
  }
  // anul localității și cele cinci misiuni (monitor.accessinfo.ro/localitatea-mea/)
  function anulHtml(R) {
    var d = new Date(), an = d.getMonth() < 2 ? d.getFullYear() - 1 : d.getFullYear(), F = pasaport()[JUD + "/" + LOC] || {};
    var n = Object.keys(F).length;
    return '<a class="anl" href="' + esc(adrMisiuni(LOC)) + '"><span><b>Cinci misiuni pentru ' + esc(R.nume) + "</b><span>" + (n ? "Ai făcut " + (n > 4 ? "toate cele cinci misiuni." : pl(n, "misiune", "misiuni") + " din cinci. Continuă.") : "Câteva minute fiecare, fără cont. Vezi și anul " + an + " în câteva cartonașe.") + '</span></span><i aria-hidden="true">→</i></a>';
  }
  // ---------- fișa unei localități ----------
  function localitate(R, J, JC, V) {
    if (CONS) VER = "https://monitor.accessinfo.ro/verifica/?judet=consilii-judetene";
    var u = (CONS ? ((JC && JC.uat) || []).filter(function (x) { return x.slug === JUD; }) : ((J && J.uat) || []).filter(function (x) { return x.slug === LOC; }))[0] || {}, SECT = CONS && CAP ? (J && J.uat) || [] : [], fata = CONS ? (CAP ? "Primar general" : "Președinte") : "Primar", clasIn = CONS ? "consiliile județene" : JN, slugR = CONS ? JUD : LOC, prim = R.tip === "comună" ? "comunei" : R.tip === "sector" ? "" : R.tip === "oraș" ? "orașului" : "municipiului";
    document.title = R.nume + (CONS ? "" : ", " + JN) + " - AccessInfo";
    var C = R.consiliu_2024 || [], tot = C.reduce(function (s, p) { return s + p[1]; }, 0), H = R.hcl || [], gazda = (R.site || "").replace(/^https?:\/\/(www\.)?/, "").replace(/\/.*$/, "");
    var EV = {}, DL = [];
    H.forEach(function (x) { if (x[2]) { EV[x[2]] = EV[x[2]] || { d: x[2], s: "", n: 0 }; EV[x[2]].n++; } });
    (R.pv || []).forEach(function (x) { if (x[0] && x[0] <= AZI) { EV[x[0]] = EV[x[0]] || { d: x[0], s: "", n: 0 }; EV[x[0]].pv = x[2]; } });
    (R.sedinte || []).forEach(function (x) { EV[x[0]] = EV[x[0]] || { d: x[0], s: "", n: 0 }; EV[x[0]].ora = x[1]; EV[x[0]].u = x[3]; });
    (R.grupe || []).forEach(function (x) { if (x[0] && x[0] <= AZI && !EV[x[0]]) EV[x[0]] = { d: x[0], s: "", n: 0, u: x[2] }; });   // hotărârile unei ședințe, toate într-un document
    EV = Object.keys(EV).map(function (k) { return EV[k]; });
    DL = H.slice().sort(function (x, y) { return (y[2] || y[1] + "") < (x[2] || x[1] + "") ? -1 : (y[2] || y[1] + "") > (x[2] || x[1] + "") ? 1 : y[0] - x[0]; }).slice(0, 80).map(function (x) { return [x[2], LOC || JUD, x[0], x[1], x[3], x[4]]; });
    var NJ = {}; ((J && J.uat) || []).forEach(function (x) { NJ[x.slug] = x.nume; });
    var lat = (R.zona || []).length ? stiriHtml((R.stiri || []).map(function (x) { return { t: x.t, d: x.d, s: x.s, u: x.u, l: [LOC] }; }).concat(R.zona), NJ, "Știri din zonă") : stiriHtml(R.stiri, null, "Știri locale"), PR = (R.proiecte || []).filter(function (x) { return x[0] && x[0] >= iso(new Date(Date.now() - 60 * 864e5)); }).map(function (x) { return [x[0], "", x[1], x[2]]; });
    app.innerHTML = '' + (CONS && CAP ? "" : '<p class="fir"><a href="' + esc(SUS) + '">← ' + (CAP ? "Primăria Capitalei și sectoarele" : TARA ? "Toate consiliile" : "Tot județul " + esc(NUME)) + "</a></p>") +
      panou(R.nume, (CONS ? (CAP ? "Consiliul General și primarul general" : "administrația " + esc(JN).replace("județul", "județului")) : esc(R.tip) + ", " + esc(JN)) + (R.site && !R.pierdut ? ' · <a href="' + url(R.site) + '" rel="noopener nofollow">' + esc(gazda) + "</a>" : ""), CONS ? stema("ste") : stemaLoc(LOC, "ste", R.nume), CONS ? null : desenLoc(R, J, V)) +
      (CONS ? "" : trimite()) + aziHtml(R, EV, V, !CONS) + (CONS ? "" : participaHtml() + anulHtml(R) + taxeHtml() + baniHtml()) +
      (EV.length || DL.length || lat || R.vecini ? '<div class="doua"' + (lat ? "" : ' style="grid-template-columns:minmax(0,1fr)"') + '><div class="st1">' + sedinteHtml(EV, null) + (DL.length ? deciziiHtml("Ultimele decizii") : "") + (R.vecini ? deciziiHtml("Ce s-a hotărât prin vecini", "De la primăria " + prim + ((R.grupe || []).length ? " avem doar documente cu mai multe hotărâri la un loc (le vezi mai jos). Iată și" : " încă nu avem hotărâri. Între timp, iată") + " ce au decis consiliile din apropiere.") : "") + proiecteHtml(PR, null) + altadata(H) + (CONS ? "" : civicHtml(R) + altiiHtml()) + (EV.length || DL.length || R.vecini ? "" : '<div class="gol2"><h2 style="font-size:1.2rem;margin-bottom:6px">Încă nu avem hotărâri de aici</h2><p style="margin:0">Le căutăm pe site-ul primăriei în fiecare săptămână. Mai jos vezi ce știm despre localitate.</p></div>') + "</div>" + lat + "</div>" : "") + '<div class="lat">' +
      (SECT.length ? '<section style="margin:0 0 28px"><h2 style="margin-bottom:12px">Sectoarele</h2><div class="grid">' + SECT.map(function (s) {
        return '<a class="uat" href="' + "https://sector" + esc(s.slug.slice(-1)) + ".accessinfo.ro/" + '"><div class="corp"><div class="cap">' + stemaLoc(s.slug, "stc") + '<span class="nm"><b>' + esc(s.nume) + "</b></span>" + scor(s) + "</div>" + (s.hcl ? '<div class="n">' + nr(s.hcl) + "<small>hotărâri</small></div>" + ani(s.ani) : "<p>" + (s.refuz ? "Site-ul nu ne-a lăsat să-l citim automat." : "Nu am găsit hotărâri pe site.") + "</p>") + "</div></a>";
      }).join("") + '</div></section><section class="harta" id="harta"></section><h2 style="margin-bottom:12px">Primăria generală</h2><p id="moncap" hidden></p>' : "") +
      '<div class="fisa"><section class="cd"><h2>Transparența site-ului</h2>' + (u.scor != null ? '<div class="n">' + u.scor + "<small>din 100, nota " + esc(u.nota) + (u.loc ? ", locul " + u.loc + (CONS ? " între " : " în ") + esc(clasIn) : "") + "</small></div>" +
        '<p style="margin-top:12px"><a href="' + VER + "#" + encodeURIComponent(slugR) + '">Ce publică, ce lipsește și cererea către ' + (CONS && !CAP ? "consiliu" : "primărie") + ' →</a></p>' : "<p>" + (R.site ? "Site-ul nu a putut fi verificat automat." : "Nu am găsit site-ul oficial. Dacă îl știi, scrie-ne.") + "</p>") + "</section>" +
      (R.primar_2024 || tot ? '<section class="cd"><h2>' + (CONS ? "Conducerea aleasă" : "Aleși la 9 iunie 2024") + "</h2>" + (R.primar_2024 ? "<p>" + fata + ": <b>" + esc(R.primar_2024) + "</b>" + (R.partid_primar ? " (" + esc(R.partid_primar) + ")" : "") + (R.ales_la ? ", ales la " + esc(R.ales_la) : "") + "</p>" : "") +
        ((R.voturi_2024 || []).length ? "<p style=\"margin-top:12px\">Voturile pentru " + (CAP ? "Consiliul General" : "consiliul județean") + ', 9 iunie 2024:</p><div class="pr">' + R.voturi_2024.map(function (v) { return "<span>" + esc(v[0]) + "</span><span>" + String(v[1]).replace(".", ",") + '%</span><span class="b"><i style="width:' + v[1] + "%;background:" + culp(v[0]) + '"></i></span>'; }).join("") + "</div>" : "") +
        (tot ? "<p>Consiliul local, " + pl(tot, "mandat", "mandate") + ':</p><div class="locuri" aria-hidden="true">' + C.map(function (p) { return new Array(p[1] + 1).join('<i style="background:' + culp(p[0]) + '"></i>'); }).join("") + '</div><ul class="leg2">' +
          C.map(function (p) { return '<li><i style="background:' + culp(p[0]) + '"></i>' + esc(p[0]) + " " + p[1] + "</li>"; }).join("") + "</ul>" : "") + '<p class="note" style="margin:10px 0 0">Între timp pot fi schimbări.</p></section>' : "") + (CONS && CAP ? "" : '<section class="cd rp" id="reper"></section>') + "</div>" +
      '<div id="localitati">' + capS("dec", 4, "Toate documentele") + '</div><div class="tabs" role="tablist">' + [["hcl", "Hotărâri", H.length], ["pv", "Procese-verbale", (R.pv || []).length], ["proiecte", "Proiecte de hotărâre", (R.proiecte || []).length], ["grupe", "Alte documente cu hotărâri", (R.grupe || []).length], ["stiri", "Știri", (R.stiri || []).length]].filter(function (t, i) { return !i || t[2]; })
        .map(function (t) { return '<button type="button" role="tab" data-t="' + t[0] + '">' + t[1] + " <small>" + nr(t[2]) + "</small></button>"; }).join("") + '</div><div id="corp"></div>' +
      '<p class="note" style="margin-top:22px">' + (R.actualizat ? "Citit de pe site la " + zi(R.actualizat) + ". " : "") + (V && V.loc && V.loc[LOC] ? 'Vremea: <a href="https://www.met.no/en" rel="noopener">MET Norway</a> (CC BY 4.0). ' : "") + "Numărul, data și titlul sunt scoase automat din paginile primăriei sau, unde lipsesc, din primele rânduri ale documentului, așa că pot avea greșeli de citire. Documentul original e cel de pe site." + (CONS ? "" : stemaSursa(LOC)) + "</p></div>";
    if (EV.length) calendar(EV, null); decizii(R.vecini || DL, R.vecini ? NJ : null); stiriPorneste(); aMea(R); if (!CONS) { participa(LOC, R.nume); bani(LOC, R.nume); taxe(LOC, R.nume); }
    var bi = document.getElementById("ics"); if (bi) bi.addEventListener("click", function () { ics(EV.filter(function (e) { return e.d >= AZI; }).sort(function (a, b) { return a.d < b.d ? -1 : 1; })[0], R.nume); });
    pH.then(function (H) { if (SECT.length) harta(document.getElementById("harta"), H, SECT); reper(document.getElementById("reper"), H, CONS ? "" : LOC); });
    if (SECT.length) fetch("uat/index.json").then(function (r) { return r.ok ? r.json() : {}; }).then(function (d) {   // monitorul complet al Capitalei, când e publicat
      if (!(d.uat || []).some(function (x) { return x.slug === "bucuresti"; })) return;
      var m = document.getElementById("moncap"); m.hidden = false; m.innerHTML = '<a class="btn" href="' + esc(SUS) + 'primaria-capitalei/">Deschide monitorul complet: ședințe, voturi, urbanism, buget →</a>';
    }).catch(function () {});
    var corp = document.getElementById("corp"), tab = location.hash === "#stiri" && (R.stiri || []).length ? "stiri" : "hcl", an = "", s = "", arat = 100;
    function arata() {
      Array.prototype.forEach.call(document.querySelectorAll(".tabs button"), function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-t") === tab)); });
      var L, A = [], vechi = "";
      if (tab === "hcl") {
        if (!H.length && CONS && R.stare === "necitit") { corp.innerHTML = '<div class="gol2"><h2 style="font-size:1.2rem;margin-bottom:6px">Hotărârile sunt în curs de strângere</h2><p style="margin:0">Le citim de pe site-ul oficial și apar aici în zilele următoare.</p></div>'; return; }
        var gA = Math.max.apply(null, [0].concat((R.grupe || []).map(function (x) { return x[3]; }))),   // documentele cu mai multe hotărâri la un loc: se arată, nu se numără
          gT = "Primăria pune mai multe hotărâri într-un singur document sau le pune fără număr în titlu, așa că nu le putem număra una câte una. Le găsești mai sus, la <b>Alte documente cu hotărâri</b> (" + nr((R.grupe || []).length) + ").";
        if (!H.length && gA) { corp.innerHTML = '<div class="gol2"><h2 style="font-size:1.2rem;margin-bottom:6px">Hotărârile sunt puse mai multe la un loc</h2><p style="margin:0">' + gT + "</p></div>"; return; }
        if (!H.length) { var necitit = R.site && R.stare && R.stare !== "ok"; corp.innerHTML = '<div class="gol2"><h2 style="font-size:1.2rem;margin-bottom:6px">' + (R.registru && necitit ? "Hotărârile sunt pe alt site" : necitit ? "Nu am putut citi site-ul" : "Nu am găsit hotărâri") + '</h2><p style="margin:0">' + (R.registru && necitit ? "Primăria trimite, de pe site-ul ei, la monitorul oficial local ținut pe alt site, pe care nu îl putem citi automat. Le poți citi acolo: <a href=\"" + esc(R.registru) + "\" target=\"_blank\" rel=\"noopener\">" + esc(R.registru.replace(/^https?:\/\/([^\/]+).*$/, "$1")) + "</a>." : necitit ? "Motivul: " + esc(R.stare) + ". Nu înseamnă că primăria nu publică hotărârile; încercăm din nou săptămâna viitoare." : R.site ? "Pe site nu am găsit hotărâri numerotate pe care să le putem citi automat. Pot fi publicate ca imagini, în arhive sau pe pagini pe care nu le putem deschide." : "Fără site-ul oficial nu avem de unde citi hotărârile.") + "</p></div>"; return; }
        A = Object.keys(R.hcl_pe_ani || {}).sort().reverse();
        vechi = !R.inrolat && !CONS && A[0] && A[0] < iso(new Date(Date.now() - 90 * 864e5)).slice(0, 4) ? '<p class="note" style="margin:0 0 14px">Cele mai noi hotărâri găsite pe site, cu numărul lor, sunt din ' + esc(A[0]) + ". " + (gA > +A[0] ? "Altele, mai noi, sunt în documente cu mai multe hotărâri la un loc sau fără număr în titlu: le găsești mai sus, la <b>Alte documente cu hotărâri</b> (" + nr(R.grupe.length) + ")." : /^https?:\/\/(www\.|app\.)?(emol\.ro|citymanager\.online|mol\.edigitalizare\.ro)\//.test(R.registru || "") ? "Primăria trimite, de pe site-ul ei, la monitorul oficial local ținut pe alt site, pe care nu îl putem citi automat. Acolo pot fi și cele mai noi: <a href=\"" + esc(R.registru) + "\" target=\"_blank\" rel=\"noopener\">" + esc(R.registru.replace(/^https?:\/\/([^\/]+).*$/, "$1")) + "</a>." : "Nu înseamnă că de atunci consiliul nu a mai hotărât nimic: pe cele noi le poți cere la primărie.") + "</p>" : "";
        L = H.filter(function (x) { return (!an || String(x[1]) === an) && (!s || cheie(faraNume(x[3]) + " " + x[0]).indexOf(s) >= 0); }).map(function (x) { return { k: x[0] + "/" + x[1], d: x[2], t: faraNume(x[3]), u: x[4] }; });
      } else if (tab === "stiri") L = R.stiri.filter(function (x) { return !s || cheie(x.t).indexOf(s) >= 0; }).map(function (x) { return { k: zi(x.d), d: "", t: x.t, u: x.u, p: x.s }; });
      else L = (R[tab] || []).filter(function (x) { return !s || cheie(faraNume(x[1])).indexOf(s) >= 0; }).map(function (x) { return { k: zi(x[0]) || (tab === "grupe" ? String(x[3]) : "fără dată"), d: "", t: faraNume(x[1]), u: x[2] }; });
      if (tab === "grupe") vechi = '<p class="note" style="margin:0 0 14px">Fiecare rând e un document în care primăria a pus mai multe hotărâri la un loc sau o hotărâre fără număr în titlu. Ce s-a votat afli deschizând documentul.</p>';
      if (!document.getElementById("lista")) corp.innerHTML = '<div class="ord"><div class="cauta" style="flex:1 1 260px"><input id="f" type="search" aria-label="Caută în titluri" placeholder="Caută în titluri"></div>' + (A.length > 1 ? '<label for="an">Anul</label><select id="an"><option value="">toți</option>' + A.map(function (a) { return "<option>" + a + "</option>"; }).join("") + "</select>" : "") + '</div><div id="lista"></div>';
      document.getElementById("lista").innerHTML = vechi + (L.length ? '<ul class="lst">' + L.slice(0, arat).map(function (x) { return '<li><a href="' + url(x.u) + '" rel="noopener nofollow" target="_blank"><b>' + esc(x.k) + "</b><span>" + esc(x.t) + (x.d ? "<small>" + zi(x.d) + "</small>" : "") + (x.p ? "<small>" + esc(x.p) + "</small>" : "") + "</span></a>" + (tab === "hcl" || tab === "proiecte" ? cuvinte(x.t) : "") + "</li>"; }).join("") + "</ul>" +
        (L.length > arat ? '<button class="btn mai" type="button" id="mai" style="border:0;font:inherit;font-weight:700;cursor:pointer">Mai multe (' + nr(L.length - arat) + ")</button>" : "") + (tab === "stiri" ? '<p class="note" style="margin-top:12px">Titluri din presa locală, adunate automat; articolul e pe site-ul publicației. Nu preluăm accidente, infracțiuni sau decese.</p>' : "") : '<p class="empty">Nimic cu aceste cuvinte.</p>');
      var f = document.getElementById("f"), a = document.getElementById("an"), m = document.getElementById("mai");
      f.oninput = function () { s = cheie(f.value).trim(); arat = 100; arata(); }; if (a) a.onchange = function () { an = a.value; arat = 100; arata(); }; if (m) m.onclick = function () { arat += 300; arata(); };
    }
    document.querySelector(".tabs").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; tab = b.getAttribute("data-t"); an = s = ""; arat = 100; corp.innerHTML = ""; arata(); });
    arata();
  }

  // știrile din presa locală (monitor_colector/presa.py)
  function cuStiri(R) { var k = CONS ? (CAP ? "bucuresti" : "") : LOC; return k ? get("stiri/" + k + ".json").then(function (d) { R.stiri = d.stiri || []; return R; }, function () { return R; }) : R; }
  // localitatea cu puține știri le arată și pe ale vecinilor, apoi pe ale județului
  function cuZona(R) {
    if (!LOC || CAP || (R.stiri || []).length >= 6) return R;
    return Promise.all([get("stiri/judet.json"), get("vecini.json").catch(function () { return {}; })]).then(function (d) {
      var am = {}, V = d[1][LOC] || []; (R.stiri || []).forEach(function (x) { am[x.u] = 1; });
      var L = (d[0].stiri || []).filter(function (x) { return !am[x.u]; }), aproape = L.filter(function (x) { return (x.l || []).some(function (k) { return V.indexOf(k) >= 0; }); });
      R.zona = aproape.concat(L.filter(function (x) { return aproape.indexOf(x) < 0; })).slice(0, 14); return R;
    }).catch(function () { return R; });
  }
  // localitatea fără hotărâri: ce s-a decis la vecini, apoi în județ
  function cuVecini(R) {
    if (!LOC || CAP || (R.hcl || []).length) return R;
    return Promise.all([get("noutati.json"), get("vecini.json").catch(function () { return {}; })]).then(function (d) {
      var V = d[1][LOC] || [], D = d[0].decizii || [], a = D.filter(function (x) { return V.indexOf(x[1]) >= 0 && x[0] >= deAcum(120); }), v = a.concat(D.filter(function (x) { return a.indexOf(x) < 0; })).slice(0, 60);
      if (v.length) R.vecini = v; return R;
    }).catch(function () { return R; });
  }
  var pV = LOC ? get("vreme.json").catch(function () { return null; }) : Promise.resolve(null);
  var pJ = Promise.all([get("judet.json"), pS]).then(function (d) { return d[0]; });
  var pC = CONS || !LOC ? get("consilii.json").catch(function () { return null; }) : Promise.resolve(null);
  (CONS ? Promise.all([get("consiliu.json").then(cuStiri), pJ.catch(function () { return null; }), pC]).then(function (d) { localitate(d[0], d[1], d[2]); })
      .catch(function (e) { if (CAP) return pJ.then(function (J) { CONS = false; judet(J, null); }); throw e; })   // până se strâng datele primăriei generale: sectoarele
    : LOC ? Promise.all([get("loc/" + LOC + ".json").then(cuStiri).then(cuZona).then(cuVecini), pJ.catch(function () { return null; }), pV]).then(function (d) { localitate(d[0], d[1], null, d[2]); }) : Promise.all([pJ, TARA ? null : pC, get("noutati.json").catch(function () { return null; }), get("stiri/judet.json").catch(function () { return null; })]).then(function (d) { judet(d[0], d[1], d[2], (d[3] || {}).stiri); }))
    .catch(function () { app.innerHTML = '<section class="erou"><h1>' + esc(document.title.replace(" - AccessInfo", "")) + '</h1><p class="lead">Strângem acum datele acestei pagini. Le vei vedea aici după prima colectare.</p><a class="btn" href="https://monitor.accessinfo.ro/#judete">Alte județe</a></section>'; });
})();
