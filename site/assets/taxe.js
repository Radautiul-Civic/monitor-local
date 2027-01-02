/* monitor.accessinfo.ro/taxe/: a votat consiliul local impozitele și taxele pentru anul viitor? Datele: monitor_colector/taxe_an.py. Temeiurile: docs/EDUCATIE.md.
   Se spune doar ce scrie în titlul documentului. „Nu am găsit” nu devine niciodată „nu s-a votat”. */
(function () {
  "use strict";
  var C = window.Civic, $ = function (i) { return document.getElementById(i); };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : ""; }
  function azi() { var d = new Date(); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
  function cate(n, unu, multe) { return n === 1 ? unu : n + (n % 100 > 19 || n && n % 100 === 0 ? " de " : " ") + multe; }

  /* regulile fiecărui an: până când se votează, ce e special. Un an nou se scrie doar după ce legea a fost citită (docs/EDUCATIE.md) */
  var OUG = '<a href="https://static.anaf.ro/static/10/Anaf/legislatie/OUG_52_2026.pdf" rel="noopener" target="_blank">OUG nr. 52/2026</a>';
  var LEGE = {
    2027: { pana: "2026-12-31", din: "2026-12-11",
      cauta: [
        ["Cota pentru case", "Procentul cu care se calculează impozitul pe clădiri. Pentru 2027, consiliul nu poate alege o cotă mai mică decât cea din 2026."],
        ["Cei 7,3% la casă, teren și mașină", "Aceste trei impozite nu cresc singure cu inflația în 2027. Consiliul putea însă vota o cotă suplimentară de 7,3%. Caută în document „cotă suplimentară” sau „7,3%”."],
        ["Cotele adiționale", "Sunt altceva decât cei 7,3% și se pot adăuga peste ei. Și ele se aplică doar dacă le-a votat consiliul."],
        ["Celelalte taxe în lei", "Se măresc cu inflația, prin hotărâre. Dacă indexarea nu a fost votată până pe 31 decembrie 2026, primăria aplică nivelurile maxime din Codul fiscal, indexate."]],
      temei: "Temei: " + OUG + ", art. I (cota pe clădiri) și art. II alin. (1)-(5) (regulile pentru 2027). Verificat la 29.12.2026.",
      vot: "Pentru 2027, hotărârea s-a putut vota sau modifica până pe 31 decembrie 2026 inclusiv. Din 2027, termenul obișnuit devine 30 aprilie, pentru taxele din anul următor.",
      temeiVot: "Codul administrativ, art. 129 alin. (4) lit. c) și art. 139 alin. (3) lit. c); " + OUG + ", art. I pct. 12 și art. II alin. (4) și (5)." }
  };

  function titlu(h) { var t = window.Titlu ? window.Titlu.curat(h[4], h[1]) : h[4]; return t ? t.replace(/[\s.;,]+$/, "") : h[1] ? "Hotărârea nr. " + h[1] : "Documentul de pe site-ul primăriei"; }
  function buton(u, text) { return url(u) ? '<a class="bt pr" href="' + url(u) + '" rel="noopener nofollow" target="_blank">' + text + "</a>" : ""; }
  function pe(d) { return d ? "pe " + C.zi(d) : ""; }
  function doc(eti, t, u, text) { return '<div class="doc"><p class="eti">' + eti + "</p><p>" + esc(t) + "</p>" + (url(u) ? '<div class="act">' + buton(u, text) + "</div>" : "") + "</div>"; }
  var SEMN = { votat: '<path d="M5 12.5l4.5 4.5L19 7.5"/>', posibil: '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.5v.1"/>', proiect: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>', gol: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5"/>' };
  function cap(s, eti, mare, sub) { return '<div class="s-' + s + '"><p class="stare"><svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">' + SEMN[s] + "</svg>" + eti + '</p><h2 class="mare" tabindex="-1">' + mare + '</h2><p class="mare2">' + sub + "</p>"; }

  /* răspunsul pentru o localitate: x = rândul ei din taxe.json, an = anul taxelor, z = ziua de azi */
  function raspuns(x, an, z) {
    var L = LEGE[an], cine = x.cg ? "Consiliul General al Capitalei" : "Consiliul local din " + esc(x.n), H = x.h || [], P = x.p || [], h = H[0], o = "";
    var inca = L && z <= L.pana, termen = L ? (inca ? " Consiliul mai poate vota până pe " + C.zi(L.pana) + "." : " Termenul de vot a fost " + C.zi(L.pana) + ".") : "";
    if (x.v && P[0]) {
      o = cap("votat", "Votate", "Da, taxele pe " + an + " sunt votate", cine + " a votat proiectul " + pe(x.v) + ". Hotărârea, cu numărul ei, nu am găsit-o încă pe site; mai jos e proiectul votat.") + doc("Proiectul votat", titlu([0, 0, 0, 0, P[0][1]]), P[0][2], "Deschide documentul");
    } else if (x.s === "votat") {
      var b = H.filter(function (y) { return y[2] === "n"; })[0] || h, m = H.filter(function (y) { return y[2] === "m"; })[0], A = H.filter(function (y) { return y !== b; });
      o = cap("votat", "Votate", "Da, taxele pe " + an + " sunt votate", cine + " a votat hotărârea" + (b[0] ? " " + pe(b[0]) : " în " + (an - 1) + " (ziua nu apare pe site)") + (m && m !== b ? " și a modificat-o" + (m[0] ? " " + pe(m[0]) : " apoi") : "") + ". Sumele sunt în anexele ei." +
        (b[3] === "mentinute" ? " Titlul spune că taxele <b>rămân la nivelul de acum</b>." : b[3] === "indexate" ? " Titlul spune că taxele sunt <b>indexate</b>, adică mărite cu inflația." : "")) +
        doc(b[2] === "m" ? "Modificarea hotărârii" : "Hotărârea", titlu(b), b[5], b[6] ? "Deschide documentul" : "Deschide hotărârea");
      if (b[6]) o += '<p class="nota">Titlul de pe site vorbește despre taxe, dar documentul din spatele lui pare să fie altul. Hotărârea o poți <a href="#cerere">cere primăriei</a>.</p>';
      if (L && h[0] && h[0] < L.din) o += '<p class="nota">Votul e dinainte de ' + C.zi(L.din) + ", când s-au schimbat regulile pentru " + an + ". " + (inca ? "Consiliul mai poate modifica hotărârea" : "Consiliul o putea modifica") + " până pe " + C.zi(L.pana) + ". Dacă apare o hotărâre nouă pe site, o vei vedea aici.</p>";
      if (A.length) o += alte("Tot despre taxele pe " + an, A);
    } else if (x.s === "posibil") {
      o = cap("posibil", "De verificat", "Probabil da, dar titlul nu spune anul", cine + " a votat " + pe(h[0]) + " o hotărâre despre impozite și taxe locale. Titlul nu spune pentru ce an, așa că deschide documentul și caută „" + an + "”.") + doc("Hotărârea", titlu(h), h[5], "Deschide hotărârea");
    } else if (x.s === "proiect") {
      o = cap("proiect", "Proiect", "Am găsit proiectul, nu și votul", "Primăria a publicat documente despre taxele pe " + an + (P[0][0] ? "; cel de mai jos e din " + C.zi(P[0][0]) : "") + ". Hotărârea votată nu am găsit-o încă." + termen) + doc("Ce a publicat primăria", titlu([0, 0, 0, 0, P[0][1]]), P[0][2], "Deschide documentul");
      if (P[0][3]) o += '<p class="nota">Titlul de pe site e al unei hotărâri, dar în document scrie „proiect de hotărâre”. De aceea nu îl socotim vot.</p>';
    } else {
      o = cap("gol", "Nu știm încă", "Nu am găsit hotărârea pentru " + an, (x.x === "registru" ? "Primăria își ține hotărârile pe un site care nu permite citirea automată. Le poți căuta tu acolo." : x.x === "refuz" ? "Site-ul primăriei nu s-a lăsat citit automat. Asta nu spune nimic despre vot: caută pe site, la hotărâri." : x.x === "fara" ? "Nu știm care e site-ul oficial al primăriei, așa că nu am avut unde căuta." :
        "Asta nu înseamnă că nu s-a votat. " + (x.u ? "Cea mai nouă hotărâre cu dată pe care o avem de aici e din " + C.zi(x.u) + "." : "De aici nu avem nicio hotărâre cu dată.")) + termen) +
        (url(x.w) ? '<div class="act" style="margin-top:16px">' + buton(x.w, x.x === "registru" ? "Deschide registrul de hotărâri" : "Deschide site-ul primăriei") + "</div>" : "");
    }
    if (x.a) o += alte("Alte taxe votate pentru " + an, x.a);
    if (x.cg) o += '<p class="nota">În București, impozitele și taxele locale le hotărăște Consiliul General, pentru toate sectoarele.</p>';
    return o + "</div>";
  }
  function alte(t, L) { return '<div class="alte"><h3>' + t + "</h3><ul>" + L.map(function (y) { return "<li>" + (url(y[5]) ? '<a href="' + url(y[5]) + '" rel="noopener nofollow" target="_blank">' + esc(titlu(y)) + "</a>" : esc(titlu(y))) + (y[0] ? ", " + C.zi(y[0]) : "") + "</li>"; }).join("") + "</ul></div>"; }

  /* județul: unde am găsit votul, unde doar proiectul */
  function judetul(T, j, l, jn) {
    var N = Object.keys(T.loc).sort(function (a, b) { return T.loc[a].n.localeCompare(T.loc[b].n, "ro"); }), G = function (f) { return N.filter(function (s) { return f.indexOf(T.loc[s].s) >= 0; }); };
    var V = G(["votat", "posibil"]), P = G(["proiect"]), gr = function (t, L) { return L.length ? '<div class="gr"><h3>' + t + " <small>(" + L.length + ")</small></h3><ul>" + L.map(function (s) { return "<li" + (s === l ? ' class="eu"' : "") + '><a href="?judet=' + j + "&amp;loc=" + s + '">' + esc(T.loc[s].n) + "</a></li>"; }).join("") + "</ul></div>" : ""; };
    $("judet").hidden = j === "bucuresti" || !(V.length + P.length); $("ju-h").textContent = "În " + (/^județul/i.test(jn) ? jn : "județul " + jn);
    $("ju-s").textContent = "Am găsit hotărârea la " + cate(V.length, "o localitate", "localități") + " din " + N.length + (P.length ? ", iar la " + (P.length === 1 ? "încă una" : "alte " + P.length) + " doar proiectul" : "") + ". La celelalte nu am găsit încă nimic, ceea ce nu înseamnă că nu au votat.";
    if (!V.length) $("ju-s").textContent = "Nu am găsit încă nicio hotărâre din cele " + N.length + " localități, doar proiecte la " + P.length + ". Asta nu înseamnă că nu s-a votat.";
    $("ju-l").innerHTML = gr("Hotărâre găsită", V) + gr("Doar proiectul", P);
  }

  function regula(an) {
    var L = LEGE[an]; Array.prototype.forEach.call(document.querySelectorAll(".an"), function (e) { e.textContent = an; }); document.title = document.title.replace(/20\d\d/, an);
    $("cauta").hidden = !L;
    if (L) { $("ca-l").innerHTML = L.cauta.map(function (x) { return "<li><b>" + x[0] + "</b><p>" + x[1] + "</p></li>"; }).join(""); $("ca-t").innerHTML = L.temei; }
    $("vo-l").innerHTML = ["Hotărârea despre taxe trece doar dacă votează pentru mai mult de jumătate din consilierii în funcție, nu doar din cei prezenți.", L ? L.vot : "", "Înainte de vot, proiectul se publică și poți trimite propuneri. <a href=\"../invata/#cv-parere\">Cum îți spui părerea</a>"].filter(Boolean).map(function (x) { return "<li>" + x + "</li>"; }).join("") ;
    var t = $("vo-t") || $("vot").appendChild(document.createElement("p")); t.id = "vo-t"; t.className = "tem"; t.innerHTML = "Temei: " + (L ? L.temeiVot : "Codul administrativ, art. 129 alin. (4) lit. c) și art. 139 alin. (3) lit. c).");
  }
  function cerere(n, an, cg) {
    $("cer").value = C.model(n ? { nume: cg ? "Municipiului București" : n } : null, "hotărârea " + (cg ? "Consiliului General" : "consiliului local") + " privind impozitele și taxele locale pentru anul " + an + ", cu toate anexele, sau, dacă nu a fost adoptată, proiectul ei;\n- raportul de specialitate și referatul de aprobare care au stat la baza ei");
  }

  function arata(R, j, l, jn) {
    window.Alege.get(j + "/date/taxe.json").then(function (T) {
      var x = T.loc[l]; if (!x) { $("st").textContent = "Nu avem încă date despre taxele din " + R.nume + "."; return; }
      regula(T.an); $("h").textContent = x.n + ": taxele pe " + T.an; $("sh").innerHTML = 'Hotărârea consiliului despre impozitul pe casă, teren și mașină și despre celelalte taxe locale. <a href="../judete/' + j + "/" + l + '/">Pagina localității</a>';
      document.title = x.n + ": taxele pe " + T.an + " | AccessInfo"; $("inainte").hidden = true; $("rz").hidden = false; $("rz").innerHTML = raspuns(x, T.an, azi());
      judetul(T, j, l, jn || ""); cerere(x.n, T.an, x.cg);
      if (window.Comparator) { $("h").textContent = "Cât plătești la " + x.n + " în " + T.an + "?"; $("cmp-t").hidden = true; window.Comparator.arata(j, l, x.n, jn || ""); }
    }).catch(function () { $("st").textContent = "Nu am putut încărca datele despre taxe. Încearcă din nou."; });
  }

  window.Taxe = { raspuns: raspuns, LEGE: LEGE };   // pentru teste
  if ($("rz") && window.Alege) {
    var d = new Date(), AN = d.getMonth() < 4 ? d.getFullYear() : d.getFullYear() + 1; regula(AN); cerere("", AN);
    window.Alege.get("taxe.json").then(function (T) { if (T.votat) $("tara").textContent = "Până la " + C.zi(T.actualizat) + " am găsit hotărârea pentru " + T.an + " la " + cate(T.votat, "o localitate", "localități") + ", iar la " + (T.proiect === 1 ? "încă una" : "alte " + T.proiect) + " doar proiectul. Căutăm în fiecare zi."; }).catch(function () {});
    window.Alege.porneste(arata);
    if (window.Comparator) window.Comparator.inceput();
  }
})();
