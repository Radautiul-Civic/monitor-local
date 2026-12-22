/* Pagina unui județ (categorii: municipii, orașe, comune, clasament) și fișa unei localități fără monitor complet.
   Datele: date/judet.json și date/loc/<localitate>.json, scrise de monitor_colector/national.py. */
(function () {
  "use strict";
  var B = document.body, BAZA = B.getAttribute("data-baza"), JUD = B.getAttribute("data-judet"), NUME = B.getAttribute("data-nume"), LOC = B.getAttribute("data-loc"), app = document.getElementById("app");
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
  function scor(u) { return u.scor == null ? "" : '<span class="tsc ' + esc(u.nota) + '" title="Scorul de transparență al site-ului, din 100">' + u.scor + " · " + esc(u.nota) + "</span>"; }

  // ---------- pagina județului ----------
  var TIPURI = [["municipiu", "Municipii"], ["oraș", "Orașe"], ["comună", "Comune"], ["sector", "Sectoare"]], PAS = 60;
  function judet(J) {
    var U = J.uat || [], cu = U.filter(function (u) { return u.scor != null; }), med = cu.length ? Math.round(cu.reduce(function (s, u) { return s + u.scor; }, 0) / cu.length) : null;
    var total = U.reduce(function (s, u) { return s + (u.hcl || 0); }, 0), cat = TIPURI.map(function (t) { return [t[0], t[1], U.filter(function (u) { return u.tip === t[0]; })]; }).filter(function (t) { return t[2].length; });
    document.title = "Primăriile din " + JN + " - AccessInfo";
    app.innerHTML = '<section class="erou"><h1>Primăriile din ' + esc(JN) + '</h1><p class="lead">Ce hotărăsc consiliile locale și cât de deschis lucrează primăriile. Alege localitatea ta.</p>' +
      '<div class="cauta"><label for="q">Caută localitatea</label><input id="q" type="search" autocomplete="off" placeholder="Scrie numele"></div></section>' +
      '<div class="kpi">' + [[nr(U.length), "localități"], [nr(total), "hotărâri găsite"], [nr(cu.length), "site-uri verificate"], med == null ? null : [med, "scorul mediu, din 100"]].filter(Boolean)
        .map(function (k) { return "<div><b>" + k[0] + "</b><span>" + k[1] + "</span></div>"; }).join("") + "</div>" +
      '<div class="tabs" role="tablist">' + cat.map(function (t) { return '<button type="button" role="tab" data-t="' + t[0] + '">' + t[1] + " <small>" + t[2].length + "</small></button>"; }).join("") +
      '<button type="button" role="tab" data-t="clasament">Clasament</button></div><div id="corp"></div>' +
      '<p class="note" style="margin-top:22px">Actualizat la ' + zi(J.actualizat) + ". Fiecare pătrățel e un an: plin, dacă am găsit hotărârile anului; deschis, doar câteva; gol, niciuna.</p>";
    var corp = document.getElementById("corp"), q = document.getElementById("q"), tab = "", ord = "nume", arat = PAS;
    function card(u) {
      return '<a class="uat' + (u.hcl ? "" : " gol") + '" href="' + BAZA + esc(u.slug) + '/"><div class="corp"><div class="cap"><span><b>' + esc(u.nume) + '</b><span class="t">' + esc(u.tip) + (u.inrolat ? " · monitor complet" : "") + "</span></span>" + scor(u) + "</div>" +
        (u.hcl ? '<div class="n">' + nr(u.hcl) + "<small>" + (u.hcl === 1 ? "hotărâre" : "hotărâri") + "</small></div>" + ani(u.ani) : "<p>" + (u.refuz ? "Site-ul nu ne-a lăsat să-l citim automat. Încercăm din nou săptămâna viitoare." : u.site ? "Nu am găsit hotărâri pe site-ul primăriei." : "Nu am găsit site-ul oficial al primăriei.") + "</p>") + "</div></a>";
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
        '<p class="note" style="margin:0 0 12px">Cât publică fiecare primărie din ce cere legea (Legea 544/2001, Legea 52/2003, Codul administrativ), verificat automat. „Nu am găsit” nu înseamnă sigur că documentul lipsește.' + (fara ? " " + pl(fara, "site nu a", "site-uri nu au") + " putut fi verificat" + (fara === 1 ? "" : "e") + " sau nu există." : "") + "</p>" +
        '<div class="cls">' + L.map(function (u, i) { return '<a href="' + VER + "#" + encodeURIComponent(u.slug) + '"><span class="l">' + (i + 1) + "</span><span><b>" + esc(u.nume) + '</b> <span class="note">' + esc(u.tip) + '</span></span><span class="bara"><i style="width:' + u.scor + "%;background:" + (CULN[u.nota] || "#888") + '"></i></span>' + scor(u) + "</a>"; }).join("") + "</div>";
    }
    function arata() {
      var s = cheie(q.value).trim();
      Array.prototype.forEach.call(document.querySelectorAll(".tabs button"), function (b) { b.setAttribute("aria-selected", String(!s && b.getAttribute("data-t") === tab)); });
      if (s) return lista(U.filter(function (u) { return cheie(u.nume).indexOf(s) >= 0; }));
      if (tab === "clasament") return clasament();
      lista((cat.filter(function (t) { return t[0] === tab; })[0] || cat[0])[2]);
    }
    function din() { var h = cheie(decodeURIComponent(location.hash.slice(1))), A = { municipii: "municipiu", orase: "oraș", comune: "comună", sectoare: "sector", clasament: "clasament" }; tab = A[h] || cat[0][0]; if (tab !== "clasament" && !cat.some(function (t) { return t[0] === tab; })) tab = cat[0][0]; arat = PAS; arata(); }
    document.querySelector(".tabs").addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return; q.value = "";
      var t = b.getAttribute("data-t"), h = { municipiu: "municipii", "oraș": "orase", "comună": "comune", sector: "sectoare", clasament: "clasament" }[t];
      if (location.hash === "#" + h) din(); else location.hash = h;
    });
    q.addEventListener("input", arata); window.addEventListener("hashchange", din); din();
  }

  // ---------- fișa unei localități ----------
  function localitate(R, J) {
    var u = ((J && J.uat) || []).filter(function (x) { return x.slug === LOC; })[0] || {}, prim = R.tip === "comună" ? "comunei" : R.tip === "sector" ? "" : R.tip === "oraș" ? "orașului" : "municipiului";
    document.title = R.nume + ", " + JN + " - AccessInfo";
    var C = R.consiliu_2024 || [], tot = C.reduce(function (s, p) { return s + p[1]; }, 0), H = R.hcl || [], gazda = (R.site || "").replace(/^https?:\/\/(www\.)?/, "").replace(/\/.*$/, "");
    app.innerHTML = '<p class="fir"><a href="' + BAZA + '">Primăriile din ' + esc(JN) + '</a></p><section class="erou" style="padding-top:12px"><h1>' + esc(R.nume) + '</h1><p class="lead" style="margin-bottom:0">' + esc(R.tip) + ", " + esc(JN) +
      (R.site ? ' · <a href="' + url(R.site) + '" rel="noopener nofollow">' + esc(gazda) + "</a>" : "") + "</p></section>" +
      '<div class="fisa"><section class="cd"><h2>Transparența site-ului</h2>' + (u.scor != null ? '<div class="n">' + u.scor + "<small>din 100, nota " + esc(u.nota) + (u.loc ? ", locul " + u.loc + " în " + esc(JN) : "") + "</small></div>" +
        '<p style="margin-top:12px"><a href="' + VER + "#" + encodeURIComponent(LOC) + '">Ce publică, ce lipsește și cererea către primărie →</a></p>' : "<p>" + (R.site ? "Site-ul nu a putut fi verificat automat." : "Nu am găsit site-ul oficial al primăriei. Dacă îl știi, scrie-ne.") + "</p>") + "</section>" +
      (R.primar_2024 || tot ? '<section class="cd"><h2>Aleși la 9 iunie 2024</h2>' + (R.primar_2024 ? "<p>Primar: <b>" + esc(R.primar_2024) + "</b>" + (R.partid_primar ? " (" + esc(R.partid_primar) + ")" : "") + "</p>" : "") +
        (tot ? "<p>Consiliul local, " + pl(tot, "mandat", "mandate") + ':</p><div class="locuri" aria-hidden="true">' + C.map(function (p) { return new Array(p[1] + 1).join('<i style="background:' + culp(p[0]) + '"></i>'); }).join("") + '</div><ul class="leg2">' +
          C.map(function (p) { return '<li><i style="background:' + culp(p[0]) + '"></i>' + esc(p[0]) + " " + p[1] + "</li>"; }).join("") + "</ul>" : "") + '<p class="note" style="margin:10px 0 0">Între timp pot fi schimbări.</p></section>' : "") + "</div>" +
      '<div class="tabs" role="tablist">' + [["hcl", "Hotărâri", H.length], ["pv", "Procese-verbale", (R.pv || []).length], ["proiecte", "Proiecte de hotărâre", (R.proiecte || []).length]].filter(function (t, i) { return !i || t[2]; })
        .map(function (t) { return '<button type="button" role="tab" data-t="' + t[0] + '">' + t[1] + " <small>" + nr(t[2]) + "</small></button>"; }).join("") + '</div><div id="corp"></div>' +
      '<p class="note" style="margin-top:22px">Citit de pe site la ' + zi(R.actualizat) + ". Numărul, data și titlul sunt scoase automat din paginile primăriei; documentul original e cel de pe site.</p>";
    var corp = document.getElementById("corp"), tab = "hcl", an = "", s = "", arat = 100;
    function arata() {
      Array.prototype.forEach.call(document.querySelectorAll(".tabs button"), function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-t") === tab)); });
      var L, A = [];
      if (tab === "hcl") {
        if (!H.length) { var necitit = R.site && R.stare && R.stare !== "ok"; corp.innerHTML = '<div class="gol2"><h2 style="font-size:1.2rem;margin-bottom:6px">' + (necitit ? "Nu am putut citi site-ul" : "Nu am găsit hotărâri") + '</h2><p style="margin:0">' + (necitit ? "Motivul: " + esc(R.stare) + ". Nu înseamnă că primăria nu publică hotărârile; încercăm din nou săptămâna viitoare." : R.site ? "Pe site-ul primăriei nu am găsit hotărâri numerotate ale consiliului local pe care să le putem citi automat. Pot fi publicate ca imagini, în arhive sau pe pagini pe care nu le putem deschide." : "Fără site-ul oficial nu avem de unde citi hotărârile.") + "</p></div>"; return; }
        A = Object.keys(R.hcl_pe_ani || {}).sort().reverse();
        L = H.filter(function (x) { return (!an || String(x[1]) === an) && (!s || cheie(x[3] + " " + x[0]).indexOf(s) >= 0); }).map(function (x) { return { k: x[0] + "/" + x[1], d: x[2], t: x[3], u: x[4] }; });
      } else L = (R[tab] || []).filter(function (x) { return !s || cheie(x[1]).indexOf(s) >= 0; }).map(function (x) { return { k: zi(x[0]) || "fără dată", d: "", t: x[1], u: x[2] }; });
      if (!document.getElementById("lista")) corp.innerHTML = '<div class="ord"><div class="cauta" style="flex:1 1 260px"><input id="f" type="search" aria-label="Caută în titluri" placeholder="Caută în titluri"></div>' + (A.length > 1 ? '<label for="an">Anul</label><select id="an"><option value="">toți</option>' + A.map(function (a) { return "<option>" + a + "</option>"; }).join("") + "</select>" : "") + '</div><div id="lista"></div>';
      document.getElementById("lista").innerHTML = L.length ? '<ul class="lst">' + L.slice(0, arat).map(function (x) { return '<li><a href="' + url(x.u) + '" rel="noopener nofollow" target="_blank"><b>' + esc(x.k) + "</b><span>" + esc(x.t) + (x.d ? "<small>" + zi(x.d) + "</small>" : "") + "</span></a></li>"; }).join("") + "</ul>" +
        (L.length > arat ? '<button class="btn mai" type="button" id="mai" style="border:0;font:inherit;font-weight:700;cursor:pointer">Mai multe (' + nr(L.length - arat) + ")</button>" : "") : '<p class="empty">Nimic cu aceste cuvinte.</p>';
      var f = document.getElementById("f"), a = document.getElementById("an"), m = document.getElementById("mai");
      f.oninput = function () { s = cheie(f.value).trim(); arat = 100; arata(); }; if (a) a.onchange = function () { an = a.value; arat = 100; arata(); }; if (m) m.onclick = function () { arat += 300; arata(); };
    }
    document.querySelector(".tabs").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; tab = b.getAttribute("data-t"); an = s = ""; arat = 100; corp.innerHTML = ""; arata(); });
    arata();
  }

  var pJ = get("judet.json");
  (LOC ? Promise.all([get("loc/" + LOC + ".json"), pJ.catch(function () { return null; })]).then(function (d) { localitate(d[0], d[1]); }) : pJ.then(judet))
    .catch(function () { app.innerHTML = '<section class="erou"><h1>Primăriile din ' + esc(JN) + '</h1><p class="lead">Strângem datele acestui județ. Le vei vedea aici după prima colectare.</p><a class="btn" href="https://monitor.accessinfo.ro/#judete">Alte județe</a></section>'; });
})();
