/* Comparatorul de taxe (monitor.accessinfo.ro/taxe/): cât plătești, față de anul trecut și față de localitățile asemănătoare. Datele: monitor_colector/taxe_comparator.py
   (judete/taxe-comparator.json, pentru toată țara, și <județ>/date/taxe-cifre.json, cu anii din urmă). O sumă apare doar dacă toate numerele ei sunt citite din hotărâre sau
   vin din lege; ce nu am putut citi se spune pe față. Regulile: docs/TAXE.md. */
(function () {
  "use strict";
  var $ = function (i) { return document.getElementById(i); }, NE = new Intl.NumberFormat("ro-RO", { maximumFractionDigits: 3 });
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : ""; }
  function cate(n, unu, multe) { return n === 1 ? unu : NE.format(n) + (n % 100 > 19 || n && n % 100 === 0 ? " de " : " ") + multe; }
  function lei(n) { return cate(n, "1 leu", "lei"); }
  function procent(c) { return NE.format(c) + "%"; }
  var LUCRU = {
    casa: { i: 0, t: "Casa", ce: "Casă de 100 mp", mic: "casa de 100 mp", cum: "din cărămidă sau beton, cu apă, canalizare, curent și încălzire, în zona A" },
    mica: { i: 1, t: "Mașina", ce: "Mașină de 1,6 litri, Euro 6", mic: "mașina de 1,6 litri, Euro 6,", cum: "benzină sau motorină" },
    diesel: { i: 2, t: "Mașina mai veche", ce: "Mașină de 1,9 litri, Euro 4", mic: "mașina de 1,9 litri, Euro 4,", cum: "de exemplu, o motorină din 2007" }
  };
  var TOT = ["casa", "mica", "diesel"], FEL = { m: ["municipii", "municipiile"], o: ["orașe", "orașele"], c: ["comune", "comunele"] };
  var IC = {
    casa: '<path d="M4 17 17 5l13 12M8 14v15h18V14M14 29v-8h6v8"/>',
    mica: '<path d="M7 24H3v-6l4-2 4-7h11l5 7 4 2v6h-3M13 24h9M12 16h13"/><circle cx="10" cy="24" r="3"/><circle cx="25" cy="24" r="3"/>',
    gunoi: '<path d="M8 11h18l-2 19H10zM5 11h24M13 11V6h8v5M14 16v9M20 16v9"/>'
  };
  IC.diesel = IC.mica;
  function ico(k) { return '<svg viewBox="0 0 34 34" aria-hidden="true">' + IC[k] + "</svg>"; }
  function val(x, k, an) { return x && x[5][an] ? x[5][an][LUCRU[k].i] : null; }

  /* localitățile asemănătoare: același fel (municipiu, oraș, comună), cele mai apropiate ca număr de alegători, cu suma știută în același an */
  function seamana(T, eu, k, an, n) {
    if (!eu[4]) return [];
    return T.filter(function (x) { return x[3] === eu[3] && x[4] && !(x[0] === eu[0] && x[1] === eu[1]) && val(x, k, an); })
      .map(function (x) { return [Math.abs(Math.log(x[4] / eu[4])), x]; }).filter(function (x) { return x[0] < 0.7; })
      .sort(function (a, b) { return a[0] - b[0]; }).slice(0, n || 10).map(function (x) { return x[1]; });
  }
  function bara(nume, leg, v, M, eu) {
    return "<li" + (eu ? ' class="eu"' : "") + '><span class="bn">' + (leg ? '<a href="?judet=' + leg[0] + "&amp;loc=" + leg[1] + '">' + esc(nume) + "</a>" : esc(nume)) +
      '</span><span class="bb"><i style="width:' + (v / M * 100).toFixed(1) + '%"></i></span><span class="bv">' + NE.format(v) + " lei</span></li>";
  }
  function bare(li, cap) { return '<ol class="bare">' + li.slice(0, cap).join("") + "</ol>" + (li.length > cap ? "<details><summary>Arată încă " + (li.length - cap) + '</summary><ol class="bare">' + li.slice(cap).join("") + "</ol></details>" : ""); }

  // ---- bonul
  function rand(k, s, a, ant) {
    var x = s - a, d = !a ? "" : Math.abs(x) < 1 ? "la fel ca în " + ant : "cu " + lei(Math.abs(x)) + (x > 0 ? " mai mult" : " mai puțin") + " decât în " + ant;
    return "<li>" + ico(k) + "<div><b>" + LUCRU[k].ce + "</b><small>" + LUCRU[k].cum + "</small></div><p><b>" + NE.format(s) + " lei</b><small>pe an" + (d ? ", " + d : "") + "</small></p></li>";
  }
  function bon(nume, A, an) {
    var x = A[an] || {}, y = A[an - 1] || {}, o = TOT.filter(function (k) { return x[k]; }).map(function (k) { return rand(k, x[k], y[k], an - 1); }).join("");
    if (o && x.g) o += "<li>" + ico("gunoi") + "<div><b>Gunoiul, de persoană</b><small>taxa de salubrizare din aceeași hotărâre</small></div><p><b>" + NE.format(x.g) + " lei</b><small>pe lună</small></p></li>";
    if (!o) return "";
    return '<div class="bon"><p class="bc">' + esc(nume) + ", taxele pe " + an + "</p><ul>" + o + "</ul>" + (x.s === "vechi" ? '<p class="bt2">Sumele au în ele cei 7,3%. Vezi alături de ce s-ar putea să nu se mai aplice.</p>' : "") + (x.b ? '<p class="bt2">Dacă plătești tot anul până la 31 martie, ai o reducere de ' + x.b + "%.</p>" : "") +
      '<p class="bs">' + (x.n ? esc(x.n) + " " : (x.nr ? "Hotărârea nr. " + x.nr + (x.z ? " din " + x.z.split("-").reverse().join(".") : "") : "Hotărârea consiliului") + ", citită automat. ") + (url(x.u) ? '<a href="' + url(x.u) + '" rel="noopener nofollow" target="_blank">Verifică în document</a>' : "") + "</p></div>";
  }

  // ---- ce a ales consiliul, ce a hotărât legea
  function ales(A, an, cg) {
    var x = A[an] || {}, z = an === 2026 && A[2027] && A[2027].s ? A[2027] : x, cine = cg ? "Consiliul General" : "Consiliul local", o = "";
    if (x.c) {
      var max = x.c > 0.2 ? 0.3 : 0.2, p = ((Math.min(max, Math.max(0.08, x.c)) - 0.08) / (max - 0.08) * 100).toFixed(1);
      o += '<div class="al1"><h3>Cota pentru case: ' + procent(x.c) + "</h3><p>Legea lasă consiliul să aleagă între 0,08% și 0,2%. Cu cât cota e mai mare, cu atât plătești mai mult.</p>" +
        '<div class="rigla" role="img" aria-label="Cota de ' + procent(x.c) + ", pe o scară de la 0,08% la " + procent(max) + '"><i style="left:' + p + '%"></i></div><div class="rl"><span>0,08%<br>cea mai mică</span><span>' + (max > 0.2 ? "0,3%<br>cu tot cu majorări" : "0,2%<br>cea mai mare") + "</span></div></div>";
    }
    if (z.s === "vechi" && (an === 2027 || z !== x)) o += '<div class="al1"><h3>' + (z.z ? "Votată înainte să se schimbe regula" : "Are cei 7,3%") + "</h3><p>Hotărârea" + (z.z ? " din " + z.z.split("-").reverse().join(".") : "") + " mărește cu 7,3% și casa, și mașina. Din 11 decembrie 2026, aceste impozite nu mai cresc singure: cei 7,3% se puteau adăuga doar prin vot, până la 31 decembrie. " + (z.z ? "Nu știm dacă aici s-a mai votat ceva după aceea." : "Nu am putut citi data votului.") + " Întreabă la primărie.</p></div>";
    else if (z.s && (an === 2027 || z !== x)) o += '<div class="al1"><h3>' + (z.s === "da" ? "A adăugat cei 7,3% pentru 2027" : "Nu a adăugat cei 7,3% pentru 2027") + "</h3><p>" + (z.s === "da" ?
      cine + " putea păstra nivelul din 2026 la casă, teren și mașină. A ales să adauge 7,3%, cât inflația." : "Consiliile puteau adăuga 7,3% la casă, teren și mașină. " + cine + " a păstrat nivelul din 2026.") + "</p></div>";
    if (x.ad) o += '<div class="al1"><h3>Are cote adiționale</h3><p>' + cine + " a pus un procent în plus la " + ({ c: "case", m: "mașini" }[x.ad] || "unele impozite") + ". Nu putem socoti sigur suma" + (x.ad === "c" ? " pentru casă" : x.ad === "m" ? " pentru mașină" : "") + ", așa că nu o dăm. Caută în document „cotă adițională”.</p></div>";
    return o ? '<section class="ales"><h2>Ce a hotărât consiliul</h2><div class="al2">' + o + "</div></section>" : "";
  }

  // ---- față de localități asemănătoare
  function fata(T, eu, k, an) {
    var S = seamana(T, eu, k, an), a = val(eu, k, an), f = FEL[eu[3]]; if (S.length < 4) return "";
    var V = S.map(function (x) { return val(x, k, an); }), sub = V.filter(function (v) { return a && v < a; }).length, peste = V.filter(function (v) { return a && v > a; }).length, n = V.length;
    var R = S.map(function (x) { return [x[2], val(x, k, an), x]; }); if (a) R.push([eu[2], a, null]);
    R.sort(function (x, y) { return x[1] - y[1] || (x[2] ? 1 : 0) - (y[2] ? 1 : 0) || x[0].localeCompare(y[0], "ro"); });
    var M = R[R.length - 1][1], din = function (c) { return c === n ? "la toate cele " + n + " " + f[0] : "la " + c + " din " + n + " " + f[0]; };
    var v = !a ? "La " + f[1] + " asemănătoare, pentru " + LUCRU[k].mic + " se plătesc " + (R[0][1] === M ? lei(M) : "între " + NE.format(R[0][1]) + " și " + lei(M)) + " pe an." :
      sub + peste === 0 ? "Aici plătești <b>la fel</b> ca " + din(n) + " asemănătoare." :
      peste > sub ? "Aici plătești <b>mai puțin</b> decât " + din(peste) + " asemănătoare" + (n - peste - sub ? ", iar la " + cate(n - peste - sub, "una e la fel", "e la fel") : "") + "." :
      sub > peste ? "Aici plătești <b>mai mult</b> decât " + din(sub) + " asemănătoare" + (n - peste - sub ? ", iar la " + cate(n - peste - sub, "una e la fel", "e la fel") : "") + "." : "Aici plătești <b>cam cât</b> la " + f[1] + " asemănătoare.";
    return '<p class="verd">' + v + "</p>" + bare(R.map(function (x) { return bara(x[0], x[2], x[1], M, !x[2]); }), 20);
  }
  function similare(T, eu, an) {
    var K = TOT.filter(function (k) { return seamana(T, eu, k, an).length >= 4; }), f = FEL[eu[3]]; if (!K.length) return "";
    var vm = seamana(T, eu, K[0], an).map(function (x) { return x[4]; });
    return '<section class="sim" data-an="' + an + '"><h2>Față de ' + f[0] + " ca " + esc(eu[2]) + '</h2><p class="sub">Aceleași exemple, pe ' + an + ", la " + f[1] + " cele mai apropiate ca număr de alegători: " + esc(eu[2]) + " are " + NE.format(eu[4]) + ", celelalte între " +
      NE.format(Math.min.apply(0, vm)) + " și " + NE.format(Math.max.apply(0, vm)) + ". Intră doar cele la care am putut citi hotărârea.</p>" +
      (K.length > 1 ? '<div class="fel" role="group" aria-label="Ce compari">' + K.map(function (k, i) { return '<button type="button" data-k="' + k + '" aria-pressed="' + !i + '">' + LUCRU[k].t + "</button>"; }).join("") + "</div>" : "") + '<div class="ft" aria-live="polite">' + fata(T, eu, K[0], an) + "</div></section>";
  }

  // ---- anii din urmă
  function ani(nume, A) {
    function unul(k, t) {
      var Y = Object.keys(A).filter(function (a) { return A[a][k]; }).sort(); if (Y.length < 3) return "";
      var M = Math.max.apply(0, Y.map(function (a) { return A[a][k]; })), din = +Y[0], pana = +Y[Y.length - 1], o = "";
      for (var a = din; a <= pana; a++) { var v = (A[a] || {})[k]; o += v ? "<li" + (a === pana ? ' class="eu"' : "") + "><b>" + NE.format(v) + '</b><i style="height:' + Math.max(4, v / M * 150).toFixed(0) + 'px"></i><span>' + a + "</span></li>" : '<li class="lip"><b>nu știm</b><i></i><span>' + a + "</span></li>"; }
      return '<div class="an1"><h3>' + t + ', lei pe an</h3><ol class="col">' + o + "</ol></div>";
    }
    var o = unul("casa", "Casă de 100 mp") + unul("mica", "Mașină de 1,6 litri");
    return o ? '<section class="anii"><h2>Cum s-au schimbat, an de an</h2><p class="sub">Saltul din 2026 vine din lege: Legea nr. 239/2025 a mărit în toată țara valoarea la care se socotesc casele și impozitul pe mașini. De consiliul din ' + esc(nume) + ' depind cota și procentele adăugate.</p><div class="an2">' + o + "</div></section>" : "";
  }

  // ---- județul
  function judet(T, j, jn, l) {
    var ia = function (a) { return T.filter(function (x) { return x[0] === j && val(x, "casa", a); }); }, an = ia(2027).length < 6 ? 2026 : 2027, L = ia(an); if (L.length < 3) return "";
    return '<section class="jud" id="in-judet"><h2>Aceeași casă, în ' + (/^județul|bucure/i.test(jn) ? esc(jn) : "județul " + esc(jn)) + '</h2><p class="sub">Impozitul pe ' + an + " pentru casa de 100 mp, la " + cate(L.length, "o localitate", "localități") + " la care am putut citi hotărârea. Între orașe și comune diferența vine mai ales din lege: aceeași casă e socotită cam de două ori mai scump la oraș.</p>" +
      ["m", "o", "c"].map(function (f) {
        var G = L.filter(function (x) { return x[3] === f; }).sort(function (a, b) { return val(a, "casa", an) - val(b, "casa", an) || a[2].localeCompare(b[2], "ro"); }); if (!G.length) return "";
        var P = {}; G.forEach(function (x) { var v = val(x, "casa", an); (P[v] = P[v] || []).push(x); });
        return "<h3>" + (G.length === 1 ? { m: "Municipiu", o: "Oraș", c: "Comună" } : { m: "Municipii", o: "Orașe", c: "Comune" })[f] + '</h3><ul class="gal">' + Object.keys(P).sort(function (a, b) { return a - b; }).map(function (v) {
          return "<li><b>" + lei(+v) + (P[v].length > 1 ? "<small>la " + cate(P[v].length, "una", "localități") + "</small>" : "") + "</b><p>" + P[v].map(function (x) { return '<a href="?judet=' + j + "&amp;loc=" + x[1] + '"' + (x[1] === l ? ' class="eu"' : "") + ">" + esc(x[2]) + "</a>"; }).join(", ") + "</p></li>";
        }).join("") + "</ul>";
      }).join("") + "</section>";
  }

  // ---- toată țara
  function tara(T) {
    var da = 0, nu = 0, o = ""; T.forEach(function (x) { var s = (x[5]["2027"] || [])[4]; if (s === "da") da++; else if (s === "nu") nu++; });
    if (da + nu > 30) o += '<section class="t73"><h2>Câte consilii au adăugat cei 7,3%?</h2><p class="sub">Pentru 2027, fiecare consiliu putea să adauge 7,3% la impozitul pe casă, teren și mașină sau să păstreze nivelul din 2026. Am aflat răspunsul din ' + cate(da + nu, "o hotărâre", "hotărâri") + '.</p><div class="ban"><p><b>' + nu + "</b> " + (nu === 1 ? "a" : "au") + " păstrat nivelul</p><p><b>" + da + "</b> " + (da === 1 ? "a" : "au") + ' adăugat 7,3%</p></div><div class="banb" aria-hidden="true"><i style="flex:' + nu + '"></i><i class="da" style="flex:' + da + '"></i></div></section>';
    var de = function (a) { return T.filter(function (x) { return x[3] === "m" && val(x, "casa", a); }); }, an = de(2027).length >= 12 ? 2027 : 2026;
    var L = de(an).sort(function (a, b) { return val(a, "casa", an) - val(b, "casa", an) || a[2].localeCompare(b[2], "ro"); });
    if (L.length >= 8) { var M = val(L[L.length - 1], "casa", an); o += '<section class="jud"><h2>Aceeași casă, în alt municipiu</h2><p class="sub">Impozitul pe ' + an + " pentru o casă de 100 mp, din cărămidă, cu toate instalațiile, în zona A. Doar municipiile la care am putut citi hotărârea.</p>" + bare(L.map(function (x) { return bara(x[2], x, val(x, "casa", an), M); }), 24) + "</section>"; }
    return o;
  }

  var T = null, CER = 0;
  function toate() { return T ? Promise.resolve(T) : window.Alege.get("taxe-comparator.json").then(function (d) { T = d.L; return T; }); }
  function arata(j, l, nume, jn) {
    var E = $("cmp"), nr = ++CER; E.innerHTML = ""; E.hidden = true; $("cmp-t").hidden = true;
    return Promise.all([toate(), window.Alege.get(j + "/date/taxe-cifre.json").catch(function () { return {}; }), window.Alege.get("localitati.json")]).then(function (d) {
      if (nr !== CER) return;
      var L = d[0], A = (d[1].loc || {})[l] || {}, eu = L.filter(function (x) { return x[0] === j && x[1] === l; })[0], cg = j === "bucuresti";
      if (!eu) { var J = d[2].filter(function (x) { return x[0] === j; })[0], u = (J ? J[2] : []).filter(function (x) { return x[1] === l; })[0] || []; eu = [j, l, nume, u[2] || "c", u[3] || 0, {}]; }
      var are = function (a) { var x = A[a] || {}; return x.casa || x.mica; }, an = are(2027) ? 2027 : are(2026) ? 2026 : A[2027] ? 2027 : 2026, sus = bon(nume, A, an), a2 = ales(A, an, cg);
      var ac = seamana(L, eu, "casa", an).length >= 4 ? an : an === 2027 ? 2026 : 2027, o = "";   // anul comparației: al bonului, dacă sunt destule localități
      if (sus) o = (an === 2026 ? '<p class="nota">Sumele sunt pe 2026: pe 2027 nu am putut citi încă toate cifrele.</p>' : "") + '<div class="doi">' + sus + a2 + "</div>";
      else if (!cg) o = '<p class="nota">Nu am putut citi sumele din hotărârea de aici: fie nu am găsit documentul cu anexele lui, fie e o scanare prea slabă. Nu ghicim. Mai jos vezi cât se plătește la localități asemănătoare și unde e documentul.</p>' + a2;
      o += (cg ? "" : similare(L, eu, ac)) + ani(nume, A) + (cg ? "" : judet(L, j, jn || "", l));
      E.innerHTML = o; E.hidden = !o;
      var F = E.querySelector(".fel"); if (F) F.addEventListener("click", function (e) {
        var b = e.target.closest("button"); if (!b) return; Array.prototype.forEach.call(F.children, function (c) { c.setAttribute("aria-pressed", String(c === b)); });
        E.querySelector(".ft").innerHTML = fata(L, eu, b.getAttribute("data-k"), ac);
      });
    }).catch(function () { /* fără comparator, pagina rămâne cu hotărârea */ });
  }
  function inceput() {
    var j = new URLSearchParams(location.search).get("judet") || "", l = new URLSearchParams(location.search).get("loc"); if (l || !/^[a-z-]{3,20}$/.test(j)) j = "";
    Promise.all([toate(), j ? window.Alege.get("localitati.json") : []]).then(function (d) {
      var L = d[0], J = d[1].filter(function (x) { return x[0] === j; })[0], o = J ? judet(L, j, J[1], "") : ""; if (J) $("h").textContent = "Cât plătești în " + (/bucure/i.test(J[1]) ? J[1] : "județul " + J[1]) + "?"; if (!o) o = tara(L); if (o && !CER) { $("cmp-t").innerHTML = o; $("cmp-t").hidden = false; }
    }).catch(function () {});
  }
  window.Comparator = { arata: arata, inceput: inceput, seamana: seamana, fata: fata, bon: bon, ales: ales };
})();
