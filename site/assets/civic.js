/* „Învață pe viu”: întrebări civice explicate pe fapte din localitate. Folosit de pagina localității (judet.js) și de monitor.accessinfo.ro/invata/.
   Intrarea e fișa localității (date/loc/<slug>.json). Temeiurile sunt verificate în formele consolidate (docs/EDUCATIE.md); o schimbare aici se verifică din nou.
   Hotărârile care numesc o persoană nu se dau ca exemplu. */
(function () {
  "use strict";
  var LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie"];
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function url(u) { return /^https?:\/\//i.test(u || "") ? esc(u) : ""; }
  function zi(s) { var p = String(s).split("-"); return +p[2] + " " + LUNI[p[1] - 1] + " " + p[0]; }
  function norm(s) { return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
  function cate(n, c) { return n + (n % 100 > 19 || n % 100 === 0 ? " de " : " ") + c; }
  function azi() { var d = new Date(); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
  function curat(t, n) { return window.Titlu ? window.Titlu.curat(t, n) : t; }
  var PERS = /\b(d-?l|d-?na|dl|dna|domnul(ui)?|doamn(a|ei)|numit(ul|a|ei|ului)|familia|mostenitor|minor(ul|a|ului|ei)|cnp|handicap|ajutor|cadou|stimulent|bursa|apartament\w*|balcon\w*|garaj\w*|favoarea|cetatean de onoare)\b|asistent\w* personal|viceprimar|validarea|incetarea|presedinte\w* de sedinta|ordin\w+ de zi|proces\w*-verbal/;
  var PRENUME = "adela adelina adina adrian adriana agata alex alexandra alexandru alin alina ana anca andra andreea andrei anton antonia aurel aurelia aurelian aurica avram beatrice bianca bogdan calin camelia carmen catalin catalina cecilia cezar ciprian claudia claudiu constantin corina cornel cornelia cosmin costel costica cristi cristian cristina cristinel dan daniel daniela danut darius david delia denisa diana dinu doina dorel dorin dorina doru dorut dragos dumitra dumitru ecaterina eduard elena eleonora elisabeta elvira emanuel emil emilia emilian eugen eugenia eva felicia felix filip flavius florentina florica florin florina gabi gabriel gabriela gavril george georgeta georgian georgiana gheorghe gheorghita grigore horatiu horia iacob ileana ilie ilinca ioan ioana ion ionel ionela ionica ionut irina istvan iulia iulian iuliana iuliu ivan janos jozsef lacramioara larisa laszlo laura laurentiu lavinia lenuta leontina lidia ligia liliana livia liviu loredana lorena lucia lucian luciana lucica ludovic luminita madalin madalina magda manuela marcel marcela maria marian mariana maricica marilena marin marinela marius marta matei mihaela mihai mihail mihaita mircea mirela miron miruna monica nadia narcisa natalia neculai nelu nicolae nicoleta nicu niculina nicusor oana octavian olga olimpia otilia ovidiu paraschiva patricia paul paula pavel petre petrica petronela petru radu raluca ramona rares raul razvan rebeca remus robert rodica romeo romulus roxana sabin sabina sanda sandor sandu sebastian septimiu serban sergiu silvia silviana silviu simina simion simona sofia sorin sorina stefan stefania stefanita stela stelian steliana tatiana teodor teodora teofil tiberiu titu toader toma traian tudor valentin valentina valer valeria valeriu vasile vasilica veronica veta victor vioara violeta viorel viorica virgil virginia vlad vladimir zamfir zoltan".split(" ");   // aceeași listă ca în national.py; aici nu se fac excepții pentru străzi: exemplul se poate pierde, numele nu poate scăpa
  function cuNume(t) {
    if (PERS.test(norm(t))) return true;
    var C = String(t).split(/[^A-Za-z\u00C0-\u024F-]+/), i, mare = function (x) { return x.length > 2 && x.charAt(0) !== x.charAt(0).toLowerCase(); };
    for (i = 0; i < C.length; i++) if (mare(C[i]) && PRENUME.indexOf(norm(C[i]).split("-")[0]) >= 0 && ((i && mare(C[i - 1])) || (i + 1 < C.length && mare(C[i + 1])))) return true;
    return /\blui [A-ZĂÂÎȘȚ][a-zăâîșț]+ [A-ZĂÂÎȘȚ]/.test(t) || /\b([Ee]valuator(ul|ului)?(\s+[Aa]utorizat)?|[Aa]rhitect(ul|ului)?|[Aa]vocat(ul|ului|a|ei)?|[Dd]octor(ul|ului)?|[Ii]ng\.|[Aa]rh\.|[Aa]v\.)\s+[A-ZĂÂÎȘȚŞŢ]\S+\s+[A-ZĂÂÎȘȚŞŢ]/.test(t);
  }
  function inainte(z) { var d = new Date(Date.now() - z * 864e5); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
  var OB = /^(pentru |privind )?(aprob|rectific|stabil|modific|complet|actualiz|trecere|conces|inchiri|vanzare|dare|preluar|transmit|atribui|prelung|insusi|infiint|reorganiz|index|moderniz|reabilit|declar|constat|solicit|utiliz|asocier|particip|revoc|abrog|instit|organiz|schimb|dezmembr|alipir|cumpar|dobandi|bugetul|taxe|impozit)/;   // titlul spune ce s-a hotărât

  function cuNumeLoc(t, n) {   // titlul scris tot cu majuscule ajunge cu litere mici: „municipiului lugoj” își primește numele înapoi
    if (!n || /[A-ZĂÂÎȘȚŞŢ]/.test(t.slice(1))) return t;
    var c = { a: "[aăâ]", i: "[iî]", s: "[sșş]", t: "[tțţ]" }, r = norm(n).replace(/[^a-z0-9]/g, "\\W").replace(/[aist]/g, function (x) { return c[x]; });
    return t.replace(new RegExp("(^|[^a-zăâîșț])" + r + "(?![a-zăâîșț])", "g"), function (x, i) { return i + n; });
  }
  function anVechi(x) { var a = x.t.match(/\b20[0-3]\d\b/g); return a && Math.max.apply(null, a) < x.an - 1; }   // fără dată și despre un an demult trecut: anul hotărârii e nesigur
  var NEPR = /^\W*(referat|raport|amendament|aviz)\b/;
  function taxeVechi(x) { return !x.d && /\bimpozit|\btaxe\w* locale/.test(norm(x.t)) && !/modific|complet|rectific/.test(norm(x.t)) && new RegExp("\\b" + x.an + "\\b").test(x.t); }   // taxele pe 2026 s-au votat, de regulă, în 2025: fără dată, nu spunem „în 2026, consiliul a adoptat”
  /* ce știm despre localitate, în forma de care au nevoie exemplele */
  function date(R) {
    var A = azi(), n = (R.consiliu_2024 || []).reduce(function (s, p) { return s + (+p[1] || 0); }, 0); if (n % 2 === 0) n = 0;   // consiliile au număr impar de locuri: un total par înseamnă că lipsește cineva din datele alegerilor
    var H = (R.hcl || []).filter(function (x) { return x[2] ? x[2] <= A : x[1] >= +A.slice(0, 4) - (A.slice(5, 7) < "07" ? 1 : 0); }).map(function (x) { return { nr: x[0], an: x[1], d: x[2] || "", t: cuNumeLoc(curat(x[3], x[0]).replace(/[.\s]+$/, ""), R.nume), u: x[4] }; })
      .filter(function (x) { return x.t && x.t.replace(/[^A-Za-zĂÂÎȘȚăâîșț]/g, "").length > 25 && (!x.d || x.d >= inainte(550)) && OB.test(norm(x.t)) && !cuNume(x.t) && (x.d || !anVechi(x) && !taxeVechi(x)); }).sort(function (a, b) { return a.d && b.d && a.d !== b.d ? (a.d < b.d ? 1 : -1) : b.an - a.an || b.nr - a.nr; });
    var S = (R.sedinte || []).filter(function (x) { return x[0]; }), viit = S.filter(function (x) { return x[0] >= A; }).sort(function (a, b) { return a[0] < b[0] ? -1 : 1; })[0];
    var ult = (R.hcl || []).map(function (x) { return x[2]; }).concat((R.pv || []).map(function (x) { return x[0]; })).filter(function (d) { return d && d <= A; }).sort().pop();
    var pv = (R.pv || []).filter(function (x) { return x[0] && x[0] <= A; }).sort(function (a, b) { return a[0] < b[0] ? 1 : -1; })[0];
    var pr = (R.proiecte || []).filter(function (x) { return x[0] && x[0] <= A && x[0] >= inainte(60) && x[1] && !cuNume(x[1]) && /proiect|regulament|aprob/.test(norm(x[1])) && !/retrag|anulat|convoca|ordinea de zi|^punctul|rezultat|proces-verbal|dezbatere/.test(norm(x[1])); }).sort(function (a, b) { return NEPR.test(norm(a[1])) - NEPR.test(norm(b[1])) || (a[0] < b[0] ? 1 : -1); })[0];   // întâi proiectul, apoi referatul sau amendamentul lui
    return { nume: R.nume || "localitatea ta", la: (/^Sector/.test(R.nume || "") ? "în " : "la ") + (R.nume || "localitatea ta"), cons: n, abs: n ? Math.floor(n / 2) + 1 : 0, doua: n ? Math.ceil(2 * n / 3) : 0, H: H, viit: viit, ult: ult && ult >= inainte(150) ? ult : "", pv: pv, pr: pr, areHcl: (R.hcl || []).length > 0, citit: R.stare !== "necitit" && R.stare !== "refuz" };
  }
  function cauta(D, rx, nu) { return D.H.filter(function (x) { var t = norm(x.t); return rx.test(t) && !(nu && nu.test(t)); })[0]; }
  function La(D) { return esc(D.la.charAt(0).toUpperCase() + D.la.slice(1)); }
  function leg(t, u) { var h = url(u); return h ? '<a href="' + h + '" rel="noopener nofollow" target="_blank">' + esc(t) + "</a>" : esc(t); }
  function ex(x) { return x ? (x.d ? "Pe " + zi(x.d) : "În " + x.an) + ", consiliul a adoptat hotărârea " + (x.nr ? "nr. " + x.nr : "") + ": " + leg(x.t, x.u) + "." : ""; }

  var S = [
    { k: "cine", i: 1, q: "Cine hotărăște la noi: primarul sau consiliul local?",
      r: "Amândoi, dar lucruri diferite. Consiliul local hotărăște prin vot: bugetul, taxele, ce se construiește, ce se vinde sau se închiriază. Primarul propune, pune în aplicare hotărârile și conduce primăria.",
      f: ["Înainte să ceri ceva, întreabă-te cine poate decide: o groapă pe stradă se semnalează primăriei; bugetul pentru străzi îl votează consiliul.", "Află cine sunt consilierii tăi. Ei te reprezintă chiar dacă nu i-ai votat."],
      l: function (D) { return D.cons ? La(D) + ", consiliul are <b>" + cate(D.cons, "locuri") + "</b>. Pentru buget sau taxe e nevoie de cel puțin <b>" + cate(D.abs, "voturi") + "</b>, iar pentru vânzarea unui teren, de <b>" + D.doua + "</b>, dacă toți consilierii sunt în funcție." : ""; },
      t: "Codul administrativ, art. 129, art. 139 alin. (2) și (3), art. 155" },
    { k: "sedinta", i: 4, q: "Pot merge la ședința consiliului local?",
      r: "Da. Ședințele sunt publice, iar cine locuiește în localitate poate asista sau le poate urmări pe internet, după regulamentul consiliului. Consiliul se întrunește cel puțin o dată pe lună.",
      f: ["Caută convocarea: spune ziua, ora și ce se discută.", "Citește ordinea de zi și alege un singur subiect care te interesează.", "Dacă vrei să iei cuvântul, întreabă înainte la primărie cum se face: regulile sunt în regulamentul consiliului."],
      l: function (D) { return D.viit ? "Următoarea ședință " + esc(D.la) + ": <b>" + zi(D.viit[0]) + (D.viit[1] ? ", ora " + esc(D.viit[1]) : "") + "</b>. " + leg("Vezi convocarea", D.viit[3]) + "." : D.ult ? "Ultima ședință pe care o știm " + esc(D.la) + " a fost pe <b>" + zi(D.ult) + "</b>. Următoarea nu e anunțată încă pe site." : ""; },
      t: "Codul administrativ, art. 133 alin. (1), art. 134 alin. (5), art. 138 alin. (1), (2) și (4)" },
    { k: "parere", i: 3, q: "Cum îmi spun părerea înainte de vot?",
      r: "Când pregătește o regulă pentru toți (o taxă, un regulament), primăria trebuie să publice proiectul și să primească propuneri scrise cel puțin 10 zile. Propunerile sunt recomandări: nu obligă, dar rămân la dosar.",
      f: ["Scrie la ce articol din proiect te referi și ce ai schimba.", "Cere confirmarea că propunerea ta a fost înregistrată.", "O asociație legal constituită poate cere în scris o dezbatere publică."],
      l: function (D) { return D.pr ? (NEPR.test(norm(D.pr[1])) ? "Nu am găsit proiectul, doar un document despre el, " : "Cel mai nou proiect pe care l-am găsit ") + esc(D.la) + ", publicat pe " + zi(D.pr[0]) + ": " + leg(curat(D.pr[1]) || D.pr[1], D.pr[2]) + ". Vezi în document dacă mai primește propuneri." : D.citit ? La(D) + " nu am găsit proiecte de hotărâre din ultimele două luni. Le poți cere la primărie." : ""; },
      t: "Legea nr. 52/2003, art. 7" },
    { k: "vot", i: 5, q: "Cum aflu cum a votat consilierul meu?",
      r: "Din procesul-verbal al ședinței. El trebuie să arate cum a votat fiecare consilier, în afară de votul secret. După ce consiliul îl aprobă, se publică pe site în 3 zile.",
      f: ["Caută procesul-verbal al ședinței care te interesează și uită-te la votul fiecăruia.", "Dacă nu e pe site, cere-l în scris: e document public."],
      l: function (D) { return D.pv ? "Cel mai nou proces-verbal găsit " + esc(D.la) + ": " + leg("ședința din " + zi(D.pv[0]), D.pv[2]) + "." : D.citit ? La(D) + " nu am găsit procese-verbale pe site. E un bun prilej pentru prima ta cerere de informații." : ""; },
      t: "Codul administrativ, art. 138 alin. (13) și (17), art. 139 alin. (4)-(6)" },
    { k: "buget", i: 6, q: "De ce se schimbă bugetul în timpul anului?",
      r: "Bugetul e un plan. Când vin bani în plus sau o lucrare costă mai mult, planul se modifică: asta e o rectificare. O votează tot consiliul, cu majoritatea consilierilor în funcție. Proiectul de buget se publică la începutul anului, iar locuitorii pot depune contestații în 15 zile.",
      f: ["Compară: de unde s-au luat bani și unde s-au pus?", "La începutul anului, urmărește când se publică proiectul de buget: atunci părerea ta contează cel mai mult."],
      l: function (D) { return ex(cauta(D, /rectific\w*.*buget|buget\w*.*rectific|\bbuget\w* (local|general|propriu|de venituri)/, /tehnico|spital|societat|impozit|\btaxe|s\.\s?a\.|s\.?r\.?l/)); },
      t: "Legea nr. 273/2006, art. 39; Codul administrativ, art. 139 alin. (3)" },
    { k: "taxe", i: 6, q: "Cine stabilește taxele locale?",
      r: "Consiliul local, prin hotărâre, în limitele din Codul fiscal. Cele pentru anul următor se votează de obicei la sfârșitul anului.",
      f: ["Caută hotărârea și anexele ei: acolo sunt sumele.", "Vezi dacă există reduceri pentru plata din timp sau scutiri care ți se potrivesc."],
      l: function (D) { return ex(cauta(D, /impozit\w*\b(?! pe venit)|\btax[ae]\w*\b(?! pe valoare)/, /cadastral|participare|directi|organigram|functionar|esalon|scutir/)); },
      t: "Codul administrativ, art. 129 alin. (4) lit. c), art. 139 alin. (3) lit. c)" },
    { k: "teren", i: 2, q: "Poate primăria să vândă un teren?",
      r: "Doar din domeniul privat al localității. Străzile, parcurile și școlile țin de domeniul public și nu se pot vinde. Pentru vânzare e nevoie de două treimi din consilierii în funcție.",
      f: ["Citește raportul care însoțește proiectul: de ce se vinde și la ce preț pornește.", "Întreabă dacă terenul e în domeniul public sau în cel privat."],
      l: function (D) { return ex(cauta(D, /(vanzar|instrain|concesion|inchiri)\w*.*\b(teren|imobil|parcel|spati|supraf)|\bteren\w*.*(vanzar|vandut|licitati|concesion|inchiri)/, /locuint|urbanis|p\.?u\.?[zdg]\b|repartiz|functionar/)); },
      t: "Constituția, art. 136 alin. (4); Codul administrativ, art. 139 alin. (2)" },
    { k: "lucrare", i: 1, q: "Cum începe repararea unei străzi sau a unei școli?",
      r: "Cu hârtii, nu cu utilaje. La propunerea primarului, consiliul aprobă documentația lucrării: ce se face, cât costă, cât durează. Urmează banii, licitația și abia apoi șantierul.",
      f: ["Caută „indicatorii tehnico-economici”: valoarea și durata lucrării sunt acolo.", "Notează termenul și verifică peste un an."],
      l: function (D) { return ex(cauta(D, /indicator\w* tehnic|tehnico.?economic|moderniz|reabilit|asfalt|repara/, /\btax[ae]|urbanis|p\.?u\.?[zdg]\b|telecomunic|comunicatii|domeniul|inchiri|concesion|vanzar/)); },
      t: "Codul administrativ, art. 129 alin. (4) lit. d)" },
    { k: "document", i: 3, q: "Cum cer un document de la primărie?",
      r: "Printr-o cerere scrisă, trimisă și pe e-mail. Nu trebuie să explici de ce îl vrei. Răspunsul vine în 10 zile sau în cel mult 30, dacă primăria te anunță în primele 10 că are nevoie de mai mult timp.",
      f: ["Spune exact ce document vrei: numărul, data, subiectul.", "Dacă ești refuzat sau nu primești răspuns, poți face reclamație la conducătorul instituției, în 30 de zile, sau plângere la tribunal, fără taxă de timbru."],
      l: function (D) { return D.pv || !D.citit ? "" : "De exemplu, " + esc(D.la) + " ai putea cere procesul-verbal al ultimei ședințe" + (D.ult ? ", cea din " + zi(D.ult) : "") + "."; }, model: true,
      t: "Legea nr. 544/2001, art. 6, art. 7, art. 21 și art. 22" },
    { k: "nelegal", i: 5, q: "Ce pot face dacă o hotărâre mi se pare nelegală?",
      r: "Hotărârile ajung la prefect în cel mult 10 zile lucrătoare. El le verifică și le poate ataca în instanță. Îl poți sesiza și tu. Dacă hotărârea îți încalcă un drept, îi poți cere întâi consiliului să o revoce, apoi poți merge în instanță.",
      f: ["Spune ce regulă crezi că a fost încălcată, nu doar că hotărârea e nedreaptă.", "Nu amâna: pentru actele care te privesc direct, cererea de revocare se face în 30 de zile de când ți-au fost comunicate. Pentru un caz concret, întreabă un avocat."],
      l: function () { return ""; },
      t: "Codul administrativ, art. 197 și art. 255; Legea nr. 554/2004, art. 7" }
  ];
  var IC = {
    cine: '<circle cx="8" cy="8" r="3"/><circle cx="16" cy="8" r="3"/><path d="M2.5 19c.4-3.3 2.5-5.5 5.5-5.5s5.1 2.2 5.5 5.5M13.5 14c.7-.3 1.6-.5 2.5-.5 3 0 5.1 2.2 5.5 5.5"/>',
    sedinta: '<path d="M4 20V8l8-4 8 4v12M3 20h18M9 20v-6h6v6"/>', parere: '<path d="M4 5h16v11H10l-5 4v-4H4z"/><path d="M8 9h8M8 12h5"/>',
    vot: '<rect x="4" y="10" width="16" height="10" rx="2"/><path d="M8 10l3-6 5 2.5-2 3.5M9.5 15l2 2 3.5-3.5"/>', buget: '<rect x="3" y="6" width="18" height="13" rx="3"/><path d="M3 10.5h18M7 15h4"/>',
    taxe: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>', teren: '<path d="M3 18l5-9 4 6 3-4 6 7z"/><circle cx="17" cy="6" r="2"/>',
    lucrare: '<path d="M4 20h16M7 20l3-13h4l3 13M8.5 14h7"/>', document: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>', nelegal: '<path d="M12 4v16M6 20h12M5 8h14M5 8l-2.5 6h5zM19 8l-2.5 6h5z"/>'
  };
  function desen(k, m) { return '<svg width="' + (m || 24) + '" height="' + (m || 24) + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + IC[k] + "</svg>"; }

  /* întrebarea săptămânii: una singură pentru toată țara, ca oamenii să poată vorbi despre ea; întâi se preferă cele cu exemplu local */
  function saptamana() { var d = new Date(), u = Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5; return Math.floor((u + 3) / 7); }
  function aSaptamanii(D) { var n = S.length, k = saptamana(), i; for (i = 0; i < n; i++) if (!D || S[(k + i) % n].l(D)) return S[(k + i) % n]; return S[k % n]; }

  function model(D, doc) {
    var ce = doc ? doc : D && !D.pv && D.ult ? "procesul-verbal al ședinței consiliului local din " + zi(D.ult) : "[documentul: numărul, data și subiectul lui]";
    return "Către: Primăria " + (D ? D.nume : "[localitatea]") + "\n\nSubsemnatul/Subsemnata [nume și prenume], în temeiul Legii nr. 544/2001 privind liberul acces la informațiile de interes public, vă rog să îmi comunicați" + (doc ? "" : " o copie a următorului document") + ":\n\n- " + ce + ".\n\nDoresc să primesc răspunsul în format electronic, la adresa de e-mail [adresa ta].\n\nVă mulțumesc,\n[nume, dată, semnătură]";
  }
  function fisa(s, D, deschis) {
    var l = D ? s.l(D) : "";
    return '<article class="cv" id="cv-' + s.k + '" style="--t:var(--t' + s.i + ");--i:var(--i" + s.i + ')"><details' + (deschis ? " open" : "") + '><summary><i>' + desen(s.k) + "</i><b>" + esc(s.q) + "</b></summary><div class=\"cv-c\"><p>" + esc(s.r) + "</p>" +
      (l ? '<p class="cv-l"><strong>Exemplu local.</strong> ' + l + "</p>" : "") + "<h4>Ce poți face</h4><ul>" + s.f.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>" +
      (s.model ? '<details class="cv-m"><summary>Model de cerere</summary><textarea readonly rows="12" aria-label="Model de cerere">' + esc(model(D)) + '</textarea><button type="button" class="cv-cp">Copiază textul</button></details>' : "") +
      '<p class="cv-t">Temei: ' + esc(s.t) + "</p></div></details></article>";
  }

  /* ---------- testul: întrebări cu cifrele și hotărârile localității ---------- */
  function amesteca(A, s) { A = A.slice(); for (var i = A.length - 1; i > 0; i--) { s = (s * 1103515245 + 12345) % 2147483648; var j = s % (i + 1), x = A[i]; A[i] = A[j]; A[j] = x; } return A; }
  function test(D, sam) {
    var Q = [], h = D && D.H[0];
    if (D && D.cons > 6) {
      Q.push({ q: "Consiliul local din " + D.nume + " are " + cate(D.cons, "locuri") + ". Câte voturi „pentru” trebuie ca să treacă bugetul, dacă toți consilierii sunt în funcție?", a: cate(D.abs, "voturi"), g: [cate(Math.floor(D.cons / 3), "voturi"), cate(D.doua, "voturi"), cate(D.cons, "voturi")], e: "Bugetul cere majoritatea consilierilor în funcție, oricâți ar veni la ședință: jumătate plus unul, adică " + D.abs + "." });
      Q.push({ q: "Dar ca să se vândă un teren al localității " + D.nume + "?", a: cate(D.doua, "voturi"), g: [cate(D.abs, "voturi"), "un singur vot, al primarului", cate(D.cons, "voturi")], e: "Vânzarea unui teren sau a unei clădiri cere două treimi din consilierii în funcție." });
    } else Q.push({ q: "Cine votează bugetul localității?", a: "consiliul local", g: ["primarul, singur", "prefectul", "Guvernul"], e: "Primarul îl propune, consiliul local îl votează." });
    if (h) Q.push({ q: "Care dintre acestea a fost hotărâtă de consiliul local din " + D.nume + "?", a: h.t.length > 150 ? h.t.slice(0, 147).replace(/\s\S*$/, "") + "…" : h.t, g: ["privind stabilirea salariului minim pe economie", "privind modificarea Codului rutier", "privind numirea judecătorilor de la tribunal"], e: "Consiliul decide doar treburile localității. Salariul minim, Codul rutier și numirea judecătorilor se hotărăsc la nivel național." });
    Q.push({ q: "Ceri primăriei un document public. În cât timp trebuie să îți răspundă, de regulă?", a: "în 10 zile", g: ["în 24 de ore", "în 6 luni", "nu e obligată să răspundă"], e: "10 zile, sau cel mult 30 dacă te anunță în primele 10 că are nevoie de mai mult timp (Legea nr. 544/2001)." });
    Q.push({ q: "Vrei să asiști la o ședință a consiliului local. Ai voie?", a: "da, ședințele sunt publice", g: ["doar dacă ești membru de partid", "doar cu invitație de la primar", "nu, se află din presă"], e: "Ședințele consiliului local sunt publice (Codul administrativ, art. 138)." });
    Q.push({ q: "Unde vezi cum a votat fiecare consilier?", a: "în procesul-verbal al ședinței", g: ["în Monitorul Oficial al României", "în buletinul de vot de la alegeri", "nicăieri, votul e mereu secret"], e: "Procesul-verbal arată votul fiecărui consilier. Votul e secret mai ales când se hotărăște despre o persoană." });
    Q.push({ q: "Cine verifică dacă hotărârile consiliului local respectă legea și le poate ataca în instanță?", a: "prefectul", g: ["primarul din localitatea vecină", "președintele consiliului județean", "poliția locală"], e: "Prefectul primește toate hotărârile și le poate ataca la instanța de contencios administrativ." });
    Q.push({ q: "Primăria pregătește un regulament nou. Cât timp trebuie să primească propuneri de la oameni?", a: "cel puțin 10 zile", g: ["o oră, în ziua ședinței", "un an", "nu e obligată să le primească"], e: "Cel puțin 10 zile calendaristice de la publicarea anunțului (Legea nr. 52/2003, art. 7)." });
    var loc = Q.slice(0, D && D.cons > 6 ? (h ? 3 : 2) : (h ? 2 : 1)), rest = amesteca(Q.slice(loc.length), sam || 7).slice(0, 6 - loc.length);
    return loc.concat(rest).map(function (x, i) { return { q: x.q, v: amesteca([x.a].concat(x.g), (sam || 7) + i * 31), a: x.a, e: x.e }; });
  }
  function pornesteTest(el, D) {
    var sam = Date.now() % 100000, Q = test(D, sam), i = 0, bune = 0;
    function arata() {
      var x = Q[i]; if (!x) {
        var n = Q.length, m = bune === n ? "Toate corecte. Mergi la următoarea ședință?" : bune >= n * 0.6 ? "Bine. Vezi mai sus ce ți-a scăpat." : "Acum știi mai mult decât acum două minute.";
        el.innerHTML = '<div class="cvt"><p class="cvt-n">Rezultat</p><p class="cvt-s"><b>' + bune + "</b> din " + n + "</p><p>" + m + '</p><button type="button" class="cvt-b" data-r="1">Încă o dată</button></div>'; return;
      }
      el.innerHTML = '<div class="cvt"><p class="cvt-n">Întrebarea ' + (i + 1) + " din " + Q.length + '</p><p class="cvt-q" tabindex="-1">' + esc(x.q) + '</p><div class="cvt-v">' + x.v.map(function (v, k) { return '<button type="button" data-k="' + k + '">' + esc(v) + "</button>"; }).join("") + '</div><div class="cvt-e" role="status"></div></div>';
      if (i) el.querySelector(".cvt-q").focus({ preventScroll: true });
    }
    el.onclick = function (e) {
      var b = e.target.closest("button"); if (!b) return;
      if (b.hasAttribute("data-r")) { Q = test(D, ++sam); i = bune = 0; arata(); return; }
      if (b.hasAttribute("data-u")) { i++; arata(); return; }
      var x = Q[i], v = x.v[+b.getAttribute("data-k")], bun = v === x.a; if (bun) bune++;
      Array.prototype.forEach.call(el.querySelectorAll(".cvt-v button"), function (c, k) { c.disabled = true; if (x.v[k] === x.a) c.className = "ok"; else if (c === b) c.className = "nu"; });
      el.querySelector(".cvt-e").innerHTML = "<p><b>" + (bun ? "Corect." : "Răspunsul bun: " + esc(x.a) + ".") + "</b> " + esc(x.e) + '</p><button type="button" class="cvt-b" data-u="1">' + (i + 1 < Q.length ? "Următoarea" : "Vezi rezultatul") + "</button>";
    };
    arata();
  }

  /* ---------- fișa de lecție, de tipărit ---------- */
  function lectie(D, adresa) {
    var v = D.cons || 0, L = [], vaz = {};   // trei hotărâri cât mai diferite, scurtate ca fișa elevului să încapă pe o pagină
    function scurt(t) { return t.length > 170 ? t.slice(0, 167).replace(/\s\S*$/, "") + "…" : t; }
    [true, false].forEach(function (divers) { D.H.slice(0, 60).forEach(function (x) { var k = norm(x.t).slice(0, 18); if (L.length < 3 && !/organigram|stat\w* de functii|\bh\.?c\.?l\b/.test(norm(x.t)) && L.indexOf(x) < 0 && !(divers && vaz[k])) { vaz[k] = 1; L.push(x); } }); });
    return '<div class="lec"><header><p>Educație socială, clasa a VII-a: administrația locală · 45 de minute</p><h1>Ce se hotărăște la ' + esc(D.nume) + '?</h1><p>Elev: ................................................ Data: ....................</p></header>' +
      "<h2>1. Citește (10 minute)</h2>" + (L.length ? "<p>Hotărâri adoptate de consiliul local din " + esc(D.nume) + ":</p><ol>" + L.map(function (x) { return "<li>" + esc(scurt(x.t)) + " <span>(" + (x.nr ? "nr. " + x.nr + (x.d ? " din " : "/") : "") + (x.d ? zi(x.d) : x.an) + ")</span></li>"; }).join("") + "</ol>" : "<p>Hotărârile consiliului local din " + esc(D.nume) + " nu au putut fi citite automat. Cereți-le la primărie sau căutați-le pe site-ul ei și scrieți aici trei dintre ele:</p><p class=\"rl\"></p><p class=\"rl\"></p><p class=\"rl\"></p>") +
      "<p>Alege una. Pe cine ajută? Cine plătește? Ce ai vrea să știi în plus?</p><p class=\"rl\"></p><p class=\"rl\"></p>" +
      "<h2>2. Calculează (5 minute)</h2><p>" + (v ? "Consiliul local are " + cate(v, "locuri") + ". Bugetul cere votul a mai mult de jumătate dintre consilierii în funcție, iar vânzarea unui teren, votul a două treimi. Câte voturi înseamnă fiecare?" : "Aflați câți consilieri are consiliul vostru local. Bugetul cere votul a mai mult de jumătate dintre ei, iar vânzarea unui teren, votul a două treimi. Câte voturi înseamnă fiecare?") + '</p><p>Buget: .......... voturi &nbsp;&nbsp; Vânzarea unui teren: .......... voturi</p>' +
      "<h2>3. Consiliul clasei (20 de minute)</h2><p>Aveți 100.000 de lei pentru localitate. Proiectele: <b>A.</b> un teren de sport; <b>B.</b> iluminat pe străzile fără lumină; <b>C.</b> un centru pentru vârstnici. Alegeți un primar, care propune, un secretar, care scrie procesul-verbal, și consilierii, care votează. Fiecare grup are două minute să își susțină proiectul.</p><table><tr><th>Proiect</th><th>Pentru</th><th>Împotrivă</th><th>Abțineri</th></tr><tr><td>A</td><td></td><td></td><td></td></tr><tr><td>B</td><td></td><td></td><td></td></tr><tr><td>C</td><td></td><td></td><td></td></tr></table>" +
      "<h2>4. Discutați (10 minute)</h2><ul><li>Ce s-ar fi schimbat dacă ședința voastră nu era publică?</li><li>Cum poate un om care nu e consilier să influențeze votul?</li><li>Ce problemă din " + esc(D.nume) + " ați pune pe ordinea de zi?</li></ul><p><b>Acasă:</b> întreabă un adult din familie când a aflat ultima oară ce a hotărât consiliul local și de unde.</p>" +
      '<section class="prof"><h2>Pentru profesor</h2><p><b>Exercițiul 2:</b> ' + (v ? "bugetul cere " + cate(D.abs, "voturi") + ", vânzarea unui teren, " + D.doua + "." : "jumătate plus unul, respectiv două treimi, rotunjit în sus.") + " Temei: Codul administrativ, art. 139 alin. (2) și (3).</p><p><b>Exercițiul 3:</b> cereți secretarului să scrie votul fiecărui consilier, cum cere legea (art. 138 alin. (13)). La final, comparați cu un proces-verbal real" + (D.pv ? ": ședința din " + zi(D.pv[0]) + (url(D.pv[2]) ? ", " + esc(D.pv[2]) : "") : " al localității") + ".</p><p>Hotărârile sunt preluate din publicațiile primăriei, așa cum apar acolo. Verificați înainte de oră că sunt potrivite pentru clasă. Fișa nu susține și nu critică niciun partid sau ales.</p><p>Sursa: " + esc(adresa || "monitor.accessinfo.ro") + ", " + zi(azi()) + "</p></section></div>";
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest(".cv-cp"); if (!b) return; var t = b.parentNode.querySelector("textarea"); t.select();
    var gata = function () { b.textContent = "Copiat"; setTimeout(function () { b.textContent = "Copiază textul"; }, 2500); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t.value).then(gata, function () { document.execCommand("copy"); gata(); }); else { document.execCommand("copy"); gata(); }
  });
  window.Civic = { S: S, date: date, fisa: fisa, test: test, pornesteTest: pornesteTest, lectie: lectie, aSaptamanii: aSaptamanii, desen: desen, zi: zi, LUNI: LUNI, cuNume: cuNume, model: model, cate: cate };
})();
