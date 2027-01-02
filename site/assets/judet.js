/* Paginile județelor și ale localităților: o singură aplicație, cu același meniu peste tot (Hotărâri, Bani, Consiliul, Implică-te).
   Fiecare hotărâre se citește în trei pași: ce s-a hotărât, ce înseamnă, ce poți face. Datele: date/judet.json și date/loc/<localitate>.json,
   scrise de monitor_colector/national.py. Designul: docs/DESIGN.md (assets/stil.css, judete/judet.html). */
(function () {
  "use strict";
  var B = document.body, BAZA = B.getAttribute("data-baza"), JUD = B.getAttribute("data-judet"), NUME = B.getAttribute("data-nume"), LOC = B.getAttribute("data-loc"), app = document.getElementById("app");
  var LEG = B.getAttribute("data-leg") || BAZA, COMPLET = B.getAttribute("data-monitor") || "";   // COMPLET: orașul are și monitor complet, la /detalii/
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
  var pH = fetch(BAZA + "assets/harti/" + (TARA ? "romania" : JUD) + ".json").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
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
  function numePeHarta(H, M) {   // numele municipiilor, apoi ale orașelor care încap fără să se suprapună
    var puse = [];
    return H.uat.filter(function (h) { var t = (M[h.s] || {}).tip; return t && t !== "comună"; }).sort(function (x, y) { return (M[y.s].tip === "municipiu") - (M[x.s].tip === "municipiu"); }).filter(function (h) {
      var m = M[h.s].tip !== "oraș", w = M[h.s].nume.length * (m ? 19 : 14.5) / 2 + 6, z = m ? 24 : 18;
      if (puse.some(function (p) { return Math.abs(p[0] - h.c[0]) < p[2] + w && Math.abs(p[1] - h.c[1]) < p[3] + z; })) return false;
      puse.push([h.c[0], h.c[1], w, z]); return true;
    });
  }
  function harta(loc, H, U) {
    if (!loc || !H) { if (loc) loc.remove(); return; }
    var M = {}, P = praguri(U), mod = U.some(function (u) { return u.hcl; }) ? "hcl" : "scor";
    U.forEach(function (u) { M[u.slug] = u; });
    function cul(u) { return mod === "scor" ? (u && u.scor != null ? CULN[u.nota] : GRI) : u && u.hcl ? treapta(u.hcl, P) : GRI; }
    function leg() {
      var L = mod === "scor" ? [["A", CULN.A], ["B", CULN.B], ["C", CULN.C], ["D", CULN.D], ["E", CULN.E]].map(function (x) { return [x[1], "nota " + x[0]]; }).concat([[GRI, "neverificat"]])
        : (P.length ? ALB.map(function (c, i) { return [c, i === 0 ? "sub " + nr(P[0]) : i === 4 ? "peste " + nr(P[3]) : nr(P[i - 1]) + " - " + nr(P[i])]; }) : [[ALB[2], "am găsit hotărâri"]]).concat([[GRI, "nu am găsit"]]);
      return '<ul class="leg2">' + L.map(function (x) { return '<li><i style="background:' + x[0] + '"></i>' + x[1] + "</li>"; }).join("") + "</ul>";
    }
    var nume = numePeHarta(H, M);
    loc.innerHTML = '<div class="hz"><svg viewBox="-12 -12 ' + (H.l + 24) + " " + (H.h + 24) + '" role="img" aria-label="Harta localităților din ' + esc(JN) + '">' +
      H.uat.map(function (h) { return '<a href="' + legaturaLoc(h.s) + '" tabindex="-1" data-s="' + esc(h.s) + '"><path d="' + h.d + '"/></a>'; }).join("") + '<path class="ct" d="' + H.contur + '"/>' +
      nume.map(function (h) { return '<text x="' + h.c[0] + '" y="' + h.c[1] + '"' + (M[h.s].tip === "oraș" ? "" : ' class="' + (CAP ? "m s" : "m") + '"') + ">" + esc(M[h.s].nume) + "</text>"; }).join("") + "</svg></div>" +
      '<div class="hd"><h2>' + (CAP ? "Harta sectoarelor" : "Harta județului") + '</h2><div class="hm" role="group" aria-label="Ce arată culorile"><button type="button" data-m="hcl">Hotărâri găsite</button><button type="button" data-m="scor">Transparența site-ului</button></div><div id="hl"></div>' +
      '<div class="hi" id="hi"></div><p class="note hs">Limitele: <a href="https://geo-spatial.org/" rel="noopener">geo-spatial.org</a>, date ANCPI și INS, <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ro" rel="noopener">CC BY-SA 4.0</a>.</p></div>';
    var info = loc.querySelector("#hi");
    function gol() { info.innerHTML = '<p class="note" style="margin:0">Apasă pe localitatea ta și se deschide monitorul ei.</p>'; }
    function picteaza() {
      Array.prototype.forEach.call(loc.querySelectorAll("a[data-s]"), function (a) { a.firstChild.setAttribute("fill", cul(M[a.getAttribute("data-s")])); });
      Array.prototype.forEach.call(loc.querySelectorAll("[data-m]"), function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-m") === mod)); });
      loc.querySelector("#hl").innerHTML = leg();
    }
    function arata(s) {
      var u = M[s]; if (!u) return gol();
      info.innerHTML = "<b>" + esc(u.nume) + '</b><span class="note">' + esc(u.tip) + "</span><p>" + (u.hcl ? pl(u.hcl, "hotărâre găsită", "hotărâri găsite") : u.refuz ? "Site-ul nu ne-a lăsat să-l citim." : "Nu am găsit hotărâri.") + "<br>" + (u.scor != null ? "Transparență: " + u.scor + " din 100, nota " + esc(u.nota) : "Site neverificat") + '</p><a href="' + legaturaLoc(s) + '">Deschide monitorul local</a>';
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

  function consiliulHtml(c, N, nrLoc) {   // zona consiliului județean: bandă pe toată lățimea, separată de primării (cerută de Luca la 2.01.2027)
    var A_ = BAZA + "consiliul-judetean/", H = pregateste(((N || {}).hcl || []).filter(function (x) { return !x[2] || x[2] <= AZI; }), ""), L = window.Ziar.alege(H, AZI, 4).filter(function (h) { return h.d ? h.d >= deAcum(240) : h.an >= +AZI.slice(0, 4) - 1; });
    L.forEach(function (h) { h.a = A_ + "#h/" + h.k; h.cj = true; });
    return '<section class="cjz" id="judetean" aria-labelledby="cj-h"><div class="sec"><div>' + stema("ste") + '<h2 id="cj-h">' + (CAP ? "Consiliul General al Capitalei" : "Consiliul Județean " + esc(NUME)) + '</h2><p class="cj-p">' + (CAP ? "Hotărăște pentru tot orașul: transportul public, căldura, spitalele, bulevardele mari." : "Hotărăște pentru tot județul: drumurile dintre localități, spitalele județene, muzeele, bugetul județului.") + "</p>" +
      '<p class="cj-c">' + (c.primar ? (CAP ? "Primar general: <b>" : "Președinte: <b>") + esc(c.primar) + "</b>" + (c.partid ? " (" + esc(c.partid) + ")" : "") + ". " : "") + (c.hcl ? MareInt(pl(c.hcl, "hotărâre găsită", "hotărâri găsite")) + "." : c.refuz ? "Site-ul nu ne-a lăsat să citim automat hotărârile." : "Hotărârile urmează.") + '</p><p class="mai"><a class="btn2" href="' + A_ + '">' + (c.hcl ? "Vezi tot ce a hotărât" : "Deschide pagina consiliului") + "</a></p></div>" +
      (L.length ? '<ul class="hl">' + L.map(function (h) { return rand(h); }).join("") + "</ul>" : "") + "</div></section>";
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
  // știrile: la sfârșitul paginii, primele șase; restul la cerere
  function stiriHtml(L, nume, titlu) {
    if (!L || !L.length) return "";
    var IM = L.filter(function (x) { return x.i >= 3 && String(x.d) >= deAcum(30); }).sort(function (a, b) { return b.i - a.i || (a.d < b.d ? 1 : -1); }).slice(0, 2);   // banii și deciziile comunității stau întâi
    L = IM.concat(L.filter(function (x) { return IM.indexOf(x) < 0; }));
    return '<section class="stiri sec" id="stiri" style="padding-top:50px;padding-bottom:60px"><h2 class="mare">' + titlu + '</h2><div class="stl">' + L.slice(0, 40).map(function (x, i) {
      return '<a class="sti" href="' + url(x.u) + '" rel="noopener nofollow" target="_blank"' + (i > 5 ? " hidden" : "") + "><b>" + esc(x.t) + "</b><span>" + (nume && (x.l || []).length ? "<em>" + (x.l.length > 2 ? esc(nume[x.l[0]] || "") + " și alte " + (x.l.length - 1) : x.l.map(function (k) { return esc(nume[k] || ""); }).filter(Boolean).join(", ")) + "</em>, " : "") + esc(x.s || "") + ", " + cand(String(x.d).slice(0, 10)) + "</span></a>";
    }).join("") + "</div>" + (L.length > 6 ? '<p class="mai"><button type="button" class="btn2">Arată mai multe știri</button></p>' : "") + '<p class="note">Titluri din presa locală și națională. Cele despre banii și deciziile comunității stau primele. Articolul se deschide pe site-ul publicației.</p></section>';
  }
  function stiriPorneste() { var b = document.querySelector("#stiri .btn2"); if (b) b.addEventListener("click", function () { Array.prototype.forEach.call(document.querySelectorAll("#stiri .sti"), function (x) { x.hidden = false; }); b.parentNode.remove(); }); }
  // calendarul: E = [{d, s, n, ora, u, pv}]; o zi cu hotărâri adoptate a fost zi de ședință
  var CJN = CAP ? "Consiliul General" : "Consiliul Județean";
  function randSed(e, nume) {
    var viit = e.d >= AZI, ce = e.ora ? "ora " + e.ora : e.n ? pl(e.n, "hotărâre", "hotărâri") : viit ? "ședință anunțată" : "ședință", h = e.cj ? BAZA + "consiliul-judetean/" : nume ? legaturaLoc(e.s) : url(e.u || e.pv || "");
    var c = "<span>" + (e.cj ? "<b>" + CJN + "</b>" : nume ? esc(nume[e.s] || e.s) : "Ședința consiliului") + "</span><small>" + ce + "</small>";
    return "<li>" + (h !== "#" ? '<a href="' + h + '"' + (nume ? "" : ' rel="noopener nofollow" target="_blank"') + ">" + c + "</a>" : "<span>" + c + "</span>") + "</li>";
  }
  function calendar(E0, nume) {   // pe pagina județului, butoanele aleg: toate, consiliul județean, consiliile locale
    var F = document.getElementById("calf"); if (F) F.addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; F.querySelectorAll("button").forEach(function (x) { x.setAttribute("aria-pressed", x === b); }); luna_(b.getAttribute("data-c")); });
    function luna_(c) { var E = E0.filter(function (e) { return !c || (c === "cj") === !!e.cj; }), m = document.getElementById("calm"); if (!m) return; var n = m.cloneNode(false); m.parentNode.replaceChild(n, m); if (E.length) calendarul(E, nume); }
    luna_("");
  }
  function calendarul(E, nume) {
    var m = document.getElementById("calm"), z = document.getElementById("calz");
    var P = {}; E.forEach(function (e) { (P[e.d] = P[e.d] || []).push(e); });
    var K = Object.keys(P).sort(), trec = K.filter(function (d) { return d <= AZI; }), viit = K.filter(function (d) { return d >= AZI; }), ales = viit[0] || trec[trec.length - 1], luna = ales.slice(0, 7), min = K[0].slice(0, 7), max = [K[K.length - 1].slice(0, 7), AZI.slice(0, 7)].sort()[1];
    function muta(l, n) { var d = new Date(+l.slice(0, 4), +l.slice(5) - 1 + n, 1); return d.getFullYear() + "-" + doi(d.getMonth() + 1); }
    function deseneaza() {
      var a = +luna.slice(0, 4), l = +luna.slice(5) - 1, n = new Date(a, l + 1, 0).getDate(), gol = (new Date(a, l, 1).getDay() + 6) % 7, h = "<tr>" + new Array(gol + 1).join("<td></td>");
      for (var i = 1; i <= n; i++) {
        var d = luna + "-" + doi(i), L = P[d];
        h += '<td class="' + (d === AZI ? "azi" : "") + '">' + (L ? '<button type="button" data-d="' + d + '" class="' + (d >= AZI ? "viit" : "") + (L.some(function (e) { return e.cj; }) ? " cj" : "") + '" aria-pressed="' + (d === ales) + '" aria-label="' + ziText(d) + ", " + pl(L.length, "ședință", "ședințe") + '">' + i + (nume && L.length > 1 ? "<small>" + L.length + "</small>" : "") + "</button>" : "<span>" + i + "</span>") + "</td>";
        if ((gol + i) % 7 === 0 && i < n) h += "</tr><tr>";
      }
      m.innerHTML = '<div class="calc"><button type="button" data-n="-1" aria-label="Luna dinainte"' + (luna <= min ? " disabled" : "") + ">‹</button><b>" + LUNI[l] + " " + a + '</b><button type="button" data-n="1" aria-label="Luna următoare"' + (luna >= max ? " disabled" : "") + '>›</button></div><table class="cal"><thead><tr>' + ["lu", "ma", "mi", "jo", "vi", "sâ", "du"].map(function (x) { return "<th>" + x + "</th>"; }).join("") + "</tr></thead><tbody>" + h + "</tr></tbody></table>";
      var L2 = P[ales] || [];
      z.innerHTML = "<h3>" + ziText(ales, true).replace(/^./, function (c) { return c.toUpperCase(); }) + "</h3><ul>" + L2.slice().sort(function (x, y) { return (y.cj || 0) - (x.cj || 0) || (y.n || 0) - (x.n || 0); }).map(function (e) { return randSed(e, nume); }).join("") + "</ul>";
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
  function scena(nume, sub, st, des, vreme) {
    return '<section class="scena"' + cer(des) + ">" + fundal(des) + '<div class="sc-z">' + (st || "") + indicator(nume, "<p>" + sub + (vreme ? '<span class="ziua">' + vreme.replace("<br>", ", ") + "</span>" : "") + "</p>") + (vreme ? '<p class="vr">' + vreme + "</p>" : "") + "</div></section>";
  }
  // capul paginilor de județ: harta, nu indicatorul (indicatorul e doar la localități)
  function erou(ce, nume, spune, jos) {
    return '<section class="erou jud"><div class="sec"><div><div class="cap-j">' + stema("") + '<h1' + (nume.length > 11 ? ' class="lung"' : "") + ">" + (ce ? '<span class="ce">' + ce + "</span> " : "") + "<span>" + esc(nume) + '</span></h1></div><p class="spune">' + spune + "</p>" + (jos || "") + '</div><div class="hartae" id="hsus"></div></div></section>';
  }
  function hartaSus(H, U, N, cuLeg) {
    var el = document.getElementById("hsus"), M = {}, n = {}, z = deAcum(30); if (!el) return; if (!H) return el.remove(); U.forEach(function (u) { M[u.slug] = u; });
    ((N || {}).sedinte || []).forEach(function (e) { if (e.n && e.d >= z && e.d <= AZI) n[e.s] = (n[e.s] || 0) + e.n; });
    window.Harta(el, { l: H.l, h: H.h, contur: H.contur, nume: TARA ? "Harta județelor" : "Harta localităților din " + JN, cifre: true, trepte: TARA ? [10, 30] : [5, 15], fara: !cuLeg, ce: "în ultimele 30 de zile", leg: "Hotărâri noi în ultimele 30 de zile", indemn: TARA ? "Apasă pe județul tău." : "Apasă pe localitatea ta.",
      parti: (H.uat || H.judete).map(function (h) { return { s: h.s, d: h.d, nume: (M[h.s] || {}).nume || h.s, n: cuLeg ? n[h.s] : 0, href: cuLeg ? (TARA ? "https://" + h.s + ".accessinfo.ro/" + (h.s === "bucuresti" ? "" : "consiliul-judetean/") : legaturaLoc(h.s)) : "" }; }),
      et: TARA || !cuLeg ? [] : numePeHarta(H, M).map(function (h) { return { s: "", x: h.c[0], y: h.c[1], t: M[h.s].nume, m: M[h.s].tip !== "oraș" }; }) });
  }
  function capPagina(t, sub) { return '<div class="sec capp"><h1>' + t + "</h1>" + (sub ? "<p>" + sub + "</p>" : "") + "</div>"; }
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
      return { k: k, nr: x[0], an: x[1], d: /^\d{4}-(0[1-9]|1[0-2])-([0-2]\d|3[01])$/.test(x[2] || "") ? x[2] : "", t: t, tk: window.Teme.din(t || String(x[3] || "")), brut: faraNume(String(x[3] || "").replace(/^\s*pdf:\s*/i, "")), u: x[4], loc: loc };
    });
  }
  function scurt(h) { return h.t ? window.Ziar.titlu(h.t, h.loc) : ""; }
  function intelesuri(t, n) { var T = window.Termeni; if (!T) return []; var K = T.gaseste(t, n); return T.L.filter(function (x) { return K.indexOf(x.k) >= 0; }).sort(function (a, b) { return K.indexOf(a.k) - K.indexOf(b.k); }); }
  function cine() { return CONS ? (CAP ? "Consiliul General" : "Consiliul județean") : "Consiliul local"; }
  function adr(h) { return h.a || "#h/" + h.k; }
  function ceInst() { return CONS && !CAP ? "consiliul" : "primăria"; }
  function pasi(L) { return '<ol class="drum">' + L.map(function (x, i) { return '<li><span class="nod" aria-hidden="true">' + (i + 1) + "</span><h3>" + x[0] + "</h3>" + x[1] + "</li>"; }).join("") + "</ol>"; }
  function alJudetului(h) { return h.cj || (CONS || TARA) && !CAP; }   // hotărârile consiliului județean nu se explică vorbind despre primărie
  function cuvinteDin(h, t, n) { var E = intelesuri(t, n); return alJudetului(h) ? E.filter(function (x) { return !/localit|primări|local[ăe]?\b/.test(x.r); }) : E; }
  function inseamna(h, n) { var t = h.t || h.brut, E = cuvinteDin(h, scurt(h) || t, n); if (!E.length) E = cuvinteDin(h, t, n); return E.length ? E.map(function (x) { return "<p><b>" + esc(MareInt(x.s || x.n)) + ".</b> " + esc(x.r) + "</p>"; }).join("") : "<p>" + esc(window.Ziar.inseamna(t, alJudetului(h))) + "</p>"; }
  function votata(h, H, deLa) {   // „Consiliul local a votat hotărârea pe 30 decembrie. Are numărul 169...”
    var f = deLa ? 0 : H.filter(function (x) { return h.d && x !== h && x.d === h.d; }).length;
    return (deLa ? (/^CJ /.test(deLa) ? "Consiliul Județean " + esc(deLa.slice(3)) : "Consiliul local din " + esc(deLa)) : cine()) + " a votat hotărârea " + (h.d ? cand(h.d).replace(/^(\d)/, "pe $1") : "în " + h.an) + ". Are numărul " + h.nr + (f ? ", iar în aceeași zi " + (f === 1 ? "a mai trecut una" : "au mai trecut alte " + nr(f)) : "") + ".";
  }
  function alineate(L) { return L.map(function (x) { return "<p>" + esc(x) + "</p>"; }).join(""); }
  function sumele(ar) { return (ar.cifre || []).length ? '<dl class="sume">' + ar.cifre.map(function (x) { return "<div><dt>" + esc(x[0]) + "</dt><dd>" + esc(x[1]) + "</dd></div>"; }).join("") + "</dl>" : ""; }
  function fata(h, H, deLa, et, ar) {   // hotărârea din față; deLa: numele localității, pe pagina județului sau când vine de la vecini
    var a = adr(h);
    return window.Ziar.fata({ et: et, t: ar ? (deLa && cheie(ar.t).indexOf(cheie(deLa)) < 0 ? deLa + ": " : "") + ar.t : (deLa ? deLa + ": " : "") + scurt(h), a: a, brut: h.t || h.brut, e: esentialul(h), ar: ar, nr: "Hotărârea nr. " + h.nr + " din " + (h.d ? dt(h.d).getDate() + " " + LUNI[dt(h.d).getMonth()] + " " + h.d.slice(0, 4) : h.an) + ", " + (deLa ? (/^CJ /.test(deLa) ? "Consiliul Județean " + esc(deLa.slice(3)) : "Consiliul Local " + esc(deLa)) : cine()),
      ins: ar ? alineate(ar.ins.slice(0, 1)) : inseamna(h, 1), face: (ar ? alineate(ar.fa.slice(0, 1)) : "<p>" + esc(window.Ziar.face(h.t)) + "</p>") + '<p class="ac"><a href="' + a + '/intreaba">Întreabă ' + ceInst() + "</a></p>" });
  }
  function dinFata(A, art) { var i = window.Ziar.inFata(A, esentialul, art); if (i) A.unshift(A.splice(i, 1)[0]); return A; }   // cea cu ceva concret trece prima
  var PE_SCURT = { taxe: "Taxe", salubritate: "Gunoi", drumuri: "Drumuri", scoli: "Școli", terenuri: "Terenuri", apa: "Apă", energie: "Iluminat", cultura: "Cultură, sport", social: "Sprijin social", personal: "Posturi" };
  function foaie(h) { return h.d ? '<span class="foi"><u>' + dt(h.d).getDate() + "</u><i>" + LUNI[dt(h.d).getMonth()].slice(0, 3) + "." + (h.d < deAcum(200) ? "<br>" + h.d.slice(0, 4) : "") + "</i></span>" : '<span class="foi an">' + h.an + "</span>"; }
  var ES = {}, ESC = {};   // ce scrie în hotărâri, pe localități și la consiliul județean (esential.json)
  function esentialul(h) { return h.cj || CONS ? ESC[JUD + "/" + h.nr + "-" + h.an] : ES[(h.l || LOC) + "/" + h.nr + "-" + h.an]; }
  function rand(h, deLa, scurta) {   // un rând: data, titlul pe înțeles, apoi ce înseamnă (pe prima pagină) sau tema și numărul (în lista întreagă)
    var x = !scurta && (cuvinteDin(h, scurt(h), 1)[0] || h.tk[0] && { r: window.Ziar.inseamna(h.t, alJudetului(h)) }), te = h.tk.map(function (k) { return PE_SCURT[k] || window.Teme.nume(k); }).join(", ").toLowerCase();
    return '<li><a class="r" href="' + adr(h) + '">' + foaie(h) + "<span><b>" + (deLa ? esc(deLa) + ": " : "") + esc(scurt(h) || h.brut) + "</b><small>" + (!scurta && esentialul(h) ? "„" + window.Ziar.marcat(esentialul(h).q[0].replace(/["„”“]/g, "’")) + "”" : x ? esc(x.r) : (te ? esc(MareInt(te)) + ", hotărârea " : "Hotărârea ") + h.nr) + "</small></span></a></li>";
  }
  var OM = '<svg viewBox="0 0 24 28" aria-hidden="true"><circle cx="12" cy="7" r="6"/><path d="M1 28c0-8 4-12 11-12s11 4 11 12z"/></svg>';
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
    return '<section id="calendar"><h2 class="mare">Ședințele ' + (TARA ? "consiliilor" : nume ? "din județ" : "consiliului") + "</h2>" + (nume ? '<p class="sub">Ședințele sunt publice: poți merge la oricare. Apasă pe o zi ca să vezi cine s-a întrunit și câte hotărâri a votat.</p>' : "") + (V.length ? '<div class="urm">' + V.slice(0, 6).map(function (e) {
      var d = dt(e.d), h = e.cj ? BAZA + "consiliul-judetean/" : nume ? legaturaLoc(e.s) : url(e.u || ""), corp = '<div class="foaie"><div><b>' + d.getDate() + "</b><i>" + LUNI[d.getMonth()].slice(0, 3) + ".</i></div></div><div><strong>" + (e.cj ? CJN : nume ? esc(nume[e.s] || e.s) : "Consiliul se întrunește") + "</strong><span>" + (e.d === AZI ? "azi" : e.d === deAcum(-1) ? "mâine" : ZILE[d.getDay()]) + (e.ora ? ", ora " + e.ora : "") + "</span></div>";
      return h !== "#" ? '<a class="sed" href="' + h + '">' + corp + "</a>" : '<div class="sed">' + corp + "</div>";
    }).join("") + "</div>" : '<p class="sub">Nu am găsit ședințe anunțate pentru zilele următoare. Mai jos sunt cele ținute.</p>') + (E.some(function (e) { return e.cj; }) ? '<div class="fil" id="calf" role="group" aria-label="Ale cui ședințe">' + [["", "Toate"], ["cj", CJN], ["cl", CAP ? "Sectoarele" : "Consiliile locale"]].map(function (x) { return '<button type="button" data-c="' + x[0] + '" aria-pressed="' + !x[0] + '">' + x[1] + "</button>"; }).join("") + "</div>" : "") + '<div class="calg"><div id="calm"></div><div class="zid" id="calz" aria-live="polite"></div></div>' + (nume ? '<ul class="calx"><li><i></i>ședință ținută</li><li><i class="viit"></i>urmează</li>' + (E.some(function (e) { return e.cj; }) ? '<li><i class="cj"></i>' + CJN + "</li>" : "") + "<li>Cifra mică: câte consilii s-au întrunit</li></ul>" : "") + "</section>";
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
    function pune(id, h) { Array.prototype.forEach.call(document.querySelectorAll('[data-d="' + id + '"]'), function (e) { e.outerHTML = h; }); }
    get("propuneri.json").then(function (T) {
      var V = [], L = T.loc || {}; Object.keys(L).forEach(function (k) { if (!slug || k === slug) L[k].forEach(function (x) { if (x[0] && x[0] >= AZI && !x[6]) V.push([x[0], k]); }); }); if (!V.length) return; V.sort();
      pune("par", directie(N + "participa/" + (slug ? sq : V.every(function (x) { return x[1] === V[0][1]; }) ? "?judet=" + encodeURIComponent(JUD) + "&amp;loc=" + encodeURIComponent(V[0][1]) : "#toate"), V.length === 1 ? "Un proiect așteaptă părerea ta" : pl(V.length, "proiect", "proiecte") + " așteaptă părerea ta", (V.length === 1 ? "până pe " : "primul termen: ") + ziText(V[0][0]), -90));
    }).catch(function () {});
    var l = new Date().getMonth();
    if (!CAP && !TARA && (l < 4 || l > 9)) get("taxe.json").then(function (T) {
      var x = slug && T.loc[slug], L = Object.keys(T.loc).map(function (k) { return T.loc[k]; }), v = L.filter(function (y) { return y.s === "votat"; }).length; if (slug ? !x : !v) return;
      pune("tax", directie(N + "taxe/" + (slug ? sq : "?judet=" + encodeURIComponent(JUD)), "Cât plătești în " + T.an + "?", slug ? (x.s === "votat" ? "taxele sunt votate; compară cu alte localități" : x.s === "proiect" ? "taxele sunt în proiect; compară cu alte localități" : "casa și mașina, față de alte localități") : "casa și mașina, în localitățile din județ", -45));
    }).catch(function () {});
    if (TARA || CONS) return;
    get("finantari.json").then(function (F) {
      var S = document.getElementById("santier"), M = document.getElementById("bani-l"), P = slug ? (F[slug] || {}).p || [] : [];
      if (!slug) return get("bani.json").then(function (X) { var t = 0, c = 0; Object.keys(X).forEach(function (k) { t += X[k][0]; c += X[k][1]; }); if (c) pune("ban", directie(N + "bani/", MareInt(leu(t)), "atrași de primării din 2021 încoace", 0)); });
      if (!P.length) return;
      function bare(L) { return '<ul class="sant">' + L.map(function (p) { var g = p[7] === "f" ? 1 : p[6] || 0; return "<li><b>" + lucrare(p[3]) + '</b><i aria-hidden="true"' + (g ? "" : ' style="visibility:hidden"') + '><u style="width:' + Math.round(100 * g) + '%"></u></i><span>' + stadiu(p) + "</span></li>"; }).join("") + "</ul>"; }
      var A = P.filter(function (p) { return p[0] !== "afm" && p[7] !== "a" && p[9] !== 2; }).sort(function (a, b) { return (a[7] === "f") - (b[7] === "f") || b[5] - a[5]; }), t = P.reduce(function (s, p) { return s + (/^(saligny|pnrr|ue)$/.test(p[0]) && p[7] !== "a" && !p[9] ? p[5] : 0); }, 0);
      if (S && A.length) { S.hidden = false; S.innerHTML = '<h2 class="mare">Pe ce se duc banii</h2><p class="sub">Lucrări plătite de la stat și din fonduri europene, bani pe care primăria nu trebuie să îi dea înapoi.</p>' + bare(A.slice(0, 3)) + '<p class="mai"><a href="' + (COMPLET ? N + "bani/" + sq : "#bani") + '">Toate lucrările și sumele</a></p>'; }
      if (M) M.innerHTML = (t ? '<p class="sub">' + MareInt(leu(t)) + " în contracte semnate din 2021 încoace prin Anghel Saligny, PNRR și fonduri europene. Sunt bani pe care primăria nu trebuie să îi dea înapoi." + (P.some(function (p) { return p[0] === "pndl" || p[0] === "afm"; }) ? " În tabel sunt și celelalte programe." : "") + "</p>" : "") + '<div class="tb2"><table class="tb"><thead><tr><th scope="col" style="width:48%">Lucrarea</th><th scope="col" style="width:20%">Din ce bani</th><th scope="col" style="width:18%">Stadiul</th><th scope="col" style="text-align:right">Suma</th></tr></thead><tbody>' +
        P.slice().sort(function (a, b) { return b[5] - a[5]; }).slice(0, 20).map(function (p) { return '<tr><th scope="row">' + lucrare(p[3]) + "</th><td>" + PROG[p[0]] + (p[8] && p[0] !== "afm" ? ", " + p[8] : "") + "</td><td>" + MareInt(stadiu(p)) + '</td><td style="text-align:right;font-weight:800">' + (p[5] ? leu(p[5]).replace(" de lei", " lei").replace(" milioane", " mil.").replace(" de mil.", " mil.") : "") + "</td></tr>"; }).join("") + "</tbody></table></div>";
    }).catch(function () {});
  }

  /* ---------- secțiunile: #hotarari, #bani, #consiliul, #implica și #h/<număr>-<an>[/intreaba]; adresele vechi (#ziar, #monitor, #hcl...) duc la locul lor ---------- */
  function vederi(RUTE, deschide, dupa) {
    var V = {}, acum = "", pozitie = {}, T0 = document.title, M = document.querySelectorAll("nav.meniu a"); Array.prototype.forEach.call(app.querySelectorAll("[data-v]"), function (e) { V[e.getAttribute("data-v")] = e; });
    function ruta(prima) {
      var h = "", v, t = null; try { h = decodeURIComponent(location.hash.slice(1)); } catch (e) {}
      if (h.indexOf("h/") === 0) { v = V.doc && deschide(h.slice(2).replace(/\/intreaba$/, "")) ? "doc" : "hotarari"; if (v === "doc" && /\/intreaba$/.test(h)) t = document.getElementById("cere"); }
      else if (!h || h === "acasa") v = "acasa";
      else if (RUTE[h]) { v = RUTE[h][0]; t = RUTE[h][1] && document.getElementById(RUTE[h][1]); }
      else if (V[h]) v = h;
      else { t = document.getElementById(h); var c = t && t.closest("[data-v]"); v = c ? c.getAttribute("data-v") : COMPLET ? "" : "acasa"; }
      if (!V[v]) { if (COMPLET) { location.replace(COMPLET + "#" + ({ hotarari: "consiliu/hcl", bani: "bani", consiliul: "consiliu" }[v || h] || h)); return; } v = "acasa"; }
      if (acum) pozitie[acum] = window.pageYOffset;
      var alta = acum !== v; acum = v;
      Object.keys(V).forEach(function (k) { V[k].hidden = k !== v; });
      Array.prototype.forEach.call(M, function (a) { var m = a.getAttribute("data-m"); if (m === v || v === "doc" && m === "hotarari") a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
      if (v !== "doc") document.title = (v === "acasa" ? "" : V[v].querySelector("h1").textContent + ", ") + T0;
      if (dupa) dupa(v, h);
      if (t && V[v].contains(t)) t.scrollIntoView(); else if (!prima && (alta || v === "doc" || !h || V[h])) window.scrollTo(0, h && V[h] || h.indexOf("h/") === 0 ? 0 : pozitie[v] || 0);
    }
    window.addEventListener("hashchange", function () { ruta(false); }); ruta(true);
  }

  // ---------- o hotărâre, în detaliu ----------
  function documentul(k, H, R, unde, pv) {
    var h = H.filter(function (x) { return x.k === k; })[0], D = document.getElementById("v-doc"); if (!h) return false;
    var ar = (R.art || {})[k], t = ar ? ar.t : scurt(h) || "Hotărârea " + h.nr + " din " + h.an, E = intelesuri(h.t || h.brut, 2), Q = window.Ziar.cauta(h.t || h.brut), fr = h.d ? H.filter(function (x) { return x !== h && x.d === h.d; }) : [], te = window.Teme.din(h.t || h.brut)[0], as = te ? H.filter(function (x) { return x !== h && x.d !== h.d && x.t && window.Teme.din(x.t)[0] === te; }).sort(function (a, b) { return a.d < b.d ? 1 : -1; }).slice(0, 5) : [], p = pv[h.d];
    document.title = t + ", " + R.nume + " - AccessInfo";
    var cerere = "Către " + (CONS ? R.nume : "Primăria " + R.nume) + "\n\nBună ziua,\n\nÎn legătură cu Hotărârea nr. " + h.nr + " din " + (h.d ? zi(h.d) : h.an) + (h.t ? " (" + t.replace(/…$/, "") + ")" : "") + ", vă rog să îmi spuneți:\n" + Q.map(function (q, i) { return (i + 1) + ". " + q.charAt(0).toLocaleLowerCase("ro") + q.slice(1) + ";"; }).join("\n").replace(/;$/, ".") + "\n\nCer aceste informații în temeiul Legii nr. 544/2001 privind liberul acces la informațiile de interes public. Vă rog să îmi răspundeți pe e-mail, la adresa de la care scriu.\n\nNumele și prenumele: \nAdresa: \nData: " + zi(AZI), L = COMPLET ? COMPLET + "#consiliu/hcl" : "#hotarari";
    D.innerHTML = '<div class="sec cap1"><a class="inapoi" href="' + L + '">Toate hotărârile din ' + esc(R.nume) + '</a><h1 class="' + (t.length > 78 ? "lung" : "") + '">' + esc(t) + '</h1><p class="nrh">Hotărârea nr. ' + h.nr + " din " + (h.d ? dt(h.d).getDate() + " " + LUNI[dt(h.d).getMonth()] + " " + h.d.slice(0, 4) : h.an) + "</p>" + (h.t && h.t.length > t.length + 4 ? '<p class="ofic">Titlul din document: ' + esc(h.t) + "</p>" : !h.t ? '<p class="ofic">Titlul de pe site nu spune despre ce e. Obiectul ei e scris în document.</p>' : "") + pasi([
      ["Ce s-a hotărât", (ar ? alineate(ar.hot) + sumele(ar) : esentialul(h) ? '<div class="cit">' + esentialul(h).q.map(function (q) { return "<p>„" + window.Ziar.marcat(q.replace(/["„”“]/g, "’")) + "”</p>"; }).join("") + "</div>" : "") + "<p>" + votata(h, H, "") + "</p><p>" + (p ? 'Cum s-a discutat și cum s-a votat scrie în <a href="' + url(p) + '" rel="noopener nofollow" target="_blank">procesul-verbal al ședinței</a>.' : "Cum a votat fiecare consilier scrie în procesul-verbal al ședinței. Încă nu l-am găsit pe site.") + '</p><p class="ac"><a class="btn" href="' + url(h.u) + '" rel="noopener nofollow" target="_blank">Deschide documentul</a></p>'],
      ["Ce înseamnă", (ar ? alineate(ar.ins) : inseamna(h, 2)) + "<p>Caută în document:</p><ul class=\"cau\">" + Q.map(function (q) { return "<li>" + esc(q) + "</li>"; }).join("") + '</ul><p class="ac"><a href="https://monitor.accessinfo.ro/invata/#cuvinte">Cuvintele grele, explicate</a></p>'],
      ["Ce poți face", (ar ? alineate(ar.fa) : "<p>" + esc(window.Ziar.face(h.t || h.brut)) + "</p>") + '<p class="ac"><a class="btn" href="#h/' + k + '/intreaba">Întreabă ' + ceInst() + '</a></p><p class="ac"><a href="https://wa.me/?text=' + encodeURIComponent(R.nume + ": " + t + " " + location.href.replace(/\/intreaba$/, "")) + '"' + inFila() + ">Trimite hotărârea unui vecin</a></p>"]]) + (ar ? '<p class="sub semnat">Explicația e scrisă de AccessInfo din textul hotărârii și verificată înainte de publicare. Valoare oficială are doar documentul.</p>' : "") + "</div>" +
      '<div class="fond2" style="margin:0"><div class="sec jos1"><section id="cere" class="cer"><h2>Întreabă ' + ceInst() + '</h2><p class="sub">Textul e gata. Adaugă numele tău și trimite-l pe e-mail. ' + (CONS && !CAP ? "Consiliul" : "Primăria") + ' răspunde în 10 zile sau, dacă te anunță că are nevoie de mai mult, în cel mult 30.</p><textarea aria-label="Întrebarea ta">' + esc(cerere) + '</textarea><div class="rand"><button type="button" class="btn2 cop">Copiază textul</button></div></section>' +
      (fr.length ? "<section><h2>Votate în aceeași zi</h2><ul class=\"hl\">" + fr.slice(0, 6).map(function (x) { return rand(x, "", 1); }).join("") + "</ul>" + (fr.length > 6 ? '<p class="mai"><a href="' + L + '">Vezi toate hotărârile</a></p>' : "") + "</section>" : "") + (as.length ? "<section><h2>Alte hotărâri despre " + esc(window.Teme.nume(te).toLocaleLowerCase("ro")) + '</h2><ul class="hl">' + as.map(function (x) { return rand(x, "", 1); }).join("") + "</ul></section>" : "") + "</div></div>";
    copiaza(D);
    return true;
  }
  function copiaza(D) {
    var c = D.querySelector(".cop"); if (c) c.addEventListener("click", function () { var a = D.querySelector(".cer textarea"); function gata() { c.textContent = "Copiat"; } if (navigator.clipboard) navigator.clipboard.writeText(a.value).then(gata, function () { a.select(); }); else { a.select(); document.execCommand("copy"); gata(); } });
  }

  // știrile din presa locală (monitor_colector/presa.py)
  function cuArticole(R) { return get("articole.json").then(function (A) { R.art = {}; Object.keys(A).forEach(function (k) { var p = k.split("/"); if (p[0] === LOC) R.art[p[1]] = A[k]; }); return R; }, function () { return R; }); }   // doar cele aprobate (docs/ARTICOLE.md)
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
    // în față: hotărârile de aici; fără ele, ce știm despre site și ce s-a hotărât la vecini
    var A = window.Ziar.alege(H, AZI, 6), VEC = [], F, anN = H.length ? H[0].an : 0, anA = +AZI.slice(0, 4);
    if (A.length && (A[0].d ? A[0].d < deAcum(240) : A[0].an < anA - 1)) A = [];   // o hotărâre veche nu e noutate
    if (!A.length && R.vecini) VEC = window.Ziar.alege(R.vecini.map(function (x) { var h = pregateste([[x[2], x[3], x[0], x[4], x[5]]], NJ[x[1]] || "")[0]; h.a = legaturaLoc(x[1]) + "#h/" + h.nr + "-" + h.an; h.l = x[1]; h.de = NJ[x[1]] || x[1]; return h; }), AZI, 5);
    var cuA = R.art ? H.filter(function (x) { return R.art[x.k] && x.d && x.d >= deAcum(120); }).sort(function (a, b) { return a.d < b.d ? 1 : -1; })[0] : null;   // una explicată de noi trece în față
    if (cuA) A = [cuA].concat(A.filter(function (x) { return x !== cuA && x.k !== cuA.k; })).slice(0, 6); else if (A.length) A = dinFata(A.filter(function (x) { return x.d ? x.d >= deAcum(400) : x.an >= anA - 1; }));   // „recente” înseamnă cel mult un an
    F = noi(R) + (A.length ? fata(A[0], H, "", cuA ? "Hotărâre nouă, explicată de noi" : A[0].d && A[0].d < deAcum(60) ? "Cea mai nouă hotărâre găsită" : "Hotărâre nouă", cuA ? R.art[cuA.k] : null) : putin(R, H, anN, anA, prim));
    var F5 = pasaport()[JUD + "/" + LOC] || {}, nm = Object.keys(F5).length, HREF = COMPLET ? COMPLET + "#consiliu/hcl" : "#hotarari", CONSL = COMPLET ? COMPLET + "#consiliu" : "#consiliul", KEY = "#" + encodeURIComponent(slugR);
    var dM = CONS ? "" : directie(esc(adrMisiuni(LOC)), "Fă cele cinci misiuni", nm ? "ai făcut " + (nm > 4 ? "toate cinci" : nm + " din cinci") : "câteva minute fiecare", 0), dS = directie(COMPLET ? COMPLET + "#consiliu/sedinte" : EV.length ? "#calendar" : "#consiliul", "Mergi la o ședință", "sunt publice; vezi când se întrunesc", 0),
      dN = directie(VER + KEY, "Vezi ce publică " + prim, u.scor != null ? u.scor + " din 100, nota " + esc(u.nota) : "verifică site-ul", 0), dI = CONS ? "" : directie("https://monitor.accessinfo.ro/invata/?judet=" + encodeURIComponent(JUD) + "&amp;loc=" + encodeURIComponent(LOC), "Învață cum se hotărăște", "zece întrebări și un test, pe cazul tău", 0),
      dW = directie("https://wa.me/?text=" + encodeURIComponent("Ce se hotărăște la " + R.nume + ": " + location.href.split("#")[0]), "Trimite pagina unui vecin", "pe WhatsApp", 45, inFila()), SL = '<i data-d="par" hidden></i>' + (CONS ? "" : '<i data-d="tax" hidden></i>');
    var US = EV.filter(function (e) { return e.d >= AZI; }).sort(function (a, b) { return a.d < b.d ? -1 : 1; })[0], UL = EV.filter(function (e) { return e.d < AZI; }).sort(function (a, b) { return a.d < b.d ? 1 : -1; })[0], sef = CONS ? (CAP ? "primarul general" : "președintele consiliului") : "primarul";
    var CINE = '<section class="cine"><h2 class="mare">Cine hotărăște</h2>' + (tot ? '<div class="oameni' + (tot > 27 ? " m" : "") + '" role="img" aria-label="' + pl(tot, "consilier", "consilieri") + '">' + new Array(tot + 1).join(OM) + "</div>" : "") + "<p>" + (tot ? pl(tot, "consilier", "consilieri") + (CONS ? (CAP ? " generali votează" : " județeni votează") : " locali votează") : MareInt(cine()) + " votează") + " hotărârile, iar " + sef + " le pune în aplicare.</p><p>" + (US ? "Se întrunesc <b>" + (US.d === AZI ? "azi" : US.d === deAcum(-1) ? "mâine" : ziText(US.d, true)) + (US.ora ? ", la ora " + US.ora : "") + "</b>. Ședința e publică, poți merge." : UL ? "Ultima ședință găsită a fost " + cand(UL.d).replace(/^(\d)/, "pe $1") + ". Următoarea nu e anunțată încă." : "Ședințele sunt publice, poți merge la oricare.") + "</p>" + (US ? '<p><button type="button" class="btn2" id="ics">Pune ședința în calendar</button></p>' : "") + '<p class="mai"><a href="' + CONSL + '">Vezi consilierii și ședințele</a></p></section>';
    var sub = CONS ? (CAP ? "Consiliul General și primarul general" : 'administrația <a href="' + esc(SUS) + '">' + esc(JN).replace("județul", "județului") + "</a>") : esc(R.tip) + (CAP ? ', <a href="' + esc(SUS) + '">București</a>' : ', <a href="' + esc(SUS) + '">' + esc(JN) + "</a>");
    var SB = (CONS || CAP ? R.nume : R.nume + ", " + JN), TM = subiecte(H);
    var ACASA = '<div data-v="acasa">' + (CONS && !CAP ? erou("Consiliul Județean", NUME, MareInt(sub) + ". Hotărăște bugetul județului, drumurile județene, spitalele și muzeele județene.") : scena(R.nume, sub, st, des, VZ)) + (SECT.length ? '<div class="cautare"><div class="sec"><label>Alege sectorul</label><div class="repede">' + SECT.map(function (x) { return '<a href="' + legaturaLoc(x.slug) + '">' + esc(x.nume) + "</a>"; }).join("") + "</div></div></div>" : "") +
      (H.length ? '<form class="cautare" id="afla" role="search"><div class="sec"><label for="aflaq">Ce vrei să afli?</label><div class="ci"><input class="camp" id="aflaq" type="search" autocomplete="off" maxlength="80" placeholder="gunoi, taxe, o stradă"></div><button class="btn3">Caută</button>' + (TM.length ? '<div class="repede">' + TM.slice(0, 6).map(function (x) { return '<a href="' + HREF + '" data-t="' + x[0] + '">' + x[1] + "</a>"; }).join("") + "</div>" : "") + "</div></form>" : "") +
      '<div class="sec fata" id="decizii">' + F + "</div>" +
      '<div class="sec doua"><div class="st1">' + (A.length > 1 ? '<section id="alte"><h2 class="mare">Alte hotărâri recente</h2><ul class="hl">' + A.slice(1).sort(function (a, b) { return a.d < b.d ? 1 : a.d > b.d ? -1 : b.nr - a.nr; }).map(function (h) { return rand(h); }).join("") + "</ul></section>" : VEC.length ? '<section id="alte"><h2 class="mare">Ce s-a hotărât aproape de tine</h2><ul class="hl">' + VEC.map(function (h) { return rand(h, h.de); }).join("") + "</ul></section>" : "") + (H.length > 1 && (A.length || VEC.length) ? '<p class="mai" style="margin-top:-28px"><a class="btn2" href="' + HREF + '">Vezi toate cele ' + pl(H.length, "hotărâre", "hotărâri") + "</a></p>" : "") + '</div><div class="st2"><section class="' + (CONS && !CAP ? "pasi-i" : "dir") + ' scurt" aria-labelledby="dir-h"><div><h2 id="dir-h">Implică-te, începe de aici</h2>' + SL + dM + dS + dN + '<p class="tot"><a href="#implica">Toate felurile de a te implica</a></p></div></section></div></div>' +
      '<div class="fond2"><div class="sec doua"><div class="st1" id="st-bani"><section id="santier" hidden></section></div><div class="st2">' + CINE + "</div></div></div>" + lat + "</div>";

    function unice(L) { var v = {}; return (L || []).slice().sort(function (a, b) { return (b[0] || "") < (a[0] || "") ? -1 : 1; }).filter(function (y) { var k = (y[0] || "") + cheie(y[1]).replace(/[^a-z0-9]/g, ""); return v[k] ? false : (v[k] = 1); }); }   // același document, prins cu două adrese
    var L2 = [["pv", "Procese-verbale", unice(R.pv)], ["proiecte", "Proiecte de hotărâre", unice(R.proiecte).filter(function (y) { return cheie(y[1]).replace(/proiecte?|de|hotarare|hotarari|referat|aprobare|raport|docx?|pdf|nr|[^a-z]/g, "").length > 7; })], ["grupe", "Alte documente cu hotărâri", unice(R.grupe)]].filter(function (x) { return (x[2] || []).length; }), ANI = Object.keys(R.hcl_pe_ani || {}).sort().reverse();
    function are(k) { return L2.some(function (x) { return x[0] === k; }); }
    var NOTA = '<p class="note">' + (R.actualizat ? "Citit de pe site la " + zi(R.actualizat) + ". " : "") + "Numărul, data și titlul sunt scoase automat din paginile primăriei sau, unde lipsesc, din primele rânduri ale documentului, așa că pot avea greșeli de citire. Documentul original e cel de pe site.</p>";
    var HOT = COMPLET ? "" : '<div data-v="hotarari" hidden>' + capPagina("Hotărâri", esc(SB)) + '<div class="sec sect"><section id="hcl"></section>' + (are("grupe") ? '<section id="grupe"></section>' : "") + (are("proiecte") ? '<section id="proiecte"></section>' : "") + altadata(H) + altiiHtml() + NOTA + "</div></div>";
    var BANI = COMPLET || CONS ? "" : '<div data-v="bani" hidden>' + capPagina("Bani", esc(SB)) + '<div class="sec sect"><section id="bani-s"><h2>Lucrări și bani atrași</h2><div id="bani-l"><p class="sub">Nu am găsit ' + (CAP ? "sectorul" : "localitatea") + " în listele publice ale programelor Anghel Saligny, PNRR, PNDL, Fondul pentru mediu și fonduri europene 2021-2027. Nu înseamnă sigur că nu a cerut: cele mai multe liste arată doar cererile aprobate.</p></div>" + '<p class="ac"><a class="btn" href="https://monitor.accessinfo.ro/bani/?judet=' + encodeURIComponent(JUD) + "&amp;loc=" + encodeURIComponent(LOC) + '">La ce programe mai putea cere bani</a></p></section>' + buget(H) + "</div></div>";
    var CONSI = COMPLET ? "" : '<div data-v="consiliul" hidden>' + capPagina(CONS ? (CAP ? "Consiliul General" : "Consiliul județean") : "Consiliul local", esc(SB) + (R.site && !R.pierdut ? ', <a href="' + url(R.site) + '" rel="noopener nofollow" target="_blank">' + esc(gazda) + "</a>" : "")) + '<div class="sec sect">' + (sedinteHtml(EV, null) || '<section id="calendar"><h2>Ședințe</h2><p class="sub">Nu am găsit pe site date de ședință pe care să le putem citi. Ședințele sunt publice: întreabă la primărie când e următoarea.</p></section>') + '<div class="per">' + (tot || R.primar_2024 || (R.voturi_2024 || []).length ? '<section id="consiliu"><h2>' + (CONS ? "Conducerea aleasă" : "Cine votează pentru tine") + "</h2>" + (tot ? '<p class="sub">' + pl(tot, "consilier ales", "consilieri aleși") + " pe 9 iunie 2024. Bugetul trece cu cel puțin " + (Math.floor(tot / 2) + 1) + ' voturi.</p><div class="locuri" aria-hidden="true">' + C.map(function (p) { return new Array(p[1] + 1).join('<i style="background:' + culp(p[0]) + '"></i>'); }).join("") + '</div><ul class="leg2">' + C.map(function (p) { return '<li><i style="background:' + culp(p[0]) + '"></i>' + esc(p[0]) + " " + p[1] + "</li>"; }).join("") + "</ul>" : "") +
        (R.primar_2024 ? '<p style="margin:14px 0 0">' + (CONS ? (CAP ? "Primar general" : "Președinte") : "Primar") + ": <b>" + esc(R.primar_2024) + "</b>" + (R.partid_primar ? " (" + esc(R.partid_primar) + ")" : "") + (R.ales_la ? ", ales la " + esc(R.ales_la) : "") + "</p>" : "") + ((R.voturi_2024 || []).length ? '<p style="margin:14px 0 0">Voturile pentru ' + (CAP ? "Consiliul General" : "consiliul județean") + ', 9 iunie 2024:</p><div class="pr">' + R.voturi_2024.map(function (v) { return "<span>" + esc(v[0]) + "</span><span>" + String(v[1]).replace(".", ",") + '%</span><span class="b"><i style="width:' + v[1] + "%;background:" + culp(v[0]) + '"></i></span>'; }).join("") + "</div>" : "") + '<p class="note">Între timp pot fi schimbări.</p></section>' : "") +
      '<section id="nota"><h2>Cât publică ' + prim + "</h2>" + (u.scor != null ? '<p class="cifra">' + u.scor + " <small>din 100, nota " + esc(u.nota) + "</small></p><p>" + (u.loc ? "Locul " + u.loc + (CONS ? " între consiliile județene. " : " în " + esc(JN) + ". ") : "") + 'Nota arată ce am găsit automat pe site, din ce cere legea.</p><p><a href="' + VER + KEY + '"><b>Ce lipsește și cum îl ceri</b></a></p>' : "<p>" + (R.site ? "Site-ul nu a putut fi verificat automat." : 'Nu am găsit site-ul oficial. Dacă îl știi, <a href="https://monitor.accessinfo.ro/despre/#contact">scrie-ne</a>.') + "</p>") + "</section>" + (CONS && CAP ? "" : '<section class="rp" id="reper"></section>') + "</div>" + (are("pv") ? '<section id="pv"></section>' : "") + NOTA + "</div></div>";
    var SEC6 = SECT.length ? '<div data-v="localitati" hidden>' + capPagina("Sectoare", "București") + '<div class="sec sect"><section class="harta" id="harta"></section></div></div>' : "";
    var IMPL = '<div data-v="implica" hidden>' + capPagina("Implică-te", esc(SB)) + '<div class="sec doua"><div class="st1">' + (A.length ? "" : cerereLista(R, anA)) + (CONS ? "" : civicHtml(R)) + (CONS ? '<section><h2>De ce contează</h2><p class="sub">Drumurile județene, spitalele, muzeele și bugetul județului se hotărăsc aici. Hotărârile, ședințele și proiectele sunt publice: le poți citi, poți cere documente și poți trimite propuneri.</p></section>' : "") + '</div><div class="st2"><section class="dir" aria-labelledby="dir-t"><div><h2 id="dir-t">Alege un pas</h2>' + SL + dM + dS + dN + dI + dW + (CONS ? "" : '<button type="button" id="amea"></button>') + "</div></section></div></div></div>";
    app.innerHTML = ACASA + HOT + BANI + CONSI + SEC6 + IMPL + '<div data-v="doc" id="v-doc" class="doc" hidden></div>' + '<div class="sec"><p class="note" style="margin:22px 0 30px">' + (V && V.loc && V.loc[LOC] ? 'Vremea: <a href="https://www.met.no/en" rel="noopener">MET Norway</a> (CC BY 4.0). ' : "") + "Scris automat din documentele publicate de " + (CONS && !CAP ? "consiliu" : "primărie") + ". Titlurile sunt scurtate; fiecare duce la documentul original." + (CONS ? "" : stemaSursa(LOC)) + "</p></div>";

    if (EV.length && !COMPLET) calendar(EV, null); stiriPorneste(); aMea(); completeaza(CONS ? "" : LOC, R.nume); copiaza(app);
    var bi = document.getElementById("ics"); if (bi) bi.addEventListener("click", function () { ics(US, R.nume); });
    var CAUT = null;   // lista hotărârilor: căutarea de pe prima pagină intră direct în ea
    function du(q, t) { if (COMPLET) location.href = COMPLET + "#cauta" + (q ? "?q=" + encodeURIComponent(q) : ""); else { CAUT(q, t); location.hash = "#hotarari"; } }
    if (!COMPLET) {
      pH.then(function (X) { if (SECT.length) harta(document.getElementById("harta"), X, SECT); reper(document.getElementById("reper"), X, CONS ? "" : LOC); hartaSus(X, UJ, null, false); });
      CAUT = tabel(document.getElementById("hcl"), H, R, ANI);
      L2.forEach(function (x) { lista2(document.getElementById(x[0]), x); });
      if (SECT.length) fetch("uat/index.json").then(function (r) { return r.ok ? r.json() : {}; }).then(function (d) {   // toate datele Capitalei, când sunt publicate
        if ((d.uat || []).some(function (x) { return x.slug === "bucuresti"; })) document.getElementById("hcl").insertAdjacentHTML("beforebegin", '<p style="margin:0"><a class="btn" href="' + esc(SUS) + 'primaria-capitalei/">Ședințele, voturile și bugetul Capitalei, pe larg</a></p>');
      }).catch(function () {});
    }
    var af = document.getElementById("afla"); if (af) { af.addEventListener("submit", function (e) { e.preventDefault(); var q = document.getElementById("aflaq").value.trim(); if (q) du(q, ""); else document.getElementById("aflaq").focus(); }); af.addEventListener("click", function (e) { var a = e.target.closest("a[data-t]"); if (!a) return; e.preventDefault(); du(COMPLET ? { Gunoi: "salubrizare", Drumuri: "străzi", Taxe: "impozite", Terenuri: "teren", Școli: "școală", Apă: "canalizare" }[a.textContent] || a.textContent.toLowerCase() : "", a.getAttribute("data-t")); }); }
    vederi({ ziar: ["acasa"], decizii: ["acasa"], stiri: ["acasa", "stiri"], monitor: ["hotarari"], hcl: ["hotarari"], altii: ["hotarari", "altii"], sectoare: ["localitati"], consiliu: ["consiliul", "consiliu"], misiuni: ["implica"], santier: ["bani"] }, function (k) { return documentul(k, H, R, JN, PV); });
  }
  // subiectele care chiar apar în hotărârile de aici, cu numele pe care le folosește omul
  function subiecte(H) { return [["taxe", "Taxe"], ["salubritate", "Gunoi"], ["drumuri", "Drumuri"], ["scoli", "Școli"], ["terenuri", "Terenuri"], ["apa", "Apă"], ["sanatate", "Sănătate"], ["buget", "Buget"], ["urbanism", "Urbanism"]].filter(function (x) { return H.some(function (h) { return h.tk.indexOf(x[0]) >= 0; }); }); }
  function buget(H) {
    var L = H.filter(function (h) { return h.tk.indexOf("buget") >= 0; }).slice(0, 6); if (!L.length) return "";
    return '<section id="buget"><h2>Hotărârile despre buget</h2><p class="sub">Bugetul e planul de bani al localității: cât se strânge într-un an și pe ce se cheltuie. Când se schimbă în timpul anului, se numește rectificare.</p><ul class="hl">' + L.map(function (h) { return rand(h, "", 1); }).join("") + "</ul></section>";
  }
  // localitatea despre care știm puțin: tot trei pași, spuși cinstit
  function putin(R, H, anN, anA, prim) {
    var recente = H.length && anN >= anA - 1, m = H.length ? null : motiv(R), T = H.length ? (recente ? "Hotărârile sunt publicate, dar fără să spună despre ce sunt" : "Aici știm încă puțin. Poți ajuta") : "Aici știm încă puțin. Poți ajuta";
    return '<h2 class="tit lung">' + T + "</h2>" + pasi([
      ["Ce am găsit", "<p>" + (H.length ? pl(H.length, "hotărâre", "hotărâri") + " pe site-ul " + (CONS && !CAP ? "consiliului" : "primăriei") + ". " + (H.length === 1 ? "E" : "Cele mai noi sunt") + " din " + anN + "." : m[1]) + "</p>" + (H.length ? '<p class="ac"><a href="' + (COMPLET ? COMPLET + "#consiliu/hcl" : "#hotarari") + '">Vezi hotărârile găsite</a></p>' : R.site && !R.pierdut ? '<p class="ac"><a href="' + url(R.site) + '" rel="noopener nofollow" target="_blank">Deschide site-ul oficial</a></p>' : "")],
      ["Ce înseamnă", "<p>" + (recente ? "Titlurile celor mai noi nu spun despre ce e fiecare, așa că trebuie deschise pe rând. Obiectul lor e scris în document." : "Probabil consiliul a votat și altele. Ori nu sunt publicate, ori nu le-am putut citi noi.") + "</p><p>Hotărârile sunt publice și le poate cere oricine.</p>"],
      ["Ce poți face", "<p>Cere lista hotărârilor din ultimul an, cu subiectul fiecăreia. Mesajul e gata scris, adaugi doar numele tău.</p>" + '<p class="ac"><a class="btn" href="#cere-lista">Cere hotărârile</a></p>']]);
  }
  function cerereLista(R, an) {
    var c = new Date().getMonth() < 3 ? an - 1 : an, T = "Către " + (CONS ? R.nume : "Primăria " + R.nume) + "\n\nBună ziua,\n\nVă rog să îmi trimiteți lista hotărârilor adoptate de " + (CONS ? "consiliu" : "consiliul local") + " în anul " + c + ", cu numărul, data și obiectul fiecăreia, și să îmi spuneți unde sunt publicate pe site.\n\nCer aceste informații în temeiul Legii nr. 544/2001 privind liberul acces la informațiile de interes public. Vă rog să îmi răspundeți pe e-mail, la adresa de la care scriu.\n\nNumele și prenumele: \nAdresa: \nData: " + zi(AZI);
    return '<section id="cere-lista" class="cer"><h2>Cere lista hotărârilor</h2><p class="sub">Textul e gata. Adaugă numele tău și trimite-l pe e-mail. Răspunsul vine în 10 zile sau, dacă te anunță că e nevoie de mai mult, în cel mult 30.</p><textarea aria-label="Cererea ta">' + esc(T) + '</textarea><div class="rand"><button type="button" class="btn2 cop">Copiază textul</button></div></section>';
  }
  function aMea() {   // localitatea ta: pagina județului o arată prima
    var b = document.getElementById("amea"); if (!b) return; function x() { var e = tine("a-mea") === LOC; b.innerHTML = '<svg viewBox="0 0 34 34" aria-hidden="true"><path d="' + (e ? "M6 18l8 8L29 9" : "M17 5v24M5 17h24") + '"/></svg><span><b>' + (e ? "E localitatea mea" : "Asta e localitatea mea") + "</b><small>" + (e ? "o vezi prima în pagina județului" : "ține minte, doar în browserul tău") + "</small></span>"; b.setAttribute("aria-pressed", String(e)); }
    b.addEventListener("click", function () { tine("a-mea", tine("a-mea") === LOC ? "" : LOC); x(); }); x();
  }
  function avis(t, p) { return '<div class="avis"><h3>' + t + "</h3><p>" + p + "</p></div>"; }
  function gazdaReg(R) { return '<a href="' + url(R.registru) + '" target="_blank" rel="noopener">' + esc(R.registru.replace(/^https?:\/\/([^\/]+).*$/, "$1")) + "</a>"; }
  function motiv(R) {   // de ce nu avem hotărâri, fără să presupunem ceva despre primărie: [titlu, explicație]
    var necitit = R.site && R.stare && R.stare !== "ok", gA = (R.grupe || []).length;
    if (CONS && R.stare === "necitit") return ["Hotărârile sunt în curs de strângere", "Le citim de pe site-ul oficial și apar aici în zilele următoare."];
    if (gA) return ["Hotărârile sunt puse mai multe la un loc", "Primăria pune mai multe hotărâri într-un singur document sau le pune fără număr în titlu, așa că nu le putem număra una câte una. Le găsești la <a href=\"#grupe\">Alte documente cu hotărâri</a> (" + nr(gA) + ")."];
    if (R.registru && necitit) return ["Hotărârile sunt pe alt site", "Primăria trimite, de pe site-ul ei, la monitorul oficial local ținut pe alt site, pe care nu îl putem citi automat. Le poți citi acolo: " + gazdaReg(R) + "."];
    if (necitit) return ["Nu am putut citi site-ul", "Nu am putut citi site-ul: " + esc(R.stare) + ". Nu înseamnă că primăria nu publică hotărârile; încercăm din nou săptămâna viitoare."];
    return ["Nu am găsit hotărâri", R.site ? "Pe site nu am găsit hotărâri numerotate pe care să le putem citi automat. Pot fi publicate ca imagini, în arhive sau pe pagini pe care nu le putem deschide." : "Nu am găsit site-ul oficial, așa că nu avem de unde citi hotărârile."];
  }
  function tabel(S, H, R, ANI) {   // hotărârile: căutare, an, teme, descărcare
    if (!H.length) { var mo = motiv(R); S.innerHTML = avis(mo[0], mo[1]) + '<p class="ac" style="margin:20px 0 0"><a class="btn" href="#cere-lista">Cere hotărârile</a></p>'; return function () {}; }
    var gA = Math.max.apply(null, [0].concat((R.grupe || []).map(function (x) { return x[3] || 0; }))), vechi = !R.inrolat && !CONS && ANI[0] && ANI[0] < deAcum(90).slice(0, 4) ? '<div style="margin:16px 0 4px">' + avis("Cele mai noi, cu numărul lor, sunt din " + esc(ANI[0]), gA > +ANI[0] ? "Altele, mai noi, sunt în documente cu mai multe hotărâri la un loc: le găsești mai jos, la <a href=\"#grupe\">Alte documente cu hotărâri</a>." : /^https?:\/\/(www\.|app\.)?(emol\.ro|citymanager\.online|mol\.edigitalizare\.ro)\//.test(R.registru || "") ? "Primăria trimite, de pe site-ul ei, la monitorul oficial local ținut pe alt site, pe care nu îl putem citi automat. Acolo pot fi și cele mai noi: " + gazdaReg(R) + "." : "Nu înseamnă că de atunci consiliul nu a mai hotărât nimic: pe cele noi le poți cere la primărie.") + "</div>" : "";
    var s = "", an = "", te = "", cate = 15, n = {}; H.forEach(function (h) { h.te = h.tk[0] ? window.Teme.nume(h.tk[0]) : "Altele"; h.c = cheie(h.t || h.brut) + " " + h.nr; h.tk.forEach(function (k) { n[k] = (n[k] || 0) + 1; }); });
    var TL = Object.keys(n).sort(function (a, b) { return n[b] - n[a]; }).slice(0, 8);
    S.innerHTML = vechi + '<div class="cauta"><div><label for="cu">Caută în ' + (H.length > 1 ? "cele " + pl(H.length, "hotărâre", "hotărâri") : "hotărâri") + '</label><input id="cu" type="search" placeholder="gunoi, taxe, numele unei străzi"></div>' + (ANI.length > 1 ? '<div><label for="an">Anul</label><select id="an"><option value="">Toți anii</option>' + ANI.map(function (a) { return '<option value="' + a + '">' + a + " (" + nr(R.hcl_pe_ani[a]) + ")</option>"; }).join("") + "</select></div>" : "") + "</div>" + (TL.length > 1 ? '<div class="fil" role="group" aria-label="Despre ce"></div>' : '<div style="height:16px"></div>') + '<div id="ht" class="hotl" aria-live="polite"></div><div class="rand"><button type="button" class="btn2" id="maim">Arată mai multe</button><button type="button" class="btn2" id="csv">Descarcă lista</button></div>';
    var f = S.querySelector(".fil"), ht = S.querySelector("#ht"), mm = S.querySelector("#maim"), G, cuData = H.filter(function (h) { return h.d; }).length > H.length / 2;
    function grup(h) { return cuData && h.d ? MareInt(LUNI[dt(h.d).getMonth()]) + " " + h.d.slice(0, 4) : cuData ? "Fără dată, din " + h.an : "Anul " + h.an; }
    function arata() {
      G = H.filter(function (h) { return (!an || String(h.an) === an) && (!te || h.tk.indexOf(te) >= 0) && (!s || window.Ziar.potrivit(h.c, s)); });
      if (f) f.innerHTML = [["", "Toate", H.length]].concat(TL.map(function (k) { return [k, PE_SCURT[k] || window.Teme.nume(k), n[k]]; })).concat(te && TL.indexOf(te) < 0 ? [[te, window.Teme.nume(te), n[te] || 0]] : []).map(function (x) { return '<button type="button" data-t="' + esc(x[0]) + '" aria-pressed="' + (x[0] === te) + '">' + esc(x[1]) + " <small>" + nr(x[2]) + "</small></button>"; }).join("");
      var u = "", o = ""; G.slice(0, cate).forEach(function (h) { var g = grup(h); if (g !== u) { o += (u ? "</ul>" : "") + '<h2 class="luna">' + g + '</h2><ul class="hl">'; u = g; } o += rand(h, "", 1); });
      ht.innerHTML = G.length ? (s || te || an ? '<p class="note" style="margin:0">' + pl(G.length, "hotărâre", "hotărâri") + "</p>" : "") + o + "</ul>" : "<p><b>Nimic cu aceste cuvinte.</b> Încearcă un cuvânt mai scurt sau alege „Toate”.</p>";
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
    return function (q, t) { s = cheie(q).trim(); te = t || ""; an = ""; cate = 15; S.querySelector("#cu").value = q || ""; if (S.querySelector("#an")) S.querySelector("#an").value = ""; arata(); };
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
  function judet(J, JC, N, ST, CN) {
    var U = J.uat || [], cu = U.filter(function (u) { return u.scor != null; }), med = cu.length ? Math.round(cu.reduce(function (s, u) { return s + u.scor; }, 0) / cu.length) : null, total = U.reduce(function (s, u) { return s + (u.hcl || 0); }, 0);
    var cat = TIPURI.map(function (t) { return [t[0], t[1], U.filter(function (u) { return u.tip === t[0]; })]; }).filter(function (t) { return t[2].length; }), nume = {}, inr = {};
    var titlu = TARA ? "Consiliile județene" : CAP ? "București" : "Monitorul județean " + NUME;
    U.forEach(function (u) { nume[u.slug] = u.nume; if (u.inrolat) inr[u.slug] = 1; }); N = N || {};
    function legatura(u) { return TARA ? "https://" + esc(u.slug) + ".accessinfo.ro/" + (u.slug === "bucuresti" ? "" : "consiliul-judetean/") : legaturaLoc(u.slug); }
    var ED = (N.sedinte || []).concat(TARA ? [] : ((CN || {}).sedinte || []).map(function (e) { e.cj = 1; return e; })), DD = (N.decizii || []).map(function (x) { var h = pregateste([[x[2], x[3], x[0], x[4], x[5]]], TARA ? "" : nume[x[1]] || "")[0]; h.l = x[1]; h.de = nume[x[1]] || x[1]; h.a = (TARA ? "https://" + esc(x[1]) + ".accessinfo.ro/" + (x[1] === "bucuresti" ? "" : "consiliul-judetean/") : legaturaLoc(x[1])) + "#h/" + h.nr + "-" + h.an; return h; });
    var ART = N.art || {}, A = dinFata(window.Ziar.alege(DD, AZI, 7), function (h) { return ART[h.l + "/" + h.nr + "-" + h.an]; }), lat = stiriHtml(ST, nume, TARA ? "Știri din țară" : "Știri din județ"), mea = nume[tine("a-mea") || ""] && tine("a-mea"), mari = U.filter(function (u) { return u.tip !== "comună" && u.slug !== mea; }).sort(function (x, y) { return (y.alegatori || 0) - (x.alegatori || 0); }).slice(0, 6);
    document.title = (TARA ? titlu : titlu + ": hotărâri, ședințe, știri") + " - AccessInfo";
    var S7 = DD.filter(function (h) { return h.d >= deAcum(7) && h.d <= AZI; }).length, VI = ED.filter(function (e) { return e.d >= AZI; }).length;
    function numeDe(h) { return TARA ? h.de.replace(/^Consiliul Județean /, "CJ ") : h.de; }
    var MISI = TARA ? directie("#localitati", "Alege consiliul", "județul tău și hotărârile lui", 0) : directie("#misiuni", "Fă cele cinci misiuni", "alegi localitatea și începi", 0), DCLS = directie("#clasament", "Compară cât publică fiecare", med == null ? "clasamentul transparenței" : "media e " + med + " din 100", 0), DSED = directie("#calendar", "Mergi la o ședință", VI ? pl(VI, "anunțată", "anunțate") + " în zilele următoare" : "sunt publice; vezi când se întrunesc", 0), SL = '<i data-d="par" hidden></i><i data-d="tax" hidden></i>';
    var RC = TARA ? null : randCons(JC), BJ = RC ? consiliulHtml(RC, CN, U.length) : "", CAPJ = CAP && !TARA, SB = TARA ? "Toate județele și Capitala" : esc(titlu);
    var REP = TARA ? "" : '<div class="repede">' + (mea ? '<a href="' + legaturaLoc(mea) + '">' + esc(nume[mea]) + " (a mea)</a>" : "") + mari.map(function (u) { return '<a href="' + legaturaLoc(u.slug) + '">' + esc(u.nume) + "</a>"; }).join("") + "</div>";
    var CAUTA = '<label for="q">' + (TARA ? "Caută județul tău" : CAP ? "Caută sectorul tău" : "Caută localitatea ta") + '</label><div class="ci"><input class="camp" id="q" type="search" autocomplete="off" placeholder="Scrie numele" aria-controls="sug"><ul class="sug" id="sug" hidden></ul></div>';
    var ACASA = '<div data-v="acasa">' + (CAPJ ? scena(titlu, pl(U.length, "sector", "sectoare"), stema("ste"), null, "") + '<div class="cautare"><div class="sec">' + CAUTA + REP + "</div></div>"
      : erou(TARA ? "" : "Monitorul județean", TARA ? titlu : NUME, TARA ? "Hotărăsc bugetul județului, drumurile județene, spitalele și muzeele județene. Aici sunt toate, împreună cu Consiliul General al Capitalei." : "Ce hotărăsc consiliul județean și primăriile din cele " + pl(U.length, "localitate", "localități") + " ale județului.", '<div class="gas">' + CAUTA + REP + "</div>")) +
      BJ + (BJ ? '<div class="sec primz"><h2>' + (CAP ? "Primăriile de sector" : "Primăriile din județ") + "</h2><p>" + (CAP ? "În fiecare sector hotărăște consiliul local al sectorului: curățenia, parcurile, școlile, străzile mici." : "În fiecare din cele " + pl(U.length, "localitate", "localități") + " hotărăște consiliul ei local: impozitele, gunoiul, străzile, școlile.") + "</p></div>" : "") +
      '<div class="sec fata" id="decizii">' + (A.length ? fata(A[0], [], numeDe(A[0]), "Hotărâre nouă din " + (TARA ? "țară" : CAP ? "sectoare" : "județ"), ART[A[0].l + "/" + A[0].nr + "-" + A[0].an]) : '<h2 class="tit lung">' + (TARA ? "Ce hotărăsc județele" : "Strângem hotărârile din " + esc(JN)) + '</h2><p class="sub" style="margin-top:14px">' + (TARA ? "Drumurile județene, spitalele, muzeele și bugetul județului se hotărăsc la consiliul județean. Alege județul tău și vezi hotărârile, ședințele și cine îl conduce." : "Apar aici pe măsură ce le găsim pe site-urile primăriilor.") + "</p>") + "</div>" +
      '<div class="sec doua"><div class="st1">' + (A.length > 1 ? '<section id="alte"><h2 class="mare">' + (BJ ? "Alte hotărâri ale primăriilor" : "Alte hotărâri recente") + '</h2><ul class="hl">' + A.slice(1).map(function (h) { return rand(h, numeDe(h)); }).join("") + '</ul></section><p class="mai" style="margin-top:-28px"><a class="btn2" href="#hotarari">' + (S7 > 7 ? "Vezi cele " + pl(S7, "hotărâre", "hotărâri") + " din ultimele șapte zile" : "Vezi toate hotărârile noi") + "</a></p>" : "") + '</div><div class="st2"><section class="pasi-i scurt" aria-labelledby="dir-h"><h2 id="dir-h">Implică-te, începe de aici</h2>' + SL + MISI + (ED.length ? DSED : "") + DCLS + '<p class="tot"><a href="#implica">Toate felurile de a te implica</a></p></section></div></div>' + (ED.length ? '<div class="calz-j"><div class="sec">' + sedinteHtml(ED, nume) + "</div></div>" : "") + lat + "</div>";
    var HOT = '<div data-v="hotarari" hidden>' + capPagina("Hotărâri noi", SB) + '<div class="sec sect"><section id="recente"></section>' + altiiHtml(TARA ? "" : JUD) + proiecteHtml(N.proiecte || [], nume) + "</div></div>";
    // „Localități”: întâi drumul spre monitorul fiecăreia, apoi harta; clasamentul transparenței stă ultimul (cerut de Luca la 2.01.2027)
    var LOCS = '<div data-v="localitati" hidden>' + capPagina(TARA ? "Alege consiliul" : CAP ? "Alege sectorul" : "Alege localitatea ta", TARA ? "Apasă pe județ și vezi ce a hotărât consiliul lui." : "Fiecare " + (CAP ? "sector" : "comună și oraș") + " are monitorul local propriu: ce s-a votat, cât plătești, cine hotărăște și ce poți face.") + '<div class="sec sect"><section id="locl"></section>' + (TARA ? "" : '<section class="harta" id="harta"></section>') + '<section id="clasament"></section><div class="kpi">' + [[nr(U.length), TARA ? "instituții" : CAP ? "sectoare" : "localități"], [nr(total), "hotărâri găsite"], [nr(cu.length), "site-uri verificate"], med == null ? null : [med, "scorul mediu, din 100"]].filter(Boolean).map(function (k) { return "<div><b>" + k[0] + "</b><span>" + k[1] + "</span></div>"; }).join("") + '</div><p class="note">Actualizat la ' + zi(J.actualizat) + ".</p></div></div>";
    var IMPL = '<div data-v="implica" hidden>' + capPagina("Implică-te", SB) + '<div class="sec doua"><div class="st1">' + (TARA ? '<section><h2>De ce contează</h2><p class="sub">Drumurile județene, spitalele, muzeele și bugetul județului se hotărăsc aici. Hotărârile, ședințele și proiectele sunt publice.</p></section>' : misiuniHtml(U, mea)) + '</div><div class="st2"><section class="pasi-i" aria-labelledby="dir-t"><h2 id="dir-t">Alege un pas</h2>' + SL + (TARA ? MISI : "") + (ED.length ? DSED : "") + '<i data-d="ban" hidden></i>' + DCLS + directie("https://monitor.accessinfo.ro/invata/" + (TARA ? "" : "?judet=" + encodeURIComponent(JUD)), "Învață cum se hotărăște", "zece întrebări și un test", 0) + directie("https://wa.me/?text=" + encodeURIComponent("Ce se hotărăște în " + (TARA ? "județe" : JN) + ": " + location.href.split("#")[0]), "Trimite pagina unui vecin", "pe WhatsApp", 45, inFila()) + "</section></div></div></div>";
    app.innerHTML = ACASA + HOT + LOCS + IMPL + '<div class="sec"><p class="note" style="margin:0 0 30px">Scris automat din documentele publicate de ' + (TARA ? "consilii" : "primării") + ". Titlurile sunt scurtate; fiecare duce la documentul original.</p></div>";
    if (ED.length) calendar(ED, nume); stiriPorneste(); completeaza("", "");
    var mf = document.getElementById("misf"); if (mf) mf.addEventListener("submit", function (e) { e.preventDefault(); var l = document.getElementById("misl").value; if (l) location.href = adrMisiuni(l); });
    pH.then(function (H) { if (!TARA) harta(document.getElementById("harta"), H, U); hartaSus(H, U, N, true); });

    (function () {   // hotărârile noi din tot județul, după subiect
      var S = document.getElementById("recente"), T = {}, te = "", cate = 15, L = DD.filter(function (h) { return h.t; }); if (!L.length) return S.remove();
      L.forEach(function (h) { h.tk.forEach(function (k) { T[k] = (T[k] || 0) + 1; }); }); var TL = Object.keys(T).sort(function (a, b) { return T[b] - T[a]; }).slice(0, 8);
      S.innerHTML = '<div class="fil" role="group" aria-label="Despre ce"></div><div class="hotl"></div><div class="rand"><button type="button" class="btn2">Arată mai multe</button></div>'; var f = S.querySelector(".fil"), b = S.querySelector(".rand button");
      function arata() {
        var G = L.filter(function (h) { return !te || h.tk.indexOf(te) >= 0; }), o = "", u = "";
        f.innerHTML = [["", "Toate", L.length]].concat(TL.map(function (k) { return [k, PE_SCURT[k] || window.Teme.nume(k), T[k]]; })).map(function (x) { return '<button type="button" data-t="' + esc(x[0]) + '" aria-pressed="' + (x[0] === te) + '">' + esc(x[1]) + " <small>" + nr(x[2]) + "</small></button>"; }).join("");
        G.slice(0, cate).forEach(function (h) { var g = h.d ? MareInt(LUNI[dt(h.d).getMonth()]) + " " + h.d.slice(0, 4) : "Anul " + h.an; if (g !== u) { o += (u ? "</ul>" : "") + '<h2 class="luna">' + g + '</h2><ul class="hl">'; u = g; } o += rand(h, numeDe(h), 1); });
        S.querySelector(".hotl").innerHTML = o + "</ul>"; b.hidden = G.length <= cate;
      }
      f.addEventListener("click", function (e) { var x = e.target.closest("button"); if (x) { te = x.getAttribute("data-t"); cate = 15; arata(); } }); b.addEventListener("click", function () { cate += 30; arata(); }); arata();
    })();

    (function () {   // lista localităților: tot rândul duce la monitorul local
      var S = document.getElementById("locl"), UH = {}; ED.forEach(function (e) { if (!e.cj && e.n && e.d <= AZI && (UH[e.s] || "") < e.d) UH[e.s] = e.d; });
      S.innerHTML = '<div class="cauta"><div><label for="fl">' + (TARA ? "Scrie numele județului" : "Scrie numele localității") + '</label><input id="fl" type="search" autocomplete="off"></div></div><p class="sari">' + (TARA ? "" : '<a href="#harta">Alege de pe hartă</a>') + '<a href="#clasament">Compară cât publică fiecare</a></p><div id="ul"></div>';
      function cardul(u) {
        return '<li><a href="' + legatura(u) + '">' + (TARA ? '<img class="stc" loading="lazy" alt="" src="' + BAZA + "assets/embleme/" + esc(u.slug) + '.png">' : stemaLoc(u.slug, "stc")) + "<span><b>" + esc(u.nume) + "</b><small>" +
          (UH[u.slug] ? "ultima găsită: " + dt(UH[u.slug]).getDate() + " " + (LUNI[dt(UH[u.slug]).getMonth()].slice(0, 3) + ". ").replace("mai.", "mai") + UH[u.slug].slice(0, 4) : u.hcl ? pl(u.hcl, "hotărâre găsită", "hotărâri găsite") : u.pierdut ? "căutăm adresa nouă a site-ului" : u.refuz ? "site-ul nu ne-a lăsat să-l citim" : u.site ? "nu am găsit hotărâri pe site" : "nu am găsit site-ul oficial") + "</small></span>" + sageata(0) + "</a></li>";
      }
      function grup(t, L) { return L.length ? (t ? "<h2>" + t + "</h2>" : "") + '<ul class="locg">' + L.map(cardul).join("") + "</ul>" : ""; }
      function lista(q2) {
        var o = function (L) { return L.slice().sort(function (a, b) { return a.nume.localeCompare(b.nume, "ro"); }); };
        S.querySelector("#ul").innerHTML = q2 ? grup("", o(U.filter(function (u) { return cheie(u.nume).indexOf(q2) >= 0; }))) || "<p>Nicio localitate cu acest nume în " + esc(JN) + ".</p>" : cat.length < 2 ? grup("", o(U)) : cat.map(function (t) { return grup(t[1], o(t[2])); }).join("");
      }
      var f = S.querySelector("#fl"); f.addEventListener("input", function () { lista(cheie(f.value).trim()); }); f.addEventListener("keydown", function (e) { var a = S.querySelector(".locg a"); if (e.key === "Enter" && f.value.trim() && a) location.href = a.href; }); lista("");
    })();
    (function () {
      var K = document.getElementById("clasament"), L = cu.slice().sort(function (a, b) { return b.scor - a.scor || a.nume.localeCompare(b.nume, "ro"); }), fara = U.length - L.length, cate = 12;
      function arata() {
        K.innerHTML = "<h2>Clasamentul transparenței</h2>" + (!L.length ? '<p class="sub">Site-urile din ' + esc(JN) + " nu au fost încă verificate.</p>" : '<p class="sub">Cât publică fiecare ' + (TARA ? "consiliu" : "primărie") + ' din ce cere legea (Legea 544/2001, Legea 52/2003, Codul administrativ), verificat automat. „Nu am găsit” nu înseamnă sigur că documentul lipsește. <a href="' + VER + '">Ce am verificat la fiecare site</a>.' + (fara ? " " + pl(fara, "site nu a", "site-uri nu au") + " putut fi verificat" + (fara === 1 ? "" : "e") + " sau nu există." : "") + '</p><div class="cls">' +
          L.slice(0, cate).map(function (u, i) { return '<a href="' + legatura(u) + '"><span class="l">' + (i + 1) + "</span><b>" + esc(u.nume) + '</b><span class="bara"><i style="width:' + u.scor + "%;background:" + (CULN[u.nota] || "#888") + '"></i></span>' + scor(u) + "</a>"; }).join("") + "</div>" + (L.length > cate ? '<div class="rand"><button type="button" class="btn2">Arată tot clasamentul</button></div>' : ""));
        var b = K.querySelector(".rand button"); if (b) b.addEventListener("click", function () { cate = 1e4; arata(); });
      }
      arata();
    })();
    var q = document.getElementById("q"), g = document.getElementById("sug");
    q.addEventListener("input", function () { var L = gasesteU(U, q.value); g.hidden = !q.value.trim(); g.innerHTML = L.map(function (u) { return '<li><a href="' + legatura(u) + '">' + (TARA ? "" : stemaLoc(u.slug, "stc")) + esc(u.nume) + "<small>" + esc(u.tip) + (u.hcl ? ", " + pl(u.hcl, "hotărâre", "hotărâri") : "") + "</small></a></li>"; }).join("") || '<li class="note">Nicio localitate cu acest nume în ' + esc(JN) + ".</li>"; });
    q.addEventListener("keydown", function (e) { var a = document.querySelector("#sug a"); if (e.key === "Enter" && a) location.href = a.href; });
    var ALIAS = { municipii: "municipiu", orase: "oraș", comune: "comună", sectoare: "sector", judetene: "consiliu județean", capitala: "primăria capitalei" };
    var RUTE = { ziar: ["acasa"], decizii: ["acasa"], stiri: ["acasa", "stiri"], monitor: ["hotarari"], recente: ["hotarari"], altii: ["hotarari", "altii"] }; Object.keys(ALIAS).forEach(function (k) { RUTE[k] = ["localitati", "locl"]; });
    vederi(RUTE, null, function (v, h) { if (ALIAS[h]) { tab = ALIAS[h]; lista(); } });
  }
  function gasesteU(U, v) { var s = cheie(v).trim(); return !s ? [] : U.filter(function (u) { return cheie(u.nume).indexOf(s) >= 0; }).sort(function (x, y) { return cheie(x.nume).indexOf(s) - cheie(y.nume).indexOf(s) || (y.alegatori || 0) - (x.alegatori || 0); }).slice(0, 7); }

  // „Salcea, schimbă”, în antet: localitățile din județ; restul țării, de pe prima pagină
  (function () {
    var b = document.getElementById("schimba"), f = document.getElementById("altf"), q = document.getElementById("alt"), l = document.getElementById("alt-l"), poz = -1; if (!b) return;
    function inchide() { f.hidden = true; b.setAttribute("aria-expanded", "false"); }
    b.addEventListener("click", function () { if (!f.hidden) return inchide(); f.hidden = false; b.setAttribute("aria-expanded", "true"); q.value = ""; arata(); q.focus(); });
    function rl(h, t, s, i) { return '<li role="option" id="al' + i + '"><a tabindex="-1" href="' + h + '"><b>' + t + "</b><span>" + s + "</span></a></li>"; }
    function arata() {
      pJ.catch(function () { return null; }).then(function (J) {
        var v = q.value.trim(), L = gasesteU((J && J.uat) || [], v).slice(0, 6), i = 0; poz = -1;
        l.innerHTML = L.map(function (u) { return rl(TARA ? "https://" + esc(u.slug) + ".accessinfo.ro/" : legaturaLoc(u.slug), esc(u.nume), esc(u.tip), i++); }).join("") + (!v && (LOC || CONS && !CAP) ? rl(esc(SUS), CAP ? "București" : "Județul " + esc(NUME), "toate localitățile", i++) : "") + rl("https://monitor.accessinfo.ro/" + (v ? "?cauta=" + encodeURIComponent(v) : "#q"), "Caută în toată țara", v && !L.length ? "nu e în " + esc(TARA ? "listă" : JN) : "", i++);
      });
    }
    q.addEventListener("input", arata);
    f.addEventListener("keydown", function (e) { var L = l.querySelectorAll("li"); if (e.key === "Escape") { inchide(); b.focus(); return; } if ((e.key === "ArrowDown" || e.key === "ArrowUp") && L.length) { e.preventDefault(); poz = (poz + (e.key === "ArrowDown" ? 1 : -1) + L.length) % L.length; Array.prototype.forEach.call(L, function (x, i) { x.className = i === poz ? "al" : ""; }); q.setAttribute("aria-activedescendant", "al" + poz); } });
    f.addEventListener("submit", function (e) { e.preventDefault(); var a = l.querySelectorAll("a")[Math.max(0, poz)]; if (a) location.href = a.href; });
    document.addEventListener("click", function (e) { if (!e.target.closest("#altl")) inchide(); });
  })();

  // ce scrie în hotărâri, cuvânt cu cuvânt (monitor_colector/esential.py); fără fișier, paginile merg la fel
  var pE = Promise.all([CONS ? null : get("esential.json").then(function (e) { ES = e || {}; }, function () {}), TARA || CAP && !CONS ? null : get("consiliu-esential.json").then(function (e) { ESC = e || {}; }, function () {})]);
  function dupaE(v) { return pE.then(function () { return v; }); }
  (CONS ? Promise.all([get("consiliu.json").then(cuStiri), pJ.catch(function () { return null; }), pC]).then(dupaE).then(function (d) { localitate(d[0], d[1], d[2]); })
      .catch(function (e) { if (CAP) return pJ.then(function (J) { CONS = false; judet(J, null); }); throw e; })   // până se strâng datele primăriei generale: sectoarele
    : LOC ? Promise.all([get("loc/" + LOC + ".json").then(cuStiri).then(cuArticole).then(cuZona).then(cuVecini), pJ.catch(function () { return null; }), pV]).then(dupaE).then(function (d) { localitate(d[0], d[1], null, d[2]); }) : Promise.all([pJ, TARA ? null : pC, get("noutati.json").catch(function () { return null; }), get("stiri/judet.json").catch(function () { return null; }), TARA || CAP ? null : get("consiliu-noi.json").catch(function () { return null; }), TARA ? null : get("articole.json").catch(function () { return null; })]).then(dupaE).then(function (d) { if (d[5]) (d[2] = d[2] || {}).art = d[5]; judet(d[0], d[1], d[2], (d[3] || {}).stiri, d[4]); }))
    .catch(function () { app.innerHTML = '<div class="sec" style="padding-top:60px;padding-bottom:80px"><h1>' + esc(document.title.replace(" - AccessInfo", "")) + '</h1><p>Strângem acum datele acestei pagini. Le vei vedea aici după prima colectare.</p><a class="btn" href="https://monitor.accessinfo.ro/#judete">Alte județe</a></div>'; });
})();
