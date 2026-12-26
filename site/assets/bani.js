/* monitor.accessinfo.ro/bani/: ce se construiește la tine și din ce bani; la ce programe putea cere primăria și unde apare.
   Datele: monitor_colector/finantari.py (listele oficiale). Regulile și temeiurile: docs/FINANTARI.md. Niciun verdict: „nu apare pe listă” nu înseamnă „nu a cerut”. */
(function () {
  "use strict";
  var C = window.Civic, $ = function (i) { return document.getElementById(i); }, TARA = null, X = null, PAS = 8;
  // proiectul: [program, linia din „putea”, domeniul, titlul, valoarea, nerambursabil, grad, stadiu, an, 1 = prin asociație / 2 = numărat la celălalt program]
  var PR = {
    saligny: ["Anghel Saligny", "de la bugetul statului", "Programul național pornit în 2021 pentru drumuri, poduri, apă, canalizare și gaze. Banii vin de la bugetul statului, prin Ministerul Dezvoltării."],
    pnrr: ["PNRR", "bani europeni", "Planul Național de Redresare și Reziliență: bani de la Uniunea Europeană, o parte daruri, o parte împrumuturi luate de stat. Primăria nu îi dă înapoi, dacă respectă contractul."],
    ue: ["Fonduri europene", "2021-2027", "Programele regionale și naționale din perioada 2021-2027. Primăria pune de obicei o parte din bani de la ea."],
    afm: ["Fondul pentru mediu", "aprobate de AFM", "Administrația Fondului pentru Mediu strânge taxele de mediu și dă banii înapoi pe proiecte: iluminat, stații de încărcare, clădiri, apă. Lista arată ce s-a aprobat, nu ce s-a plătit."],
    pndl: ["PNDL", "de la bugetul statului", "Programul Național de Dezvoltare Locală, dinaintea lui Anghel Saligny. Contractele sunt din 2015-2020, iar unele lucrări încă nu sunt terminate."]
  }, ORD = ["saligny", "pnrr", "ue", "afm", "pndl"], CUL = { saligny: 1, pnrr: 3, ue: 4, afm: 6, pndl: 2 };
  var DOM = { drumuri: "Drumuri și poduri", apa: "Apă și canalizare", scoli: "Școli, grădinițe, creșe", cladiri: "Clădiri și blocuri", sanatate: "Sănătate", social: "Servicii sociale", transport: "Transport", energie: "Iluminat și energie", gaze: "Gaze", mediu: "Mediu și deșeuri", cultura: "Cultură", digital: "Digital și urbanism", locuinte: "Locuințe", centru: "Centrul localității", altele: "Altele" };
  var TIP = { "comună": ["comune", "comuna"], "oraș": ["orașe", "orașul"], "municipiu": ["municipii", "municipiul"], "sector": ["sectoare", "sectorul"] };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : ""; }
  function nr(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function cate(n, unu, multe) { return n === 1 ? unu : nr(n) + (n % 100 > 19 || n && n % 100 === 0 ? " de " : " ") + multe; }
  function zec(x) { return x >= 100 ? nr(x) : String(Math.round(x * 10) / 10).replace(".", ","); }
  function deLa(m) { var n = +m.replace(/\./g, ""); return /^[\d.]+$/.test(m) && (n % 100 > 19 || n % 100 === 0) ? " de " : " "; }
  function bani(v) {
    var m, x = v >= 999.5e6 ? [1e9, "miliard", "miliarde"] : v >= 999500 ? [1e6, "milion", "milioane"] : null;
    if (x) { m = zec(v / x[0]); return m === "1" ? "1 " + x[1] + " de lei" : m + deLa(m) + x[2] + " de lei"; }
    m = Math.round(v / 1000); return m ? (m === 1 ? "o mie" : cate(m, "", "mii")) + " de lei" : "sub o mie de lei";
  }
  function procente(x) { return Math.round(100 * x) + "%"; }

  /* ---------- ce spun cifrele ---------- */
  function suma(P, f) { return P.reduce(function (s, p) { return s + (f(p) ? p[5] : 0); }, 0); }
  function stadiu(p) {
    var g = p[6];
    if (p[0] === "afm") return "Aprobat" + (p[8] ? " în " + p[8] : "");
    if (p[7] === "f") return "Terminat" + (p[0] === "saligny" && p[8] ? " în " + p[8] : "");
    if (p[7] === "a") return "Aprobat, fără contract semnat încă";
    if (p[0] === "pnrr") return g >= .995 ? "Lucrări 100%, neînchis încă" : g ? "Lucrări " + (procente(g) === "0%" ? "sub 1%" : procente(g)) : "Lucrări neîncepute în evidențe";
    if (p[0] === "ue") return "În lucru";
    return g >= .995 ? "Plătit integral, neînchis încă" : g ? "Plătit " + (procente(g) === "0%" ? "sub 1%" : procente(g)) : "Contract semnat, încă nicio plată";
  }
  /* un rând pentru fiecare program la care se poate spune, după ghidul oficial, cine putea cere */
  function verdicte(d) {
    return (TARA.putea || []).map(function (r) {
      var A = d.p.filter(function (p) { return p[1] === r.k; }), R = d.r.filter(function (x) { return x[0] === r.k; }).sort(function (a, b) { return b[1] - a[1]; }), c = TARA.cota[r.k + "|" + d.tip] || [0, 0];
      var pot = (r.da || []).indexOf(d.tip) >= 0 ? "da" : (r.nu || []).indexOf(d.tip) >= 0 ? "nu" : "depinde";
      return { r: r, A: A, R: R, tuturor: pot === "da", pot: A.length ? "da" : pot, cota: c, s: A.length ? "primit" : R.length ? "respins" : pot === "nu" ? "nu" : "lipsa", suma: suma(A, function (p) { return p[9] !== 2; }) };
    });
  }
  function locul(d) {
    var g = TARA.grup[d.b], t = X.t; if (!g || g[1] < 6) return "";
    var c = TIP[d.tip][0];
    return "Jumătate din " + (d.tip === "sector" ? "sectoare" : c + "le cu un număr apropiat de alegători") + " au contracte de peste " + bani(g[0]) + ". " + esc(X.nume) + " are " + (t >= g[0] ? "mai mult" : "mai puțin") + ": " + (d.loc ? cate(d.loc, "una", c) + " din " + nr(g[1]) + (d.loc === 1 ? " are" : " au") + " contracte mai mici." : t ? "e cea mai mică sumă dintre cele " + nr(g[1]) + "." : "nu am găsit niciun contract.");
  }

  /* ---------- bucățile paginii ---------- */
  function rezumat(d) {
    var S = d.s || {}, L = ["saligny", "pnrr", "ue"].filter(function (k) { return S[k]; }), afm = suma(d.p, function (p) { return p[0] === "afm"; }), nou = suma(d.p, function (p) { return p[0] === "saligny" && p[7] === "a" && !p[9]; }), adi = d.p.filter(function (p) { return p[9] === 1; }), pndl = suma(d.p, function (p) { return p[0] === "pndl"; }), I = [];
    if (afm) I.push("<b>" + bani(afm) + "</b> aprobate de Fondul pentru mediu");
    if (nou) I.push("<b>" + bani(nou) + "</b> aprobate prin Anghel Saligny, fără contract semnat încă");
    if (adi.length) I.push("<b>" + bani(suma(adi, function () { return true; })) + "</b> prin asociații cu alte localități");
    if (pndl) I.push("<b>" + bani(pndl) + "</b> din programul mai vechi, PNDL");
    return (X.t ? '<p class="mare">' + bani(X.t) + '</p><p class="mare2">în contracte semnate din 2021 încoace, bani pe care ' + (X.cj ? "consiliul județean" : "primăria") + " nu trebuie să îi dea înapoi.</p>" : '<p class="mare2">Nu am găsit niciun contract semnat din 2021 încoace prin Anghel Saligny, PNRR sau fondurile europene.</p>') +
      (L.length ? '<div class="ban" aria-hidden="true">' + L.map(function (k) { return '<i style="flex:' + S[k] + ' 1 0;background:var(--i' + CUL[k] + ')"></i>'; }).join("") + '</div><ul class="leg">' + L.map(function (k) { return '<li><i style="background:var(--i' + CUL[k] + ')"></i><span>' + PR[k][0] + "</span><b>" + bani(S[k]) + "</b></li>"; }).join("") + "</ul>" : "") +
      (d.b ? '<p class="fata">' + locul(d) + "</p>" : "") + (I.length ? '<p class="inplus">În afara acestei sume: ' + I.join("; ") + ".</p>" : "");
  }
  function rand(p) {
    var g = p[6], cu = g != null && p[7] !== "a" && p[0] !== "afm";
    return '<li><div><b>' + esc(p[3]) + '</b><span class="et"><i style="background:var(--i' + CUL[p[0]] + ')"></i>' + PR[p[0]][0] + (p[0] === "pndl" || p[0] === "pnrr" || p[0] === "ue" ? p[8] ? ", " + p[8] : "" : "") + " · " + stadiu(p) + (p[9] === 1 ? " · prin asociație cu alte localități" : p[9] === 2 ? " · trecut și în celălalt program, nu îl numărăm de două ori" : "") + "</span>" +
      (cu ? '<span class="pg" aria-hidden="true"><i style="width:' + Math.round(100 * (p[7] === "f" ? 1 : g)) + '%"></i></span>' : "") + '</div><p>' + (p[5] ? bani(p[5]) : "suma nu e în listă") + (p[4] > p[5] * 1.05 ? "<small>din " + bani(p[4]) + "</small>" : "") + "</p></li>";
  }
  function proiecte() {
    var d = X.d, F = d.p.filter(function (p) { return (!X.dom || p[2] === X.dom) && (!X.pr || p[0] === X.pr); }), n = {}, D = [];
    d.p.forEach(function (p) { if (!X.pr || p[0] === X.pr) { if (!n[p[2]]) D.push(p[2]); n[p[2]] = (n[p[2]] || 0) + 1; } });
    $("dm").innerHTML = D.length > 1 ? '<button type="button" data-d="" aria-pressed="' + !X.dom + '">Toate</button>' + D.sort(function (a, b) { return n[b] - n[a]; }).map(function (k) { return '<button type="button" data-d="' + k + '" aria-pressed="' + (X.dom === k) + '">' + DOM[k] + " <small>" + n[k] + "</small></button>"; }).join("") : "";
    $("pl").innerHTML = F.length ? F.slice(0, X.cate).map(rand).join("") : '<li class="gol">Nu am găsit niciun proiect în listele oficiale.</li>';
    $("pm").hidden = F.length <= X.cate; $("pm").textContent = "Arată încă " + (F.length - X.cate);
  }
  function putea(d) {
    var V = verdicte(d), P = V.filter(function (v) { return v.tuturor; }), a = P.filter(function (v) { return v.s === "primit"; }).length, r = P.filter(function (v) { return v.s === "respins"; }).length, l = P.length - a - r, om = TIP[d.tip][0], N = { primit: 0, respins: 1, lipsa: 2, nu: 3 }, B = [];
    V.sort(function (x, y) { return N[x.s] - N[y.s] || (x.pot === "depinde") - (y.pot === "depinde") || y.suma - x.suma; });
    B.push(a ? "a primit bani de la <b>" + (a === P.length ? "toate" : a === 1 ? "unul singur" : a) + "</b>" : "nu a primit bani de la <b>niciunul</b>"); if (r) B.push("la <b>" + (r === 1 ? "unul" : r) + "</b> a cerut și a fost respinsă"); if (l && (a || r)) B.push("la <b>" + (l === 1 ? "unul" : l) + "</b> nu apare pe listă");
    $("ps").innerHTML = "Din " + cate(P.length, "singurul program deschis", "programe deschise") + " tuturor " + { "comună": "comunelor", "oraș": "orașelor", "municipiu": "municipiilor", "sector": "sectoarelor" }[d.tip] + ", " + esc(X.nume) + " " + B.join(B.length === 2 ? ", iar " : ", ") + ".";
    $("pt").innerHTML = V.map(function (v) {
      var R = v.R[0], pc = v.cota[1] ? v.cota[0] / v.cota[1] : 0;
      var ce = v.s === "primit" ? "<b>A primit</b> " + cate(v.A.length, "un proiect", "proiecte") + (v.suma ? ", " + bani(v.suma) : "") + "." + (v.R.length ? " A avut și o cerere respinsă." : "")
        : v.s === "respins" ? "<b>A cerut și a fost respinsă</b>" + (R[1] ? " în " + R[1] : "") + "." + (R[2] ? '</p><p class="motiv">Motivul scris de AFM: „' + esc(R[2].replace(/[„”"]/g, "’")) + "”" : "") + (url(R[3]) ? ' <a href="' + url(R[3]) + '" rel="noopener nofollow" target="_blank">Lista AFM</a>' : "")
          : v.s === "nu" ? "<b>Nu putea cere.</b>" : "<b>Nu apare pe listă.</b> Nu știm dacă a cerut.";
      return '<li class="v-' + v.s + '"><div class="v1"><b>' + esc(v.r.n) + '</b><span class="pot">' + (v.pot === "da" ? "Putea cere" : v.pot === "nu" ? "Nu putea cere" : "Depindea de condiții") + "</span></div><div class=\"v2\"><p>" + ce + "</p>" + (v.s === "nu" ? "" : '<p class="cota">' + (v.cota[0] === v.cota[1] ? "Au primit toate cele " + nr(v.cota[1]) + " " + om : v.cota[0] ? (v.cota[0] === 1 ? "A primit 1 din " : "Au primit " + nr(v.cota[0]) + " din ") + cate(v.cota[1], "", om) + (pc >= .01 ? " (" + procente(pc) + ")" : "") : "Nu a primit niciunul dintre cele " + nr(v.cota[1]) + " " + om) + ".</p>") +
        '<p class="tem">' + esc(v.r.ce) + (url(v.r.u) ? ' <a href="' + url(v.r.u) + '" rel="noopener nofollow" target="_blank">' + esc(v.r.t) + "</a>" : " " + esc(v.r.t)) + "</p></div></li>";
    }).join("");
    var Q = V.filter(function (v) { return v.s === "lipsa" && v.tuturor; });
    return Q.map(function (v) { return v.r.n; });
  }
  function acum(d) {
    var t = new Date(), A = (TARA.deschise || []).filter(function (x) { return new Date(x.pana + ":00+02:00") > t && x.pentru.indexOf(d.tip) >= 0; });
    $("ac").hidden = !A.length;
    $("ac").innerHTML = A.map(function (x) { var z = x.pana.split("T"); return "<h3>Se poate cere acum: " + esc(x.n) + "</h3><p>Până pe <b>" + C.zi(z[0]) + ", ora " + esc(z[1]) + "</b>. " + esc(x.ce) + ' <a href="' + url(x.u) + '" rel="noopener nofollow" target="_blank">Ghidul programului</a></p><p>Întreabă-ți primarul sau un consilier dacă au depus cererea.</p>'; }).join("");
  }
  function cerere(Q) {
    var ce = "lista cererilor de finanțare depuse din 2021 până în prezent (programul, titlul proiectului, suma cerută, data depunerii și rezultatul)" + (Q.length ? ";\n- documentele din care rezultă dacă s-a analizat depunerea unei cereri la: " + Q.join("; ") : "");
    $("cer").value = C.model({ nume: X.nume }, ce).replace("Către: Primăria Consiliul", "Către: Consiliul");
  }
  function vecini() {
    var J = X.J, T = {}, L = Object.keys(J).filter(function (s) { return J[s].n; }).map(function (s) { var d = J[s], S = d.s || {}; T[d.tip || ""] = 1; return { s: s, n: d.n, tip: d.tip || "", t: (S.saligny || 0) + (S.pnrr || 0) + (S.ue || 0), nr: d.p.length }; });
    var F = L.filter(function (x) { return !X.tipV || x.tip === X.tipV; }).sort(function (a, b) { return b.t - a.t || a.n.localeCompare(b.n, "ro"); }), m = (F[0] || {}).t || 1, K = Object.keys(T);
    $("vt").innerHTML = K.length > 1 ? ["municipiu", "oraș", "comună", "sector"].filter(function (k) { return T[k]; }).map(function (k) { return '<button type="button" data-v="' + k + '" aria-pressed="' + (X.tipV === k) + '">' + TIP[k][0].charAt(0).toUpperCase() + TIP[k][0].slice(1) + "</button>"; }).join("") : "";
    var i = F.map(function (x) { return x.s; }).indexOf(X.l), A = F.slice(0, X.totV ? F.length : 10);
    if (i >= A.length) A.push(F[i]);
    $("vl").innerHTML = A.map(function (x) { return '<li' + (x.s === X.l ? ' class="eu"' : "") + '><span class="po">' + (F.indexOf(x) + 1) + '</span><a href="?judet=' + X.j + "&amp;loc=" + x.s + '">' + esc(x.n) + '</a><span class="vb" aria-hidden="true"><i style="width:' + Math.max(.5, 100 * x.t / m) + '%"></i></span><b>' + (x.t ? bani(x.t) : "nimic găsit") + "</b></li>"; }).join("");
    $("vm").hidden = X.totV || F.length <= 10; $("vm").textContent = "Arată-le pe toate " + F.length;
    $("vc").hidden = X.cj; $("vc").innerHTML = '<a href="?judet=consilii-judetene&amp;loc=' + X.j + '">' + (X.j === "bucuresti" ? "Ce proiecte are Primăria Capitalei" : "Ce proiecte are consiliul județean") + "</a>";
  }
  function surse() {
    var L = TARA.la || {}, z = function (k) { return L[k] ? C.zi(L[k]) : "?"; };
    $("sz").innerHTML = "<li>Anghel Saligny și PNDL: listele Ministerului Dezvoltării, stadiul la " + z("saligny") + '. <a href="https://www.mdlpa.ro" rel="noopener">mdlpa.ro</a></li><li>PNRR: lista contractelor de la Ministerul Investițiilor și Proiectelor Europene, din ' + z("pnrr") + '. <a href="https://mfe.gov.ro/pnrr-dashboard/" rel="noopener">mfe.gov.ro</a></li><li>Fonduri europene 2021-2027: harta aceluiași minister, din ' + z("ue") + ". Vedem doar proiectele în care primăria e lider.</li><li>Fondul pentru mediu: listele cererilor aprobate și respinse, ultima din " + z("afm") + '. <a href="https://www.afm.ro" rel="noopener">afm.ro</a></li>';
  }
  function tara() {
    var P = TARA.prog, m = Math.max.apply(null, ORD.map(function (k) { return (P[k] || [0, 0])[1]; }));
    $("tr").innerHTML = ORD.filter(function (k) { return P[k]; }).map(function (k) { return '<li><div><b>' + PR[k][0] + "</b><span>" + PR[k][2] + '</span></div><div class="tb"><i style="width:' + 100 * P[k][1] / m + "%;background:var(--i" + CUL[k] + ')"></i></div><p><b>' + bani(P[k][1]) + "</b><span>" + cate(P[k][0], "un proiect", "proiecte") + (P[k][2] ? ", " + nr(P[k][2]) + " terminate" : "") + "</span></p></li>"; }).join("");
  }

  /* ---------- pagina ---------- */
  function arata(R, j, l, jn) {
    window.Alege.get(j + "/date/finantari.json").then(function (J) {
      var d = J[l]; if (!d) { $("st").textContent = "Nu avem încă finanțările pentru " + R.nume + "."; return; }
      var S = d.s || {}, cj = j === "consilii-judetene";
      X = { R: R, J: J, d: d, j: j, l: l, nume: R.nume, cj: cj, t: (S.saligny || 0) + (S.pnrr || 0) + (S.ue || 0), dom: "", pr: "", cate: PAS, tipV: d.tip || "", totV: false };
      $("h").textContent = X.nume + ": ce se construiește și din ce bani"; $("sh").innerHTML = "Din listele oficiale ale ministerelor și ale Fondului pentru mediu." + (cj ? "" : ' <a href="../judete/' + j + "/" + l + '/">Pagina localității</a>');
      document.title = X.nume + ": banii atrași | AccessInfo"; $("inainte").hidden = true; $("dupa").hidden = false;
      $("rz").innerHTML = rezumat(d);
      var K = ORD.filter(function (k) { return d.p.some(function (p) { return p[0] === k; }); });
      $("prs").innerHTML = '<option value="">Toate programele</option>' + K.map(function (k) { return '<option value="' + k + '">' + PR[k][0] + "</option>"; }).join(""); $("prf").hidden = K.length < 2;
      proiecte(); $("putea").hidden = !TIP[d.tip]; cerere(TIP[d.tip] ? putea(d) : []); acum(d);
      $("vh").textContent = cj ? "Consiliile județene și Primăria Capitalei" : jn && jn !== "București" ? "Restul județului " + jn.replace(/^județul /i, "") : "Celelalte sectoare"; vecini();
      if (location.hash) { var e = $(location.hash.slice(1)); if (e) e.scrollIntoView(); }
    }).catch(function () { $("st").textContent = "Nu am putut încărca finanțările. Încearcă din nou."; });
  }
  function csv() {
    var L = [["Program", "Domeniu", "Titlu", "Valoare totală (lei)", "Bani nerambursabili (lei)", "Stadiu", "An"]].concat(X.d.p.map(function (p) { return [PR[p[0]][0], DOM[p[2]], p[3], p[4], p[5], stadiu(p), p[8] || ""]; }));
    var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["\ufeff" + L.map(function (r) { return r.map(function (c) { c = String(c); return '"' + (/^[=+\-@]/.test(c) ? "'" : "") + c.replace(/"/g, '""') + '"'; }).join(";"); }).join("\r\n")], { type: "text/csv;charset=utf-8" }));
    a.download = "Bani atrasi " + X.l + ".csv"; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("button"); if (!b || !X) return;
    if (b.hasAttribute("data-d")) { X.dom = b.getAttribute("data-d"); X.cate = PAS; proiecte(); var q = $("dm").querySelector('[data-d="' + X.dom + '"]'); if (q) q.focus(); }
    else if (b.hasAttribute("data-v")) { X.tipV = b.getAttribute("data-v"); X.totV = false; vecini(); $("vt").querySelector('[data-v="' + X.tipV + '"]').focus(); }
    else if (b.id === "pm") { X.cate += 20; proiecte(); }
    else if (b.id === "vm") { X.totV = true; vecini(); }
    else if (b.id === "csv") csv();
  });
  window.Bani = { bani: bani, stadiu: stadiu, verdicte: function (d, T) { if (T) TARA = T; return verdicte(d); } };   // pentru teste
  if ($("rz")) {
    $("prs").addEventListener("change", function () { X.pr = this.value; X.dom = ""; X.cate = PAS; proiecte(); });
    fetch("tara.json?v=" + Math.floor(Date.now() / 6e5)).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (T) { TARA = T; tara(); surse(); window.Alege.porneste(arata); }).catch(function () { $("st").textContent = "Datele nu se încarcă acum. Încearcă din nou peste câteva minute."; });
  }
})();
