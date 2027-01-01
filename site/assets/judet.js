/* Paginile județelor și ale localităților: „Ziarul” (ce s-a hotărât, pe scurt, pentru oricine), „Monitorul” (toate datele, cu căutare) și pagina unei hotărâri.
   Datele: date/judet.json și date/loc/<localitate>.json, scrise de monitor_colector/national.py. Designul: 1.01.2027 (assets/stil.css, judete/judet.html). */
(function () {
  "use strict";
  var B = document.body, BAZA = B.getAttribute("data-baza"), JUD = B.getAttribute("data-judet"), NUME = B.getAttribute("data-nume"), LOC = B.getAttribute("data-loc"), app = document.getElementById("app");
  var LEG = B.getAttribute("data-leg") || BAZA, COMPLET = B.getAttribute("data-monitor") || "";   // COMPLET: orașul are monitor complet, la altă adresă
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
  function legaturaLoc(s) { return CAP ? "https://sector" + s.slice(-1) + ".accessinfo.ro/" : LEG + esc(s) + "/"; }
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
      (h ? pl(h, "hotărâre găsită", "hotărâri găsite") : c.refuz ? "site-ul nu ne-a lăsat să-l citim automat" : "hotărârile urmează") + (c.primar ? "; " + (CAP ? "primar general" : "președinte") + ": " + esc(c.primar) + (c.partid ? " (" + esc(c.partid) + ")" : "") : "") + "</span></span>" +
      (c.scor != null ? '<span class="sc">' + c.scor + ", nota " + esc(c.nota) + "<small>transparență, din 100</small></span>" : "<span></span>") + "</a>";
  }
  function randCons(J) {   // rândul consiliului acestui județ, din lista tuturor consiliilor
    var u = ((J && J.uat) || []).filter(function (x) { return x.slug === JUD; })[0];
    return u && { nume: u.nume, hcl: u.hcl, refuz: u.refuz, primar: u.primar_2024, partid: u.partid_primar, scor: u.scor, nota: u.nota, loc: u.loc };
  }
  function scor(u) { return u.scor == null ? "" : '<span class="tsc ' + esc(u.nota) + '" title="Scorul de transparență al site-ului, din 100">' + u.scor + " " + esc(u.nota) + "</span>"; }

  // ---------- piese comune ale paginilor (23.12.2026): ilustrația, știrile din lateral, calendarul, ultimele decizii ----------
  var LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie"], ZILE = ["duminică", "luni", "marți", "miercuri", "joi", "vineri", "sâmbătă"];
  function doi(n) { return (n < 10 ? "0" : "") + n; }
  function iso(d) { return d.getFullYear() + "-" + doi(d.getMonth() + 1) + "-" + doi(d.getDate()); }
  var AZI = iso(new Date());
  function dt(s) { var p = s.split("-"); return new Date(+p[0], p[1] - 1, +p[2]); }
  function ziText(s, cuZi) { var d = dt(s), an = d.getFullYear() !== new Date().getFullYear() ? " " + d.getFullYear() : ""; return (cuZi ? ZILE[d.getDay()] + ", " : "") + d.getDate() + " " + LUNI[d.getMonth()] + an; }
  function cand(s) { var n = Math.round((dt(AZI) - dt(s)) / 864e5); return n === 0 ? "azi" : n === 1 ? "ieri" : n === -1 ? "mâine" : n > 1 && n < 7 ? "acum " + n + " zile" : ziText(s); }
  // ---------- „Azi, pe scurt”: ce te aduce înapoi mâine (vremea, următoarea ședință, ce a apărut de la ultima vizită) ----------
  function tine(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function vremea(c) {
    return c == null ? ["", "nor"] : c === 0 ? ["senin", "soare"] : c <= 2 ? ["parțial senin", "variabil"] : c === 3 ? ["înnorat", "nor"] : c <= 48 ? ["ceață", "ceata"] : c <= 57 ? ["burniță", "ploaie"] : c === 66 || c === 67 ? ["ploaie înghețată", "ploaie"] : c <= 65 ? ["ploaie", "ploaie"] : c <= 77 ? ["ninsoare", "zapada"] : c <= 82 ? ["averse", "ploaie"] : c <= 86 ? ["averse de ninsoare", "zapada"] : ["furtună", "furtuna"];
  }
  function grade(n) { return String(n).replace("-", "\u2212") + "°"; }
  function vremeText(V, slug) {
    var i = V && (V.zile || []).indexOf(AZI), L = V && V.loc && V.loc[slug]; if (!L || i < 0 || !L[i] || L[i][1] == null) return "";
    var a = L[i], x = vremea(a[0]); return (a[2] === a[1] ? grade(a[1]) : grade(a[2]) + " / " + grade(a[1])) + (x[0] ? "<br>" + x[0] : "");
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
  function ics(e, nume, site) {
    var z = e.d.replace(/-/g, ""), o = (e.ora || "").replace(":", ""), dupa = iso(new Date(+dt(e.d) + 26 * 36e5)).replace(/-/g, ""), t = "Ședința consiliului local " + nume, h2 = o && doi(Math.min(23, +o.slice(0, 2) + 2)) + o.slice(2);
    var T = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AccessInfo//Calendar//RO", "BEGIN:VEVENT", "UID:" + z + "-" + JUD + "-" + LOC + "@accessinfo.ro", "DTSTAMP:" + new Date().toISOString().replace(/[-:]|\.\d+/g, ""), o ? "DTSTART:" + z + "T" + o + "00" : "DTSTART;VALUE=DATE:" + z, o ? "DTEND:" + z + "T" + h2 + "00" : "DTEND;VALUE=DATE:" + dupa, "SUMMARY:" + t.replace(/[,;\\]/g, "\\$&"), "URL:" + location.href.split("#")[0], "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([T], { type: "text/calendar;charset=utf-8" })); a.download = "sedinta " + e.d + ".ics"; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
  }
  // știrile: se derulează singure, încet; se opresc cât ești cu mausul sau cu tastatura pe ele și din buton
  function stiriHtml(L, nume, titlu) {
    if (!L || !L.length) return "";
    return '<aside class="stiri" id="stiri" aria-label="Știri"><div class="sh"><h2 class="mare">' + titlu + '</h2><button class="pauza" type="button" hidden>Oprește</button></div>' + '<div class="rol" tabindex="0" role="region" aria-label="Lista știrilor">' + L.map(function (x) {
      return '<a class="sti" href="' + url(x.u) + '" rel="noopener nofollow" target="_blank"><b>' + esc(x.t) + "</b><span>" + (nume && (x.l || []).length ? "<em>" + (x.l.length > 2 ? esc(nume[x.l[0]] || "") + " și alte " + (x.l.length - 1) : x.l.map(function (k) { return esc(nume[k] || ""); }).filter(Boolean).join(", ")) + "</em>, " : "") + esc(x.s || "") + ", " + cand(String(x.d).slice(0, 10)) + "</span></a>";
    }).join("") + '</div><p class="note">Titluri din presa locală. Articolul se deschide pe site-ul publicației.</p></aside>';
  }
  function stiriPorneste() {
    var a = document.getElementById("stiri"); if (!a) return;
    var r = a.querySelector(".rol"), b = a.querySelector(".pauza"), lat = window.matchMedia("(min-width: 1px)"), merge = !window.matchMedia("(prefers-reduced-motion: reduce)").matches, sta = false, poz = 0, t0 = 0, copie = null;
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
  var TEME = [["Bani și buget", /buget|rectific|excedent|credit|imprumut|cont\w* de executie|finantar/], ["Taxe", /impozit|\btax|tarif|scutir/], ["Străzi și lucrări", /strad|strazi|drum|trotuar|\bpod|parcar|iluminat|canaliz|\bapa\b|asfalt|modernizar|reabilit|investit|tehnico/], ["Școli", /scoal|scolar|gradinit|cres[ae]|liceu|invatamant|burs/], ["Terenuri și clădiri", /teren|imobil|concesi|inchiri|vanzar|licitat|domeni|patrimoni|dezmembr|apartament|locuint/], ["Urbanism", /urbanism|\bpuz\b|\bpud\b|\bpug\b/], ["Social și sănătate", /social|sanatat|spital|ajutor|asistent|indemniz/]];
  var curat = window.Titlu.curat;   // assets/titlu.js
  var faraNume = window.Titlu.faraNume;   // paginile județelor lansate se găsesc pe Google: numele rămân în documentul primăriei
  function cuvinte(t) { return window.Termeni ? window.Termeni.rand(t) : ""; }   // „Ce înseamnă”: cuvintele grele din titlu, explicate sub el (termeni.js)

  // ---------- piese ale designului nou ----------
  function MareInt(s) { return String(s).replace(/^./, function (c) { return c.toLocaleUpperCase("ro"); }); }
  function indicator(nume, sub) {   // numele pe indicator; cel lung, pe două rânduri cât mai egale
    var W = nume.split(" "), R = [nume], i, a, b;
    if (nume.length > 15 && W.length > 1) for (i = 1; i < W.length; i++) { a = W.slice(0, i).join(" "); b = W.slice(i).join(" "); if (R.length < 2 || Math.max(a.length, b.length) < Math.max(R[0].length, R[1].length)) R = [a, b]; }
    return '<div class="semn" style="--n:' + Math.max.apply(null, R.map(function (x) { return x.length; }).concat(7)) + (R.length > 1 ? ";--max:88px" : "") + '"><div class="semn-p"><div class="semn-i"><h1>' + R.map(function (x) { return "<span>" + esc(x) + "</span>"; }).join(" ") + "</h1>" + (sub || "") + '</div></div><div class="stalpi" aria-hidden="true"><i></i><i></i></div></div>';
  }
  function fundal(des) { return (des && des.svg || '<img class="pz" src="' + BAZA + "assets/img/" + (des && des.img || "judete/" + esc(JUD)) + '.svg" alt="" onerror="this.style.visibility=\'hidden\'">') + (des && des.efect || ""); }
  function cer(des) { return des && des.cer ? ' style="background:' + des.cer + '"' : ""; }
  function scenaZiar(nume, st, des, vreme) {
    var z = dt(AZI), d = MareInt(ZILE[z.getDay()]) + "<br>" + z.getDate() + " " + LUNI[z.getMonth()] + " " + z.getFullYear(), sus = LOC && !CAP ? '<br><a href="' + esc(SUS) + '">Tot județul ' + esc(NUME) + "</a>" : LOC ? '<br><a href="' + esc(SUS) + '">Capitala și sectoarele</a>' : CONS && !CAP ? '<br><a href="' + esc(SUS) + '">Județul ' + esc(NUME) + "</a>" : "";
    return '<section class="scena"' + cer(des) + ">" + fundal(des) + '<div class="sc-z"><p>' + (st || "") + d + sus + "</p>" + indicator(nume, '<p class="ziua" style="display:none">' + d.replace("<br>", ", ") + (vreme ? "; " + vreme.replace("<br>", ", ") : "") + "</p>") + "<p>" + (vreme || "") + "</p></div></section>";
  }
  function scenaMica(nume, sub, des) { return '<section class="scena mic"' + cer(des) + ">" + fundal(des) + '<div class="sc-m">' + indicator(nume, "<p>" + sub + "</p>").replace("<h1>", '<h1 class="h1m">') + "</div></section>"; }
  function sageata(r) { return '<svg viewBox="0 0 34 34" aria-hidden="true" style="transform:rotate(' + r + 'deg)"><path d="M4 17h22M17 7l10 10-10 10"/></svg>'; }
  function directie(h, t, s, r, x) { return '<a href="' + h + '"' + (x || "") + ">" + sageata(r) + "<span><b>" + t + "</b>" + (s ? "<small>" + s + "</small>" : "") + "</span></a>"; }
  function inFila(u) { return ' rel="noopener" target="_blank"'; }
  function leu(v) {
    var x = v >= 999.5e6 ? [1e9, "miliard", "miliarde"] : v >= 999500 ? [1e6, "milion", "milioane"] : null, m;
    if (!x) { m = Math.round(v / 1000); return m ? (m === 1 ? "o mie" : pl(m, "", "mii")) + " de lei" : "sub o mie de lei"; }
    m = v / x[0]; m = m >= 100 ? nr(Math.round(m)) : String(Math.round(m * 10) / 10).replace(".", ","); return m === "1" ? "1 " + x[1] + " de lei" : m + (/^[\d.]+$/.test(m) && (+m.replace(/\./g, "") % 100 > 19 || +m.replace(/\./g, "") % 100 === 0) ? " de " : " ") + x[2] + " de lei";
  }
  var PROG = { saligny: "Anghel Saligny", pnrr: "PNRR", ue: "Fonduri europene", afm: "Fondul pentru mediu", pndl: "PNDL" };
  function stadiu(p) {   // aceleași cuvinte ca în pagina „Banii atrași” (bani.js)
    var g = p[6], pr = g ? (Math.round(100 * g) || "sub 1") + "%" : "";
    if (p[0] === "afm") return "aprobat" + (p[8] ? " în " + p[8] : ""); if (p[7] === "f") return "terminat"; if (p[7] === "a") return "fără contract încă";
    if (p[0] === "pnrr") return g ? "lucrări " + pr : "neînceput în evidențe"; if (p[0] === "ue") return "în lucru"; return g ? "plătit " + pr : "nicio plată încă";
  }
  function lucrare(t) { return esc(MareInt(String(t).replace(/,?\s*(jude[țţt]ul|jud\.)\s*[A-ZĂÂÎȘȚ][\p{L}-]+(\s[A-ZĂÂÎȘȚ][\p{L}-]+)?/gu, "").trim())); }

  /* ---------- hotărârile, pregătite o dată: titlul curățat, titlul scurt, cheia din adresă ---------- */
  function pregateste(H, loc) {
    var K = {};
    return H.map(function (x) {
      var k = x[0] + "-" + x[1], c = curat(x[3], x[0]), t = c ? faraNume(c) : ""; K[k] = (K[k] || 0) + 1; if (K[k] > 1) k += "-" + K[k];
      return { k: k, nr: x[0], an: x[1], d: x[2] || "", t: t, brut: faraNume(String(x[3] || "").replace(/^\s*pdf:\s*/i, "")), u: x[4], loc: loc };
    });
  }
  function scurt(h) { return h.t ? window.Ziar.titlu(h.t, h.loc) : ""; }
  function tema(h) { var k = window.Teme.din(h.t || h.brut)[0]; return k ? window.Teme.nume(k) : "Altele"; }
  function intelesuri(t, n) { var T = window.Termeni; if (!T) return []; var K = T.gaseste(t, n); return T.L.filter(function (x) { return K.indexOf(x.k) >= 0; }).sort(function (a, b) { return K.indexOf(a.k) - K.indexOf(b.k); }); }
  function clasa(t) { return t.length <= 48 ? "l1" : t.length <= 84 ? "l2" : "l3"; }
  function cine() { return CONS ? (CAP ? "Consiliul General" : "Consiliul județean") : "Consiliul local"; }

  function fata(h, H, cheie_, deLa) {   // articolul din față; deLa: numele localității, în ziarul județului
    var t = scurt(h), E = intelesuri(h.t, 2), frati = H.filter(function (x) { return h.d && x !== h && x.d === h.d && x.loc === h.loc; }).length, a = adr(h);
    return '<h2 class="' + clasa((deLa ? deLa + ": " : "") + t) + '"><a href="' + a + '">' + (deLa ? esc(deLa) + ": " : "") + esc(t) + '</a></h2><div class="fata-c"><div class="art"><p>' + (deLa ? "Consiliul local din " + esc(deLa) : cine()) + " a votat hotărârea " + (h.d ? cand(h.d).replace(/^(\d)/, "pe $1") : "în " + h.an) + ". Are numărul " + h.nr + (frati && !deLa ? ", iar în aceeași zi " + (frati === 1 ? "a mai trecut una" : "au mai trecut alte " + pl(frati, "", "hotărâri").replace(/ hotărâri$/, "").replace(/ de$/, "")) : "") + ".</p>" +
      (h.t.length > t.length + 12 ? "<p>Titlul întreg: „" + esc(h.t.replace(/["„”]/g, "’").replace(/[.;,\s]+$/, "")) + "”.</p>" : "") +
      E.map(function (x) { return "<p><b>" + esc(MareInt(x.s || x.n)) + ".</b> " + esc(x.r) + "</p>"; }).join("") + '<p><a href="' + a + '">Ce să cauți în hotărâre</a></p></div>' + cheie_ + "</div>";
  }
  function adr(h) { return h.a || (COMPLET ? url(h.u) : "#h/" + h.k); }
  function mic(h, deLa) {
    var t = scurt(h), x = intelesuri(h.t, 1)[0];
    return '<article><h3><a href="' + adr(h) + '">' + (deLa ? esc(deLa) + ": " : "") + esc(t) + "</a></h3><p>" + (x ? "<b>" + esc(MareInt(x.s || x.n)) + ".</b> " + esc(x.r) : "Hotărârea a fost votată " + (h.d ? cand(h.d).replace(/^(\d)/, "pe $1") : "în " + h.an) + ". Detaliile sunt în document.") + '</p><p><a class="lk" href="' + adr(h) + '">Hotărârea ' + h.nr + (h.d ? ", " + cand(h.d) : "") + "</a></p></article>";
  }
  function cheieSedinta(EV, H) {   // caseta galbenă: următoarea ședință sau ultima
    var V = EV.filter(function (e) { return e.d >= AZI; }).sort(function (a, b) { return a.d < b.d ? -1 : 1; })[0], U = EV.filter(function (e) { return e.d < AZI; }).sort(function (a, b) { return a.d < b.d ? 1 : -1; })[0];
    if (V) return '<div class="galb"><p class="g1">Consiliul se întrunește</p><p class="g2 mare">' + (V.d === AZI ? "azi" : V.d === deAcum(-1) ? "mâine" : ZILE[dt(V.d).getDay()] + ", " + dt(V.d).getDate() + " " + LUNI[dt(V.d).getMonth()].slice(0, 3)) + '</p><p class="g3">' + (V.ora ? "La ora " + V.ora + ". " : "") + 'Ședința e publică, poți merge.</p><button type="button" class="btn3" id="ics">Pune în calendarul tău</button></div>';
    if (U) return '<div class="galb"><p class="g1">Ultima ședință, ' + cand(U.d).replace(/^(\d)/, "pe $1") + '</p><p class="g2 mare">' + (U.n ? pl(U.n, "hotărâre", "hotărâri") : "s-a ținut") + '</p><p class="g3">' + (U.n ? (U.n === 1 ? "Atât" : "Atâtea") + " am găsit pe site, votate în ziua aceea." : "Nu am găsit încă hotărârile ei pe site.") + '</p><a class="btn3" href="' + (COMPLET || "#hcl") + '">' + (U.n ? "Vezi-le pe toate" : "Toate hotărârile") + "</a></div>";
    return "";
  }
  function noi(R) {   // de la ultima vizită; adresele văzute se țin doar în browserul tău
    var cheia = "vazut:" + JUD + "/" + (LOC || ""), acum = { h: (R.hcl || []).slice().sort(function (a, b) { return (b[2] || "") < (a[2] || "") ? -1 : 1; }).slice(0, 60).map(function (x) { return x[4]; }), p: (R.proiecte || []).slice(0, 60).map(function (x) { return x[2]; }), s: (R.stiri || []).slice(0, 60).map(function (x) { return x.u; }) }, vechi = null, N = {};
    try { vechi = JSON.parse(tine(cheia) || "null"); } catch (e) {}
    function amp(u) { var h = 0, i; u = String(u); for (i = 0; i < u.length; i++) h = (h * 31 + u.charCodeAt(i)) | 0; return (h >>> 0).toString(36); }
    Object.keys(acum).forEach(function (k) { N[k] = acum[k].map(amp); });
    if (!vechi || vechi.z !== AZI) tine(cheia, JSON.stringify({ z: AZI, v: N }));   // în aceeași zi, noutățile rămân marcate
    if (!vechi || !vechi.v) return "";
    var c = function (k) { return N[k].filter(function (a) { return (vechi.v[k] || []).indexOf(a) < 0; }).length; }, t = lista3([plural(c("h"), "hotărâre", "hotărâri"), plural(c("p"), "proiect", "proiecte"), plural(c("s"), "știre", "știri")]);
    return t ? '<p class="nou">Nou de la ultima ta vizită, ' + cand(vechi.z) + ": " + t + ".</p>" : "";
  }
  function sedinteHtml(E, nume) {
    var V = E.filter(function (e) { return e.d >= AZI; }).sort(function (a, b) { return a.d < b.d ? -1 : a.d > b.d ? 1 : (a.ora || "99") < (b.ora || "99") ? -1 : 1; }); if (!E.length) return "";
    return '<section id="calendar"><h2 class="mare">Ședințele ' + (TARA ? "consiliilor" : nume ? "consiliilor locale" : "consiliului") + "</h2>" + (V.length ? '<div class="urm">' + V.slice(0, 6).map(function (e) {
      var d = dt(e.d), h = nume ? legaturaLoc(e.s) : url(e.u || ""), corp = '<div class="foaie"><div><b>' + d.getDate() + "</b><i>" + LUNI[d.getMonth()].slice(0, 3) + ".</i></div></div><div><strong>" + (nume ? esc(nume[e.s] || e.s) : "Consiliul se întrunește") + "</strong><span>" + (e.d === AZI ? "azi" : e.d === deAcum(-1) ? "mâine" : ZILE[d.getDay()]) + (e.ora ? ", ora " + e.ora : "") + "</span></div>";
      return h !== "#" ? '<a class="sed" href="' + h + '">' + corp + "</a>" : '<div class="sed">' + corp + "</div>";
    }).join("") + "</div>" : '<p class="sub">Nu am găsit ședințe anunțate pentru zilele următoare. Mai jos sunt cele ținute.</p>') + '<div class="calg"><div id="calm"></div><div class="zid" id="calz" aria-live="polite"></div></div></section>';
  }
  function altadata(H) {   // „În zilele acestea, în alți ani”
    var z = dt(AZI), an = z.getFullYear(), L = [], A_ = {};
    H.forEach(function (x) { if (!x.d || +x.d.slice(0, 4) >= an || !x.t) return; var d = dt(x.d), k = Math.abs(Math.round((new Date(an, d.getMonth(), d.getDate()) - z) / 864e5)); if (k <= 5) L.push([k, an - d.getFullYear(), x]); });
    if (!L.length) return "";
    L.sort(function (a, b) { return a[0] - b[0] || b[1] - a[1] || a[2].nr - b[2].nr; }); L = L.filter(function (x) { return !A_[x[1]] && (A_[x[1]] = 1); }).slice(0, 3).sort(function (a, b) { return a[1] - b[1]; });
    return '<section id="altadata"><h2 class="mare">În zilele acestea, în alți ani</h2><div class="alt3">' + L.map(function (x) { return '<a href="' + adr(x[2]) + '"' + (COMPLET ? inFila() : "") + "><b>" + (x[1] === 1 ? "Acum un an" : "Acum " + x[1] + (x[1] > 19 ? " de" : "") + " ani") + "</b><p>" + esc(scurt(x[2])) + "</p><small>" + ziText(x[2].d) + "</small></a>"; }).join("") + "</div></section>";
  }
  function proiecteHtml(P, nume) {
    var vazute = {};   // același proiect, urcat de două ori sau prins cu două forme ale adresei, apare o singură dată
    P = P.filter(function (x) { return !/^\W*hot[aă]r[aâ]rea\s+(nr|\d)/i.test(x[2] || ""); });   // „Hotărârea nr. 522 privind aprobarea proiectului...” e deja votată
    P = P.filter(function (x) { var k = [x[0], x[1], String(x[2]).toLowerCase().replace(/[^a-zăâîșț0-9]+/g, " ").trim()].join("|"); return vazute[k] ? false : (vazute[k] = true); });
    return !P.length ? "" : '<section id="proiecte"><h2 class="mare">Proiecte publicate de curând</h2><p class="sub">Puse pe site în ultimele două luni. La cele încă nevotate poți trimite propuneri.</p><ul class="lst" style="--c:1">' + P.slice(0, 6).map(function (x) { return '<li><a style="grid-template-columns:88px minmax(0,1fr)" href="' + url(x[3]) + '" rel="noopener nofollow" target="_blank"><b>' + dt(x[0]).getDate() + " " + LUNI[dt(x[0]).getMonth()].slice(0, 3) + ".</b><span>" + (nume && nume[x[1]] ? "<b>" + esc(nume[x[1]]) + ":</b> " : "") + esc(faraNume(x[2])) + "</span></a>" + cuvinte(faraNume(x[2])) + "</li>"; }).join("") + "</ul></section>";
  }
  // „Învață pe viu”: întrebarea săptămânii, cu exemplul de aici (civic.js)
  function civicHtml(R) {
    var C = window.Civic; if (!C) return ""; var D = C.date(R), A = "https://monitor.accessinfo.ro/invata/?judet=" + encodeURIComponent(JUD) + "&amp;loc=" + encodeURIComponent(LOC);
    return '<section class="cvsc" id="invata"><h2 class="mare">Întrebarea săptămânii</h2><p class="sub">Cum se hotărăște, pas cu pas, la ' + esc(R.nume) + '.</p><div class="cvs">' + C.fisa(C.aSaptamanii(D), D, true) + '</div><p class="cv-n"><a href="' + A + '">Toate întrebările</a><a href="' + A + '#test">Fă testul despre consiliul tău</a><a href="' + A + '#scoala">Fișă pentru clasă</a></p></section>';
  }
  function altiiHtml(judet) {   // căutarea în hotărârile din toată țara (monitor.accessinfo.ro/hotarari/)
    var Te = window.Teme, A = "https://monitor.accessinfo.ro/hotarari/";
    return '<section class="altii" id="altii"><h2' + (judet ? "" : ' class="mare"') + ">" + (judet ? "Caută în toate hotărârile din județ" : "Cum au hotărât alții?") + "</h2><p>" + (judet ? "Toate primăriile, într-un singur loc." : "Caută în hotărârile consiliilor locale din toată țara, ca să compari cu ce se decide la tine.") + '</p><form action="' + A + '" method="get" role="search"><label class="sr" for="alq">Ce cauți</label><input class="camp" id="alq" name="q" type="search" maxlength="120" required placeholder="taxă de salubritate, parcări">' + (judet ? '<input type="hidden" name="judet" value="' + esc(judet) + '">' : "") + '<button class="btn">Caută</button></form><div class="al-t">' +
      ["taxe", "drumuri", "scoli", "salubritate", "terenuri", "investitii"].map(function (k) { return '<a href="' + A + "?tema=" + k + (judet ? "&amp;judet=" + encodeURIComponent(judet) : "") + '">' + esc(Te.nume(k)) + "</a>"; }).join("") + "</div></section>";
  }
  function pasaport() { try { return JSON.parse(localStorage.getItem("pasaport") || "{}") || {}; } catch (e) { return {}; } }
  function adrMisiuni(loc) { return "https://monitor.accessinfo.ro/localitatea-mea/?judet=" + encodeURIComponent(JUD) + "&loc=" + encodeURIComponent(loc) + "#misiuni"; }
  function misiuniHtml(U, mea) {
    var V = U.slice().sort(function (a, b) { return a.nume.localeCompare(b.nume, "ro"); });
    return '<section class="mis" id="misiuni"><div><h2>Cinci misiuni pentru ' + (CAP ? "sectorul tău" : "localitatea ta") + '</h2><p>Găsești o hotărâre, afli cine te reprezintă, mergi la o ședință. Câteva minute fiecare, fără cont.</p></div><form id="misf"><label for="misl">' + (CAP ? "Sectorul" : "Localitatea") + '</label><select id="misl" required><option value="">Alege din listă</option>' +
      V.map(function (u) { return '<option value="' + esc(u.slug) + '"' + (u.slug === mea ? " selected" : "") + ">" + esc(u.nume) + "</option>"; }).join("") + '</select><button class="btn3">Începe</button></form></section>';
  }
  // rânduri care vin după ce se încarcă datele lor: propunerile deschise, taxele, banii
  function completeaza(slug, nume) {
    var sq = "?judet=" + encodeURIComponent(JUD) + (slug ? "&loc=" + encodeURIComponent(slug) : ""), N = "https://monitor.accessinfo.ro/";
    function pune(id, h) { var e = document.getElementById(id); if (e) e.outerHTML = h; }
    get("propuneri.json").then(function (T) {
      var V = [], L = T.loc || {}; Object.keys(L).forEach(function (k) { if (!slug || k === slug) L[k].forEach(function (x) { if (x[0] && x[0] >= AZI && !x[6]) V.push([x[0], k]); }); }); if (!V.length) return; V.sort();
      pune("d-par", directie(N + "participa/" + (slug ? sq : V.every(function (x) { return x[1] === V[0][1]; }) ? "?judet=" + encodeURIComponent(JUD) + "&amp;loc=" + encodeURIComponent(V[0][1]) : "#toate"), V.length === 1 ? "Un proiect așteaptă părerea ta" : pl(V.length, "proiect", "proiecte") + " așteaptă părerea ta", (V.length === 1 ? "până pe " : "primul termen: ") + ziText(V[0][0]), -90));
    }).catch(function () {});
    var l = new Date().getMonth();
    if (!CAP && !TARA && (l < 4 || l > 9)) get("taxe.json").then(function (T) {
      var x = slug && T.loc[slug], L = Object.keys(T.loc).map(function (k) { return T.loc[k]; }), v = L.filter(function (y) { return y.s === "votat"; }).length; if (slug ? !x : !v) return;
      pune("d-tax", directie(N + "taxe/" + (slug ? sq : ""), slug ? "Taxele pe " + T.an + (x.s === "votat" ? ", votate" : x.s === "proiect" ? ", în proiect" : "") : "Taxele pe " + T.an + ": cine a votat", slug ? (x.s === "votat" ? "documentul și ce să cauți în el" : x.s === "proiect" ? "vezi ce a publicat primăria" : "ce știm până acum") : pl(v, "localitate", "localități") + " din " + nr(L.length), -45));
    }).catch(function () {});
    if (TARA || CONS) return;
    get("finantari.json").then(function (F) {
      var S = document.getElementById("santier"), M = document.getElementById("bani"), P = slug ? (F[slug] || {}).p || [] : [], n = document.getElementById("n-bani");
      if (!slug) { S = null; return get("bani.json").then(function (X) { var t = 0, c = 0; Object.keys(X).forEach(function (k) { t += X[k][0]; c += X[k][1]; }); if (c) pune("d-ban", directie(N + "bani/", MareInt(leu(t)), "atrași de primării din 2021 încoace", 0)); }); }
      if (!P.length) return; if (n) n.textContent = P.length;
      var A = P.filter(function (p) { return p[0] !== "afm" && p[7] !== "a" && p[9] !== 2; }).sort(function (a, b) { return (a[7] === "f") - (b[7] === "f") || b[5] - a[5]; }).slice(0, 5), t = P.reduce(function (s, p) { return s + (/^(saligny|pnrr|ue)$/.test(p[0]) && p[7] !== "a" && !p[9] ? p[5] : 0); }, 0);
      if (S && A.length) { S.hidden = false; S.innerHTML = '<h2 class="mare">Pe șantier</h2><p class="sub">Ce se construiește cu bani pe care primăria nu trebuie să îi dea înapoi.</p><ul class="sant">' + A.map(function (p) { var g = p[7] === "f" ? 1 : p[6] || 0; return "<li><b>" + lucrare(p[3]) + '</b><i aria-hidden="true"><u style="width:' + Math.round(100 * g) + '%"></u></i><span>' + stadiu(p) + "</span></li>"; }).join("") + '</ul><p class="mai"><a href="' + N + "bani/" + sq + '">Din ce bani și la ce programe mai putea cere primăria</a></p>'; }
      if (M) { M.hidden = false; M.innerHTML = "<h2>Lucrări și bani</h2>" + (t ? '<p class="sub">' + MareInt(leu(t)) + " în contracte semnate din 2021 încoace prin Anghel Saligny, PNRR și fonduri europene." + (P.some(function (p) { return p[0] === "pndl" || p[0] === "afm"; }) ? " În tabel sunt și celelalte programe." : "") + "</p>" : "") + '<div class="tb2"><table class="tb"><thead><tr><th scope="col" style="width:48%">Lucrarea</th><th scope="col" style="width:20%">Din ce bani</th><th scope="col" style="width:18%">Stadiul</th><th scope="col" style="text-align:right">Suma</th></tr></thead><tbody>' +
        P.slice().sort(function (a, b) { return b[5] - a[5]; }).slice(0, 12).map(function (p) { return '<tr><th scope="row">' + lucrare(p[3]) + "</th><td>" + PROG[p[0]] + (p[8] && p[0] !== "afm" ? ", " + p[8] : "") + "</td><td>" + MareInt(stadiu(p)) + '</td><td style="text-align:right;font-weight:800">' + (p[5] ? leu(p[5]).replace(" de lei", " lei").replace(" milioane", " mil.").replace(" de mil.", " mil.") : "") + "</td></tr>"; }).join("") + '</tbody></table></div><p class="mai"><a href="' + N + "bani/" + sq + '">' + (P.length > 12 ? "Toate cele " + pl(P.length, "lucrare", "lucrări") + " și" : "Vezi și") + " la ce programe mai putea cere bani</a></p>"; }
      var b = document.getElementById("l-bani"); if (b) b.hidden = false;
    }).catch(function () {});
  }

  /* ---------- vederile: #ziar, #monitor (și secțiunile lui), #h/<număr>-<an> ---------- */
  var DIN_ZIAR = /^(ziar|decizii|calendar|stiri|invata|misiuni|altadata|altii|santier)?$/, TITLU_Z = "";
  function vederi(deschide, laMonitor) {
    var V = { ziar: document.getElementById("v-ziar"), monitor: document.getElementById("v-monitor"), doc: document.getElementById("v-doc") }, acum = "", pozitie = {};
    TITLU_Z = document.title;
    function ruta(prima) {
      var h = ""; try { h = decodeURIComponent(location.hash.slice(1)); } catch (e) {}
      var v = h.indexOf("h/") === 0 && V.doc ? "doc" : DIN_ZIAR.test(h) || h === "proiecte" && !COMPLET && document.querySelector("#v-ziar #proiecte") ? "ziar" : "monitor";
      if (v === "monitor" && COMPLET) { location.replace(COMPLET); return; }
      if (v === "doc" && !deschide(h.slice(2))) v = "monitor";
      if (acum) pozitie[acum] = window.pageYOffset;
      var alta = acum !== v; acum = v;
      Object.keys(V).forEach(function (k) { if (V[k]) V[k].hidden = k !== v; });
      Array.prototype.forEach.call(document.querySelectorAll(".comut a"), function (a) { var e = a.getAttribute("data-v") === (v === "doc" ? "monitor" : v); if (e) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
      if (v !== "doc") document.title = v === "monitor" ? TITLU_Z.replace(" - AccessInfo", ": toate datele - AccessInfo") : TITLU_Z;
      if (v === "monitor" && laMonitor) laMonitor(h);
      var t = h && v !== "doc" && h !== "ziar" && h !== "monitor" && document.getElementById(h);
      if (t && V[v].contains(t)) t.scrollIntoView(); else if (!prima && (alta || v === "doc")) window.scrollTo(0, v === "doc" || h === "ziar" || h === "monitor" ? 0 : pozitie[v] || 0);
    }
    window.addEventListener("hashchange", function () { ruta(false); }); ruta(true);
  }

  // ---------- o hotărâre, în detaliu ----------
  function documentul(k, H, R, unde, pv) {
    var h = H.filter(function (x) { return x.k === k; })[0], D = document.getElementById("v-doc"); if (!h) return false;
    var t = scurt(h) || "Hotărârea " + h.nr + " din " + h.an, E = intelesuri(h.t || h.brut, 4), Q = window.Ziar.cauta(h.t || h.brut), fr = h.d ? H.filter(function (x) { return x !== h && x.d === h.d; }) : [], te = window.Teme.din(h.t || h.brut)[0], as = te ? H.filter(function (x) { return x !== h && x.d !== h.d && x.t && window.Teme.din(x.t)[0] === te; }).sort(function (a, b) { return a.d < b.d ? 1 : -1; }).slice(0, 5) : [], p = pv[h.d];
    function rd(L) { return '<ul class="lst">' + L.map(function (x) { return '<li><a href="#h/' + x.k + '"><b>' + x.nr + "</b><span>" + esc(scurt(x) || x.brut) + (x.d !== h.d && x.d ? ' <span class="note">' + ziText(x.d) + "</span>" : "") + "</span></a></li>"; }).join("") + "</ul>"; }
    document.title = t + ", " + R.nume + " - AccessInfo";
    var cerere = "Către " + (CONS ? R.nume : "Primăria " + R.nume) + "\n\nBună ziua,\n\nÎn legătură cu Hotărârea nr. " + h.nr + " din " + (h.d ? zi(h.d) : h.an) + (h.t ? " (" + t.replace(/…$/, "") + ")" : "") + ", vă rog să îmi spuneți:\n" + Q.map(function (q, i) { return (i + 1) + ". " + q.charAt(0).toLocaleLowerCase("ro") + q.slice(1) + ";"; }).join("\n").replace(/;$/, ".") + "\n\nCer aceste informații în temeiul Legii nr. 544/2001 privind liberul acces la informațiile de interes public. Vă rog să îmi răspundeți pe e-mail, la adresa de la care scriu.\n\nNumele și prenumele: \nAdresa: \nData: " + zi(AZI);
    D.innerHTML = '<div class="sec sus1"><div><a class="inapoi" href="#hcl">Toate hotărârile din ' + esc(R.nume) + '</a><h1 class="' + (t.length > 84 ? "lung" : "") + '">' + esc(t) + "</h1>" + (h.t && h.t.length > t.length + 4 ? '<p class="ofic">Titlul din document: ' + esc(h.t) + "</p>" : !h.t ? '<p class="ofic">Titlul de pe site nu spune despre ce e. Obiectul ei e scris în document.</p>' : "") +
      '<p class="nrh">Hotărârea nr. ' + h.nr + " din " + h.an + (h.d ? ", votată pe " + dt(h.d).getDate() + " " + LUNI[dt(h.d).getMonth()] + " " + h.d.slice(0, 4) : "") + '</p><div class="rand"><a class="btn" href="' + url(h.u) + '" rel="noopener nofollow" target="_blank">Deschide documentul original</a><a class="btn2" href="https://wa.me/?text=' + encodeURIComponent(R.nume + ": " + t + " " + location.href) + '"' + inFila() + ">Trimite unui vecin</a></div></div>" +
      '<div class="galb"><h2>Ce să cauți în document</h2><ul>' + Q.map(function (q) { return "<li>" + esc(q) + "</li>"; }).join("") + "</ul></div></div>" +
      (E.length ? '<div class="fond"><div class="sec"><section><h2>Ce înseamnă</h2>' + E.map(function (x) { return '<div class="ex">' + window.Termeni.explica(x.k) + "</div>"; }).join("") + "</section>" + urmeaza(h, p, fr) + "</div></div>" : "") +
      '<div class="sec jos1">' + (E.length ? "" : urmeaza(h, p, fr)) + (fr.length ? '<section><h2>Votate în aceeași zi</h2>' + rd(fr.slice(0, 8)) + (fr.length > 8 ? '<p class="mai"><a href="#hcl">Vezi toate hotărârile</a></p>' : "") + "</section>" : "") + (as.length ? "<section><h2>Alte hotărâri despre " + esc(window.Teme.nume(te).toLocaleLowerCase("ro")) + "</h2>" + rd(as) + "</section>" : "") +
      '<section class="cer"><h2 class="m">Nu e clar? Întreabă primăria</h2><p class="sub">Textul e gata. Adaugă numele tău și trimite-l pe e-mail. Primăria răspunde în 10 zile sau, dacă te anunță că are nevoie de mai mult, în cel mult 30.</p><textarea aria-label="Întrebare către primărie">' + esc(cerere) + '</textarea><div class="rand"><button type="button" class="btn2" id="cop">Copiază textul</button></div></section></div>';
    var c = document.getElementById("cop"); c.addEventListener("click", function () { var a = D.querySelector("textarea"); function gata() { c.textContent = "Copiat"; } if (navigator.clipboard) navigator.clipboard.writeText(a.value).then(gata, function () { a.select(); }); else { a.select(); document.execCommand("copy"); gata(); } });
    return true;
  }
  function urmeaza(h, p, fr) {
    return '<section><h2 class="m">Drumul ei</h2><ol class="pasi">' + (h.d ? '<li class="da"><span>' + dt(h.d).getDate() + " " + LUNI[dt(h.d).getMonth()].slice(0, 3) + ".</span><span><b>" + cine() + " o votează</b>" + (fr.length ? (fr.length === 1 ? "Încă una în aceeași zi" : "Alte " + pl(fr.length, "hotărâre", "hotărâri") + " în aceeași zi") : "Ședința din " + ziText(h.d)) + "</span></li>" : "") +
      '</ol><p class="sub">' + (p ? 'Cum s-a discutat și cum s-a votat scrie în <a href="' + url(p) + '" rel="noopener nofollow" target="_blank">procesul-verbal al ședinței</a>.' : "Cum a votat fiecare consilier scrie în procesul-verbal al ședinței. Încă nu l-am găsit pe site.") + "</p></section>";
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
    if (!LOC || CAP || (R.hcl || []).some(function (x) { return x[1] >= +AZI.slice(0, 4) - 1; })) return R;
    return Promise.all([get("noutati.json"), get("vecini.json").catch(function () { return {}; })]).then(function (d) {
      var V = d[1][LOC] || [], D = d[0].decizii || [], a = D.filter(function (x) { return V.indexOf(x[1]) >= 0 && x[0] >= deAcum(120); }), v = a.concat(D.filter(function (x) { return a.indexOf(x) < 0; })).slice(0, 60);
      if (v.length) R.vecini = v; return R;
    }).catch(function () { return R; });
  }
  var pV = LOC ? get("vreme.json").catch(function () { return null; }) : Promise.resolve(null);
  var pJ = Promise.all([get("judet.json"), pS]).then(function (d) { return d[0]; });
  var pC = CONS || !LOC ? get("consilii.json").catch(function () { return null; }) : Promise.resolve(null);
  // ---------- pagina unei localități (sau a unui consiliu județean) ----------
  function localitate(R, J, JC, V) {
    if (CONS) VER = "https://monitor.accessinfo.ro/verifica/?judet=consilii-judetene";
    var UJ = (J && J.uat) || [], u = (CONS ? ((JC && JC.uat) || []).filter(function (x) { return x.slug === JUD; }) : UJ.filter(function (x) { return x.slug === LOC; }))[0] || {}, SECT = CONS && CAP ? UJ : [], prim = CONS ? (CAP ? "primăria" : "consiliul") : "primăria", slugR = CONS ? JUD : LOC;
    var C = R.consiliu_2024 || [], tot = C.reduce(function (s, p) { return s + p[1]; }, 0), H = pregateste(R.hcl || [], R.nume), PV = {}, EV = {}, NJ = {}, gazda = (R.site || "").replace(/^https?:\/\/(www\.)?/, "").replace(/\/.*$/, "");
    UJ.forEach(function (x) { NJ[x.slug] = x.nume; });
    var cuData = H.filter(function (h) { return h.d; }).length > H.length / 2;   // unde cele mai multe nu au dată, ordinea e cea a numerelor
    H.sort(function (x, y) { var a = cuData ? x.d || x.an + "" : "", b = cuData ? y.d || y.an + "" : ""; return b < a ? -1 : b > a ? 1 : y.an - x.an || y.nr - x.nr; });
    H.forEach(function (x) { if (x.d) { EV[x.d] = EV[x.d] || { d: x.d, s: "", n: 0 }; EV[x.d].n++; } });
    (R.pv || []).forEach(function (x) { if (x[0] && x[0] <= AZI) { PV[x[0]] = PV[x[0]] || x[2]; EV[x[0]] = EV[x[0]] || { d: x[0], s: "", n: 0 }; EV[x[0]].pv = x[2]; } });
    (R.sedinte || []).forEach(function (x) { EV[x[0]] = EV[x[0]] || { d: x[0], s: "", n: 0 }; EV[x[0]].ora = x[1]; EV[x[0]].u = x[3]; });
    (R.grupe || []).forEach(function (x) { if (x[0] && x[0] <= AZI && !EV[x[0]]) EV[x[0]] = { d: x[0], s: "", n: 0, u: x[2] }; });   // hotărârile unei ședințe, toate într-un document
    EV = Object.keys(EV).map(function (k) { return EV[k]; });
    document.title = R.nume + (CONS ? "" : ", " + JN) + " - AccessInfo";
    var des = CONS ? null : desenLoc(R, J, V), VZ = CONS ? "" : vremeText(V, LOC), st = CONS ? stema("ste") : stemaLoc(LOC, "ste", R.nume);
    var lat = (R.zona || []).length ? stiriHtml((R.stiri || []).map(function (x) { return { t: x.t, d: x.d, s: x.s, u: x.u, l: [LOC] }; }).concat(R.zona), NJ, "Știri din zonă") : stiriHtml(R.stiri, null, "Din presa locală");
    var PR = (R.proiecte || []).filter(function (x) { return x[0] && x[0] >= deAcum(60); }).map(function (x) { return [x[0], "", x[1], x[2]]; });
    // ce punem în față: hotărârile de aici; fără ele, ale vecinilor; fără nici acelea, ce știm despre site
    var A = window.Ziar.alege(H, AZI, 4), deLa = null, ch = cheieSedinta(EV, H), F;
    var anN = H.length ? H[0].an : 0, anA = +AZI.slice(0, 4);
    if (A.length && (A[0].d ? A[0].d < deAcum(240) : A[0].an < anA - 1)) A = [];   // o hotărâre veche nu e știrea zilei
    if (!A.length && R.vecini) { A = window.Ziar.alege(R.vecini.map(function (x) { var h = pregateste([[x[2], x[3], x[0], x[4], x[5]]], NJ[x[1]] || "")[0]; h.a = legaturaLoc(x[1]) + "#h/" + h.nr + "-" + h.an; h.l = x[1]; h.de = NJ[x[1]] || x[1]; return h; }), AZI, 4); deLa = A.length ? 1 : null; }
    var nota_ = u.scor != null ? '<div class="galb"><p class="g1">Cât publică ' + prim + '</p><p class="g2 mare">' + u.scor + ' din 100</p><p class="g3">din ce cere legea, după ce am găsit automat pe site.</p><a class="btn3" href="' + VER + "#" + encodeURIComponent(slugR) + '">Vezi ce lipsește</a></div>' : "";
    if (A.length && !deLa) F = noi(R) + fata(A[0], H, ch || nota_, "");
    else if (A.length) F = '<p class="nou">' + (anN ? "Cele mai noi hotărâri găsite de la " + esc(R.nume) + " sunt din " + anN + ". Iată și ce s-a hotărât în apropiere." : (R.grupe || []).length ? "De la " + esc(R.nume) + " avem doar documente cu mai multe hotărâri la un loc: le găsești în Monitor. Până atunci, ce s-a hotărât în apropiere." : "Încă nu avem hotărâri de la " + esc(R.nume) + ". Până le găsim, iată ce s-a hotărât în apropiere.") + "</p>" + fata(A[0], [], ch || nota_, A[0].de);
    else F = noi(R) + '<h2 class="l2">' + (H.length ? "Hotărârile din " + esc(R.nume) + " sunt în Monitor" : "Încă nu avem hotărâri de la " + esc(R.nume)) + '</h2><div class="fata-c"><div class="art"><p>' + (H.length ? (anN >= anA - 1 ? "Titlurile celor mai noi nu spun despre ce e fiecare hotărâre, așa că nu le putem povesti aici. Le găsești pe toate în Monitor, cu documentul original." : "Cele mai noi pe care le-am găsit sunt din " + anN + ". Pe cele de după le poți cere la primărie.") : "Le căutăm pe site-ul " + (CONS ? "consiliului" : "primăriei") + " în fiecare săptămână. Nu înseamnă că nu există: pot fi publicate într-o formă pe care nu o putem citi automat.") + "</p></div>" + (ch || nota_) + "</div>";
    var F5 = pasaport()[JUD + "/" + LOC] || {}, nm = Object.keys(F5).length, M = COMPLET || "#monitor";
    var DIR = '<section class="dir" aria-labelledby="dir-h"><div><h2 id="dir-h">Ce poți face</h2><i id="d-par" hidden></i>' + (CONS ? "" : '<i id="d-tax" hidden></i>' + directie(esc(adrMisiuni(LOC)), "Fă cele cinci misiuni", nm ? "ai făcut " + (nm > 4 ? "toate cinci" : nm + " din cinci") : "câteva minute fiecare", 0)) + (EV.length ? directie("#calendar", "Mergi la o ședință", "vezi când se întrunesc", 0) : "") + directie(VER + "#" + encodeURIComponent(slugR), "Vezi ce publică " + prim, u.scor != null ? u.scor + " din 100, nota " + esc(u.nota) : "verifică site-ul", 0) +
      directie("https://wa.me/?text=" + encodeURIComponent("Ce se hotărăște la " + R.nume + ": " + location.href.split("#")[0]), "Trimite ziarul unui vecin", "pe WhatsApp", 45, inFila()) + (CONS ? "" : '<button type="button" id="amea"></button>') + "</div></section>";
    var ZI = '<div id="v-ziar">' + scenaZiar(CONS ? R.nume : R.nume + " azi", st, des, VZ) + (SECT.length ? '<div class="cautare"><div class="sec"><label>Alege sectorul</label><div class="repede">' + SECT.map(function (s) { return '<a href="' + legaturaLoc(s.slug) + '">' + esc(s.nume) + "</a>"; }).join("") + "</div></div></div>" : "") +
      '<div class="sec fata" id="decizii">' + F + (A.length > 1 ? '<div class="trei">' + A.slice(1).map(function (h) { return mic(h, deLa ? h.de : ""); }).join("") + "</div>" : "") + "</div>" +
      '<div class="sec doua"><div class="st1">' + sedinteHtml(EV, null) + '<section id="santier" hidden></section>' + proiecteHtml(PR, null) + altadata(H) + (CONS ? "" : civicHtml(R)) + altiiHtml() + '</div><div class="st2">' + DIR + lat + "</div></div>" +
      '<div class="banda"><div class="sec"><h2 class="mare">' + (H.length > 1 ? "Vrei toate documentele? " + pl(H.length, "hotărâre", "hotărâri") + (H.length % 100 > 19 || H.length > 1 ? " te așteaptă" : "") + " în Monitor" : "Vrei toate datele? Sunt în Monitor") + '</h2><a class="btn" href="' + M + '">Deschide Monitorul</a><p>Scris automat din documentele publicate de ' + (CONS && !CAP ? "consiliu" : "primărie") + ". Titlurile sunt scurtate; fiecare articol duce la hotărârea lui.</p></div></div></div>";

    /* Monitorul */
    function unice(L) { var v = {}; return (L || []).slice().sort(function (a, b) { return (b[0] || "") < (a[0] || "") ? -1 : 1; }).filter(function (y) { var k = (y[0] || "") + cheie(y[1]).replace(/[^a-z0-9]/g, ""); return v[k] ? false : (v[k] = 1); }); }   // același document, prins cu două adrese
    var L2 = [["pv", "Procese-verbale", unice(R.pv)], ["proiecte", "Proiecte de hotărâre", unice(R.proiecte)], ["grupe", "Alte documente cu hotărâri", unice(R.grupe)]].filter(function (x) { return (x[2] || []).length; }), ANI = Object.keys(R.hcl_pe_ani || {}).sort().reverse();
    function rl(h, t, n, id) { return '<a href="' + h + '"' + (id ? ' id="' + id + '" hidden' : "") + "><span>" + t + '</span><span class="nr"' + (id ? ' id="n-bani"' : "") + ">" + n + "</span></a>"; }
    var PANOU = '<section class="dir" aria-labelledby="ce-h"><div><h2 id="ce-h">Ce cauți?</h2><nav aria-label="Secțiunile Monitorului">' + rl("#hcl", "Hotărâri", nr(H.length)) + L2.map(function (x) { return rl("#" + x[0], x[1], nr(x[2].length)); }).join("") + (CONS ? "" : rl("#bani", "Lucrări și bani", "", "l-bani")) + (tot || R.primar_2024 ? rl("#consiliu", CONS ? "Conducerea" : "Consilieri", tot || "") : "") + rl("#nota", "Cât publică " + prim, u.scor != null ? u.scor : "") + (SECT.length ? rl("#harta", "Sectoarele", 6) : "") + "</nav></div></section>";
    var sub = (CONS ? (CAP ? "Consiliul General și primarul general" : "Administrația " + esc(JN).replace("județul", "județului")) : esc(MareInt(R.tip)) + (CAP ? "" : ", " + esc(JN))) + (R.site && !R.pierdut ? '<br><a href="' + url(R.site) + '" rel="noopener nofollow" target="_blank">' + esc(gazda) + "</a>" : "");
    var MO = COMPLET ? "" : '<div id="v-monitor" hidden>' + scenaMica(R.nume, sub, des) + '<div class="sec mon">' + PANOU + '<div class="corp"><section id="hcl"></section>' + L2.map(function (x) { return '<section id="' + (x[0] === "proiecte" ? "m-" : "") + x[0] + '" class="lista2"></section>'; }).join("") + (SECT.length ? '<section class="harta" id="harta"></section>' : "") + (CONS ? "" : '<section id="bani" hidden></section>') +
      '<div class="per">' + (tot || R.primar_2024 || (R.voturi_2024 || []).length ? '<section id="consiliu"><h2>' + (CONS ? "Conducerea aleasă" : "Cine votează pentru tine") + "</h2>" + (tot ? '<p class="sub">' + pl(tot, "consilier ales", "consilieri aleși") + " pe 9 iunie 2024. Bugetul trece cu cel puțin " + (Math.floor(tot / 2) + 1) + ' voturi.</p><div class="locuri" aria-hidden="true">' + C.map(function (p) { return new Array(p[1] + 1).join('<i style="background:' + culp(p[0]) + '"></i>'); }).join("") + '</div><ul class="leg2">' + C.map(function (p) { return '<li><i style="background:' + culp(p[0]) + '"></i>' + esc(p[0]) + " " + p[1] + "</li>"; }).join("") + "</ul>" : "") +
        (R.primar_2024 ? '<p style="margin:14px 0 0">' + (CONS ? (CAP ? "Primar general" : "Președinte") : "Primar") + ": <b>" + esc(R.primar_2024) + "</b>" + (R.partid_primar ? " (" + esc(R.partid_primar) + ")" : "") + (R.ales_la ? ", ales la " + esc(R.ales_la) : "") + "</p>" : "") + ((R.voturi_2024 || []).length ? '<p style="margin:14px 0 0">Voturile pentru ' + (CAP ? "Consiliul General" : "consiliul județean") + ', 9 iunie 2024:</p><div class="pr">' + R.voturi_2024.map(function (v) { return "<span>" + esc(v[0]) + "</span><span>" + String(v[1]).replace(".", ",") + '%</span><span class="b"><i style="width:' + v[1] + "%;background:" + culp(v[0]) + '"></i></span>'; }).join("") + "</div>" : "") + '<p class="note">Între timp pot fi schimbări.</p></section>' : "") +
      '<section id="nota"><h2>Cât publică ' + prim + "</h2>" + (u.scor != null ? '<p class="cifra">' + u.scor + " <small>din 100, nota " + esc(u.nota) + "</small></p><p>" + (u.loc ? "Locul " + u.loc + (CONS ? " între consiliile județene. " : " în " + esc(JN) + ". ") : "") + 'Nota arată ce am găsit automat pe site, din ce cere legea.</p><p><a href="' + VER + "#" + encodeURIComponent(slugR) + '"><b>Ce lipsește și cum îl ceri</b></a></p>' : "<p>" + (R.site ? "Site-ul nu a putut fi verificat automat." : 'Nu am găsit site-ul oficial. Dacă îl știi, <a href="https://monitor.accessinfo.ro/despre/#contact">scrie-ne</a>.') + "</p>") + "</section>" + (CONS && CAP ? "" : '<section class="rp" id="reper"></section>') + "</div>" +
      '<p class="note">' + (R.actualizat ? "Citit de pe site la " + zi(R.actualizat) + ". " : "") + (V && V.loc && V.loc[LOC] ? 'Vremea: <a href="https://www.met.no/en" rel="noopener">MET Norway</a> (CC BY 4.0). ' : "") + "Numărul, data și titlul sunt scoase automat din paginile primăriei sau, unde lipsesc, din primele rânduri ale documentului, așa că pot avea greșeli de citire. Documentul original e cel de pe site." + (CONS ? "" : stemaSursa(LOC)) + '</p></div></div></div><div id="v-doc" class="doc" hidden></div>';
    app.innerHTML = ZI + MO;

    if (EV.length) calendar(EV, null); stiriPorneste(); aMea(); completeaza(CONS ? "" : LOC, R.nume);
    var bi = document.getElementById("ics"); if (bi) bi.addEventListener("click", function () { ics(EV.filter(function (e) { return e.d >= AZI; }).sort(function (a, b) { return a.d < b.d ? -1 : 1; })[0], R.nume); });
    if (!COMPLET) {
      pH.then(function (X) { if (SECT.length) harta(document.getElementById("harta"), X, SECT); reper(document.getElementById("reper"), X, CONS ? "" : LOC); });
      tabel(document.getElementById("hcl"), H, R, ANI);
      L2.forEach(function (x) { lista2(document.getElementById((x[0] === "proiecte" ? "m-" : "") + x[0]), x); });
      if (SECT.length) fetch("uat/index.json").then(function (r) { return r.ok ? r.json() : {}; }).then(function (d) {   // monitorul complet al Capitalei, când e publicat
        if ((d.uat || []).some(function (x) { return x.slug === "bucuresti"; })) document.getElementById("hcl").insertAdjacentHTML("beforebegin", '<p style="margin:0"><a class="btn" href="' + esc(SUS) + 'primaria-capitalei/">Monitorul complet al Capitalei: ședințe, voturi, buget</a></p>');
      }).catch(function () {});
    }
    vederi(function (k) { return documentul(k, H, R, JN, PV); }, function (h) { var e = h === "proiecte" && document.getElementById("m-proiecte"); if (e) setTimeout(function () { e.scrollIntoView(); }, 0); });
  }
  function aMea() {   // localitatea ta: pagina județului o arată prima
    var b = document.getElementById("amea"); if (!b) return; function x() { var e = tine("a-mea") === LOC; b.innerHTML = '<svg viewBox="0 0 34 34" aria-hidden="true"><path d="' + (e ? "M6 18l8 8L29 9" : "M17 5v24M5 17h24") + '"/></svg><span><b>' + (e ? "E localitatea mea" : "Asta e localitatea mea") + "</b><small>" + (e ? "o vezi prima în pagina județului" : "ține minte, doar în browserul tău") + "</small></span>"; b.setAttribute("aria-pressed", String(e)); }
    b.addEventListener("click", function () { tine("a-mea", tine("a-mea") === LOC ? "" : LOC); x(); }); x();
  }
  function avis(t, p) { return '<div class="avis"><h3>' + t + "</h3><p>" + p + "</p></div>"; }
  function gazdaReg(R) { return '<a href="' + url(R.registru) + '" target="_blank" rel="noopener">' + esc(R.registru.replace(/^https?:\/\/([^\/]+).*$/, "$1")) + "</a>"; }
  function faraHotarari(R) {   // de ce nu avem hotărâri, fără să presupunem ceva despre primărie
    var necitit = R.site && R.stare && R.stare !== "ok", gA = (R.grupe || []).length;
    if (CONS && R.stare === "necitit") return avis("Hotărârile sunt în curs de strângere", "Le citim de pe site-ul oficial și apar aici în zilele următoare.");
    if (gA) return avis("Hotărârile sunt puse mai multe la un loc", "Primăria pune mai multe hotărâri într-un singur document sau le pune fără număr în titlu, așa că nu le putem număra una câte una. Le găsești mai jos, la <a href=\"#grupe\">Alte documente cu hotărâri</a> (" + nr(gA) + ").");
    if (R.registru && necitit) return avis("Hotărârile sunt pe alt site", "Primăria trimite, de pe site-ul ei, la monitorul oficial local ținut pe alt site, pe care nu îl putem citi automat. Le poți citi acolo: " + gazdaReg(R) + ".");
    if (necitit) return avis("Nu am putut citi site-ul", "Motivul: " + esc(R.stare) + ". Nu înseamnă că primăria nu publică hotărârile; încercăm din nou săptămâna viitoare.");
    return avis("Nu am găsit hotărâri", R.site ? "Pe site nu am găsit hotărâri numerotate pe care să le putem citi automat. Pot fi publicate ca imagini, în arhive sau pe pagini pe care nu le putem deschide." : "Fără site-ul oficial nu avem de unde citi hotărârile.");
  }
  function tabel(S, H, R, ANI) {   // hotărârile: căutare, an, teme, descărcare
    if (!H.length) { S.innerHTML = "<h2>Hotărâri</h2><div style=\"margin-top:18px\">" + faraHotarari(R) + "</div>"; return; }
    var gA = Math.max.apply(null, [0].concat((R.grupe || []).map(function (x) { return x[3] || 0; }))), vechi = !R.inrolat && !CONS && ANI[0] && ANI[0] < deAcum(90).slice(0, 4) ? '<div style="margin:16px 0 4px">' + avis("Cele mai noi, cu numărul lor, sunt din " + esc(ANI[0]), gA > +ANI[0] ? "Altele, mai noi, sunt în documente cu mai multe hotărâri la un loc: le găsești mai jos, la <a href=\"#grupe\">Alte documente cu hotărâri</a>." : /^https?:\/\/(www\.|app\.)?(emol\.ro|citymanager\.online|mol\.edigitalizare\.ro)\//.test(R.registru || "") ? "Primăria trimite, de pe site-ul ei, la monitorul oficial local ținut pe alt site, pe care nu îl putem citi automat. Acolo pot fi și cele mai noi: " + gazdaReg(R) + "." : "Nu înseamnă că de atunci consiliul nu a mai hotărât nimic: pe cele noi le poți cere la primărie.") + "</div>" : "";
    var T = {}, s = "", an = "", te = "", cate = 15; H.forEach(function (h) { h.te = tema(h); T[h.te] = (T[h.te] || 0) + 1; h.c = cheie(h.t || h.brut) + " " + h.nr; });
    var TL = Object.keys(T).filter(function (k) { return k !== "Altele"; }).sort(function (a, b) { return T[b] - T[a]; }).slice(0, 7);
    S.innerHTML = "<h2>Hotărâri</h2>" + vechi + '<div class="cauta"><div><label for="cu">Caută în hotărâri</label><input id="cu" type="search" placeholder="ex. buget, școală, salubrizare"></div>' + (ANI.length > 1 ? '<div><label for="an">Anul</label><select id="an"><option value="">Toți anii</option>' + ANI.map(function (a) { return '<option value="' + a + '">' + a + " (" + nr(R.hcl_pe_ani[a]) + ")</option>"; }).join("") + "</select></div>" : "") + "</div>" + (TL.length > 1 ? '<div class="fil" role="group" aria-label="Tema"></div>' : '<div style="height:16px"></div>') + '<div id="ht" aria-live="polite"></div><div class="rand"><button type="button" class="btn2" id="maim">Arată mai multe</button><button type="button" class="btn2" id="csv">Descarcă lista</button></div>';
    var f = S.querySelector(".fil"), ht = S.querySelector("#ht"), mm = S.querySelector("#maim"), G;
    function arata() {
      G = H.filter(function (h) { return (!an || String(h.an) === an) && (!te || h.te === te) && (!s || s.split(" ").every(function (x) { return h.c.indexOf(x) >= 0; })); });
      if (f) f.innerHTML = [["", "Toate"]].concat(TL.map(function (k) { return [k, k]; })).map(function (x) { return '<button type="button" data-t="' + esc(x[0]) + '" aria-pressed="' + (x[0] === te) + '">' + esc(x[1]) + "</button>"; }).join("");
      ht.innerHTML = G.length ? (s || te || an ? '<p class="note" style="margin:0 0 6px">' + pl(G.length, "hotărâre", "hotărâri") + "</p>" : "") + '<table class="tb hot"><thead><tr><th scope="col" style="width:11%">Nr.</th><th scope="col" style="width:16%">Data</th><th scope="col">Despre ce e</th><th scope="col" style="width:19%">Tema</th></tr></thead><tbody>' + G.slice(0, cate).map(function (h) {
        var t = scurt(h), l = h.t && h.t.length > t.length + 34; return '<tr><th scope="row">' + h.nr + "</th><td>" + (h.d ? ziText(h.d) : h.an) + '</td><td><a href="#h/' + h.k + '">' + esc(t || h.brut) + "</a>" + (l ? "<small>" + esc(h.t.length > 190 ? h.t.slice(0, 185).replace(/\s+\S*$/, "") + "…" : h.t) + "</small>" : "") + "</td><td>" + esc(h.te) + "</td></tr>"; }).join("") + "</tbody></table>" : "<p><b>Nimic cu aceste cuvinte.</b> Încearcă un cuvânt mai scurt sau alege „Toate”.</p>";
      mm.hidden = G.length <= cate; mm.textContent = "Arată mai multe (" + nr(G.length - cate) + ")";
    }
    S.querySelector("#cu").addEventListener("input", function (e) { s = cheie(e.target.value).trim(); cate = 15; arata(); });
    if (S.querySelector("#an")) S.querySelector("#an").addEventListener("change", function (e) { an = e.target.value; cate = 15; arata(); });
    if (f) f.addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; te = b.getAttribute("data-t"); cate = 15; arata(); var x = Array.prototype.filter.call(f.querySelectorAll("button"), function (y) { return y.getAttribute("data-t") === te; })[0]; if (x) x.focus(); });
    mm.addEventListener("click", function () { cate += 60; arata(); });
    S.querySelector("#csv").addEventListener("click", function () {
      var q = function (x) { return '"' + String(x == null ? "" : x).replace(/"/g, '""').replace(/^([=+@-])/, "'$1") + '"'; }, T = "\ufeff" + [["Numărul", "Anul", "Data", "Titlul", "Tema", "Documentul"]].concat(G.map(function (h) { return [h.nr, h.an, h.d, h.t || h.brut, h.te, h.u]; })).map(function (r) { return r.map(q).join(";"); }).join("\r\n"), a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([T], { type: "text/csv;charset=utf-8" })); a.download = "hotarari " + (LOC || JUD).replace(/-/g, " ") + (an ? " " + an : "") + ".csv"; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
    });
    arata();
  }
  function lista2(S, x) {   // procese-verbale, proiecte, documente cu mai multe hotărâri
    var cate = 8, L = x[2];
    function arata() {
      S.innerHTML = "<h2>" + x[1] + "</h2>" + (x[0] === "grupe" ? '<p class="sub">Fiecare rând e un document în care primăria a pus mai multe hotărâri la un loc sau o hotărâre fără număr în titlu. Ce s-a votat afli deschizând documentul.</p>' : "") + '<ul class="lst">' + L.slice(0, cate).map(function (y) { var t = faraNume(y[1]); return '<li><a style="grid-template-columns:116px minmax(0,1fr)" href="' + url(y[2]) + '" rel="noopener nofollow" target="_blank"><b>' + (zi(y[0]) || (x[0] === "grupe" ? String(y[3]) : "fără dată")) + "</b><span>" + esc(t) + "</span></a>" + (x[0] === "proiecte" ? cuvinte(t) : "") + "</li>"; }).join("") + "</ul>" + (L.length > cate ? '<div class="rand"><button type="button" class="btn2">Arată mai multe (' + nr(L.length - cate) + ")</button></div>" : "");
      var b = S.querySelector(".rand button"); if (b) b.addEventListener("click", function () { cate += 60; arata(); });
    }
    arata();
  }

  // ---------- pagina județului ----------
  var TIPURI = [["municipiu", "Municipii"], ["oraș", "Orașe"], ["comună", "Comune"], ["sector", "Sectoare"], ["consiliu județean", "Consilii județene"], ["primăria capitalei", "Primăria Capitalei"]];
  function judet(J, JC, N, ST) {
    var U = J.uat || [], cu = U.filter(function (u) { return u.scor != null; }), med = cu.length ? Math.round(cu.reduce(function (s, u) { return s + u.scor; }, 0) / cu.length) : null, total = U.reduce(function (s, u) { return s + (u.hcl || 0); }, 0);
    var cat = TIPURI.map(function (t) { return [t[0], t[1], U.filter(function (u) { return u.tip === t[0]; })]; }).filter(function (t) { return t[2].length; }), nume = {}, inr = {};
    var titlu = TARA ? "Consiliile județene" : CAP ? "București" : JUD === "maramures" ? "Maramureș" : "Județul " + NUME;
    U.forEach(function (u) { nume[u.slug] = u.nume; if (u.inrolat) inr[u.slug] = 1; }); N = N || {};
    function legatura(u) { return TARA ? "https://" + esc(u.slug) + ".accessinfo.ro/" + (u.slug === "bucuresti" ? "" : "consiliul-judetean/") : legaturaLoc(u.slug); }
    var ED = N.sedinte || [], DD = (N.decizii || []).map(function (x) { var h = pregateste([[x[2], x[3], x[0], x[4], x[5]]], TARA ? "" : nume[x[1]] || "")[0]; h.l = x[1]; h.de = nume[x[1]] || x[1]; h.a = TARA || inr[x[1]] || CAP ? url(x[5]) : legaturaLoc(x[1]) + "#h/" + h.nr + "-" + h.an; return h; });
    var A = window.Ziar.alege(DD, AZI, 4), lat = stiriHtml(ST, nume, TARA ? "Știri din țară" : "Știri din județ"), mea = nume[tine("a-mea") || ""] && tine("a-mea"), mari = U.filter(function (u) { return u.tip !== "comună" && u.slug !== mea; }).sort(function (x, y) { return (y.alegatori || 0) - (x.alegatori || 0); }).slice(0, 6);
    document.title = (TARA ? titlu : titlu + ": decizii, ședințe, știri") + " - AccessInfo";
    var S7 = DD.filter(function (h) { return h.d >= deAcum(7) && h.d <= AZI; }).length, VI = ED.filter(function (e) { return e.d >= AZI; }).length;
    var ch = VI ? '<div class="galb"><p class="g1">În zilele următoare</p><p class="g2 mare">' + pl(VI, "ședință", "ședințe") + '</p><p class="g3">' + (VI === 1 ? "anunțată de un consiliu. E publică, poți merge." : "anunțate de consilii. Sunt publice, poți merge.") + '</p><a class="btn3" href="#calendar">Vezi calendarul</a></div>' : S7 ? '<div class="galb"><p class="g1">În ultimele șapte zile</p><p class="g2 mare">' + pl(S7, "hotărâre", "hotărâri") + '</p><p class="g3">găsite pe site-urile ' + (TARA ? "consiliilor" : "primăriilor") + ' din ' + (TARA ? "țară" : "județ") + '.</p><a class="btn3" href="#monitor">Vezi-le pe toate</a></div>' : med != null ? '<div class="galb"><p class="g1">Cât publică ' + (TARA ? "consiliile" : "primăriile") + '</p><p class="g2 mare">' + med + ' din 100</p><p class="g3">în medie, din ce cere legea.</p><a class="btn3" href="#clasament">Vezi clasamentul</a></div>' : "";
    function numeDe(h) { return TARA ? h.de.replace(/^Consiliul Județean /, "CJ ") : h.de; }
    var ZI = '<div id="v-ziar">' + scenaZiar(titlu, stema("ste"), null, "") + '<div class="cautare"><div class="sec"><label for="q">' + (TARA ? "Caută județul tău" : CAP ? "Caută sectorul tău" : "Caută localitatea ta") + '</label><div class="ci"><input class="camp" id="q" type="search" autocomplete="off" placeholder="Scrie numele" aria-controls="sug"><ul class="sug" id="sug" hidden></ul></div>' + (TARA ? "" : '<div class="repede">' + (mea ? '<a href="' + legaturaLoc(mea) + '">' + esc(nume[mea]) + " (a mea)</a>" : "") + mari.map(function (u) { return '<a href="' + legaturaLoc(u.slug) + '">' + esc(u.nume) + "</a>"; }).join("") + "</div>") + "</div></div>" +
      '<div class="sec fata" id="decizii">' + (A.length ? fata(A[0], [], ch, numeDe(A[0])).replace("Consiliul local din CJ ", "Consiliul Județean ") : TARA ? '<h2 class="l1">Ce hotărăsc județele</h2><div class="fata-c"><div class="art"><p>Drumurile județene, spitalele, muzeele și bugetul județului se hotărăsc la consiliul județean.</p><p>Alege județul tău și vezi hotărârile, ședințele și cine îl conduce.</p></div>' + ch + "</div>" : '<h2 class="l2">Strângem hotărârile din ' + esc(JN) + '</h2><div class="fata-c"><div class="art"><p>Apar aici pe măsură ce le găsim pe site-urile primăriilor.</p></div>' + ch + "</div>") + (A.length > 1 ? '<div class="trei">' + A.slice(1).map(function (h) { return mic(h, numeDe(h)); }).join("") + "</div>" : "") + "</div>" +
      '<div class="sec doua"><div class="st1">' + sedinteHtml(ED, nume) + proiecteHtml(N.proiecte || [], nume) + (TARA ? "" : misiuniHtml(U, mea)) + altiiHtml(TARA ? "" : JUD).replace("<h2>", '<h2 class="mare">') + '</div><div class="st2"><section class="dir" aria-labelledby="dir-h"><div><h2 id="dir-h">Ce poți face</h2><i id="d-par" hidden></i><i id="d-tax" hidden></i>' + (TARA ? "" : directie("#misiuni", "Fă cele cinci misiuni", "alegi localitatea și începi", 0)) + '<i id="d-ban" hidden></i>' + directie("#localitati", TARA ? "Alege consiliul" : CAP ? "Alege sectorul" : "Alege localitatea", pl(U.length, "instituție", TARA ? "instituții" : CAP ? "sectoare" : "localități"), 0) + directie("#clasament", "Compară cât publică fiecare", med == null ? "clasamentul transparenței" : "media e " + med + " din 100", 0) + directie("https://wa.me/?text=" + encodeURIComponent("Ce se hotărăște în " + (TARA ? "județe" : JN) + ": " + location.href.split("#")[0]), "Trimite ziarul unui vecin", "pe WhatsApp", 45, inFila()) + "</div></section>" + lat + "</div></div>" +
      '<div class="banda"><div class="sec"><h2 class="mare">Vrei toate datele? ' + pl(total, "hotărâre", "hotărâri") + ' din ' + pl(U.length, "loc", TARA ? "instituții" : CAP ? "sectoare" : "localități") + '</h2><a class="btn" href="#monitor">Deschide Monitorul</a><p>Scris automat din documentele publicate de ' + (TARA ? "consilii" : "primării") + ". Titlurile sunt scurtate; fiecare articol duce la hotărârea lui.</p></div></div></div>";
    function rl(h, t, n) { return '<a href="' + h + '"><span>' + t + '</span><span class="nr">' + n + "</span></a>"; }
    var MO = '<div id="v-monitor" hidden>' + scenaMica(titlu, TARA ? "Hotărârile consiliilor județene și ale Consiliului General" : pl(U.length, "localitate", CAP ? "sectoare" : "localități") + ", " + pl(total, "hotărâre", "hotărâri"), null) + '<div class="sec mon"><section class="dir" aria-labelledby="ce-h"><div><h2 id="ce-h">Ce cauți?</h2><nav aria-label="Secțiunile Monitorului">' + rl("#recente", "Hotărâri noi", nr(DD.length)) + rl("#altii", "Caută în toate", "") + (TARA ? "" : rl("#harta", "Harta", "")) + rl("#localitati", TARA ? "Consiliile" : CAP ? "Sectoarele" : "Localitățile", U.length) + rl("#clasament", "Clasamentul", cu.length) + (randCons(JC) ? rl("#judetean", CAP ? "Primăria Capitalei" : "Consiliul județean", "") : "") + '</nav></div></section><div class="corp"><section id="recente"></section>' + altiiHtml(TARA ? "" : JUD).replace('id="altii"', 'id="altii2"').replace(/alq/g, "alq2").replace(' class="mare"', "") +
      (TARA ? "" : '<section class="harta" id="harta"></section>') + '<section id="localitati"></section><section id="clasament"></section>' + (randCons(JC) ? '<section id="judetean">' + banda(randCons(JC)) + "</section>" : "") + '<div class="kpi">' + [[nr(U.length), TARA ? "instituții" : CAP ? "sectoare" : "localități"], [nr(total), "hotărâri găsite"], [nr(cu.length), "site-uri verificate"], med == null ? null : [med, "scorul mediu, din 100"]].filter(Boolean).map(function (k) { return "<div><b>" + k[0] + "</b><span>" + k[1] + "</span></div>"; }).join("") + '</div><p class="note">Actualizat la ' + zi(J.actualizat) + ". La fiecare localitate, un pătrățel e un an: plin, dacă am găsit hotărârile anului; deschis, doar câteva; gol, niciuna.</p></div></div></div>";
    app.innerHTML = ZI + MO;
    if (ED.length) calendar(ED, nume); stiriPorneste(); completeaza("", "");
    var mf = document.getElementById("misf"); if (mf) mf.addEventListener("submit", function (e) { e.preventDefault(); var l = document.getElementById("misl").value; if (l) location.href = adrMisiuni(l); });
    pH.then(function (H) { harta(document.getElementById("harta"), H, U); });

    (function () {   // hotărârile noi din tot județul, pe teme
      var S = document.getElementById("recente"), T = {}, te = "", cate = 15, L; if (!DD.length) return S.remove();
      DD.forEach(function (h) { h.te = tema(h); if (h.t) T[h.te] = (T[h.te] || 0) + 1; }); L = DD.filter(function (h) { return h.t; }); var TL = Object.keys(T).filter(function (k) { return k !== "Altele"; }).sort(function (a, b) { return T[b] - T[a]; }).slice(0, 7);
      S.innerHTML = '<h2>Hotărâri noi</h2><div class="fil" role="group" aria-label="Tema"></div><div class="ht"></div><div class="rand"><button type="button" class="btn2">Arată mai multe</button></div>'; var f = S.querySelector(".fil"), b = S.querySelector(".rand button");
      function arata() {
        var G = L.filter(function (h) { return !te || h.te === te; });
        f.innerHTML = [["", "Toate"]].concat(TL.map(function (k) { return [k, k]; })).map(function (x) { return '<button type="button" data-t="' + esc(x[0]) + '" aria-pressed="' + (x[0] === te) + '">' + esc(x[1]) + "</button>"; }).join("");
        S.querySelector(".ht").innerHTML = '<table class="tb hot"><thead><tr><th scope="col" style="width:23%">' + (TARA ? "Consiliul" : "Localitatea") + '</th><th scope="col" style="width:15%">Data</th><th scope="col">Despre ce e</th><th scope="col" style="width:18%">Tema</th></tr></thead><tbody>' + G.slice(0, cate).map(function (h) { return '<tr><th scope="row" style="white-space:normal"><a style="color:inherit" href="' + (TARA ? "https://" + esc(h.l) + ".accessinfo.ro/" + (h.l === "bucuresti" ? "" : "consiliul-judetean/") : legaturaLoc(h.l)) + '">' + esc(h.de) + "</a></th><td>" + (h.d ? cand(h.d) : h.an) + '</td><td><a href="' + h.a + '">' + esc(scurt(h)) + "</a></td><td>" + esc(h.te) + "</td></tr>"; }).join("") + "</tbody></table>";
        b.hidden = G.length <= cate;
      }
      f.addEventListener("click", function (e) { var x = e.target.closest("button"); if (x) { te = x.getAttribute("data-t"); cate = 15; arata(); } }); b.addEventListener("click", function () { cate += 30; arata(); }); arata();
    })();

    var S = document.getElementById("localitati"), tab = cat[0] ? cat[0][0] : "", ord = "nume", q2 = "";
    S.innerHTML = "<h2>" + (TARA ? "Toate consiliile" : CAP ? "Sectoarele" : "Toate localitățile") + '</h2><div class="cauta"><div><label for="fl">Caută după nume</label><input id="fl" type="search"></div><div><label for="ord">Ordonează după</label><select id="ord"><option value="nume">nume</option><option value="hcl">hotărâri găsite</option><option value="scor">transparență</option></select></div></div><div class="fil" role="group" aria-label="Felul localității"></div><div id="ul"></div>';
    function lista() {
      var f = S.querySelector(".fil"); f.hidden = cat.length < 2; f.innerHTML = cat.map(function (t) { return '<button type="button" data-t="' + t[0] + '" aria-pressed="' + (!q2 && t[0] === tab) + '">' + t[1] + " <small>" + t[2].length + "</small></button>"; }).join("");
      var L = (q2 ? U.filter(function (u) { return cheie(u.nume).indexOf(q2) >= 0; }) : (cat.filter(function (t) { return t[0] === tab; })[0] || [0, 0, U])[2]).slice().sort(ord === "scor" ? function (a, b) { return (b.scor == null ? -1 : b.scor) - (a.scor == null ? -1 : a.scor); } : ord === "hcl" ? function (a, b) { return (b.hcl || 0) - (a.hcl || 0); } : function (a, b) { return a.nume.localeCompare(b.nume, "ro"); });
      S.querySelector("#ul").innerHTML = L.length ? '<table class="tb uat"><thead><tr><th scope="col">' + (TARA ? "Consiliul" : "Localitatea") + '</th><th scope="col" class="an" style="width:28%">Anii cu hotărâri</th><th scope="col" class="dr" style="width:17%">Hotărâri</th><th scope="col" class="dr" style="width:16%">Nota</th></tr></thead><tbody>' + L.map(function (u) {
        return '<tr><td><span class="nm">' + (TARA ? '<img class="stc" loading="lazy" alt="" src="' + BAZA + "assets/embleme/" + esc(u.slug) + '.png">' : stemaLoc(u.slug, "stc")) + '<span><a href="' + legatura(u) + '">' + esc(u.nume) + "</a><small>" + (u.inrolat ? "monitor complet" : u.hcl ? esc(u.tip) : u.pierdut ? "căutăm adresa nouă a site-ului" : u.refuz ? "site-ul nu ne-a lăsat să-l citim" : u.site ? "nu am găsit hotărâri pe site" : "nu am găsit site-ul oficial") + '</small></span></span></td><td class="an">' + ani(u.ani) + '</td><td class="dr"><b>' + (u.hcl ? nr(u.hcl) : "") + '</b></td><td class="dr">' + scor(u) + "</td></tr>"; }).join("") + "</tbody></table>" : "<p>Nicio localitate cu acest nume în " + esc(JN) + ".</p>";
    }
    S.addEventListener("click", function (e) { var b = e.target.closest(".fil button"); if (b) { tab = b.getAttribute("data-t"); q2 = S.querySelector("#fl").value = ""; lista(); } });
    S.querySelector("#fl").addEventListener("input", function (e) { q2 = cheie(e.target.value).trim(); lista(); }); S.querySelector("#ord").addEventListener("change", function (e) { ord = e.target.value; lista(); }); lista();
    (function () {
      var K = document.getElementById("clasament"), L = cu.slice().sort(function (a, b) { return b.scor - a.scor || a.nume.localeCompare(b.nume, "ro"); }), fara = U.length - L.length, cate = 12;
      function arata() {
        K.innerHTML = "<h2>Clasamentul transparenței</h2>" + (!L.length ? '<p class="sub">Site-urile din ' + esc(JN) + " nu au fost încă verificate.</p>" : '<p class="sub">Cât publică fiecare ' + (TARA ? "consiliu" : "primărie") + ' din ce cere legea (Legea 544/2001, Legea 52/2003, Codul administrativ), verificat automat. „Nu am găsit” nu înseamnă sigur că documentul lipsește.' + (fara ? " " + pl(fara, "site nu a", "site-uri nu au") + " putut fi verificat" + (fara === 1 ? "" : "e") + " sau nu există." : "") + '</p><div class="cls">' +
          L.slice(0, cate).map(function (u, i) { return '<a href="' + VER + "#" + encodeURIComponent(u.slug) + '"><span class="l">' + (i + 1) + "</span><b>" + esc(u.nume) + '</b><span class="bara"><i style="width:' + u.scor + "%;background:" + (CULN[u.nota] || "#888") + '"></i></span>' + scor(u) + "</a>"; }).join("") + "</div>" + (L.length > cate ? '<div class="rand"><button type="button" class="btn2">Arată tot clasamentul</button></div>' : ""));
        var b = K.querySelector(".rand button"); if (b) b.addEventListener("click", function () { cate = 1e4; arata(); });
      }
      arata();
    })();
    var q = document.getElementById("q"), g = document.getElementById("sug");
    q.addEventListener("input", function () { var L = gasesteU(U, q.value); g.hidden = !q.value.trim(); g.innerHTML = L.map(function (u) { return '<li><a href="' + legatura(u) + '">' + (TARA ? "" : stemaLoc(u.slug, "stc")) + esc(u.nume) + "<small>" + esc(u.tip) + (u.hcl ? ", " + pl(u.hcl, "hotărâre", "hotărâri") : "") + "</small></a></li>"; }).join("") || '<li class="note">Nicio localitate cu acest nume în ' + esc(JN) + ".</li>"; });
    q.addEventListener("keydown", function (e) { var a = document.querySelector("#sug a"); if (e.key === "Enter" && a) location.href = a.href; });
    var ALIAS = { municipii: "municipiu", orase: "oraș", comune: "comună", sectoare: "sector", judetene: "consiliu județean", capitala: "primăria capitalei" };
    vederi(null, function (h) { if (h === "altii") h = "altii2"; if (ALIAS[h]) { tab = ALIAS[h]; lista(); h = "localitati"; } var e = h && document.getElementById(h); if (e) setTimeout(function () { e.scrollIntoView(); }, 0); });
  }
  function gasesteU(U, v) { var s = cheie(v).trim(); return !s ? [] : U.filter(function (u) { return cheie(u.nume).indexOf(s) >= 0; }).sort(function (x, y) { return cheie(x.nume).indexOf(s) - cheie(y.nume).indexOf(s) || (y.alegatori || 0) - (x.alegatori || 0); }).slice(0, 7); }

  // „Altă localitate”, în antet: localitățile din județ; restul țării, de pe prima pagină
  (function () {
    var f = document.getElementById("altl"), q = document.getElementById("alt"), l = document.getElementById("alt-l"), poz = -1; if (!f) return;
    function arata() {
      pJ.then(function (J) {
        var L = gasesteU((J && J.uat) || [], q.value); poz = -1; l.hidden = !q.value.trim(); q.setAttribute("aria-expanded", String(!l.hidden));
        l.innerHTML = L.slice(0, 6).map(function (u, i) { return '<li role="option" id="al' + i + '"><a tabindex="-1" href="' + (TARA ? "https://" + esc(u.slug) + ".accessinfo.ro/" : legaturaLoc(u.slug)) + '"><b>' + esc(u.nume) + "</b><span>" + esc(u.tip) + "</span></a></li>"; }).join("") + '<li role="option" id="al' + Math.min(6, L.length) + '"><a tabindex="-1" href="https://monitor.accessinfo.ro/?cauta=' + encodeURIComponent(q.value.trim()) + '"><b>Caută în toată țara</b><span>' + (L.length ? "" : "nu e în " + esc(TARA ? "listă" : JN)) + "</span></a></li>";
      }).catch(function () {});
    }
    if (window.matchMedia("(max-width:480px)").matches) q.placeholder = "Caută";
    q.addEventListener("input", arata);
    q.addEventListener("keydown", function (e) { var L = l.querySelectorAll("li"); if (e.key === "Escape") { l.hidden = true; return; } if ((e.key === "ArrowDown" || e.key === "ArrowUp") && L.length) { e.preventDefault(); poz = (poz + (e.key === "ArrowDown" ? 1 : -1) + L.length) % L.length; Array.prototype.forEach.call(L, function (x, i) { x.className = i === poz ? "al" : ""; }); q.setAttribute("aria-activedescendant", "al" + poz); } });
    f.addEventListener("submit", function (e) { e.preventDefault(); var a = l.querySelectorAll("a")[Math.max(0, poz)]; if (a) location.href = a.href; });
    document.addEventListener("click", function (e) { if (!e.target.closest("#altl")) l.hidden = true; });
  })();

  (CONS ? Promise.all([get("consiliu.json").then(cuStiri), pJ.catch(function () { return null; }), pC]).then(function (d) { localitate(d[0], d[1], d[2]); })
      .catch(function (e) { if (CAP) return pJ.then(function (J) { CONS = false; judet(J, null); }); throw e; })   // până se strâng datele primăriei generale: sectoarele
    : LOC ? Promise.all([get("loc/" + LOC + ".json").then(cuStiri).then(cuZona).then(cuVecini), pJ.catch(function () { return null; }), pV]).then(function (d) { localitate(d[0], d[1], null, d[2]); }) : Promise.all([pJ, TARA ? null : pC, get("noutati.json").catch(function () { return null; }), get("stiri/judet.json").catch(function () { return null; })]).then(function (d) { judet(d[0], d[1], d[2], (d[3] || {}).stiri); }))
    .catch(function () { app.innerHTML = '<div class="sec" style="padding-top:60px;padding-bottom:80px"><h1>' + esc(document.title.replace(" - AccessInfo", "")) + '</h1><p>Strângem acum datele acestei pagini. Le vei vedea aici după prima colectare.</p><a class="btn" href="https://monitor.accessinfo.ro/#judete">Alte județe</a></div>'; });
})();
