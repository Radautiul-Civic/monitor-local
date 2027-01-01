/* monitor.accessinfo.ro/localitatea-mea/: anul localității în cartonașe, cinci misiuni după cât se vede din ea, pașaportul și afișul.
   Profilurile și regulile: docs/LOCALITATI.md. Nimic din ce face omul aici nu pleacă de pe dispozitivul lui. */
(function () {
  "use strict";
  var C = window.Civic, T = window.Teme, $ = function (i) { return document.getElementById(i); }, X = null;
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : ""; }
  function doi(n) { return ("0" + n).slice(-2); }
  function iso(d) { return d.getFullYear() + "-" + doi(d.getMonth() + 1) + "-" + doi(d.getDate()); }
  function mare(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  function scurt(t, n) { return t.length > n ? t.slice(0, n - 3).replace(/\s\S*$/, "") + "…" : t; }
  function ziLuna(s) { return C.zi(s).replace(/ \d{4}$/, ""); }

  /* ---------- ce știm: anul și profilul ---------- */
  function anul(azi) { return azi.getMonth() < 2 ? azi.getFullYear() - 1 : azi.getFullYear(); }   // în ianuarie și februarie se povestește anul încheiat
  function cifre(R, azi) {
    azi = azi || new Date(); var A = iso(azi), an = anul(azi), v = {}, H = [], luni = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], teme = {}, zile = {}, cuT = 0, cuD = 0, max = 0, recente = 0;
    (R.hcl || []).forEach(function (x) { if (x[1] !== an || v[x[0]] || x[2] && x[2] > A) return; v[x[0]] = 1; H.push(x); });
    H.forEach(function (x) {
      max = Math.max(max, x[0]); if (x[2]) { cuD++; luni[+x[2].slice(5, 7) - 1]++; zile[x[2]] = 1; }
      var t = T.din(x[3]); if (t.length) { cuT++; teme[t[0]] = (teme[t[0]] || 0) + 1; }
    });
    (R.pv || []).forEach(function (x) { if (x[0] && x[0].slice(0, 4) === String(an) && x[0] <= A) zile[x[0]] = 1; });
    recente = (R.hcl || []).filter(function (x) { return x[1] >= an - 1; }).length;
    var D = C.date(R), bune = D.H.length, tot = H.length >= .7 * max;   // „tot”: avem aproape tot anul, deci se pot face comparații între luni și între teme
    return { D: D, an: an, n: H.length, max: max, tot: tot, putine: H.length < .4 * max && max < 1500, luni: luni, cuD: cuD, cuT: cuT, teme: Object.keys(teme).map(function (k) { return [k, teme[k]]; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, 4),
      zile: Object.keys(zile).length, pv: (R.pv || []).filter(function (x) { return x[0] && x[0].slice(0, 4) === String(an); }).length, incheiat: an < azi.getFullYear(),
      profil: bune >= 8 ? "vedere" : bune ? "jumatate" : recente ? "numere" : "nevazuta" };
  }
  var PREF = ["cultura", "scoli", "drumuri", "sanatate", "social", "energie", "apa", "taxe", "salubritate", "investitii"];
  var RUTINA = /^(pentru |privind )?(modific|complet|rectific|actualiz|indrept|revoc|abrog|stabilire tarif|prelung)|organigram|stat\w* de functii|retel\w* scolar|buget|indicator|regulament/;
  function surpriza(Z) {   // o hotărâre despre viața de zi cu zi, nu una de procedură
    var i, H = Z.D.H.filter(function (x) { return x.an === Z.an && x.t.length < 190 && !RUTINA.test(x.t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()); });
    for (i = 0; i < PREF.length; i++) { var g = H.filter(function (x) { return T.din(x.t)[0] === PREF[i]; })[0]; if (g) return [g, PREF[i]]; }
    return null;
  }

  /* ---------- cartonașele ---------- */
  function cart(cul, corp, cls) { return '<li class="ct ' + (cls || "") + '" style="--t:var(--t' + cul + ");--i:var(--i" + cul + ')">' + corp + "</li>"; }
  function cartonase() {
    var Z = X.Z, D = Z.D, R = X.R, h = "", s, m, mm, pz = window.Peisaj ? window.Peisaj.desen({ judet: X.j, loc: X.l, tip: R.tip, alt: null, cod: null, ora: 12 }) : null;
    h += '<li class="ct cop"' + (pz ? ' style="background:' + pz.cer + '"' : "") + '><p class="mic">' + (Z.incheiat ? "Anul " + Z.an : Z.an + ", până azi") + '</p><p class="nume">' + esc(D.nume) + "</p><p>" + esc(mare(R.tip || "localitate")) + (X.jn && X.jn !== "București" ? ", " + (/^județ/i.test(X.jn) ? esc(X.jn) : "județul " + esc(X.jn)) : ", București") + "</p>" + (pz ? pz.svg : "") + "</li>";
    if (Z.n && Z.putine) h += cart(1, '<p class="mic">Ultima hotărâre găsită din ' + Z.an + ' are numărul</p><p class="cif">' + Z.max + "</p><p>Noi am găsit doar <b>" + (Z.n === 1 ? "o hotărâre" : C.cate(Z.n, "hotărâri")) + '</b>. Restul nu apar acolo unde știm să citim.</p><p class="jos">Hotărârile se numără de la 1, în fiecare an.</p>');
    else if (Z.n) h += cart(1, '<p class="mic">Am găsit</p><p class="cif">' + Z.n + "</p><p><b>" + (Z.n % 100 > 19 || Z.n % 100 === 0 ? "de " : "") + (Z.n === 1 ? "hotărâre" : "hotărâri") + "</b> ale consiliului local din " + Z.an + ".</p>" + (Z.max > Z.n && Z.max < Z.n * 4 + 20 ? '<p class="jos">Ultima are numărul ' + Z.max + ", deci unele ne lipsesc.</p>" : ""));
    if (Z.tot && Z.cuT >= 6 && Z.cuT > Z.n * .4 && Z.teme.length > 1) { mm = Z.teme[0][1]; h += cart(3, '<p class="mic">Despre ce s-a hotărât cel mai des</p><ol class="bare">' + Z.teme.map(function (t) { return '<li><span>' + esc(T.nume(t[0])) + "<b>" + t[1] + '</b></span><i style="width:' + Math.max(6, Math.round(100 * t[1] / mm)) + '%"></i></li>'; }).join("") + "</ol>"); }
    if (Z.tot && Z.cuD >= 12 && Z.cuD > Z.n * .8) { m = Z.luni.indexOf(Math.max.apply(null, Z.luni)); mm = Z.luni[m]; h += cart(2, '<p class="mic">Luna cea mai plină</p><p class="cuv">' + mare(C.LUNI[m]) + "</p><p>" + C.cate(mm, "hotărâri") + '.</p><div class="col" aria-hidden="true">' + Z.luni.map(function (n, i) { return '<i' + (i === m ? ' class="v"' : "") + ' style="height:' + Math.round(100 * n / mm) + '%"></i>'; }).join("") + '</div><div class="col2" aria-hidden="true"><span>ian.</span><span>dec.</span></div>'); }
    s = surpriza(Z); if (s) h += cart(4, '<p class="mic">Știai de asta?</p><p class="hot">' + esc(scurt(s[0].t, 170)) + "</p><p>" + (s[0].d ? "Hotărâtă pe " + ziLuna(s[0].d) + ". " : "") + (url(s[0].u) ? '<a href="' + url(s[0].u) + '" rel="noopener nofollow" target="_blank">Deschide documentul</a>' : "") + "</p>");
    if (D.cons) h += cart(5, '<p class="mic">Cine votează pentru tine</p><p class="cif">' + D.cons + "</p><p><b>" + (D.cons > 19 ? "de " : "") + "consilieri locali</b>. Bugetul trece cu cel puțin " + C.cate(D.abs, "voturi") + ', dacă toți sunt în funcție.</p><div class="sc2" aria-hidden="true">' + new Array(D.cons + 1).join("0").split("").map(function (_, i) { return "<i" + (i < D.abs ? ' class="v"' : "") + "></i>"; }).join("") + "</div>");
    var gr = Z.n ? 0 : (R.grupe || []).filter(function (x) { return x[3] === Z.an; }).length;   // documente cu mai multe hotărâri la un loc: se arată, nu se numără
    if (gr) h += cart(1, '<p class="mic">Hotărâri la grămadă</p><p class="cif">' + gr + "</p><p>" + (gr === 1 ? "document" : gr % 100 > 19 || gr % 100 === 0 ? "de documente" : "documente") + " din " + Z.an + ', cu mai multe hotărâri la un loc sau fără număr în titlu. De aceea nu le putem număra una câte una.</p><p class="jos">Le găsești pe pagina localității, la „Alte documente cu hotărâri”.</p>');
    else if (X.V) h += cart(Z.n ? 6 : 1, Z.n ? '<p class="mic">Cât se vede din județ</p><p class="cif">' + X.V[0] + "</p><p>din " + C.cate(X.V[1], "localități") + ": la atâtea am găsit hotărâri din " + Z.an + ". <b>" + esc(D.nume) + " e una dintre ele.</b></p>" : '<p class="mic">Ce nu se vede</p><p class="cuv">Nicio hotărâre</p><p>din ' + Z.an + " nu am găsit pentru " + esc(D.nume) + ". În județ, am găsit hotărâri la <b>" + X.V[0] + " din " + C.cate(X.V[1], "localități") + '</b>.</p><p class="jos">Poate că sunt publicate altfel decât știm noi să citim. Primele două misiuni te ajută să afli.</p>');
    if (Z.n && Z.profil === "numere") h += cart(6, '<p class="mic">Ce nu se vede</p><p class="cuv">Doar numere</p><p>Hotărârile apar pe site cu număr, dar fără să spună despre ce sunt. Prima misiune: deschide una.</p>');
    h += cart(1, '<p class="mic">Acum e rândul tău</p><p class="cuv">Cinci misiuni</p><p>Câteva minute fiecare. La final știi mai multe despre ' + esc(D.nume) + ' decât cei mai mulți vecini.</p><p><a class="bt" href="#misiuni">Începe cu prima</a></p>', "plin");
    return h;
  }

  /* ---------- misiunile ---------- */
  function planHtml(k, ce) { return '<div class="plan"><p><b>Când o faci?</b> Alege ziua și pune-o în calendar.</p><label>Ziua <input type="date" data-z min="' + iso(new Date()) + '"></label><label>Ora <input type="time" data-o value="' + (k === "avizier" ? "17:00" : "10:00") + '"></label><button type="button" data-ics="' + esc(ce) + '">Pune în calendar</button></div>'; }
  function gata(t) { return '<button type="button" class="pl" data-gata>' + t + "</button>"; }
  var M = {
    cauta: { i: "vot", n: "Găsește o hotărâre", d: "3 minute", ce: function () {
      var x = X.tinta; return "<p>" + (x.d ? "Pe " + C.zi(x.d) : "În " + x.an) + ", consiliul local din " + esc(X.Z.D.nume) + " a hotărât:</p><p class=\"cit\">" + esc(scurt(x.t, 200)) + '</p><p>Ce număr are hotărârea? O găsești pe <a href="' + X.pag + '#localitati" target="_blank">pagina localității</a>, la „Hotărâri”.</p><div class="rasp"><label>Numărul <input type="text" inputmode="numeric" maxlength="5" data-nr></label><button type="button" class="pl" data-ver>Verifică</button></div><p class="ras" role="status"></p>'; } },
    consiliu: { i: "cine", n: "Află cine te reprezintă", d: "2 minute", ce: function () {
      var D = X.Z.D, P = (X.R.consiliu_2024 || []).length, V = [D.cons, D.cons - 6 > 6 ? D.cons - 6 : D.cons + 8, D.cons + 4].sort(function (a, b) { return a - b; });
      return "<p>Câți consilieri locali sunt " + esc(D.la) + '?</p><div class="var">' + V.map(function (v) { return '<button type="button" data-v="' + v + '">' + v + "</button>"; }).join("") + '</div><p class="ras" role="status"></p><div data-dupa hidden><p>' + (P > 1 ? "Vin de pe " + C.cate(P, "liste") + " de la alegerile din 2024. " : "") + 'Pasul următor: caută pe site-ul primăriei numele unuia dintre ei și cum îl poți contacta.' + (!X.R.pierdut && url(X.R.site) ? ' <a href="' + url(X.R.site) + '" rel="noopener nofollow" target="_blank">Deschide site-ul</a>' : "") + "</p>" + gata("Am găsit un consilier") + "</div>"; } },
    test: { i: "cine", n: "Fă testul despre consiliul tău", d: "2 minute", ce: function () { return '<p>Șase întrebări despre cine hotărăște și ce poți cere.</p><p><a href="../invata/?judet=' + X.j + "&amp;loc=" + X.l + '#test" target="_blank">Deschide testul</a></p>' + gata("L-am făcut"); } },
    sedinta: { i: "sedinta", n: "Mergi la o ședință", d: "o oră, o dată", ce: function () {
      var v = X.Z.D.viit; return "<p>Ședințele consiliului local sunt publice. Nu trebuie să vorbești; e de ajuns să asculți.</p>" + (v ? "<p>Următoarea: <b>" + C.zi(v[0]) + (v[1] ? ", ora " + esc(v[1]) : "") + "</b>." + (url(v[3]) ? ' <a href="' + url(v[3]) + '" rel="noopener nofollow" target="_blank">Vezi convocarea</a>' : "") + '</p><button type="button" class="pl" data-ics="Ședința consiliului local ' + esc(X.Z.D.nume) + '" data-zi="' + esc(v[0]) + '" data-ora="' + esc(v[1] || "") + '">Pune în calendar</button>' : "<p>Nu am găsit anunțată următoarea ședință. Întreabă la primărie, la telefon sau la avizier, apoi notează ziua:</p>" + planHtml("sedinta", "Ședința consiliului local " + X.Z.D.nume)) + '<p class="ras" role="status"></p>'; } },
    pv: { i: "vot", n: "Vezi cum s-a votat", d: "5 minute", ce: function () { var p = X.Z.D.pv; return "<p>Deschide procesul-verbal al ședinței din " + C.zi(p[0]) + " și caută un singur lucru: cine a votat împotrivă sau s-a abținut, și la ce.</p><p>" + (url(p[2]) ? '<a href="' + url(p[2]) + '" rel="noopener nofollow" target="_blank">Deschide procesul-verbal</a>' : "") + "</p>" + gata("L-am citit"); } },
    document: { i: "document", n: "Cere un document", d: "5 minute", ce: function () { return "<p>Oricine poate cere un document public, fără să spună de ce. Textul e gata: completează-ți numele și trimite-l pe e-mail la primărie.</p><textarea readonly rows=\"11\" aria-label=\"Model de cerere\">" + esc(C.model(X.Z.D, X.Z.profil === "nevazuta" ? "hotărârile adoptate de consiliul local în ultimele trei luni" : X.Z.profil === "numere" ? "lista hotărârilor adoptate de consiliul local în anul " + X.Z.an + ", cu numărul, data și titlul fiecăreia" : "")) + '</textarea><button type="button" class="cv-cp">Copiază textul</button><p>Primăria are 10 zile să răspundă, sau cel mult 30 dacă te anunță că are nevoie de mai mult.</p>' + gata("Am trimis-o"); } },
    deschide: { i: "document", n: "Deschide o hotărâre", d: "3 minute", ce: function () { var x = X.deschis; return "<p>Pe site scrie doar „Hotărârea nr. " + x[0] + "/" + x[1] + '”. Deschide-o și află despre ce e.</p><p><a href="' + url(x[4]) + '" rel="noopener nofollow" target="_blank">Deschide documentul</a></p><p>Despre ce era?</p><div class="var">' + ["buget", "taxe", "drumuri", "terenuri", "scoli", "social"].map(function (k) { return '<button type="button" data-tema="' + k + '">' + esc(T.nume(k)) + "</button>"; }).join("") + '<button type="button" data-tema="alta">Altceva</button></div><p class="ras" role="status"></p>'; } },
    avizier: { i: "sedinta", n: "Fă o plimbare până la avizier", d: "15 minute", ce: function () { return "<p>La intrarea în primărie stau de obicei anunțurile. Caută trei lucruri:</p><ul><li>Când e următoarea ședință a consiliului local?</li><li>Este afișată vreo hotărâre din ultima lună?</li><li>Ce adresă de e-mail are primăria?</li></ul>" + planHtml("avizier", "Drum la avizierul primăriei " + X.Z.D.nume) + '<p class="ras" role="status"></p>' + gata("Am fost"); } },
    site: { i: "nelegal", n: "Verifică site-ul primăriei", d: "2 minute", ce: function () { return "<p>Avem o listă cu ce trebuie să publice o primărie. Vezi ce am găsit și ce nu pe site-ul celei din " + esc(X.Z.D.nume) + '.</p><p><a href="../verifica/?judet=' + X.j + "#" + X.l + '" target="_blank">Deschide verificarea</a></p>' + gata("Am văzut lista"); } },
    vecin: { i: "parere", n: "Spune-i unui vecin", d: "1 minut", ce: function () { return "<p>Un lucru aflat singur se uită. Trimite-l cuiva din " + esc(X.Z.D.nume) + ':</p><p class="cit">' + esc(mesaj()) + '</p><button type="button" class="pl" data-trimite>Trimite</button><p class="ras" role="status"></p>'; } }
  };
  function alese() {
    var Z = X.Z, cine = Z.D.cons ? "consiliu" : "test";
    if (Z.profil === "nevazuta") return ["avizier", "site", cine, "document", "vecin"];
    if (Z.profil === "numere") return [X.deschis ? "deschide" : "site", cine, "sedinta", "document", "vecin"];
    return [X.tinta ? "cauta" : "site", cine, Z.D.pv && Z.D.pv[0] >= iso(new Date(Date.now() - 400 * 864e5)) ? "pv" : "document", "sedinta", "vecin"];
  }
  function mesaj() {
    var Z = X.Z, s = surpriza(Z); if (s) return "Știai că la noi, " + Z.D.la + ", consiliul local a hotărât asta? „" + scurt(s[0].t, 150) + "” Vezi tot anul: " + X.adr;
    return Z.n ? "Consiliul local din " + Z.D.nume + " a dat cel puțin " + ((Z.putine ? Z.max : Z.n) === 1 ? "o hotărâre" : C.cate(Z.putine ? Z.max : Z.n, "hotărâri")) + " în " + Z.an + ". Vezi ce știm despre ele: " + X.adr : "Știi când e următoarea ședință a consiliului local din " + Z.D.nume + "? Nici eu nu știam. Aflăm împreună: " + X.adr;
  }

  /* pașaportul: doar în browserul omului */
  function toate() { try { return JSON.parse(localStorage.getItem("pasaport") || "{}") || {}; } catch (e) { return X && X.mem || {}; } }
  function facute() { return toate()[X.j + "/" + X.l] || {}; }
  function bifeaza(k) { var P = toate(), c = X.j + "/" + X.l; P[c] = P[c] || {}; if (P[c][k]) return false; P[c][k] = iso(new Date()); X.mem = P; try { localStorage.setItem("pasaport", JSON.stringify(P)); } catch (e) { /* fără stocare: rămâne cât e pagina deschisă */ } contor(true); return true; }
  var TR = [[5, "Implicat", "Le-ai făcut pe toate."], [3, "Informat", "Încă puțin până la Implicat."], [1, "Curios", "La trei misiuni devii Informat."], [0, "La început", "Prima misiune te face Curios."]];
  function pasaport() {
    var F = facute(), A = X.A, n = A.filter(function (k) { return F[k]; }).length, t = TR.filter(function (x) { return n >= x[0]; })[0];
    $("pas").innerHTML = '<div><p class="mic">Pașaportul tău pentru ' + esc(X.Z.D.nume) + '</p><p class="tr">' + t[1] + "</p><p>" + t[2] + '</p></div><ol class="stamp">' + A.map(function (k) { return '<li class="' + (F[k] ? "da" : "") + '"><i>' + C.desen(M[k].i, 26) + '</i><span class="sr">' + M[k].n + (F[k] ? ": făcută" : ": nefăcută") + "</span></li>"; }).join("") + "</ol>" + (n === 5 ? '<button type="button" class="bt" id="dip">Descarcă diploma</button>' : "");
    if (n === 5) $("dip").onclick = function () { imagine(true, true); };
  }
  function misiuni(des) {
    var F = facute(), prima = X.A.filter(function (k) { return !F[k]; })[0]; if (des === undefined) des = prima;
    $("lm").innerHTML = X.A.map(function (k, i) { var m = M[k]; return '<article class="cv ms' + (F[k] ? " da" : "") + '" id="m-' + k + '" data-k="' + k + '" style="--t:var(--t' + (i + 1) + ");--i:var(--i" + (i + 1) + ')"><details' + (k === des ? " open" : "") + "><summary><i>" + C.desen(m.i) + "</i><b>" + m.n + "<small>" + (F[k] ? "Făcută pe " + ziLuna(F[k]) : m.d) + '</small></b></summary><div class="cv-c">' + m.ce() + "</div></details></article>"; }).join("");
    pasaport();
  }
  function facuta(k, txt) {   // bifează, spune ce a ieșit, apoi deschide următoarea
    var nou = bifeaza(k), a = $("m-" + k), r = a.querySelector(".ras"); a.classList.add("da"); a.querySelector("summary small").textContent = "Făcută azi"; pasaport();
    if (!r) { r = document.createElement("p"); r.className = "ras"; r.setAttribute("role", "status"); a.querySelector(".cv-c").appendChild(r); }
    var F = facute(), u = X.A.filter(function (x) { return !F[x]; })[0];
    r.innerHTML = "<b>" + esc(txt || "Misiune îndeplinită.") + "</b> " + (u ? '<button type="button" class="leg" data-urm="' + u + '">Următoarea: ' + M[u].n + "</button>" : "Le-ai terminat pe toate cinci. Diploma e sus.");
    if (nou && !u) $("pas").scrollIntoView({ block: "center" });
  }
  function calendar(titlu, z, ora) {
    var o = (ora || "").replace(":", ""), e = new Date(z + "T12:00:00"); e.setDate(e.getDate() + 1); var d = z.replace(/-/g, ""), h2 = o && doi(Math.min(23, +o.slice(0, 2) + 1)) + o.slice(2);
    var t = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AccessInfo//Misiuni//RO", "BEGIN:VEVENT", "UID:" + d + "-" + X.j + "-" + X.l + "-misiune@accessinfo.ro", "DTSTAMP:" + new Date().toISOString().replace(/[-:]|\.\d+/g, ""), o ? "DTSTART:" + d + "T" + o + "00" : "DTSTART;VALUE=DATE:" + d, o ? "DTEND:" + d + "T" + h2 + "00" : "DTEND;VALUE=DATE:" + iso(e).replace(/-/g, ""), "SUMMARY:" + titlu.replace(/[,;\\]/g, "\\$&"), "URL:" + X.adr, "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + titlu.replace(/[,;\\]/g, "\\$&"), "TRIGGER:-PT2H", "END:VALARM", "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    salveaza(new Blob([t], { type: "text/calendar;charset=utf-8" }), "misiune " + X.Z.D.nume + ".ics");
  }
  function salveaza(b, n) { var a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = n; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000); }
  function trimite(text, dupa) {
    if (navigator.share) navigator.share({ text: text }).then(function () { dupa("Trimis."); }, function () { /* a închis fereastra */ });
    else if (navigator.clipboard) navigator.clipboard.writeText(text).then(function () { dupa("Textul e copiat. Lipește-l într-un mesaj."); }, function () { window.prompt("Copiază textul:", text); });
    else window.prompt("Copiază textul:", text);
  }

  /* contorul comun (judete/misiuni.php): se trimite doar localitatea, o dată pentru fiecare misiune făcută; oprit, nu se trimite nimic */
  function contor(pune) {
    var x = X, u = "../judete/misiuni.json", q = "judet=" + x.j + "&loc=" + x.l;
    if (pune && !x.contor) return;
    fetch(pune ? u : u + "?" + q, pune ? { method: "POST", credentials: "omit", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: q } : { credentials: "omit" }).then(function (r) { return r.json(); }).then(function (d) {
      if (x !== X || !d.pornit) return; x.contor = true;
      $("ram").textContent = "Nu ai nevoie de cont. Ce bifezi rămâne pe dispozitivul tău; nouă ne ajunge doar că s-a mai făcut o misiune " + x.Z.D.la + ".";
      if (d.n) { $("cont").textContent = mare(x.Z.D.la) + " s-au făcut până acum " + C.cate(d.n, "misiuni") + "."; $("cont").hidden = false; }
    }).catch(function () { /* fără contor */ });
  }

  /* ---------- imaginea de trimis și diploma ---------- */
  function imagine(salv, diploma) {
    var Z = X.Z, W = 1080, H = 1350, c = document.createElement("canvas"), g, y; c.width = W; c.height = H; g = c.getContext("2d");
    var f = function (p, w, fam) { return (w || 800) + " " + p + 'px "' + (fam || "Nunito") + '", sans-serif'; };
    function rand(t, x, y0, lat, pas) { var L = t.split(" "), r = ""; L.forEach(function (w) { if (g.measureText(r + w).width > lat && r) { g.fillText(r.trim(), x, y0); y0 += pas; r = ""; } r += w + " "; }); g.fillText(r.trim(), x, y0); return y0 + pas; }
    return Promise.all([document.fonts.load(f(80)), document.fonts.load(f(40, 400, "Nunito Sans"))]).catch(function () {}).then(function () {
      g.fillStyle = diploma ? "#137a55" : "#1c5cab"; g.fillRect(0, 0, W, H); g.textBaseline = "alphabetic"; g.fillStyle = "#fff";
      var p = 118; g.font = f(p); while (g.measureText(Z.D.nume).width > W - 160 && p > 60) { p -= 6; g.font = f(p); }
      if (diploma) {
        g.font = f(46, 700, "Nunito Sans"); g.fillText("Am făcut cele cinci misiuni", 80, 190); g.font = f(p); g.fillText(Z.D.nume, 80, 330); y = 470;
        X.A.forEach(function (k) { g.fillStyle = "#f4c14f"; g.beginPath(); g.arc(104, y - 16, 24, 0, 7); g.fill(); g.strokeStyle = "#123"; g.lineWidth = 7; g.lineCap = "round"; g.beginPath(); g.moveTo(93, y - 16); g.lineTo(102, y - 7); g.lineTo(116, y - 25); g.stroke(); g.fillStyle = "#fff"; g.font = f(48); g.fillText(M[k].n, 156, y); y += 112; });
        g.font = f(44, 400, "Nunito Sans"); y = rand("Tu știi ce s-a hotărât la tine?", 80, 1130, W - 160, 58);
      } else {
        g.font = f(46, 700, "Nunito Sans"); g.fillText(Z.incheiat ? "Anul " + Z.an + " la noi" : Z.an + " la noi, până azi", 80, 170); g.font = f(p); g.fillText(Z.D.nume, 80, 300);
        if (Z.n) {
          g.fillStyle = "#f4c14f"; g.font = f(230); g.fillText(String(Z.putine ? Z.max : Z.n), 72, 560); g.fillStyle = "#fff"; g.font = f(48); g.fillText(Z.putine ? "e numărul ultimei hotărâri găsite" : "hotărâri găsite ale consiliului local", 80, 640); y = 770;
          if (Z.tot && Z.cuT >= 6 && Z.cuT > Z.n * .4) Z.teme.slice(0, 3).forEach(function (t) { g.fillStyle = "#fff"; g.font = f(42, 700, "Nunito Sans"); g.fillText(T.nume(t[0]), 80, y); g.textAlign = "right"; g.fillText(String(t[1]), W - 80, y); g.textAlign = "left"; g.fillStyle = "rgba(255,255,255,.25)"; g.fillRect(80, y + 20, W - 160, 16); g.fillStyle = "#f4c14f"; g.fillRect(80, y + 20, (W - 160) * t[1] / Z.teme[0][1], 16); y += 118; });
          else { g.font = f(52); rand("Știi ce scrie în ele? Aflăm împreună.", 80, y, W - 160, 68); }
        } else { g.fillStyle = "#f4c14f"; g.font = f(84); y = rand("Ce s-a hotărât la noi anul ăsta?", 80, 520, W - 160, 100); g.fillStyle = "#fff"; g.font = f(48, 400, "Nunito Sans"); rand("Nu am găsit pe internet nicio hotărâre. Întrebăm împreună.", 80, y + 30, W - 160, 64); }
      }
      g.fillStyle = "#fff"; g.font = f(40); g.fillText("monitor.accessinfo.ro/localitatea-mea", 80, H - 80);
      return new Promise(function (ok) { c.toBlob(function (b) { var n = (diploma ? "Misiuni " : "Anul " + Z.an + " ") + Z.D.nume + ".png"; if (salv) salveaza(b, n); ok(new File([b], n, { type: "image/png" })); }, "image/png"); });
    });
  }

  /* ---------- afișul pentru avizier ---------- */
  function qr(t) { var q = window.qrcode(0, "M"), n, i, k, d = ""; q.addData(t); q.make(); n = q.getModuleCount(); for (i = 0; i < n; i++) for (k = 0; k < n; k++) if (q.isDark(i, k)) d += "M" + k + " " + i + "h1v1h-1z"; return '<svg class="qr" viewBox="-2 -2 ' + (n + 4) + " " + (n + 4) + '" role="img" aria-label="Cod QR către pagina localității"><path d="' + d + '"/></svg>'; }
  function afis() {
    var Z = X.Z, D = Z.D, vaz = {}, L = D.H.filter(function (x) { var k = T.din(x.t)[0] || x.t.slice(0, 14); if (x === X.tinta || x.t.length > 230 || vaz[k] || /organigram|stat\w* de functii/.test(k + " " + x.t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase())) return false; vaz[k] = 1; return true; }).slice(0, 4), v = D.viit;
    return '<div class="af"><p class="a1">Pentru cine locuiește ' + esc(D.la) + "</p><h2>" + (L.length ? "Ce a hotărât consiliul local?" : "Știi ce hotărăște consiliul local?") + "</h2>" +
      (L.length ? "<ol>" + L.map(function (x) { return "<li>" + esc(scurt(x.t, 125)) + " <span>" + (x.nr ? "Hotărârea nr. " + x.nr + (x.d ? " din " + C.zi(x.d) : "/" + x.an) : "") + "</span></li>"; }).join("") + "</ol>" : "<ol><li>Poți asista la orice ședință a consiliului local. Sunt publice.</li><li>Poți cere primăriei orice document public. Nu trebuie să spui de ce.</li><li>Poți trimite propuneri scrise la proiectele care devin reguli pentru toți.</li></ol>") +
      (v ? '<p class="a2">Următoarea ședință: <b>' + C.zi(v[0]) + (v[1] ? ", ora " + esc(v[1]) : "") + "</b>. Poți veni.</p>" : '<p class="a2">Următoarea ședință: <span class="rl"></span></p>') +
      '<div class="a3">' + qr(X.adr) + "<div><p><b>Scanează și vezi tot anul.</b></p><p>" + esc(X.adr.replace(/^https:\/\//, "").replace(/\?.*/, "")) + "</p><p>Alege: " + esc(D.nume) + '</p></div></div><p class="a4">Făcut cu AccessInfo, un proiect al Asociației Rădăuțiul Civic, din documentele publicate de primărie. ' + C.zi(iso(new Date())) + "</p></div>";
  }

  /* ---------- pagina ---------- */
  function arata(R, j, l, jn) {
    var Z = cifre(R), baza = "https://monitor.accessinfo.ro/localitatea-mea/?judet=" + j + "&loc=" + l;
    X = { R: R, j: j, l: l, jn: jn, Z: Z, adr: baza, pag: "../judete/" + j + "/" + l + "/", V: null, mem: X && X.mem };
    var B = Z.D.H.filter(function (x) { return x.nr && x.an === Z.an && !new RegExp("(^|\\D)" + x.nr + "(\\D|$)").test(x.t) && Z.D.H.filter(function (y) { return (y.d === x.d || !x.d) && y.t === x.t; }).length === 1; });
    X.tinta = B.length ? B[Math.floor(Date.now() / 6048e5) % Math.min(B.length, 12)] : null;   // alta în fiecare săptămână
    X.deschis = (R.hcl || []).filter(function (x) { return x[1] >= Z.an - 1 && url(x[4]) && !C.cuNume(x[3]); })[0] || null;
    X.A = alese();
    $("h").textContent = Z.D.nume + (Z.incheiat ? " în " + Z.an : ", anul " + Z.an); $("sh").innerHTML = "Ce am găsit în documentele publicate de primărie și ce poți face tu. " + '<a href="' + X.pag + '">Pagina localității</a>';
    document.title = Z.D.nume + ", anul " + Z.an + " | AccessInfo"; $("dupa").hidden = false; $("inainte").hidden = true;
    function pune() { $("cart").innerHTML = cartonase(); }
    pune(); misiuni(); $("af").innerHTML = afis(); $("cont").hidden = true; contor(false);
    window.Alege.get(j + "/date/judet.json").then(function (J) { if (X.l !== l) return; var U = J.uat || []; X.V = [U.filter(function (u) { return u.slug === l ? Z.n : u.inrolat || (u.ani || {})[Z.an]; }).length, U.length]; if (X.V[0]) pune(); else X.V = null; }).catch(function () {});
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("button"), a = b && b.closest(".ms"), k = a && a.getAttribute("data-k"); if (!b) return;
    if (b.id === "ina" || b.id === "poi") { var c = $("cart"), p = c.firstElementChild.getBoundingClientRect().width + 16; c.scrollBy({ left: (b.id === "ina" ? 1 : -1) * p * Math.max(1, Math.floor(c.clientWidth / p) - 1), behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); return; }
    if (b.id === "desc") { imagine(true); return; }
    if (b.id === "tri") { imagine(false).then(function (f) { if (navigator.canShare && navigator.canShare({ files: [f] })) return navigator.share({ files: [f], text: mesaj() }).catch(function () {}); trimite(mesaj(), function (t) { $("tris").textContent = t; }); }); return; }
    if (b.id === "tip") { window.print(); return; }
    if (b.id === "cinci") { trimite("Facem împreună cele cinci misiuni din " + X.Z.D.nume + "? Fiecare durează câteva minute, iar la final știm ce s-a hotărât la noi. " + X.adr + "#misiuni", function (t) { $("cincis").textContent = t; }); return; }
    if (!a) return;
    if (b.hasAttribute("data-urm")) { var u = $("m-" + b.getAttribute("data-urm")); a.querySelector("details").open = false; u.querySelector("details").open = true; u.scrollIntoView({ block: "center" }); u.querySelector("summary").focus({ preventScroll: true }); return; }
    if (b.hasAttribute("data-gata")) facuta(k);
    else if (b.hasAttribute("data-ver")) { var n = +a.querySelector("[data-nr]").value.replace(/\D.*$/, ""); if (n === X.tinta.nr) facuta(k, "Da, e hotărârea nr. " + n + "."); else a.querySelector(".ras").textContent = n ? "Nu e " + n + ". Caută după primele cuvinte din titlu." : "Scrie numărul hotărârii."; }
    else if (b.hasAttribute("data-v")) { var ok = +b.getAttribute("data-v") === X.Z.D.cons; Array.prototype.forEach.call(a.querySelectorAll("[data-v]"), function (x) { x.disabled = true; if (+x.getAttribute("data-v") === X.Z.D.cons) x.className = "ok"; }); a.querySelector(".ras").innerHTML = "<b>" + (ok ? "Corect." : "Sunt " + X.Z.D.cons + ".") + "</b>"; a.querySelector("[data-dupa]").hidden = false; }
    else if (b.hasAttribute("data-tema")) { var t = b.getAttribute("data-tema"); facuta(k, t === "alta" ? "Acum știi ce scrie în ea." : "Notat: " + T.nume(t).toLowerCase() + ". Acum știi ce scrie în ea."); }
    else if (b.hasAttribute("data-trimite")) trimite(mesaj(), function (t) { facuta(k, t); });
    else if (b.hasAttribute("data-ics")) { var z = b.getAttribute("data-zi") || (a.querySelector("[data-z]") || {}).value, o = b.hasAttribute("data-zi") ? b.getAttribute("data-ora") : (a.querySelector("[data-o]") || {}).value; if (!z) { a.querySelector(".ras").textContent = "Alege întâi ziua."; return; } calendar(b.getAttribute("data-ics"), z, o); if (k === "sedinta") facuta(k, "E în calendar. Ne vedem acolo."); else a.querySelector(".ras").innerHTML = "<b>E în calendar.</b> Bifează misiunea după ce ai fost."; }
  });
  window.Localitate = { cifre: cifre, anul: anul, surpriza: surpriza, stare: function () { return X; } };   // „stare”: pentru tools/proba_localitate.py
  if ($("cart")) window.Alege.porneste(arata);
})();
