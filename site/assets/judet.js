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

  // ---------- pagina județului ----------
  var TIPURI = [["municipiu", "Municipii"], ["oraș", "Orașe"], ["comună", "Comune"], ["sector", "Sectoare"], ["consiliu județean", "Consilii județene"], ["primăria capitalei", "Primăria Capitalei"]], PAS = 60;
  function judet(J, JC) {
    var U = J.uat || [], cu = U.filter(function (u) { return u.scor != null; }), med = cu.length ? Math.round(cu.reduce(function (s, u) { return s + u.scor; }, 0) / cu.length) : null;
    var total = U.reduce(function (s, u) { return s + (u.hcl || 0); }, 0), cat = TIPURI.map(function (t) { return [t[0], t[1], U.filter(function (u) { return u.tip === t[0]; })]; }).filter(function (t) { return t[2].length; });
    var titlu = TARA ? "Consiliile județene" : "Primăriile din " + JN;
    document.title = titlu + " - AccessInfo";
    app.innerHTML = '<section class="erou"><h1 class="cst">' + stema("ste") + "<span>" + esc(titlu) + '</span></h1><p class="lead">' + (TARA ? "Ce hotărăsc cele 41 de consilii județene și Consiliul General al Capitalei și cât de deschis lucrează." : "Ce hotărăsc consiliile locale și cât de deschis lucrează primăriile. Alege localitatea ta.") + "</p>" +
      '<div class="cauta"><label for="q">' + (TARA ? "Caută județul" : "Caută localitatea") + '</label><input id="q" type="search" autocomplete="off" placeholder="Scrie numele"></div></section>' + banda(randCons(JC)) +
      '<div class="kpi">' + [[nr(U.length), TARA ? "instituții" : "localități"], [nr(total), "hotărâri găsite"], [nr(cu.length), "site-uri verificate"], med == null ? null : [med, "scorul mediu, din 100"]].filter(Boolean)
        .map(function (k) { return "<div><b>" + k[0] + "</b><span>" + k[1] + "</span></div>"; }).join("") + "</div>" +
      (TARA ? "" : '<section class="harta" id="harta"></section>') +
      '<div class="tabs" role="tablist">' + cat.map(function (t) { return '<button type="button" role="tab" data-t="' + t[0] + '">' + t[1] + " <small>" + t[2].length + "</small></button>"; }).join("") +
      '<button type="button" role="tab" data-t="clasament">Clasament</button></div><div id="corp"></div>' +
      '<p class="note" style="margin-top:22px">Actualizat la ' + zi(J.actualizat) + ". Fiecare pătrățel e un an: plin, dacă am găsit hotărârile anului; deschis, doar câteva; gol, niciuna.</p>";
    pH.then(function (H) { harta(document.getElementById("harta"), H, U); });
    var corp = document.getElementById("corp"), q = document.getElementById("q"), tab = "", ord = "nume", arat = PAS;
    function legatura(u) { return TARA ? "https://" + esc(u.slug) + ".accessinfo.ro/" + (u.slug === "bucuresti" ? "" : "consiliul-judetean/") : BAZA + esc(u.slug) + "/"; }
    function card(u) {
      return '<a class="uat' + (u.hcl ? "" : " gol") + '" href="' + legatura(u) + '"><div class="corp"><div class="cap">' + (TARA ? '<img class="stc" loading="lazy" alt="" src="' + BAZA + "assets/embleme/" + esc(u.slug) + '.png">' : stemaLoc(u.slug, "stc")) + '<span class="nm"><b>' + esc(u.nume) + '</b><span class="t">' + esc(u.tip) + (u.inrolat ? " · monitor complet" : "") + "</span></span>" + scor(u) + "</div>" +
        (u.hcl ? '<div class="n">' + nr(u.hcl) + "<small>" + (u.hcl === 1 ? "hotărâre" : "hotărâri") + "</small></div>" + ani(u.ani) : "<p>" + (u.refuz ? "Site-ul nu ne-a lăsat să-l citim automat. Încercăm din nou săptămâna viitoare." : u.site ? (TARA ? "Nu am găsit hotărâri pe site." : "Nu am găsit hotărâri pe site-ul primăriei.") : TARA ? "Nu am găsit site-ul oficial." : "Nu am găsit site-ul oficial al primăriei.") + "</p>") + "</div></a>";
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
    function arata() {
      var s = cheie(q.value).trim();
      Array.prototype.forEach.call(document.querySelectorAll(".tabs button"), function (b) { b.setAttribute("aria-selected", String(!s && b.getAttribute("data-t") === tab)); });
      if (s) return lista(U.filter(function (u) { return cheie(u.nume).indexOf(s) >= 0; }));
      if (tab === "clasament") return clasament();
      lista((cat.filter(function (t) { return t[0] === tab; })[0] || cat[0])[2]);
    }
    function din() { var h = cheie(decodeURIComponent(location.hash.slice(1))), A = { municipii: "municipiu", orase: "oraș", comune: "comună", sectoare: "sector", judetene: "consiliu județean", capitala: "primăria capitalei", clasament: "clasament" }; tab = A[h] || cat[0][0]; if (tab !== "clasament" && !cat.some(function (t) { return t[0] === tab; })) tab = cat[0][0]; arat = PAS; arata(); }
    document.querySelector(".tabs").addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return; q.value = "";
      var t = b.getAttribute("data-t"), h = { municipiu: "municipii", "oraș": "orase", "comună": "comune", sector: "sectoare", "consiliu județean": "judetene", "primăria capitalei": "capitala", clasament: "clasament" }[t];
      if (location.hash === "#" + h) din(); else location.hash = h;
    });
    q.addEventListener("input", arata); window.addEventListener("hashchange", din); din();
  }

  // ---------- fișa unei localități ----------
  function localitate(R, J, JC) {
    if (CONS) VER = "https://monitor.accessinfo.ro/verifica/?judet=consilii-judetene";
    var u = (CONS ? ((JC && JC.uat) || []).filter(function (x) { return x.slug === JUD; }) : ((J && J.uat) || []).filter(function (x) { return x.slug === LOC; }))[0] || {}, SECT = CONS && CAP ? (J && J.uat) || [] : [], fata = CONS ? (CAP ? "Primar general" : "Președinte") : "Primar", clasIn = CONS ? "consiliile județene" : JN, slugR = CONS ? JUD : LOC, prim = R.tip === "comună" ? "comunei" : R.tip === "sector" ? "" : R.tip === "oraș" ? "orașului" : "municipiului";
    document.title = R.nume + (CONS ? "" : ", " + JN) + " - AccessInfo";
    var C = R.consiliu_2024 || [], tot = C.reduce(function (s, p) { return s + p[1]; }, 0), H = R.hcl || [], gazda = (R.site || "").replace(/^https?:\/\/(www\.)?/, "").replace(/\/.*$/, "");
    app.innerHTML = '' + (CONS && CAP ? "" : '<p class="fir"><a href="' + esc(SUS) + '">' + (CAP ? "Primăria Capitalei și sectoarele" : "Primăriile din " + esc(JN)) + "</a></p>") + '<section class="erou" style="padding-top:' + (CONS && CAP ? 36 : 12) + 'px">' + (CONS ? '<span class="etcj">' + (CAP ? "Capitala" : "Consiliu județean") + "</span>" : "") + '<h1 class="cst">' + (CONS ? stema("ste") : stemaLoc(LOC, "ste", R.nume)) + "<span>" + esc(R.nume) + '</span></h1><p class="lead" style="margin-bottom:0">' + (CONS ? (CAP ? "Consiliul General și primarul general" : "administrația " + esc(JN).replace("județul", "județului")) : esc(R.tip) + ", " + esc(JN)) +
      (R.site ? ' · <a href="' + url(R.site) + '" rel="noopener nofollow">' + esc(gazda) + "</a>" : "") + "</p></section>" +
      (SECT.length ? '<section style="margin:0 0 28px"><h2 style="margin-bottom:12px">Sectoarele</h2><div class="grid">' + SECT.map(function (s) {
        return '<a class="uat" href="' + "https://sector" + esc(s.slug.slice(-1)) + ".accessinfo.ro/" + '"><div class="corp"><div class="cap">' + stemaLoc(s.slug, "stc") + '<span class="nm"><b>' + esc(s.nume) + "</b></span>" + scor(s) + "</div>" + (s.hcl ? '<div class="n">' + nr(s.hcl) + "<small>hotărâri</small></div>" + ani(s.ani) : "<p>" + (s.refuz ? "Site-ul nu ne-a lăsat să-l citim automat." : "Nu am găsit hotărâri pe site.") + "</p>") + "</div></a>";
      }).join("") + '</div></section><section class="harta" id="harta"></section><h2 style="margin-bottom:12px">Primăria generală</h2><p id="moncap" hidden></p>' : "") +
      '<div class="fisa"><section class="cd"><h2>Transparența site-ului</h2>' + (u.scor != null ? '<div class="n">' + u.scor + "<small>din 100, nota " + esc(u.nota) + (u.loc ? ", locul " + u.loc + (CONS ? " între " : " în ") + esc(clasIn) : "") + "</small></div>" +
        '<p style="margin-top:12px"><a href="' + VER + "#" + encodeURIComponent(slugR) + '">Ce publică, ce lipsește și cererea către ' + (CONS && !CAP ? "consiliu" : "primărie") + ' →</a></p>' : "<p>" + (R.site ? "Site-ul nu a putut fi verificat automat." : "Nu am găsit site-ul oficial. Dacă îl știi, scrie-ne.") + "</p>") + "</section>" +
      (R.primar_2024 || tot ? '<section class="cd"><h2>' + (CONS ? "Conducerea aleasă" : "Aleși la 9 iunie 2024") + "</h2>" + (R.primar_2024 ? "<p>" + fata + ": <b>" + esc(R.primar_2024) + "</b>" + (R.partid_primar ? " (" + esc(R.partid_primar) + ")" : "") + (R.ales_la ? ", ales la " + esc(R.ales_la) : "") + "</p>" : "") +
        ((R.voturi_2024 || []).length ? "<p style=\"margin-top:12px\">Voturile pentru " + (CAP ? "Consiliul General" : "consiliul județean") + ', 9 iunie 2024:</p><div class="pr">' + R.voturi_2024.map(function (v) { return "<span>" + esc(v[0]) + "</span><span>" + String(v[1]).replace(".", ",") + '%</span><span class="b"><i style="width:' + v[1] + "%;background:" + culp(v[0]) + '"></i></span>'; }).join("") + "</div>" : "") +
        (tot ? "<p>Consiliul local, " + pl(tot, "mandat", "mandate") + ':</p><div class="locuri" aria-hidden="true">' + C.map(function (p) { return new Array(p[1] + 1).join('<i style="background:' + culp(p[0]) + '"></i>'); }).join("") + '</div><ul class="leg2">' +
          C.map(function (p) { return '<li><i style="background:' + culp(p[0]) + '"></i>' + esc(p[0]) + " " + p[1] + "</li>"; }).join("") + "</ul>" : "") + '<p class="note" style="margin:10px 0 0">Între timp pot fi schimbări.</p></section>' : "") + (CONS && CAP ? "" : '<section class="cd rp" id="reper"></section>') + "</div>" +
      '<div class="tabs" role="tablist">' + [["hcl", "Hotărâri", H.length], ["pv", "Procese-verbale", (R.pv || []).length], ["proiecte", "Proiecte de hotărâre", (R.proiecte || []).length], ["stiri", "Știri", (R.stiri || []).length]].filter(function (t, i) { return !i || t[2]; })
        .map(function (t) { return '<button type="button" role="tab" data-t="' + t[0] + '">' + t[1] + " <small>" + nr(t[2]) + "</small></button>"; }).join("") + '</div><div id="corp"></div>' +
      '<p class="note" style="margin-top:22px">' + (R.actualizat ? "Citit de pe site la " + zi(R.actualizat) + ". " : "") + "Numărul, data și titlul sunt scoase automat din paginile primăriei; documentul original e cel de pe site." + (CONS ? "" : stemaSursa(LOC)) + "</p>";
    pH.then(function (H) { if (SECT.length) harta(document.getElementById("harta"), H, SECT); reper(document.getElementById("reper"), H, CONS ? "" : LOC); });
    if (SECT.length) fetch("uat/index.json").then(function (r) { return r.ok ? r.json() : {}; }).then(function (d) {   // monitorul complet al Capitalei, când e publicat
      if (!(d.uat || []).some(function (x) { return x.slug === "bucuresti"; })) return;
      var m = document.getElementById("moncap"); m.hidden = false; m.innerHTML = '<a class="btn" href="' + esc(SUS) + 'primaria-capitalei/">Deschide monitorul complet: ședințe, voturi, urbanism, buget →</a>';
    }).catch(function () {});
    var corp = document.getElementById("corp"), tab = location.hash === "#stiri" && (R.stiri || []).length ? "stiri" : "hcl", an = "", s = "", arat = 100;
    function arata() {
      Array.prototype.forEach.call(document.querySelectorAll(".tabs button"), function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-t") === tab)); });
      var L, A = [];
      if (tab === "hcl") {
        if (!H.length && CONS && R.stare === "necitit") { corp.innerHTML = '<div class="gol2"><h2 style="font-size:1.2rem;margin-bottom:6px">Hotărârile sunt în curs de strângere</h2><p style="margin:0">Le citim de pe site-ul oficial și apar aici în zilele următoare.</p></div>'; return; }
        if (!H.length) { var necitit = R.site && R.stare && R.stare !== "ok"; corp.innerHTML = '<div class="gol2"><h2 style="font-size:1.2rem;margin-bottom:6px">' + (necitit ? "Nu am putut citi site-ul" : "Nu am găsit hotărâri") + '</h2><p style="margin:0">' + (necitit ? "Motivul: " + esc(R.stare) + ". Nu înseamnă că primăria nu publică hotărârile; încercăm din nou săptămâna viitoare." : R.site ? "Pe site nu am găsit hotărâri numerotate pe care să le putem citi automat. Pot fi publicate ca imagini, în arhive sau pe pagini pe care nu le putem deschide." : "Fără site-ul oficial nu avem de unde citi hotărârile.") + "</p></div>"; return; }
        A = Object.keys(R.hcl_pe_ani || {}).sort().reverse();
        L = H.filter(function (x) { return (!an || String(x[1]) === an) && (!s || cheie(x[3] + " " + x[0]).indexOf(s) >= 0); }).map(function (x) { return { k: x[0] + "/" + x[1], d: x[2], t: x[3], u: x[4] }; });
      } else if (tab === "stiri") L = R.stiri.filter(function (x) { return !s || cheie(x.t).indexOf(s) >= 0; }).map(function (x) { return { k: zi(x.d), d: "", t: x.t, u: x.u, p: x.s }; });
      else L = (R[tab] || []).filter(function (x) { return !s || cheie(x[1]).indexOf(s) >= 0; }).map(function (x) { return { k: zi(x[0]) || "fără dată", d: "", t: x[1], u: x[2] }; });
      if (!document.getElementById("lista")) corp.innerHTML = '<div class="ord"><div class="cauta" style="flex:1 1 260px"><input id="f" type="search" aria-label="Caută în titluri" placeholder="Caută în titluri"></div>' + (A.length > 1 ? '<label for="an">Anul</label><select id="an"><option value="">toți</option>' + A.map(function (a) { return "<option>" + a + "</option>"; }).join("") + "</select>" : "") + '</div><div id="lista"></div>';
      document.getElementById("lista").innerHTML = L.length ? '<ul class="lst">' + L.slice(0, arat).map(function (x) { return '<li><a href="' + url(x.u) + '" rel="noopener nofollow" target="_blank"><b>' + esc(x.k) + "</b><span>" + esc(x.t) + (x.d ? "<small>" + zi(x.d) + "</small>" : "") + (x.p ? "<small>" + esc(x.p) + "</small>" : "") + "</span></a></li>"; }).join("") + "</ul>" +
        (L.length > arat ? '<button class="btn mai" type="button" id="mai" style="border:0;font:inherit;font-weight:700;cursor:pointer">Mai multe (' + nr(L.length - arat) + ")</button>" : "") + (tab === "stiri" ? '<p class="note" style="margin-top:12px">Titluri din presa locală, adunate automat; articolul e pe site-ul publicației. Nu preluăm accidente, infracțiuni sau decese.</p>' : "") : '<p class="empty">Nimic cu aceste cuvinte.</p>';
      var f = document.getElementById("f"), a = document.getElementById("an"), m = document.getElementById("mai");
      f.oninput = function () { s = cheie(f.value).trim(); arat = 100; arata(); }; if (a) a.onchange = function () { an = a.value; arat = 100; arata(); }; if (m) m.onclick = function () { arat += 300; arata(); };
    }
    document.querySelector(".tabs").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; tab = b.getAttribute("data-t"); an = s = ""; arat = 100; corp.innerHTML = ""; arata(); });
    arata();
  }

  // știrile din presa locală (monitor_colector/presa.py)
  function cuStiri(R) { var k = CONS ? (CAP ? "bucuresti" : "") : LOC; return k ? get("stiri/" + k + ".json").then(function (d) { R.stiri = d.stiri || []; return R; }, function () { return R; }) : R; }
  var pJ = Promise.all([get("judet.json"), pS]).then(function (d) { return d[0]; });
  var pC = CONS || !LOC ? get("consilii.json").catch(function () { return null; }) : Promise.resolve(null);
  (CONS ? Promise.all([get("consiliu.json").then(cuStiri), pJ.catch(function () { return null; }), pC]).then(function (d) { localitate(d[0], d[1], d[2]); })
      .catch(function (e) { if (CAP) return pJ.then(function (J) { CONS = false; judet(J, null); }); throw e; })   // până se strâng datele primăriei generale: sectoarele
    : LOC ? Promise.all([get("loc/" + LOC + ".json").then(cuStiri), pJ.catch(function () { return null; })]).then(function (d) { localitate(d[0], d[1]); }) : Promise.all([pJ, TARA ? null : pC]).then(function (d) { judet(d[0], d[1]); }))
    .catch(function () { app.innerHTML = '<section class="erou"><h1>' + esc(document.title.replace(" - AccessInfo", "")) + '</h1><p class="lead">Strângem acum datele acestei pagini. Le vei vedea aici după prima colectare.</p><a class="btn" href="https://monitor.accessinfo.ro/#judete">Alte județe</a></section>'; });
})();
