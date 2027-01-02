/* Hotărârea pe înțeles: titlul scurt, scos din titlul ei oficial, ce merită pus în față și cei trei pași (ce s-a hotărât, ce înseamnă, ce poți face). Fără sume și fără concluzii: doar ce scrie în titlu, mai scurt.
   Titlul întreg rămâne mereu sub cel scurt. Articolele cu sume se scriu de om și se aprobă; aici nu se inventează nimic. */
(function () {
  "use strict";
  var RO = "a-zăâîșțşţ";
  function mare(s) { return s.charAt(0).toLocaleUpperCase("ro") + s.slice(1); }
  // „taxei” -> „taxa”: doar forme sigure; când nu e sigur, rămâne „Aprobarea ...”
  var FEM = { "taxei speciale": "taxa specială", "taxei": "taxa", "rețelei școlare": "rețeaua școlară", "reţelei şcolare": "rețeaua școlară", "retelei scolare": "rețeaua școlară", "organigramei": "organigrama", "listei": "lista", "strategiei": "strategia", "documentației tehnico-economice": "documentația tehnico-economică", "documentației": "documentația", "componenței": "componența", "procedurii": "procedura", "metodologiei": "metodologia", "cotizației": "cotizația", "contribuției": "contribuția", "notei conceptuale": "nota conceptuală", "situației": "situația", "normei de hrană": "norma de hrană" };
  var FEMP = /(valor|cheltuiel|str[aă]z|[sșş]col|amenz|ur|[aă]r|[aă][tțţ]|p[aă]r[tțţ]|iun|i)$/i;   // „valorilor” -> „valorile”, „criteriilor” -> „criteriile”, dar „indicatorilor” -> „indicatorii”
  var ADJ_F = /^(tehnico[\s\u2013-]+economic|anual|lunar|local|special|școlar|tehnic|economic|public|gratuit|financiar|bugetar|social|juridic|urbanistic|nou|unic|definitiv|temporar)(e|ei|ale|ii)(?![a-zăâîșțşţ])/;
  function nominativ(r) {   // r: ce urmează după „aprobarea / stabilirea / ...”
    if (!/^\S+(ării|arii|erii|irii)\s/i.test(r) && /^.{0,110}?[\s,](și|şi|si|precum și)\s+(a|al|ale|ai)\s/i.test(r)) return "";   // „bugetului și a listei”: restul ar rămâne la genitiv
    var i, k = Object.keys(FEM).sort(function (a, b) { return b.length - a.length; }), m;
    for (i = 0; i < k.length; i++) if (r.toLowerCase().indexOf(k[i]) === 0 && !new RegExp("^[" + RO + "-]", "i").test(r.slice(k[i].length))) return ADJ_F.test(r.slice(k[i].length + 1)) ? "" : FEM[k[i]] + r.slice(k[i].length);
    m = r.match(new RegExp("^([" + RO + "-]{2,})(ului|elor|ilor|ării|arii|erii|irii|[țţtz]iei)(?![" + RO + "-])(.*)$", "i")); if (!m) return "";
    var s = m[1], t = m[2].toLowerCase(), rest = m[3];
    if (t === "ului") return s + "ul" + rest;
    if (t === "elor" || t === "ilor") { rest = rest.replace(/^(\s+(?:și|şi|si)\s+)(taxelor|impozitelor|tarifelor|amenzilor|burselor)(?=\s|$)/i, function (x, a, b) { return a + b.replace(/elor$/i, "ele").replace(/ilor$/i, "ile"); }); return /(?:elor|ilor)(?=[\s,]|$)/i.test(rest.slice(0, 40)) ? "" : s + (t === "elor" ? "ele" : FEMP.test(s) && !/^copi$/i.test(s) ? "ile" : "ii") + rest; }
    if (ADJ_F.test(rest.trim())) return "";
    if (/iei$/.test(t)) return s + t.slice(0, -3) + "ia" + rest;
    rest = rest.replace(new RegExp("^(\\s+(?:și|şi|si)\\s+(?:a\\s+)?[" + RO + "]+)(ării|arii|erii|irii)(?![" + RO + "])", "i"), function (x, a, b) { return a.replace(/(\s+(?:și|şi|si)\s+)a\s+/i, "$1") + (/a|ă/.test(b.charAt(0)) ? "area" : b.charAt(0) + "rea"); });
    return s + (t === "ării" || t === "arii" ? "area" : t === "erii" ? "erea" : "irea") + rest;
  }
  // titlu: cel curățat de titlu.js; loc: numele localității (se scoate din titlu, e deja sus pe pagină)
  var LEGAT = /\s+(și|şi|si|de|din|în|in|la|a|al|ale|cu|pentru|pe|privind|sau|prin|către|între|aferent\p{L}*|unor|unui|unei)$/iu;
  function deschis(x) { return (x.match(/["„”“]/g) || []).length % 2 === 1; }
  function taie(s, lung) {   // titlul lung se oprește la prima virgulă sau la o a doua parte, dacă ce rămâne se înțelege
    if (s.length <= 92) return s;
    var r = /;\s|,\s|\s(?=(?:precum (?:și|şi|si)|în vederea|in vederea|în scopul|aferent\p{L}*)\s)/giu, m, c;
    while (!lung && (m = r.exec(s))) { c = s.slice(0, m.index); if (m.index >= 26 && m.index <= 120 && !deschis(c) && !/\b(nr\.?|art\.?|alin\.?)\s*\S*$|\d$/i.test(c)) return c.replace(LEGAT, ""); if (m.index > 120) break; }
    if (s.length <= 120) return s;
    c = s.slice(0, 112).replace(/\s+\S*$/, "").replace(/[\s,;:–-]+$/, ""); while (LEGAT.test(c)) c = c.replace(LEGAT, ""); return c + "…";
  }
  function titlu(t, loc, scurtat) {
    var s = String(t || "").replace(/\s+/g, " ").trim(), n = String(loc || "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/[șş]/gi, "[șşs]").replace(/[țţ]/gi, "[țţt]").replace(/[ăâî]/gi, "[ăâîai]"), an;
    if (!s) return "";
    s = s.replace(/^(pdf:?\s*)?(hcl\S*|h\.\s?c\.\s?l\.?)\s*\d?\s*nr\.?\s*\d+\s*(din\s+[\d.\/]+\s*)?(privind\s+)?/iu, "");
    s = s.replace(/[\s,;(–-]+anex[aăe]\p{L}*\s*(nr\.?\s*)?\d*\)?\s*$/iu, "").replace(/(\D{12})\s\d$/, "$1");   // „... Anexă 1”, „... jocuri de noroc 1”
    s = s.replace(/,?\s*(jude[țţt]ul|jud\.?)\s+[A-ZĂÂÎȘȚŞŢ][\p{L}-]+(\s+[A-ZĂÂÎȘȚŞŢ][\p{L}-]+)?/gu, "");
    s = s.replace(/^(?:pentru|prin care se|privind)\s+(?=\p{L}+(?:area|erea|irea|țiunea|ţiunea|tiunea)(?!\p{L}))/iu, "");
    if (n) s = s.replace(new RegExp(",?\\s+(?:la nivelul|pe raza|de pe raza|din cadrul|aparținând|în|in|din|al|a|ale)\\s+(?:UAT\\s+|U\\.A\\.T\\.?\\s+|unit[aă][tț]ii administrativ[- ]teritoriale\\s+)?(?:(?:comun(?:a|ei)|ora[sșş](?:ul|ului)?|municipi(?:ul|ului)|com\\.|or\\.|mun\\.)\\s+)?" + n + "(?![\\p{L}-])", "giu"), "");
    s = s.replace(/,?\s*(cu modific[aă]rile (și|si|şi) complet[aă]rile ulterioare|republicat[aă]?|astfel cum a fost .*|conform anex\S*.*|(potrivit|în conformitate cu) .*|prin derogare.*)$/i, "");
    s = s.replace(/,?\s*precum (?:și|şi|si) (?:a|al|ale)\s+.*?(?=\s+(?:pentru|pe|în|aferent\p{L}*) anul|$)/iu, "");   // „impozitelor și taxelor locale, precum și a taxelor speciale pentru anul 2027”
    s = s.replace(/,\s*(?:a|al|ale)\s+(?:taxelor|tarifelor|amenzilor)[^,]*?(?=\s+(?:pentru|pe) anul|,|$)/iu, "");
    an = s.match(/(?:pentru|pe|în|aferent\p{L}*)\s+anul(?:\s+fiscal)?\s+(20\d\d)/iu);
    s = taie(s, scurtat); if (an && !/20\d\d/.test(s) && s.length < 90 && !/…/.test(s)) s += " pentru anul " + an[1];
    var v = s.match(/^(aprobarea|aprobare|stabilirea|adoptarea|aprob[aă]rii)\s+(.*)$/i), q = v && nominativ(v[2]);
    if (q) s = q;
    s = s.replace(/^["„”]+|[\s,;:.–-]+$/g, "").replace(/\s+([,.;])/g, "$1");
    if (deschis(s)) s += "”";
    if (s.length < 26 && /\b(titlul|proiectul|obiectivul|lucrarea|denumirea)\b|[‘'„"]\S*”?$/i.test(s) && !scurtat) return titlu(t, loc, true);   // „Proiectul cu titlul”: tăiat prea devreme
    return s.replace(/[^\p{L}]/gu, "").length < 8 ? mare(String(t)) : mare(s);
  }
  // ce privește pe mai mulți oameni merge în față; hotărârile de procedură, niciodată
  var GREU = { taxe: 10, salubritate: 9, apa: 8, scoli: 8, sanatate: 8, drumuri: 8, energie: 7, social: 7, ordine: 6, cultura: 6, urbanism: 5, investitii: 6, buget: 4, terenuri: 3, personal: 1 };
  function greutate(t, zile, an) {
    var K = window.Teme ? window.Teme.din(t) : [], w = K.length ? Math.max.apply(null, K.map(function (k) { return GREU[k] || 2; })) : 0, l = String(t).length;
    return w - zile / 5 + (l < 90 ? 1 : l > 170 ? -2 : 0) - (/impozit|\btax/i.test(t) && an && (t.match(/20\d\d/g) || []).length && Math.max.apply(null, t.match(/20\d\d/g)) < an ? 6 : 0) - (/modificarea|complet[aă]rea|[iî]ndreptarea|abrogarea|revocarea|anex/i.test(t) ? 3 : 0) - (/reprezentan|comisi|mandat|exprimarea acordului|jocuri\w* de noroc|acordului? (?:de principiu|pentru realizarea)|pre[sș]edinte|demisi|dezmembr|apartenen/i.test(t) ? 4 : 0);
  }
  function procedura(t) { return /pre[sș]edinte\w* de [sș]edin|ordin\w+ de zi|proces\w*[- ]verbal|validarea|validare consilier|^lista hcl|admiterea propuner|candidatur|numele scos|nume omis/i.test(t); }   // nu merg niciodată în față
  // L: [{t: titlul curățat, d: data, ...}], azi: AAAA-LL-ZZ; întâi cea mai importantă, apoi din teme diferite
  function alege(L, azi, n) {
    var cuData = L.filter(function (x) { return x.d; }).length > L.length / 2, M = 0, an0 = +azi.slice(0, 4) - 1; L.forEach(function (x) { if (x.an >= an0) M = Math.max(M, x.an * 1e4 + x.nr); });
    function z(d, x) { return d ? Math.max(0, Math.round((new Date(azi) - new Date(d)) / 864e5)) : 10 + (M - x.an * 1e4 - x.nr) / 2; }   // fără dată: după număr
    var A = L.filter(function (x) { return x.t && (x.d ? x.d <= azi : !cuData && x.an >= an0) && !procedura(x.t); }).map(function (x) { return { x: x, g: greutate(x.t, z(x.d, x), +azi.slice(0, 4)), k: (window.Teme ? window.Teme.din(x.t) : [])[0] || "-" }; }).sort(function (a, b) { return b.g - a.g; }), out = [], T = {}, S = {}, P = {};
    function inceput(a) { return a.x.t.toLowerCase().split(/\s+/).slice(0, 3).join(" "); }
    while (A.length && out.length < (n || 4)) {   // fiecare temă deja aleasă trage în jos următoarele hotărâri pe aceeași temă
      A.sort(function (a, b) { return (b.g - 4 * ((T[b.k] || 0) + (P[inceput(b)] || 0))) - (a.g - 4 * ((T[a.k] || 0) + (P[inceput(a)] || 0))); });
      var a = A.shift(), c = titlu(a.x.t, "").toLowerCase() + (a.x.l || ""); if (S[c]) continue; S[c] = 1; P[inceput(a)] = (P[inceput(a)] || 0) + 1; T[a.k] = (T[a.k] || 0) + 1; out.push(a);
    }
    return out.map(function (a) { return a.x; });
  }
  // ce să cauți în document, pe teme: întrebări, nu răspunsuri
  var CAUTA = {
    taxe: ["Cât se plătește și pentru ce anume", "Cine e scutit și cine primește reducere", "De când se aplică și până când se plătește"],
    salubritate: ["Cât costă pe persoană sau pe gospodărie", "Cine poate cere reducere sau scutire", "De când se aplică"],
    buget: ["Ce sume cresc și ce sume scad", "Pentru ce lucrări sau servicii", "De unde vin banii în plus"],
    drumuri: ["Ce străzi sau drumuri intră", "Cât costă și din ce bani", "Când ar trebui să fie gata"],
    scoli: ["Despre ce școală sau grădiniță e vorba", "Ce se schimbă pentru copii și părinți", "De la ce dată"],
    sanatate: ["Ce serviciu medical se schimbă", "Cât costă și cine plătește", "De la ce dată"],
    apa: ["Ce străzi sau sate primesc rețeaua", "Cât costă și din ce bani", "Ce plătesc locuitorii"],
    energie: ["Ce străzi sau clădiri intră", "Cât costă și din ce bani", "Ce economie se așteaptă"],
    terenuri: ["Unde e terenul sau clădirea și ce suprafață are", "Prețul de pornire și pe câți ani", "Dacă se face licitație publică"],
    urbanism: ["Ce zonă e vizată", "Ce se poate construi acolo și cât de înalt", "Dacă vecinii au fost întrebați"],
    investitii: ["Valoarea totală a lucrării", "Cât pune primăria de la ea", "Câte luni durează"],
    social: ["Cine are dreptul la sprijin", "Ce acte se cer și unde se depun", "Până când se pot depune"],
    cultura: ["Ce eveniment sau club primește sprijin", "Câți bani se alocă", "Când are loc"],
    ordine: ["Ce regulă nouă apare", "Cui i se aplică", "Ce se întâmplă dacă nu e respectată"],
    personal: ["Câte posturi sunt înainte și după", "Ce servicii ale primăriei se schimbă", "De la ce dată"]
  }, ORICE = ["Ce se schimbă, concret", "De când se aplică", "Cine răspunde de aplicare"];
  function cauta(t) { var k = (window.Teme ? window.Teme.din(t) : [])[0]; return CAUTA[k] || ORICE; }
  // pasul al doilea, când în titlu nu e niciun cuvânt din dicționar (termeni.js): o explicație generală a temei, adevărată la orice hotărâre de felul ei
  var INSEAMNA = {
    taxe: "Impozitele și taxele locale sunt stabilite de consiliu, în limitele legii, și intră în bugetul localității.",
    salubritate: "Salubrizarea înseamnă strângerea și transportul gunoiului și curățenia străzilor.",
    buget: "Bugetul e planul de bani al localității: cât se strânge într-un an și pe ce se cheltuie.",
    drumuri: "De străzile și drumurile localității are grijă primăria, iar lucrările mai mari trec prin consiliu.",
    scoli: "Primăria are grijă de clădirile școlilor și grădinițelor de stat. De profesori și de programă se ocupă statul.",
    sanatate: "Unele spitale și cabinete sunt în grija administrației locale: clădirile, o parte din bani și organizarea trec prin consiliu.",
    apa: "Rețelele de apă și canalizare sunt un serviciu public: consiliul aprobă lucrările și cine se ocupă de ele.",
    energie: "Iluminatul străzilor și energia clădirilor publice se plătesc din bugetul localității.",
    terenuri: "Ca să vândă, să închirieze sau să concesioneze un bun al localității, primăria are nevoie de votul consiliului.",
    urbanism: "Un plan de urbanism spune ce se poate construi într-o zonă și cât de înalt.",
    investitii: "Înainte de o lucrare mare, consiliul aprobă ce se face și cât costă.",
    social: "Administrația locală dă sprijin persoanelor și familiilor care au nevoie, după reguli aprobate de consiliu.",
    cultura: "Consiliul poate da bani pentru evenimente, cluburi și viața culturală a localității.",
    ordine: "O parte din regulile de liniște și siguranță din localitate se aprobă în consiliu.",
    personal: "Consiliul aprobă câte posturi are primăria și cum e organizată."
  }, FACE = {
    taxe: "Verifică dacă ai dreptul la o scutire sau la o reducere. Dacă ceva nu e clar, întreabă: mesajul e gata scris.",
    salubritate: "Vezi cât plătește familia ta și dacă poți cere o reducere. Dacă ceva nu e clar, întreabă: mesajul e gata scris.",
    buget: "Caută în document de unde se iau bani și unde se pun. Dacă ceva nu e clar, întreabă: mesajul e gata scris.",
    drumuri: "Caută strada ta în document. Dacă nu apare, întreabă când îi vine rândul: mesajul e gata scris.",
    scoli: "Vezi dacă e vorba de școala sau grădinița copilului tău. Dacă ceva nu e clar, întreabă: mesajul e gata scris.",
    terenuri: "Vezi unde e terenul sau clădirea și ce se face cu ele. Dacă ceva nu e clar, întreabă: mesajul e gata scris.",
    urbanism: "Vezi dacă zona e lângă tine și ce se poate construi acolo. Dacă ceva nu e clar, întreabă: mesajul e gata scris.",
    investitii: "Caută cât costă lucrarea și când trebuie să fie gata. Dacă ceva nu e clar, întreabă: mesajul e gata scris.",
    social: "Vezi cine are dreptul la sprijin și ce acte se cer. Dacă ceva nu e clar, întreabă: mesajul e gata scris."
  };
  function prima(t) { return (window.Teme ? window.Teme.din(t) : [])[0]; }
  // la consiliul județean: aceleași teme, dar cu ce ține de județ (Codul administrativ, art. 173)
  var LA_JUDET = {
    taxe: "Consiliul județean stabilește taxele și tarifele serviciilor lui, în limitele legii. Banii intră în bugetul județului.",
    buget: "Bugetul e planul de bani al județului: cât se strânge într-un an și pe ce se cheltuie.",
    drumuri: "De drumurile județene are grijă consiliul județean. Străzile și drumurile comunale țin de primării.",
    scoli: "Consiliul județean are grijă de școlile speciale din județ. De profesori și de programă se ocupă statul.",
    salubritate: "Deșeurile din tot județul se gestionează împreună, de consiliul județean și primării.",
    apa: "La rețelele mari de apă și canalizare, consiliul județean lucrează împreună cu primăriile.",
    energie: "Energia clădirilor publice ale județului se plătește din bugetul lui.",
    sanatate: "Spitalele aflate în administrarea județului au nevoie de votul consiliului județean pentru clădiri, bani și organizare.",
    terenuri: "Ca un bun al județului să fie vândut, închiriat sau concesionat, e nevoie de votul consiliului județean.",
    urbanism: "Consiliul județean hotărăște cum se dezvoltă teritoriul județului, peste planurile fiecărei localități.",
    social: "Asistența socială și protecția copilului, la nivelul județului, sunt în grija consiliului județean.",
    cultura: "Muzeele, bibliotecile și centrele culturale ale județului sunt în grija consiliului județean.",
    personal: "Consiliul județean aprobă câte posturi are fiecare instituție a județului și cum e organizată."
  };
  function inseamna(t, judet) { return judet && LA_JUDET[prima(t)] || INSEAMNA[prima(t)] || "Consiliul hotărăște în numele locuitorilor. Ce se schimbă, concret, scrie în document."; }
  function face(t) { return FACE[prima(t)] || "Deschide documentul și caută ce se schimbă pentru tine. Dacă ceva nu e clar, întreabă: mesajul e gata scris."; }
  // căutarea pe înțelesul omului: „gunoi” găsește și „salubrizare”, „strada” și „străzi”
  var LA_FEL = [[/^guno/, /gunoi|salubri|deseu|menaj/], [/^curat/, /curat|salubri/], [/^(tax|impozit)/, /\btax|impozit/], [/^(strad|straz)/, /strad|straz/], [/^(drum|sosea)/, /drum|sosea/], [/^(scoal|scoli)/, /scoal|scol/], [/^gradinit/, /gradinit/], [/^(ban|buget)/, /buget|rectific|finantar/], [/^(lumin|ilumin|curent)/, /ilumin|electric/], [/^(parcar|parcari)/, /parcar/], [/^(cain|caini)/, /cain|canin/], [/^(apa|canal)/, /\bap[ae]i?\b|canaliz/], [/^(medic|spital|sanat)/, /medic|spital|sanat/], [/^(teren|pamant)/, /teren/], [/^(caldur|termo)/, /termic|termofic|caldur/]];
  function potrivit(text, cerut) {   // ambele fără diacritice, cu litere mici
    return cerut.split(/\s+/).filter(Boolean).every(function (c) { if (text.indexOf(c) >= 0) return true; return LA_FEL.some(function (x) { return x[0].test(c) && x[1].test(text); }); });
  }
  // ---------- hotărârea din față (2.01.2027, cerută de Luca: „secțiunea 1 și 2 nu zic mare lucru”): ce scrie în ea, pe cine privește, ce înseamnă, ce poți face ----------
  // Citatele vin din documentul primăriei, cuvânt cu cuvânt (monitor_colector/esential.py): { q: [fraze], c: 3 sumă, 2 cotă sau scutire, 1 termen }
  var PRIVESTE = {
    taxe: "Pe cei care plătesc taxe și impozite în localitate: pentru casă, teren, mașină sau firmă.",
    salubritate: "Pe toate gospodăriile și firmele care plătesc gunoiul.",
    buget: "Pe toată lumea: din buget se plătesc străzile, școlile și serviciile publice.",
    drumuri: "Pe cei care locuiesc sau trec pe drumurile din proiect.",
    scoli: "Pe elevi, pe părinții lor și pe profesori.",
    sanatate: "Pe pacienți și pe cei care lucrează în unitatea medicală.",
    apa: "Pe gospodăriile din zona lucrărilor.",
    energie: "Pe cei care folosesc străzile sau clădirile din proiect.",
    terenuri: "Pe vecini și pe cei care ar vrea să cumpere, să închirieze sau să folosească locul.",
    urbanism: "Pe proprietarii și vecinii din zona planului.",
    investitii: "Pe cei care locuiesc în zona lucrării.",
    social: "Pe persoanele și familiile care au nevoie de sprijin.",
    cultura: "Pe cei care merg la evenimente și pe cluburile sau asociațiile care primesc bani.",
    ordine: "Pe toți cei care locuiesc în localitate sau trec prin ea.",
    personal: "Pe angajați și pe cei care au treabă la instituție."
  };
  function temaDinFata(t) { var K = window.Teme ? window.Teme.din(t) : []; return K.indexOf("salubritate") >= 0 ? "salubritate" : K[0]; }
  function priveste(t) { return PRIVESTE[temaDinFata(t)] || "Cui i se aplică scrie în primele articole ale documentului."; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  var SUMA = /\d[\d.]*(?:,\d+)?\s?(?:de\s)?(?:(?:mii|milioane)\s(?:de\s)?)?(?:lei|euro)(?:\s(?:cu|fără)\sTVA)?(?:\s?\/\s?[a-zăâîșț]+(?:\s?\/\s?[a-zăâîșț]+)?)?|\d+(?:,\d+)?\s?%/gi;
  function marcat(q) { return esc(q).replace(SUMA, function (x) { return "<mark>" + x + "</mark>"; }); }
  // care merge în față: ordinea din `alege`, dar una cu explicație aprobată sau cu ceva concret în document trece înaintea uneia despre care știm doar titlul
  function inFata(A, es, art) { var b = 0, m = 1e9; A.forEach(function (h, i) { var e = es(h), g = i - (art && art(h) ? 9 : e ? 1.5 + e.c : 0); if (g < m) { m = g; b = i; } }); return b; }
  // o: { et, t (titlul), a (adresa), nr (rândul cu numărul și data), e (citatele), ar (articolul aprobat), brut (titlul din document), ins, face, intreaba, inst }
  function fata(o) {
    var Q = o.ar ? "" : o.e ? '<blockquote>' + o.e.q.map(function (q) { return "<p>„" + marcat(q.replace(/["„”“]/g, "’")) + "”</p>"; }).join("") + "</blockquote>"
      : '<p class="gol">Încă nu am scos din document ce se schimbă, concret. Când îl deschizi, caută:</p><ul class="cau">' + cauta(o.brut).map(function (q) { return "<li>" + esc(q) + "</li>"; }).join("") + "</ul>";
    if (o.ar) Q = o.ar.hot.slice(0, 2).map(function (x) { return "<p>" + esc(x) + "</p>"; }).join("") + ((o.ar.cifre || []).length ? '<dl class="sume">' + o.ar.cifre.slice(0, 3).map(function (x) { return "<div><dt>" + esc(x[0]) + "</dt><dd>" + esc(x[1]) + "</dd></div>"; }).join("") + "</dl>" : "");
    return '<p class="et">' + o.et + '</p><h2 class="tit' + (o.t.length > 78 ? " lung" : "") + '"><a href="' + o.a + '">' + esc(o.t) + '</a></h2><div class="hz"><section class="act"><h3>' + (o.ar || !o.e ? "Ce s-a hotărât" : "Ce scrie în hotărâre") + '</h3><p class="nr">' + o.nr + "</p>" + Q +
      '<p class="ac"><a class="btn" href="' + o.a + '">' + (o.ar ? "Citește tot" : "Deschide hotărârea") + '</a></p></section><dl class="pt"><div><dt>Pe cine privește</dt><dd>' + esc(priveste(o.brut)) + "</dd></div><div><dt>Ce înseamnă</dt><dd>" + o.ins + "</dd></div><div><dt>Ce poți face</dt><dd>" + o.face + "</dd></div></dl></div>" +
      '<details class="dece"><summary>De ce vezi hotărârea asta aici?</summary><p>O alege un program, dintre cele mai noi, după trei lucruri: subiectul (taxele, gunoiul, apa, școlile și drumurile au întâietate, fiindcă privesc mai mulți oameni), cât de nouă e și dacă documentul spune ceva concret, de exemplu o sumă. Nu înseamnă că e cea mai importantă și nici că e bună sau rea.</p></details>';
  }
  window.Ziar = { fata: fata, inFata: inFata, priveste: priveste, marcat: marcat, titlu: titlu, greutate: greutate, alege: alege, cauta: cauta, inseamna: inseamna, face: face, potrivit: potrivit };
})();
