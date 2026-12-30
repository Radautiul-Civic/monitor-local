/* monitor.accessinfo.ro/participa/: proiectele de hotărâre la care primăriile primesc acum propuneri. Datele: monitor_colector/propuneri.py. Temeiurile: docs/EDUCATIE.md.
   Zilele rămase se arată doar când anunțul spune data. „Nu am găsit” nu devine niciodată „primăria nu a publicat”. Ce scrie omul nu pleacă din pagină. */
(function () {
  "use strict";
  var C = window.Civic, $ = function (i) { return document.getElementById(i); }, LN = C.LUNI.map(function (l) { return l.slice(0, 3) + "."; }), ARATATE = 20;
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : ""; }
  function azi() { var d = new Date(); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
  function plus(z, n) { var p = z.split("-"), d = new Date(Date.UTC(+p[0], p[1] - 1, +p[2] + n)); return d.toISOString().slice(0, 10); }
  function zile(a, b) { var f = function (x) { var p = x.split("-"); return Date.UTC(+p[0], p[1] - 1, +p[2]) / 864e5; }; return f(b) - f(a); }
  function leg(t, u) { return url(u) ? '<a href="' + url(u) + '" rel="noopener nofollow" target="_blank">' + esc(t) + "</a>" : esc(t); }
  function cate(n, unu, multe) { return n === 1 ? unu : C.cate(n, multe); }

  /* un rând: [termen, titlu, document, e-mail, publicat, zile de la publicare, hotărârea care pare să-l fi votat: data, document] */
  function deschis(x, z) { return x[6] ? false : x[0] ? x[0] >= z : !!(x[4] && x[5] && plus(x[4], x[5]) >= z); }
  function titlu(x) {
    var t = String(x[1] || "").replace(/\s+/g, " ").trim().replace(/^\W+/, "").replace(/[\s.;,\u2013-]+$/, ""), L = t.replace(/[^A-Za-zĂÂÎȘȚăâîșțŞŢşţ]/g, "");
    if (!t) return "Anunț de consultare publică";
    var c = t.replace(/^anun[tțţ]\S*\s.{0,150}?\bproiect\S* de (act normativ|hot[aă]r[aâ]re)\s*[:\u2013-]*\s*/i, "").replace(/^nr\.?\s*\d+\S*\s*(din [\d.\/]+)?\s*[:\u2013-]*\s*/i, "");   // „Anunț referitor la elaborarea unui proiect de act normativ: ...”
    if (c !== t && c.replace(/[\W\d_]/g, "").length > 18) t = (/^(privind|pentru|cu privire|referito)/i.test(c) ? "Proiect de hotărâre " : "") + c;
    if (t.length > 250) t = t.slice(0, 250).replace(/[\s,]*\S*$/, "") + "…";
    if (L.length > 14 && L.replace(/[a-zăâîșțşţ]/g, "").length > L.length * 0.8) t = t.toLocaleLowerCase("ro");
    t = t.replace(/\bp\.?h\.?c\.?l\b\.?/gi, "proiect de hotărâre");
    return t.charAt(0).toLocaleUpperCase("ro") + t.slice(1);
  }
  function ramas(x, z) {
    if (!x[0]) return '<div class="zi nu"><b>' + x[5] + "</b><span>" + (x[5] > 19 ? "de zile" : "zile") + " de la publicare</span></div>";
    var n = zile(z, x[0]), p = x[0].split("-");
    return '<div class="zi' + (n < 4 ? " gr" : "") + '"><b>' + +p[2] + " " + LN[p[1] - 1] + "</b><span>" + (n === 0 ? "azi, ultima zi" : n === 1 ? "mâine, ultima zi" : "mai sunt " + C.cate(n, "zile")) + "</span></div>";
  }
  function card(x, z, unde, i) {
    return '<li class="pr-c">' + ramas(x, z) + "<div>" + (unde ? '<p class="un">' + unde + "</p>" : "") + "<h3>" + esc(titlu(x)) + "</h3><p>" +
      (x[0] ? "Primăria primește propuneri până pe <b>" + C.zi(x[0]) + "</b>." : "Anunțul, publicat pe " + C.zi(x[4]) + ", dă " + C.cate(x[5], "zile") + " de la publicare. Verifică în document ziua exactă.") + '</p><div class="act">' +
      '<button type="button" class="bt pr" data-i="' + i + '">Scrie o propunere</button>' + (url(x[2]) ? '<a class="bt" href="' + url(x[2]) + '" rel="noopener nofollow" target="_blank">Citește anunțul</a>' : "") + "</div></div></li>";
  }
  function model(nume, x) {
    return "Către: Primăria " + (nume || "[localitatea]") + "\n\nSubsemnatul/Subsemnata [nume și prenume], în temeiul art. 7 din Legea nr. 52/2003 privind transparența decizională, trimit următoarea propunere la " + (x ? "proiectul: „" + titlu(x) + "”" : "proiectul de hotărâre [titlul și numărul lui]") +
      ".\n\n1. La ce articol sau anexă mă refer: [de exemplu, art. 3 sau anexa 1]\n2. Ce propun: [cum ar trebui să sune textul]\n3. De ce: [motivul, în două-trei fraze]\n\nVă rog să îmi confirmați înregistrarea propunerii. Dacă nu o preluați, vă rog să îmi comunicați justificarea scrisă, potrivit art. 12 alin. (3) din aceeași lege.\n\nDate de contact: [adresa ta de e-mail]\nData: " + C.zi(azi());
  }
  function cerere(nume) {
    return "Către: Primăria " + (nume || "[localitatea]") + "\n\nSubsemnatul/Subsemnata [nume și prenume], în temeiul art. 7 alin. (1) din Legea nr. 52/2003 privind transparența decizională în administrația publică, vă rog să îmi trimiteți proiectele de acte normative pe care le supuneți consultării publice, pe măsură ce sunt anunțate.\n\nDoresc să le primesc în format electronic, la adresa de e-mail [adresa ta].\n\nVă mulțumesc,\n[nume, dată, semnătură]";
  }
  /* răspunsul pentru o localitate: V = rândurile ei din date/<județ>/propuneri.json, w = site-ul primăriei */
  function raspuns(nume, V, z, w) {
    var D = V.filter(function (x) { return deschis(x, z); }).sort(function (a, b) { return (a[0] || "9") < (b[0] || "9") ? -1 : 1; }), T = V.filter(function (x) { return !x[6] && x[0] && x[0] < z; }).slice(0, 4), W = V.filter(function (x) { return x[6]; }).slice(0, 4), o;
    if (D.length) o = '<h2 class="mare" tabindex="-1">Da, poți scrie la ' + cate(D.length, "un proiect", "proiecte") + '</h2><p class="mare2">' + (D.length === 1 ? "Anunțul primăriei din " + esc(nume) + " e încă deschis." : "Anunțurile primăriei din " + esc(nume) + " sunt încă deschise.") + '</p><ul class="pl">' + D.map(function (x) { return card(x, z, "", V.indexOf(x)); }).join("") + "</ul>";
    else o = '<h2 class="mare" tabindex="-1">Nu am găsit acum un anunț deschis</h2><p class="mare2">' + (T.length ? "Ultimul termen pe care îl știm în " + esc(nume) + " a trecut pe " + C.zi(T[0][0]) + "." : "Asta nu înseamnă că primăria nu a publicat: poate nu am reușit noi să citim anunțul.") + ' Caută pe site-ul primăriei la „Transparență decizională” sau cere să primești proiectele pe e-mail.</p><div class="act" style="margin-top:16px"><a class="bt pr" href="#cerere">Cere proiectele</a>' + (url(w) ? '<a class="bt" href="' + url(w) + '" rel="noopener nofollow" target="_blank">Deschide site-ul primăriei</a>' : "") + "</div>";
    if (T.length) o += '<div class="vechi"><h3>Încheiate de curând</h3><ul>' + T.map(function (x) { return "<li>" + leg(titlu(x), x[2]) + ", propuneri până pe " + C.zi(x[0]) + "</li>"; }).join("") + "</ul></div>";
    if (W.length) o += '<div class="vechi"><h3>Par deja votate</h3><ul>' + W.map(function (x) { return "<li>" + leg(titlu(x), x[2]) + ". Am găsit " + leg("o hotărâre asemănătoare", x[6][1]) + ", din " + C.zi(x[6][0]) + (x[0] && x[0] >= z ? ", deși anunțul primește propuneri până pe " + C.zi(x[0]) + ". Întreabă la primărie dacă mai poți scrie" : "") + ".</li>"; }).join("") + "</ul></div>";
    return o;
  }

  var ALES = { nume: "", x: null };
  function scrie(nume, x, mergi) {
    ALES = { nume: nume, x: x }; $("prop").value = model(nume, x); var e = x && x[3], l = $("sc-la");
    l.hidden = !x; l.innerHTML = x ? (e ? "Adresa din anunț: " + esc(e) : "Adresa la care se trimite e scrisă în anunț.") + (url(x[2]) ? ' <a href="' + url(x[2]) + '" rel="noopener nofollow" target="_blank">Verifică în anunț</a>' : "") : "";
    $("scrie").hidden = false;
    if (mergi) { $("scrie").scrollIntoView(); $("prop").focus({ preventScroll: true }); }
  }
  function tara(T) {
    var z = azi(), R = T.r.filter(function (x) { return deschis([x[0], 0, 0, 0, x[7], x[8]], z); }), N = {}, tot = false;
    function rand(x) { return [x[0], x[4], x[5], x[6], x[7], x[8]]; }
    function arata() {
      var j = $("jd").value, L = R.filter(function (x) { return !j || x[1] === j; }), P = L.slice(0, tot ? 999 : ARATATE);
      $("to-l").innerHTML = P.map(function (x) { return card(rand(x), z, '<a href="?judet=' + esc(x[1]) + "&amp;loc=" + esc(x[2]) + '">' + esc(x[3]) + "</a>, " + esc(N[x[1]] || x[1]), R.indexOf(x)); }).join("") + (P.length < L.length ? '<li><button type="button" class="bt" id="to-m">Arată toate cele ' + L.length + "</button></li>" : "");
    }
    window.Alege.get("localitati.json").then(function (L) { L.forEach(function (j) { N[j[0]] = j[0] === "bucuresti" ? "București" : "județul " + j[1]; }); }).catch(function () {}).then(function () {
      var J = R.map(function (x) { return x[1]; }).filter(function (x, i, a) { return a.indexOf(x) === i; }).sort();
      $("to-s").textContent = R.length ? "Până la " + C.zi(T.actualizat) + " am găsit " + cate(R.length, "un proiect deschis", "proiecte deschise") + " în " + cate(R.map(function (x) { return x[1] + x[2]; }).filter(function (x, i, a) { return a.indexOf(x) === i; }).length, "o localitate", "localități") + ". Întâi, cele care se închid mai repede. Căutăm în fiecare zi." : "Acum nu am găsit niciun anunț deschis. Căutăm în fiecare zi: la începutul anului urmează proiectele de buget.";
      $("jd").innerHTML = '<option value="">Toată țara</option>' + J.map(function (j) { return '<option value="' + esc(j) + '">' + esc((N[j] || j).replace(/^județul /, "")) + "</option>"; }).join("");
      $("to-f").hidden = J.length < 3; arata();
    });
    $("jd").addEventListener("change", function () { tot = false; arata(); });
    $("to-l").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; if (b.id === "to-m") { tot = true; arata(); return; } var x = R[+b.getAttribute("data-i")]; scrie(x[3], rand(x), true); });
  }
  function arata(R, j, l) {
    window.Alege.get(j + "/date/propuneri.json").then(function (T) {
      var V = (T.loc || {})[l] || [], z = azi(), D = V.filter(function (x) { return deschis(x, z); });
      $("h").textContent = "Ce poți influența acum în " + R.nume; document.title = R.nume + ": ce poți influența acum | AccessInfo"; $("sh").innerHTML = 'Proiectele de hotărâre la care primăria primește propuneri. <a href="../judete/' + esc(j) + "/" + esc(l) + '/">Pagina localității</a>';
      $("rz").hidden = false; $("rz").innerHTML = raspuns(R.nume, V, z, R.site); $("rz").onclick = function (e) { var b = e.target.closest("button[data-i]"); if (b) scrie(R.nume, V[+b.getAttribute("data-i")], true); };
      if (D.length === 1) scrie(R.nume, D[0]); else $("scrie").hidden = true;
      $("cer").value = cerere(R.nume);
    }).catch(function () { $("st").textContent = "Nu am putut încărca datele despre proiecte. Încearcă din nou."; });
  }

  window.Participa = { raspuns: raspuns, model: model, cerere: cerere, deschis: deschis, titlu: titlu };   // pentru teste
  if ($("rz") && window.Alege) {
    $("cer").value = cerere("");
    $("sc-m").addEventListener("click", function () {
      location.href = "mailto:" + encodeURIComponent((ALES.x && ALES.x[3]) || "").replace(/%40/g, "@") + "?subject=" + encodeURIComponent("Propunere la proiectul de hotărâre" + (ALES.x ? ": " + titlu(ALES.x).slice(0, 90) : "")) + "&body=" + encodeURIComponent($("prop").value.replace(/\n/g, "\r\n"));
    });
    window.Alege.get("propuneri.json").then(tara).catch(function () { $("to-s").textContent = "Nu am putut încărca lista. Încearcă din nou mai târziu."; });
    window.Alege.porneste(arata);
  }
})();
