/* Verificatorul de transparență: motorul de scanare și de scor.
 *
 * Același fișier rulează în browser (pagina verifica/, cererile trec prin scanare.php) și în Node (testul din
 * GitHub Actions, tools/verifica_site.js, cu cereri directe). Nu știe cum se aduce o pagină: primește o funcție
 * aduce(url) care întoarce o promisiune cu {ok, status, url, tip, corp} (url = adresa finală după redirecționări,
 * tip = Content-Type, corp = textul paginii pentru HTML, XML și JSON, gol pentru documente).
 *
 * Regulile (ce căutăm, temeiul, ponderea, termenul) stau în obligatii.json; aici e doar mecanica:
 *   1. pagina de start, harta site-ului și lista paginilor WordPress (dacă există);
 *   2. paginile ale căror linkuri par să ducă la o obligație încă negăsită, cele mai promițătoare întâi;
 *   3. căutarea WordPress pentru obligațiile încă negăsite;
 *   4. starea fiecărei obligații (găsit / vechi / parțial / nu am găsit), după anii din linkuri și din numele fișierelor;
 *   5. scorul, care se poate recalcula după corecțiile cetățeanului.
 * „Nu am găsit” înseamnă exact atât: scanarea automată n-a găsit, nu că primăria nu publică.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Verificator = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var DOC = /\.(pdf|docx?|odt|xlsx?|ods|csv|xml|rtf|zip|rar|7z|jpe?g|png|gif|tiff?)(?:$|[?#])/i;
  var EDITABIL = /\.(xlsx?|ods|csv|xml)(?:$|[?#])/i;
  var INUTIL = /(wp-login|wp-admin|\/feed\/?$|\/comments\/|[?&](share|replytocom|print|lang|s)=|\/tag\/|\/author\/|\/page\/\d+|mailto:|tel:|javascript:|\.(css|js|ico)(?:$|\?))/i;
  var VALOARE = { gasit: 1, vechi: 0.5, partial: 0.5, negasit: 0 };

  // ---- text ----
  function norm(s) {
    return String(s == null ? "" : s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[^a-z0-9]+/g, " ").trim();
  }
  function decodUrl(u) { try { return decodeURIComponent(u); } catch (e) { return u; } }
  var ENT = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " ", rsquo: "'", lsquo: "'", rdquo: '"', ldquo: '"', bdquo: '"', ndash: "-", mdash: "-", hellip: "..." };
  function entitati(s) {
    return String(s).replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, function (m, e) {
      if (e[0] === "#") { var n = e[1] === "x" || e[1] === "X" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10); try { return String.fromCodePoint(n); } catch (x) { return " "; } }
      return ENT[e.toLowerCase()] != null ? ENT[e.toLowerCase()] : m;
    });
  }
  function curat(s) { s = entitati(s); if (/&[a-z]+;|&#\d+;/i.test(s)) s = entitati(s); return s.replace(/\s+/g, " ").trim(); }   // unele site-uri codează de două ori
  function attr(attrs, nume) {
    var m = new RegExp("\\b" + nume + "\\s*=\\s*(\"([^\"]*)\"|'([^']*)'|([^\\s>]+))", "i").exec(attrs || "");
    return m ? (m[2] != null ? m[2] : m[3] != null ? m[3] : m[4]) : null;
  }

  // ---- HTML: linkurile, cu textul lor și contextul (titlul secțiunii și meniul părinte) ----
  // Site-urile făcute cu JavaScript (2.01.2027): meniul, categoriile și articolele stau în datele paginii (__NUXT_DATA__), nu în legături. Aceleași adrese ca în
  // colector (monitor_colector/forme.py, nuxt), dar toate, nu doar cele despre hotărâri. Fără ele, peste 20 de primării din șapte județe nu aveau notă.
  function dinDate(html) {
    var m = /<script[^>]*id="__NUXT_DATA__"[^>]*>([\s\S]*?)<\/script>/.exec(html), L, out = [];
    try { L = m ? JSON.parse(m[1]) : null; } catch (e) { }
    if (!Array.isArray(L)) return out;
    function v(i) { var x = typeof i === "number" && i >= 0 && i < L.length ? L[i] : null; return typeof x === "string" || typeof x === "number" ? x : null; }
    L.forEach(function (x) {
      if (x && typeof x === "object" && !Array.isArray(x) && "slug" in x) {
        var s = v(x.slug), fel = v(x.model), nr = v(x.model_id), t = v(x.name) || v(x.title);
        if (typeof s !== "string" || !s) return;
        if (fel === "category" && nr != null) out.push(["/categories/" + nr + "/view/" + encodeURIComponent(s), String(t || s)]);
        else if (fel === "article" || (fel == null && x.title != null)) out.push(["/articles/" + encodeURIComponent(s), String(t || s)]);
      } else if (typeof x === "string" && /^(?:https?:\/\/[\w.\-]+)?\/(?:web\/)?ro\/[^\s"<>]{3,200}$/i.test(x)) out.push([x, decodUrl(x).replace(/[?#].*$/, "").replace(/\/+$/, "").split("/").pop().replace(/[-_]+/g, " ")]);
    });
    return out;
  }
  function parseaza(html, adresa) {
    var ascunse = dinDate(String(html || ""));
    html = String(html || "").replace(/<!--[\s\S]*?-->/g, " ").replace(/<(script|style|noscript|svg|template)\b[\s\S]*?<\/\1\s*>/gi, " ");
    var titlu = curat((/<title[^>]*>([\s\S]*?)<\/title>/i.exec(html) || [])[1] || "");
    var bazaDoc = adresa, b0 = attr((/<base\b([^>]*)>/i.exec(html) || [])[1], "href");
    try { if (b0) bazaDoc = new URL(entitati(b0).trim(), adresa).href; } catch (e) { }   // „<base href="/">” sau o bază greșită: înainte se pierdeau toate legăturile paginii (Dăești, 2.01.2027)
    var re = /<(\/?)([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>|([^<]+)/g, m;
    var linkuri = [], emailuri = [], text = [], sectiune = "", tCurent = null, a = null, li = [];
    var TITLURI = { h1: 1, h2: 1, h3: 1, h4: 1, h5: 1, h6: 1, summary: 1, legend: 1, caption: 1 };
    while ((m = re.exec(html))) {
      if (m[4] != null) {
        var bucata = m[4];
        if (tCurent) tCurent.push(bucata);
        if (a) a.text.push(bucata);
        if (text.length < 4000) text.push(bucata);
        continue;
      }
      var inchide = m[1] === "/", tag = m[2].toLowerCase(), at = m[3];
      if (TITLURI[tag]) {
        if (!inchide) tCurent = [];
        else if (tCurent) { var t = curat(tCurent.join(" ")); if (t) sectiune = t.slice(0, 160); tCurent = null; }
      } else if (tag === "li") {
        if (!inchide) li.push(null); else li.pop();
      } else if (tag === "a") {
        if (!inchide) {
          var h0 = attr(at, "href");
          if (!h0 || /^(#|javascript:)/i.test(h0)) h0 = dinJs(attr(at, "onclick")) || dinJs(h0) || h0;
          a = { href: h0, text: [], titlu: attr(at, "title") || attr(at, "aria-label") || "" };
        } else if (a) {
          var tx = curat(a.text.join(" ") + " " + a.titlu);
          if (li.length && li[li.length - 1] === null && tx) li[li.length - 1] = tx;   // eticheta elementului de meniu
          adaugaLink(a.href, tx);
          a = null;
        }
      } else if (!inchide && /^(iframe|embed|object|frame)$/.test(tag)) {   // documentul arătat în pagină, fără legătură
        var sursa = attr(at, "src") || attr(at, "data");
        if (sursa && !/youtube|google\.com\/maps|facebook|recaptcha/i.test(sursa)) adaugaLink(sursa, curat(attr(at, "title") || ""));
      } else if (tag === "button" || tag === "input") {   // butonul care deschide pagina prin JavaScript
        if (inchide && a && a.buton) { adaugaLink(a.href, curat(a.text.join(" "))); a = null; }
        else if (!inchide && !a) { var prin = dinJs(attr(at, "onclick")); if (prin) { if (tag === "input") adaugaLink(prin, curat(attr(at, "value") || "")); else a = { href: prin, text: [], titlu: "", buton: 1 }; } }
      } else if (tag === "img" && a) {
        var alt = attr(at, "alt"); if (alt) a.text.push(" " + alt + " ");
      } else if ((tag === "br" || tag === "p" || tag === "div" || tag === "td" || tag === "li") && text.length < 4000) {
        text.push(" ");
      }
    }
    function dinJs(js) { var x = /(?:window\.open\(|location(?:\.href)?\s*=\s*|location\.(?:assign|replace)\()\s*["']([^"']+)["']/.exec(entitati(js || "")); return x && x[1]; }
    function adaugaLink(href, tx) {
      if (!href) return;
      href = entitati(href).trim();
      if (/^mailto:/i.test(href)) { emailuri.push(href.slice(7).split("?")[0]); return; }
      if (/^(javascript:|tel:|#|data:)/i.test(href)) return;
      var abs;
      try { abs = new URL(href, bazaDoc); } catch (e) { return; }
      if (!/^https?:$/.test(abs.protocol)) return;
      abs.hash = "";
      var parinti = li.slice(0, -1).filter(Boolean).slice(-2).join(" › ");
      linkuri.push({ url: abs.href, text: tx.slice(0, 300), ctx: (parinti ? parinti + " › " : "") + sectiune });
    }
    ascunse.forEach(function (x) { li = []; sectiune = ""; adaugaLink(x[0], curat(x[1])); });
    var txt = curat(text.join(" "));
    (txt.match(/[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}/gi) || []).forEach(function (e) { emailuri.push(e); });
    return { titlu: titlu, linkuri: linkuri, emailuri: emailuri, text: txt };
  }

  // ---- reguli ----
  // Consiliile județene și Consiliul General al Capitalei au aceleași obligații, dar alte cuvinte: „consiliul județean”, „HCJ”,
  // „dispozițiile președintelui”. Schimbăm titlurile, petiția și tiparele de căutare; ponderile rămân aceleași.
  function pentruConsiliu(O, general) {
    O = JSON.parse(JSON.stringify(O));
    var cons = general ? "consiliului general" : "consiliului județean", consN = general ? "consiliul general" : "consiliul județean";
    function vorbe(s) {
      s = s.replace(/consiliului local/g, cons).replace(/consiliul local/g, consN).replace(/orașului sau al comunei/g, general ? "municipiului" : "județului").replace(/[Bb]ugetul(ui)? local/g, function (m) { return m.replace(" local", general ? " local" : " județean"); });
      if (general) return s.replace(/Dispozițiile primarului/g, "Dispozițiile primarului general");
      return s.replace(/aparatului de specialitate al primarului/g, "aparatului de specialitate al consiliului județean").replace(/primarului/g, "președintelui").replace(/Primarul, viceprimarul/g, "Președintele, vicepreședinții")
        .replace(/la primar, viceprimar/g, "la președinte, vicepreședinți").replace(/primăriei/g, "consiliului județean").replace(/primăria/g, "consiliul județean");
    }
    function tipar(s) {
      return s.replace(/consiliului local/g, "consiliului (local|judetean|general)").replace(/\\bhcl\\b/g, "\\b(hcl|hcj\\w{0,2}|hcgmb)\\b").replace(/\(hcl\|/g, "(hcl|hcj|hcgmb|").replace(/\|comunei\|/g, "|judetului|comunei|")
        .replace(/\|comun\|/g, "|comun|judet|").replace(/\(primarului\|/g, "(primarului|presedintelui|").replace(/al primarului/g, "al (primarului|presedintelui)").replace(/viceprimar/g, "vice(primar|presedint)")
        .replace(/consilier\\w\* local/g, "consilier\\w* (local|judetean|general)").replace(/interes local/g, "interes (local|judetean)").replace(/\(local\|de venituri/g, "(local|propriu|judet\\w*|de venituri");
    }
    (O.zone || []).forEach(function (z) { if (z.titlu) z.titlu = vorbe(z.titlu); });
    O.indicatori.forEach(function (i) {
      ["titlu", "explicatie", "petitie", "wp"].forEach(function (k) { if (i[k]) i[k] = vorbe(i[k]); });
      if (i.cauta) i.cauta = i.cauta.map(tipar);
    });
    O.consiliu = general ? "general" : "judetean";
    return O;
  }
  function compileaza(O) {
    O.indicatori.forEach(function (ind) {
      ind._re = (ind.cauta || []).map(function (s) { return new RegExp(s); });
      ind._ex = (ind.exclude || []).map(function (s) { return new RegExp(s); });
    });
    return O;
  }
  function textItem(it) {
    if (it._t == null) {
      var u = it.url || "";
      try { var x = new URL(u); u = x.hostname.replace(/^www\./, "") + " " + x.pathname + " " + x.search; } catch (e) { }
      it._t = norm(it.text);
      it._c = norm(it.ctx || "");
      it._tc = it._c ? it._t + " " + it._c : it._t;
      it._u = norm(decodUrl(u).replace(/\.(html?|php|aspx?)$/i, ""));
    }
    return it;
  }
  // textul unei legi, pe un site de legi (firma Hirama le ține la descarcari.tntsoftware.ro): nu e documentul primăriei, oricum s-ar numi
  var LEGISLATIE = /^https?:\/\/(?:[\w-]+\.)*(?:tntsoftware\.ro\/leg\/|legislatie\.just\.ro|lege5\.ro|lege-online\.ro|legex\.ro|monitoruljuridic\.ro)/i;
  // 2: linkul însuși (textul sau adresa) se potrivește; 1: doar împreună cu contextul (meniul părinte, titlul secțiunii)
  function potriveste(ind, it) {
    if (!ind._re.length) return 0;
    if (it.tip === "text" && !ind.in_text || LEGISLATIE.test(it.url || "")) return 0;
    textItem(it);
    for (var i = 0; i < ind._ex.length; i++) if (ind._ex[i].test(it._tc)) return 0;
    var prinContext = 0;
    for (var j = 0; j < ind._re.length; j++) {
      if (ind._re[j].test(it._t) || ind._re[j].test(it._u)) return 2;
      if (!prinContext && it._c && ind._re[j].test(it._tc)) prinContext = 1;
    }
    return prinContext;
  }

  // La a doua treaptă intră mii de fișiere, deci o potrivire din context nu ajunge, iar câteva confuzii văzute la probă (1.01.2027) nu trec:
  // anunțul de angajare „relații cu publicul” nu numește un responsabil 544, finalizarea unui proiect european nu e consultare publică.
  var ANGAJARE = /concurs|recrut|angaj|post(ul|uri)? (vacant|temporar)|referent|inspector|selecti|examen|interviu|rezultat/;
  var CONFUZII = { responsabil_544: ANGAJARE, sectiune_544: ANGAJARE, lista_documente: ANGAJARE, organigrama: ANGAJARE, formular_cerere: ANGAJARE,
    anunturi_52: /finalizar|implementar|finantar|fonduri|pnrr|\bpor\b|inceper|selecti|concurs|licitati|inchirier|vanzare|mediu/, sectiune_52: /urbanism|\bpu[zgd]\b|raport|concurs|referent/,
    ordine_zi: /proces\w* verbal|\bpv\b|hotarare|\bhcl\b|mandat|actionar/, subordonate: /hotarar|\bhcl\b|voucher|proiect/, proiecte_hcl: /circulati\w* proiect|raport|registru|proces verbal/,
    salarii: /\bhcl\b|hotarare|proiect/, buget: /cont de executie|executi/, executie: /camer\w* de conturi|functi\w* (?:publice? |contractual\w* )*de executie|concurs|ocupar/, bilant: /camer\w* de conturi|insusir|\bhcl\b|hotarar/, pv: /licitati|receptie|selecti|concurs|contraventi|afisare/,
    strategii: /anexa|comisi|raport|delegar|achiziti|atribuir/, integritate: /concurs|recrut|referent|diseminare|avertizare (?:general|meteo)|fenomen|meteo|cod (?:galben|portocaliu|rosu)|srpv/, conducere: /raport|concurs|referent|post(?:ul|uri)? vacant/ };
  CONFUZII.accesibilitate = /plan de accesibilit/;
  // confuziile găsite la controlul din 2.01.2027 (toate cele 546 de descoperiri din șapte județe, citite cu ochiul): aici contează doar titlul și numele
  // fișierului, nu și dosarul în care stă. Formularul de cerere nu e lista certificatelor, strategia de contractare a iluminatului nu e strategia localității.
  var CONFUZII_TITLU = { achizitii_contracte: /comisi|expert|anunt|raport\w* (al )?procedur|asociere|examen|guard|norm\w* procedur|deviz|documentati|deseuri/,
    anunturi_52: /proiectare|lansare proiect|fise\w* de proiect|ordin\w* de zi|program\w* regional/, accesibilitate: /chestionar|acord|depuner/, bilant: /bilant ter\b/, buget: /excedent|deficit|\bproiect/, buletin: /\bms ro\b|covid/,
    conducere: /ocupare|aleger|rapoart|\bhcl\b/, dispozitii: /\bhcl\b|hotarar|procedura \d|validarea/, executie: /achiziti|probatiune|contract\w* de executi/, finantari: /participarea|invitatie|servicii de intocmire/,
    hcl: /\bmodel|\bproiect|candida/, integritate: /\bproiect/, intreprinderi: /anticorupti|selecti|mandat|\bproiect/, mol_regulamente: /simplificarea|\bsmis\b/, ordine_zi: /prefect|constituire|despagubiri|\bminut/, organigrama: /iluminat/,
    petitii: /desemnare|redacted|petitie \d/, program: /autorecenz|\bbec\b|afisare/, proiecte_hcl: /\bpv\b/, pv: /preem|publicitate|rezultat/, raport_544: /macheta/, raport_activitate: /consilier|comisi/,
    responsabil_544: /confidential|petiti|stare civila|comunicat|formulare/, rof: /caiet\w* de sarcini|\bsal(a|ii)\b|aditional|\bproiect|asistenta|\bcas\b/, salarii: /regulament/, sectiune_52: /urbanis|\bpuz|desemnare/,
    sectiune_544: /raport|desemnare|macheta|formular|cerere/, strategii: /contractare|iluminat|\bfise/, subordonate: /control intern/,
    urbanism: /cerere|necesar|necesit|asistent|formular|\bf ?a? ?\d\d?\b|\bfu \d|\bf not\b|\bmodel|\bsrl\b/ };
  // ce trebuie să apară undeva în titlu sau în adresă: „formular de cerere” e și cel pentru alocația copilului, „relații cu publicul” e și un anunț oarecare
  var TREBUIE = { formular_cerere: /544|informati|interes public/, responsabil_544: /544|informati|responsabil|desemnat/ };
  var DISTRIBUIRE = /\b(linkedin|facebook|twitter|whatsapp)\b/;
  var ALEGERI = /votare|electoral|alegeri|\baep\b|recensam/;
  function potrivesteStrict(ind, it) {
    if (/\.(jpe?g|png|gif|tiff?)(?:$|[?#])/i.test(it.url || "") || potriveste(ind, it) !== 2) return 0;
    var c = CONFUZII[ind.id], t = it._t + " " + it._u;
    if (/^(hg|h g|og|o g|oug|o u g|lege|legea|ordonanta|ordinul)( de urgenta)? (nr )?\d/.test(it._t) && !/raport|formular|cerere|anunt|respons|program|secti/.test(it._t)) return 0;   // textul unei legi, nu documentul primăriei
    if (ALEGERI.test(t) || DISTRIBUIRE.test(t) || c && c.test(t)) return 0;
    var d = CONFUZII_TITLU[ind.id], m = TREBUIE[ind.id], nume = norm(decodUrl(String(it.url || "").split("?")[0].replace(/\/+$/, "").split("/").pop()));
    return d && d.test(it._t + " " + nume) || m && !m.test(t) ? 0 : 2;
  }
  // Regulile celei de-a doua trepte, strânse după ce nota a fost dată: dovezile care nu mai trec ies, iar starea și nota se socotesc din nou, fără să se
  // deschidă vreun site. Lista unei obligații are cel mult cinci dovezi; când sunt cinci și nu mai trece niciuna, mai puteau fi altele: rămâne cum era.
  function strange(raport, O) {
    O = compileaza(JSON.parse(JSON.stringify(O)));
    var ad = raport.adanc, scoase = [], atins = false;
    var gasite = (ad && ad.gasite) || [];
    var azi = new Date(raport.data + "T12:00:00");
    O.indicatori.forEach(function (ind) {
      var r = raport.indicatori.filter(function (x) { return x.id === ind.id; })[0];
      if (!r || !r.dovezi || ["gasit", "vechi"].indexOf(r.stare) < 0) return;
      var str = gasite.indexOf(ind.id) >= 0;
      if (!str && !r.dovezi.some(function (d) { return LEGISLATIE.test(d.url); })) return;   // la prima treaptă ies doar textele de lege
      var bune = r.dovezi.filter(function (d) { return !str ? !LEGISLATIE.test(d.url) : potrivesteStrict(ind, { url: d.url, text: d.text === d.url ? "" : d.text, tip: d.tip }); });
      if (bune.length === r.dovezi.length || !bune.length && r.dovezi.length >= 5) return;
      r.dovezi = bune; atins = true;
      if (!bune.length) { r.stare = "negasit"; r.nota = ""; scoase.push(ind.id); return; }
      var as = asteptat(ind.actualitate, azi), max = bune.reduce(function (m, d) { return Math.max(m, d.an || 0); }, 0);
      if (as && max) { r.stare = max < as.an ? "vechi" : "gasit"; r.nota = max < as.an ? "Cel mai recent document găsit e din " + max + "; ne așteptam la " + (as.termen || as.an) + "." : ""; }
    });
    if (scoase.length && ad && ad.gasite) { ad.gasite = ad.gasite.filter(function (i) { return scoase.indexOf(i) < 0; }); ad.raman = (ad.raman || 0) + scoase.length; }
    if (atins) calculeaza(raport, {});   // altfel nota rămâne exact cum a fost dată
    return scoase;
  }

  // ---- date ----
  function anulDe(azi) { return azi.getFullYear(); }
  function md(azi) { return (azi.getMonth() + 1) * 100 + azi.getDate(); }
  function asteptat(act, azi) {
    var y = anulDe(azi), z = md(azi);
    if (!act) return null;
    if (act.tip === "an_curent") return { an: z <= 215 ? y - 1 : y };   // până la jumătatea lui februarie primim și anul trecut
    if (act.tip === "an_anterior") { var t = parseInt(String(act.termen).replace("-", ""), 10); return { an: z > t ? y - 1 : y - 2 }; }
    if (act.tip === "ultimii_ani") return { an: y - (act.ani || 1) - (z <= 430 ? 1 : 0) };   // până la sfârșitul lui aprilie, bilanțul sau buletinul anului încheiat poate să nu fie încă făcut
    if (act.tip === "semestrial") {
      if (z >= 930) return { an: y, termen: "30 septembrie " + y };
      if (z >= 331) return { an: y, termen: "31 martie " + y };
      return { an: y - 1, termen: "30 septembrie " + (y - 1) };
    }
    return null;
  }
  // anii din textul și adresa linkului; anii din trimiterile la legi („Legea 544/2001”) nu contează
  var LEGI = /\b(544|52|273|153|57|176|350|98|50|27|109|112|123|1336|830|478|831|215|161|188|286|24|7|51|31|82|227|207|10) (19|20)\d\d\b/g;
  function ani(it, azi) {
    textItem(it);
    var max = anulDe(azi) + 1;
    function din(t) { var g = []; t.replace(LEGI, " ").replace(/\b(20[0-4]\d)\b/g, function (m, a) { a = +a; if (a <= max) g.push(a); return m; }); return g; }
    var g = din(it._t + " " + it._u);
    return g.length ? g : din(it._c || "");
  }

  // ---- completitudinea: lipsesc hotărâri? se anunță ordinea de zi la fiecare ședință? ----
  // Consiliul local se întrunește lunar în ședință ordinară (art. 133 alin. (1) din Codul administrativ), deci ne
  // uităm pe luni: luni fără hotărâri publicate, ședințe fără ordine de zi, goluri în numerotarea hotărârilor,
  // hotărâri puse pe site la mult timp după ședință. Doar unde site-ul ne dă destule date; altfel nu spunem nimic.
  var LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie"];
  var RE_LUNA = new RegExp("\\b(" + LUNI.join("|") + ")\\s+(?:anul\\s+)?(20\\d\\d)\\b", "g");
  var RE_HCJ = /\b(?:hcj|hcgmb|hcl|hotararea|hotarare|hotararii|hotararile)\s+(?:(?:cj|cgmb|consiliului (?:judetean(?: [a-z]+)?|general))\s+)?(?:nr\s+)?(\d{1,3})\s+(?:din\s+)?(?:(\d{1,2})\s+(\d{1,2})\s+)?(20\d\d)\b/g;
  var RE_HCL0 = /\b(?:hcl|hotararea|hotarare|hotararii|hotararile)\s+(?:(?:cl|consiliului local)\s+)?(?:nr\s+)?(\d{1,3})\s+(?:din\s+)?(?:(\d{1,2})\s+(\d{1,2})\s+)?(20\d\d)\b/g;
  var RE_HCL = RE_HCL0;
  function dateDin(t, max) {
    var r = [];
    String(t || "").replace(/\b(\d{1,2})\s(\d{1,2})\s(20\d\d)\b/g, function (m, d, l, a) { d = +d; l = +l; a = +a; if (d >= 1 && d <= 31 && l >= 1 && l <= 12 && a <= max) r.push({ an: a, luna: l, zi: d }); return m; });
    return r;
  }
  function luniDin(t, max) {
    var r = [];
    String(t || "").replace(RE_LUNA, function (m, l, a) { a = +a; if (a <= max) r.push({ an: a, luna: LUNI.indexOf(l) + 1 }); return m; });
    return r;
  }
  function interval(nr) {
    var o = [], i = 0; nr = nr.slice().sort(function (a, b) { return a - b; });
    while (i < nr.length) { var j = i; while (j + 1 < nr.length && nr[j + 1] === nr[j] + 1) j++; o.push(j > i ? nr[i] + "-" + nr[j] : String(nr[i])); i = j + 1; }
    return o.join(", ");
  }
  function numeLuni(l) { return l.map(function (x) { return LUNI[x - 1]; }).join(", "); }
  // luna (și anul) de care ține un document: data din titlul lui; altfel luna scrisă în titlu sau în titlul secțiunii;
  // altfel data din titlul secțiunii (poate fi data publicării, deci ultima variantă)
  function faraTrimiteri(t) {   // „privind modificarea HCL nr. 8/19.01.2026”: data altei hotărâri, nu a documentului
    var i = 0;
    return t.replace(RE_HCL, function (m, n, d, l, a, poz) { return poz <= 12 && i++ === 0 ? m : " "; });
  }
  function lunaDoc(it, max) {
    textItem(it);
    var t = faraTrimiteri(it._t);
    var d = dateDin(t, max); if (d.length) return d;
    var l = luniDin(t + " " + it._c, max); if (l.length) return l;
    return dateDin(it._c, max);
  }
  function completitudine(O, items, azi) {
    var y = azi.getFullYear(), lunaAzi = azi.getMonth() + 1, ind = {};
    O.indicatori.forEach(function (i) { ind[i.id] = i; });
    var doc = function (it) { return it.tip !== "text" && it.tip !== "pagina" && it.tip !== "harta"; };
    var hcl = items.filter(function (it) { return doc(it) && potriveste(ind.hcl, it) && potriveste(ind.proiecte_hcl, it) !== 2 && potriveste(ind.ordine_zi, it) !== 2; });
    var ord = items.filter(function (it) { return doc(it) && potriveste(ind.ordine_zi, it) === 2; });
    var R = { hcl: { ani: {}, ani_lipsa: [], intarzieri: [] }, ordine: { luni_fara: [] }, documente_hcl: hcl.length };
    var numere = {}, luni = {}, luniOrd = {}, aniVazuti = {}, aniArhiva = {}, vazut = {}, docAn = {}, docData = {};
    items.forEach(function (it) {   // filele pe ani ale arhivei: link cu textul „2019” sau „Anul 2019”, sub hotărâri
      var t = textItem(it)._t, m = /^(anul )?(20[012]\d)$/.exec(t);
      if (m && /hotar|hcl|consiliu/.test(it._c + " " + it._u)) aniArhiva[+m[2]] = 1;
    });
    hcl.forEach(function (it) {
      if (vazut[it.url]) return; vazut[it.url] = 1;
      (faraTrimiteri(textItem(it)._t) + " " + it._u).replace(RE_HCL, function (m, n, d, l, a) { a = +a; if (a <= y && +n > 0) { (numere[a] = numere[a] || {})[+n] = 1; aniVazuti[a] = 1; } return m; });
      var ld = lunaDoc(it, y);
      ld.forEach(function (x) { (luni[x.an] = luni[x.an] || {})[x.luna] = 1; aniVazuti[x.an] = 1; });
      var an0 = /\b(20\d\d)\b/.exec(it._t); if (an0) { var a0 = +an0[1]; docAn[a0] = (docAn[a0] || 0) + 1; if (ld.length) docData[a0] = (docData[a0] || 0) + 1; }
      var u = /[?&](?:an|year|anul)=(20\d\d)\b|\/(20\d\d)\/?$/.exec(it.url); if (u) aniArhiva[+(u[1] || u[2])] = 1;
      // publicate târziu: titlul secțiunii spune luna ședinței și data publicării
      var ln = luniDin(it._c, y), dt = dateDin(it._c, y);
      if (ln.length && dt.length) {
        var sed = ln[0], pub = dt[dt.length - 1], sfarsit = new Date(sed.an, sed.luna, 0), cand = new Date(pub.an, pub.luna - 1, pub.zi);
        var zile = Math.round((cand - sfarsit) / 864e5);
        if (zile > 30) R.hcl.intarzieri.push({ sedinta: LUNI[sed.luna - 1] + " " + sed.an, publicat: ("0" + pub.zi).slice(-2) + "." + ("0" + pub.luna).slice(-2) + "." + pub.an, zile: zile });
      }
    });
    ord.forEach(function (it) { lunaDoc(it, y).forEach(function (x) { (luniOrd[x.an] = luniOrd[x.an] || {})[x.luna] = 1; }); });
    var unice = {}; R.hcl.intarzieri = R.hcl.intarzieri.filter(function (x) { var k = x.sedinta + x.publicat; if (unice[k]) return false; unice[k] = 1; return true; });
    var totalOrd = Object.keys(luniOrd).reduce(function (s, a) { return s + Object.keys(luniOrd[a]).length; }, 0);
    var totalLuni = Object.keys(luni).reduce(function (s, a) { return s + Object.keys(luni[a]).length; }, 0);
    [y, y - 1].forEach(function (an) {
      var nr = Object.keys(numere[an] || {}).map(Number), ln = Object.keys(luni[an] || {}).map(Number).sort(function (a, b) { return a - b; }), z = { numere: nr.length, luni: ln };
      if (nr.length >= 10) {
        var max = Math.max.apply(null, nr), min = Math.min.apply(null, nr), lipsa = [];
        for (var k = min <= 3 ? 1 : min; k <= max; k++) if (!numere[an][k]) lipsa.push(k);
        // un șir de 5 sau mai multe numere la rând: titluri fără număr sau o pagină necitită, nu hotărâri lipsă
        var sir = [], bune = [];
        lipsa.concat([Infinity]).forEach(function (k) { if (sir.length && k !== sir[sir.length - 1] + 1) { if (sir.length < 5) bune = bune.concat(sir); sir = []; } if (k !== Infinity) sir.push(k); });
        lipsa = bune;
        z.max = max;
        if (lipsa.length && lipsa.length <= (max - (min <= 3 ? 0 : min)) * 0.3) z.lipsa = lipsa;   // mai mult: n-am văzut noi toată lista
      }
      // doar golurile dintre prima și ultima lună găsită în acel an: ce e înainte sau după poate fi o pagină pe care n-am citit-o
      // lunile contează doar dacă majoritatea hotărârilor din acel an au o dată a lor
      if (ln.length >= 3 && (docData[an] || 0) >= 0.6 * (docAn[an] || 0)) {
        var ll = []; for (var m = ln[0] + 1; m < ln[ln.length - 1]; m++) if (!luni[an][m]) ll.push(m);
        if (ll.length) z.luni_lipsa = ll;
      }
      if (Object.keys(luniOrd[an] || {}).length >= 2) { var lo = luniOrd[an]; ln.forEach(function (m) { if (!lo[m]) R.ordine.luni_fara.push({ an: an, luna: m }); }); }
      R.hcl.ani[an] = z;
    });
    var ani = Object.keys(aniArhiva).map(Number).filter(function (a) { return a >= 2010 && a <= y; });
    if (ani.length >= 3) { var min = Math.min.apply(null, ani); for (var a = min; a <= Math.max.apply(null, ani); a++) if (!aniArhiva[a] && !aniVazuti[a]) R.hcl.ani_lipsa.push(a); }
    return R;
  }
  function aplicaCompletitudine(rez, C, azi) {
    var y = azi.getFullYear(), hcl = rez.hcl, ord = rez.ordine_zi, note = [], ce = [];
    [y, y - 1].forEach(function (an) {
      var z = C.hcl.ani[an]; if (!z) return;
      if (z.lipsa) { note.push("Din " + an + " am găsit " + z.numere + " hotărâri numerotate până la nr. " + z.max + "; lipsesc nr. " + interval(z.lipsa) + "."); ce.push("hotărârile nr. " + interval(z.lipsa) + " din " + an); }
      if (z.luni_lipsa && z.luni_lipsa.length >= 2) { note.push("Nu am găsit hotărâri din lunile " + numeLuni(z.luni_lipsa) + " " + an + ", deși consiliul se întrunește lunar."); ce.push("hotărârile adoptate în lunile " + numeLuni(z.luni_lipsa) + " " + an); }
    });
    if (C.hcl.ani_lipsa.length) { note.push("În arhivă lipsesc anii " + C.hcl.ani_lipsa.join(", ") + "."); ce.push("hotărârile din anii " + C.hcl.ani_lipsa.join(", ")); }
    if (C.hcl.intarzieri.length) {
      var pe = {}; C.hcl.intarzieri.forEach(function (x) { (pe[x.publicat] = pe[x.publicat] || []).push(x.sedinta); });
      note.push("Puse pe site târziu: " + Object.keys(pe).map(function (d) { return "hotărârile ședințelor din " + pe[d].join(", ") + " au apărut la " + d; }).join("; ") + ".");
    }
    if (hcl && note.length) {
      if (hcl.stare === "gasit" && ce.length) hcl.stare = "partial";
      hcl.nota = (hcl.nota ? hcl.nota + " " : "") + note.join(" ");
      if (ce.length) hcl.petitie = ce.join("; ") + " (art. 197 alin. (5) și Anexa nr. 1 la Codul administrativ)";
    }
    var f = C.ordine.luni_fara;
    if (ord && f.length >= 2) {
      var pa = {}; f.forEach(function (x) { (pa[x.an] = pa[x.an] || []).push(x.luna); });
      var txt = Object.keys(pa).sort().map(function (a) { return numeLuni(pa[a]) + " " + a; }).join("; ");
      if (ord.stare === "gasit") ord.stare = "partial";
      ord.nota = (ord.nota ? ord.nota + " " : "") + "Am găsit hotărâri din lunile " + txt + ", dar nu și convocarea sau ordinea de zi a acelor ședințe.";
      ord.petitie = "convocările și proiectele ordinii de zi pentru ședințele consiliului local din lunile " + txt + " (art. 135 alin. (4) din Codul administrativ)";
    }
  }

  // ---- scanarea ----
  function adresaStart(s) {
    s = String(s || "").trim();
    if (!s) throw new Error("Scrie adresa site-ului.");
    if (!/^https?:\/\//i.test(s)) s = "https://" + s.replace(/^\/+/, "");
    var u = new URL(s);
    if (!u.hostname || u.hostname.indexOf(".") < 0) throw new Error("Adresa nu pare a fi a unui site.");
    return u.origin + (u.pathname || "/");
  }
  function gazdaDe(u) { try { return new URL(u).hostname.toLowerCase().replace(/^www\./, ""); } catch (e) { return ""; } }

  // robots.txt: grupul nostru, altfel grupul „*”; câștigă regula cea mai lungă, iar la egalitate „Allow”
  function robots(txt) {
    var G = { "*": [] }, cine = [], reguli = true;
    String(/<html/i.test(String(txt || "").slice(0, 500)) ? "" : txt || "").replace(/^[\ufeff\s]+|^\u00ef\u00bb\u00bf/, "").split(/\r\n|\r|\n/).forEach(function (l) {
      var m = /^\s*(user-agent|allow|disallow)\s*:\s*([^#]*)/i.exec(l); if (!m) return;
      var k = m[1].toLowerCase(), v = m[2].trim();
      if (k === "user-agent") { if (reguli) { cine = []; reguli = false; } v = v.toLowerCase(); cine.push(v); G[v] = G[v] || []; return; }
      reguli = true; if (!v) return;
      var x = new RegExp("^" + v.replace(/[.+?^{}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\$(?!$)/g, "\\$"));
      cine.forEach(function (c) { G[c].push([k === "allow", x, v.length]); });
    });
    var al = Object.keys(G).filter(function (k) { return k !== "*" && k.length > 3 && "monitorlocal-verificator".indexOf(k) === 0; })[0], R = G[al || "*"];
    return function (u) {
      var c; try { c = new URL(u); c = c.pathname + c.search; } catch (e) { return true; }
      var b = [true, -1]; R.forEach(function (q) { if (q[1].test(c) && (q[2] > b[1] || q[2] === b[1] && q[0])) b = [q[0], q[2]]; });
      return b[0];
    };
  }

  async function scaneaza(opt) {
    var O = compileaza(JSON.parse(JSON.stringify(opt.obligatii)));
    RE_HCL = O.consiliu ? RE_HCJ : RE_HCL0;
    var aduce = opt.aduce, azi = opt.azi ? new Date(opt.azi) : new Date();
    var progres = opt.progres || function () { };
    var maxPagini = opt.maxPagini || 80, maxWp = opt.maxCautari || 30, paralel = opt.paralel || 4;
    var start = adresaStart(opt.url), cereri = 0;

    var VOIE = {};   // pe fiecare site, ce lasă robots.txt să citim
    async function voie(url) {
      var o; try { o = new URL(url).origin; } catch (e) { return true; }
      if (!VOIE[o]) { var x = { ok: false }; cereri++; try { x = await aduce(o + "/robots.txt"); } catch (e) { } VOIE[o] = robots(x.ok ? x.corp : ""); }
      return VOIE[o](url);
    }
    async function ia(url) { if (!(await voie(url))) return { ok: false, status: -1, url: url, robots: true }; return cu_pauza(url, 0); }
    // „429 - prea multe cereri”: așteptăm și mergem mai rar până la capăt, câte o cerere. Site-urile făcute de aceeași firmă stau pe același server, deci la ele
    // mergem rar de la început (2.01.2027: după câteva zeci de pagini cerute repede, serverul refuza toate primăriile de pe el).
    var incet = false, coada = Promise.resolve(), prea = 0;
    function stai(ms) { return new Promise(function (g) { setTimeout(g, ms); }); }
    async function cu_pauza(url, a_cata) {
      if (incet) { var rand = coada; coada = rand.then(function () { return stai(opt.pauzaIncet == null ? 900 : opt.pauzaIncet); }); await rand; }
      var x; cereri++;
      try { x = await aduce(url); } catch (e) { x = { ok: false, status: 0, url: url, eroare: String(e && e.message || e) }; }
      if (x.status === 429) { incet = true; if (!a_cata && ++prea <= 6) { await stai(opt.pauza429 == null ? 25000 : opt.pauza429); return cu_pauza(url, 1); } }
      return x;
    }

    progres({ pas: "start", text: "Deschid " + start });
    var r0 = await ia(start);
    if ((!r0.ok || !r0.corp) && /^https:/.test(start)) { var r1 = await ia(start.replace(/^https:/, "http:")); if (r1.ok && r1.corp) r0 = r1; }
    if (r0.robots) throw new Error("Site-ul nu permite citirea automată (robots.txt).");
    if (!r0.ok || !r0.corp) throw new Error("Nu am putut deschide site-ul" + (r0.status ? " (răspuns " + r0.status + ")" : "") + ".");
    if (String(r0.corp).length < 40000 && !/<a\s[^>]*href/i.test(r0.corp) && /one moment, please|just a moment|checking your browser|este verificat|imunify360|cf-chl|captcha|verify you are human/i.test(r0.corp)) throw new Error("Site-ul cere o verificare anti-robot, pe care nu o ocolim.");
    var finala = r0.url || start, origine = new URL(finala).origin, gazda = gazdaDe(finala);
    function intern(u) { var h = gazdaDe(u); return h === gazda || h.slice(-gazda.length - 1) === "." + gazda; }

    var items = [], vazute = {}, aduse = {}, emailuri = {}, pagini = 0, wp = false, externe = 0;
    function cheie(u) { return u.replace(/\/+$/, "").replace(/^https?:\/\/(www\.)?/i, ""); }
    function adaugaPagina(r, adresa) {
      var p = parseaza(r.corp, r.url || adresa);
      pagini++;
      items.push({ url: r.url || adresa, text: p.titlu, ctx: "", tip: "pagina" });
      if (p.text) items.push({ url: r.url || adresa, text: p.text.slice(0, 6000), ctx: "", tip: "text" });   // doar pentru regulile cu „in_text”
      p.linkuri.forEach(function (l) {
        var k = cheie(l.url) + "|" + norm(l.text);
        if (vazute[k]) return; vazute[k] = 1;
        l.tip = DOC.test(l.url) ? "document" : "link"; l.pe = r.url || adresa;
        items.push(l);
      });
      p.emailuri.forEach(function (e) { emailuri[e.toLowerCase()] = 1; });
      return p;
    }
    aduse[cheie(start)] = aduse[cheie(finala)] = 1;
    if (/id="__NUXT_DATA__"/.test(r0.corp)) incet = true;
    adaugaPagina(r0, finala);
    progres({ pas: "pagina", text: "Pagina de start: " + items.length + " linkuri" });

    if (/"api\/articles\/show"/.test(String(r0.corp).replace(/\\\//g, "/"))) await listaPublica();

    // Site-uri care vin goale și își cer conținutul, ca JSON, de la ele însele (monitor_colector/forme.py, „lista publică”): categoriile, articolele, apoi
    // fișierele articolelor care par să ducă la o obligație. Aceleași cereri ca în browserul unui vizitator, cu robots.txt respectat.
    async function listaPublica() {
      async function json(cale) { var x = await ia(origine + cale); try { return x.ok ? JSON.parse(x.corp) : null; } catch (e) { return null; } }
      function ro(x) { return x && typeof x === "object" ? String(x.ro || x[Object.keys(x)[0]] || "") : String(x || ""); }
      function pune(adresa, text, ctx, tip) { aduse[cheie(adresa)] = 1; items.push({ url: adresa, text: curat(text).slice(0, 300), ctx: ctx, tip: tip || "link", pe: finala }); }   // pagina lor vine goală: nu o mai cerem
      var A = [], K = await json("/api/categories?float=left"), N = await json("/api/navigator-links");
      (function umbla(L, parinte) {
        (Array.isArray(L) ? L : []).forEach(function (c) {
          var n = ro(c && c.name), ctx = (parinte ? parinte + " › " : "") + n;
          if (c && c.slug) pune(origine + "/ro/category?slug=" + encodeURIComponent(c.slug), n || c.slug, parinte);
          ((c && c.articles) || []).forEach(function (a) { if (a && a.slug) { pune(origine + "/ro/articol?slug=" + encodeURIComponent(a.slug), ro(a.title) || a.slug, ctx); A.push(items[items.length - 1]); } });
          if (c) umbla(c.children, ctx);
        });
      })(K && K.categories, "");
      ((N && N.navLinks) || []).forEach(function (x) { var t = x && ro(x.name || x.title); if (x && x.url && t) { try { items.push({ url: new URL(x.url, origine).href, text: curat(t), ctx: "", tip: "link", pe: finala }); } catch (e) { } } });
      var MOL = ["statutul-unitatii-administrativ-teritoriale", "regulamentele-privind-procedurile-administrative", "hotararile-autoritatii-deliberative", "dispozitiile-autoritatii-executive", "documente-si-informatii-financiare", "alte-documente"];
      for (var i = 0; i < MOL.length; i++) {
        var M = await json("/api/client/mol?slug=" + MOL[i]), c = M && M.category;
        if (c && (c.articles || []).length) { pune(origine + "/ro/mol?slug=" + MOL[i], ro(c.name) || MOL[i].replace(/-/g, " "), "Monitorul Oficial Local"); c.articles.forEach(function (a) { var t = a && ro(a.title); if (t) pune(origine + "/ro/mol?slug=" + MOL[i] + "#" + (a.slug || ""), t, ro(c.name)); }); }
        else if (!i && !M) break;   // site fără monitor în lista publică
      }
      function an(x) { return Math.max.apply(null, [0].concat((x.text.match(/20[0-3]\d/g) || []).map(Number))); }
      var D = A.filter(function (x) { return O.indicatori.some(function (ind) { return ind._re.length && potriveste(ind, x); }); }).sort(function (a, b) { return an(b) - an(a); }).slice(0, 60);
      progres({ pas: "pagini", text: "Site care își cere singur conținutul: " + A.length + " articole" });
      for (var q = 0; q < D.length; q += paralel) {
        var grup = D.slice(q, q + paralel), R = await Promise.all(grup.map(function (x) { return json("/api/articles/show?slug=" + x.url.split("slug=")[1]); }));
        R.forEach(function (x, k) { if (!x) return; pagini++; (function fis(y) { if (!y || typeof y !== "object") return; if (!Array.isArray(y) && y.file_name && y.id) { var cp = y.custom_properties; pune(origine + "/storage/" + ((cp && cp.original_id) || y.id) + "/" + encodeURIComponent(y.file_name), String(y.name || y.file_name), grup[k].text, "document"); return; } Object.keys(y).forEach(function (z) { fis(y[z]); }); })(x); });
      }
    }

    // lista paginilor WordPress și harta site-ului: titluri și adrese, fără să deschidem fiecare pagină
    var wpPagini = await ia(origine + "/wp-json/wp/v2/pages?per_page=100&_fields=link,title");
    if (wpPagini.ok && /^\s*\[/.test(wpPagini.corp || "")) {
      wp = true;
      try { JSON.parse(wpPagini.corp).forEach(function (p) { if (p && p.link) items.push({ url: p.link, text: curat(String((p.title && p.title.rendered) || "").replace(/<[^>]+>/g, " ")), ctx: "", tip: "wp" }); }); } catch (e) { }
      progres({ pas: "wp", text: "Site WordPress: am citit lista paginilor" });
    }
    var harta = await ia(origine + "/sitemap.xml");
    if (!(harta.ok && /<(urlset|sitemapindex)/i.test(harta.corp || ""))) harta = await ia(origine + "/wp-sitemap.xml");
    if (harta.ok && /<(urlset|sitemapindex)/i.test(harta.corp || "")) {
      var locuri = function (x) { return (x.match(/<loc>\s*([^<\s]+)\s*<\/loc>/gi) || []).map(function (l) { return entitati(l.replace(/<\/?loc>/gi, "").trim()); }); };
      var lista = /<sitemapindex/i.test(harta.corp) ? [] : locuri(harta.corp);
      if (/<sitemapindex/i.test(harta.corp)) {
        var copii = locuri(harta.corp).filter(function (u) { return /page|pagin|post|categ/i.test(u); }).slice(0, 3);
        for (var c = 0; c < copii.length; c++) { var h2 = await ia(copii[c]); if (h2.ok && h2.corp) lista = lista.concat(locuri(h2.corp)); }
      }
      lista.slice(0, 1500).forEach(function (u) { if (intern(u)) items.push({ url: u, text: "", ctx: "", tip: "harta" }); });
      progres({ pas: "harta", text: "Harta site-ului: " + lista.length + " adrese" });
    }

    // paginile cele mai promițătoare, în valuri, până la limită
    function negasite() { return O.indicatori.filter(function (ind) { return ind._re.length && !items.some(function (it) { return potriveste(ind, it); }); }); }
    function candidati() {
      var lipsa = negasite(), scor = {};
      items.forEach(function (it) {
        if (it.tip === "document" || it.tip === "text" || DOC.test(it.url) || INUTIL.test(it.url)) return;
        var k = cheie(it.url); if (aduse[k]) return;
        var ext = !intern(it.url), s = 0;
        O.indicatori.forEach(function (ind) {
          if (!potriveste(ind, it)) return;
          var lipseste = lipsa.indexOf(ind) >= 0;
          s += lipseste ? 2 + ind.pondere : 0.3;   // o pagină care adună mai multe obligații merită deschisă chiar dacă le-am găsit
        });
        if (/informati\w* de interes public|monitor\w* oficial|transparent\w* decizional|primari|consiliul (?:local|judetean|general)|buget|achizit/.test(textItem(it)._tc)) s += 0.5;
        if (it.ctx && it.ctx.indexOf("›") >= 0) s += 1;          // element de meniu
        if ((it.text || "").length > 90) s *= 0.3;                // titluri lungi: știri și anunțuri, nu secțiuni
        if (ext) { if (!O.indicatori.some(function (ind) { return ind.id === "mol" && potriveste(ind, it); }) || externe >= 2) return; s += 3; }
        if (s > 0 && (!scor[k] || scor[k].s < s)) scor[k] = { s: s, url: it.url, ext: ext };
      });
      return Object.keys(scor).map(function (k) { return scor[k]; }).sort(function (a, b) { return b.s - a.s; });
    }
    while (pagini < maxPagini) {
      var val = candidati().slice(0, Math.min(paralel, maxPagini - pagini));
      if (!val.length) break;
      val.forEach(function (c) { aduse[cheie(c.url)] = 1; if (c.ext) externe++; });
      progres({ pas: "pagini", text: "Citesc " + val.length + " pagini (" + pagini + " citite)" });
      var rez = await Promise.all(val.map(function (c) { return ia(c.url); }));
      rez.forEach(function (r, i) {
        if (r.ok && r.corp && /html|xml/i.test(r.tip || "text/html")) { aduse[cheie(r.url || val[i].url)] = 1; adaugaPagina(r, val[i].url); }
      });
    }

    // listele de hotărâri și de ședințe, pe ani (pentru completitudine): paginile lor și filele „2026”, „2025”
    var titluri = {}; items.forEach(function (it) { if (it.tip === "pagina") titluri[cheie(it.url)] = norm(it.text); });
    var ind = {}; O.indicatori.forEach(function (i) { ind[i.id] = i; });
    var anC = azi.getFullYear(), extra = 0, maxListe = opt.maxListe || 24;
    for (var tura = 0; tura < 3 && extra < maxListe; tura++) {
      var liste = {};
      items.forEach(function (it) {
        if (it.tip !== "link" || DOC.test(it.url) || INUTIL.test(it.url) || !intern(it.url) || aduse[cheie(it.url)]) return;
        var lista = ["hcl", "ordine_zi", "pv"].some(function (k) { return potriveste(ind[k], it) === 2; });
        var pePagina = it.pe && /hotar|hcl|sedint|ordin\w* de zi|convoc|monitor\w* oficial/.test(titluri[cheie(it.pe)] || "");
        var fila = new RegExp("^\\s*(anul\\s+)?(" + anC + "|" + (anC - 1) + ")\\s*$").test(it.text || "") || new RegExp("[?&](an|year|anul)=(" + anC + "|" + (anC - 1) + ")\\b").test(it.url);
        if (lista || (fila && (pePagina || /hotar|hcl|sedint|ordin/.test(textItem(it)._c)))) liste[cheie(it.url)] = it.url;
      });
      var deAdus = Object.keys(liste).slice(0, Math.min(8, maxListe - extra));
      if (!deAdus.length) break;
      progres({ pas: "liste", text: "Citesc listele de hotărâri și de ședințe (" + deAdus.length + " pagini)" });
      for (var q = 0; q < deAdus.length; q += paralel) {
        var grupL = deAdus.slice(q, q + paralel);
        grupL.forEach(function (k) { aduse[k] = 1; });
        var rl = await Promise.all(grupL.map(function (k) { return ia(liste[k]); }));
        rl.forEach(function (r, i) { if (r.ok && r.corp && /html/i.test(r.tip || "text/html")) adaugaPagina(r, liste[grupL[i]]); });
      }
      extra += deAdus.length;
    }

    // căutarea WordPress, pentru ce n-am găsit încă
    if (wp) {
      var deCautat = negasite().filter(function (ind) { return ind.wp; }).slice(0, maxWp);
      for (var w = 0; w < deCautat.length; w += paralel) {
        var grup = deCautat.slice(w, w + paralel);
        progres({ pas: "cautare", text: "Caut pe site: " + grup.map(function (g) { return g.wp; }).join(", ") });
        var rr = await Promise.all(grup.map(function (g) { return ia(origine + "/wp-json/wp/v2/search?per_page=10&_fields=title,url&search=" + encodeURIComponent(g.wp)); }));
        rr.forEach(function (r) {
          if (!(r.ok && /^\s*\[/.test(r.corp || ""))) return;
          try { JSON.parse(r.corp).forEach(function (x) { if (x && x.url) items.push({ url: x.url, text: curat(String(x.title || "").replace(/<[^>]+>/g, " ")), ctx: "căutare pe site", tip: "wp" }); }); } catch (e) { }
        });
      }
    }

    // a doua treaptă, mai adâncă, doar pentru ce tot n-am găsit (29.12.2026: cam un sfert din „nu am găsit” erau, de fapt, pe site):
    // la WordPress toate fișierele și articolele, apoi paginile pe care prima treaptă le-a lăsat deoparte
    var laFund = negasite().filter(function (i) { return i.pondere > 0 && !i.informativ; }), strict = {}, adanc = null;
    function lipsesc() { return laFund.filter(function (i) { return !items.some(function (it) { return potrivesteStrict(i, it); }); }); }
    if (opt.adanc && lipsesc().length) {
      var inainte = lipsesc().map(function (i) { return i.id; }), pana = Date.now() + (opt.secundeAdanc || 180) * 1000, maxAdanc = opt.maxAdanc || 250;
      var IMPORTANT = /interes public|transparen|monitor\w* oficial|hotar|\bhcl\b|sedint|consiliul? (local|judetean)|dispozit|buget|financ|bilant|executie|salari|raport|buletin|\b544\b|\b52\b|achizit|organiz|primari|document|anunt|registr|formular|regulament|strateg|legislat|informati|audient|petiti|contact|accesibil|date (cu caracter )?personal/;
      for (var fel of wp ? ["media", "posts"] : []) {
        for (var nr = 1; nr <= 30 && Date.now() < pana; nr++) {
          var rf = await ia(origine + "/wp-json/wp/v2/" + fel + "?per_page=100&page=" + nr + "&_fields=" + (fel === "media" ? "source_url,title" : "link,title")), L = null;
          try { L = rf.ok ? JSON.parse(rf.corp) : null; } catch (e) { }
          if (!Array.isArray(L)) break;
          L.forEach(function (x) { var u = x.source_url || x.link; if (u) items.push({ url: u, text: curat(String((x.title && x.title.rendered) || "").replace(/<[^>]+>/g, " ")), ctx: "", tip: fel === "media" && DOC.test(u) ? "document" : "wp" }); });
          if (L.length < 100) break;
        }
      }
      var refuzuri = 0;
      while (pagini < maxAdanc && lipsesc().length && Date.now() < pana && refuzuri < 8) {
        var urmeaza = {};
        items.forEach(function (it) {
          if (it.tip === "document" || it.tip === "text" || !intern(it.url) || DOC.test(it.url) || INUTIL.test(it.url)) return;
          var k = cheie(it.url); if (aduse[k]) return;
          textItem(it);
          var s = (IMPORTANT.test(it._t + " " + it._u) ? 2 : IMPORTANT.test(it._c) ? 1 : 0) + (it.ctx && it.ctx.indexOf("›") >= 0 ? 1 : 0) - ((it.text || "").length > 90 ? 1 : 0) - it.url.split("/").length * 0.1;
          if (!urmeaza[k] || urmeaza[k].s < s) urmeaza[k] = { s: s, url: it.url };
        });
        var V2 = candidati().filter(function (c) { return !c.ext; }).slice(0, paralel);
        if (V2.length < paralel) V2 = V2.concat(Object.keys(urmeaza).map(function (k) { return urmeaza[k]; }).filter(function (c) { return !V2.some(function (v) { return cheie(v.url) === cheie(c.url); }); }).sort(function (a, b) { return b.s - a.s; }).slice(0, paralel - V2.length));
        if (!V2.length) break;
        V2.forEach(function (c) { aduse[cheie(c.url)] = 1; });
        await new Promise(function (gata) { setTimeout(gata, opt.pauzaAdanc == null ? 400 : opt.pauzaAdanc); });
        progres({ pas: "adanc", text: "A doua citire: " + V2.length + " pagini (" + pagini + " citite)" });
        var r2 = await Promise.all(V2.map(function (c) { return ia(c.url); }));
        r2.forEach(function (x, i) {
          if (x.status === 403 || x.status === 429 || !x.status) { refuzuri++; return; }
          refuzuri = 0;
          if (x.ok && x.corp && /html|xml/i.test(x.tip || "text/html")) { aduse[cheie(x.url || V2[i].url)] = 1; adaugaPagina(x, V2[i].url); }
        });
      }
      var raman = lipsesc().map(function (i) { return i.id; });
      laFund.forEach(function (i) { strict[i.id] = 1; });
      adanc = { gasite: inainte.filter(function (i) { return raman.indexOf(i) < 0; }), raman: raman.length, oprita: refuzuri >= 8 };
    }

    progres({ pas: "evaluare", text: "Calculez scorul" });
    var raport = evalueaza(O, items, { azi: azi, url: finala, emailuri: Object.keys(emailuri), pagini: pagini, wp: wp, strict: strict });
    raport.cereri = cereri;
    if (adanc) raport.adanc = adanc;
    if (opt.cuItemi) raport.itemi = items.map(function (it) { return { url: it.url, text: it.text, ctx: it.ctx, tip: it.tip, pe: it.pe }; });
    raport.cerut = opt.url;
    return raport;
  }

  // ---- evaluarea ----
  function evalueaza(O, items, info) {
    var azi = info.azi, rezultate = [];
    O.indicatori.forEach(function (ind) {
      if (!ind._re) compileaza({ indicatori: [ind] });
      var str = !!(info.strict && info.strict[ind.id]), toate = items.filter(function (it) { return str ? potrivesteStrict(ind, it) : potriveste(ind, it); });
      var directe = toate.filter(function (it) { return potriveste(ind, it) === 2; });
      var dovezi = directe.length ? directe : toate;   // anul se citește doar din linkurile care se potrivesc ele însele
      var as = asteptat(ind.actualitate, azi), r = {
        id: ind.id, zona: ind.zona, titlu: ind.titlu, explicatie: ind.explicatie, temei: ind.temei, pondere: ind.pondere,
        informativ: !!ind.informativ, temei_de_verificat: !!ind.temei_de_verificat, an: as && as.an, termen: as && as.termen,
        stare: "negasit", nota: "", dovezi: []
      };
      // dovezile: întâi documentele și linkurile cu anul cel mai recent
      dovezi.forEach(function (it) { var a = ani(it, azi); it._an = a.length ? Math.max.apply(null, a) : 0; });
      dovezi.sort(function (a, b) { return (b._an - a._an) || ((a.tip === "document") ? -1 : 0) - ((b.tip === "document") ? -1 : 0); });
      var unice = {}, lista = [];
      dovezi.forEach(function (it) { var k = it.url; if (it.tip !== "text" && !unice[k] && lista.length < 5) { unice[k] = 1; lista.push({ url: it.url, text: it.text || it.url, an: it._an || null, tip: it.tip, pe: it.pe || null }); } });
      r.dovezi = lista;
      if (dovezi.length) {
        r.stare = "gasit";
        if (as) {
          var maxAn = dovezi.reduce(function (m, it) { return Math.max(m, it._an || 0); }, 0);
          // o pagină fără an (de obicei cea curentă, lângă arhivele pe ani) nu se judecă după arhive
          if (!str && (!directe.length || directe.some(function (it) { return !it._an && it.tip !== "document" && it.tip !== "text"; }))) { maxAn = 0; }
          if (!maxAn) r.nota = "Am găsit secțiunea, dar nu am putut citi anul documentelor. Verifică dacă e la zi (" + (as.termen || as.an) + ").";
          else if (maxAn < as.an) { r.stare = "vechi"; r.nota = "Cel mai recent document găsit e din " + maxAn + "; ne așteptam la " + (as.termen || as.an) + "."; }
        }
      }
      rezultate.push(r);
    });
    var dupa = {}; rezultate.forEach(function (r) { dupa[r.id] = r; });
    var C = completitudine(O, items, azi);
    aplicaCompletitudine(dupa, C, azi);
    // monitorul oficial local ținut pe un site care nu se lasă citit: „nu am găsit” înseamnă aici că nu am putut căuta
    var altundeva = null;
    items.forEach(function (it) { var g = it.tip !== "text" && /(?:^|\.)(emol\.ro|citymanager\.online|edigitalizare\.ro|softpublic\.ro)$/.exec(gazdaDe(it.url)); if (g && !altundeva) altundeva = g[1]; });
    if (altundeva) ["mol_statut", "mol_regulamente", "mol_financiare", "hcl", "registru_hcl", "dispozitii", "registru_dispozitii", "proiecte_hcl", "ordine_zi", "pv"].forEach(function (id) {
      if (dupa[id] && dupa[id].stare === "negasit") dupa[id].nota = "Poate fi pe " + altundeva + ", unde primăria trimite din site-ul ei și pe care nu îl putem citi automat. Uită-te acolo înainte să spui că lipsește.";
    });
    // verificările speciale
    O.indicatori.forEach(function (ind) {
      var r = dupa[ind.id];
      if (ind.special === "https") {
        r.stare = /^https:/.test(info.url) ? "gasit" : "negasit";
        r.dovezi = [{ url: info.url, text: info.url }];
      } else if (ind.special === "contact") {
        var em = (info.emailuri || []).filter(function (e) { return !/(example|domain|sentry|wixpress|\.png|\.jpg)/i.test(e); });
        if (r.stare === "gasit" && em.length) r.nota = "E-mail găsit: " + em.slice(0, 2).join(", ");
        else if (r.stare === "gasit") { r.stare = "partial"; r.nota = "Am găsit pagina de contact, dar nu și o adresă de e-mail."; }
        else if (em.length) { r.stare = "partial"; r.nota = "Am găsit o adresă de e-mail (" + em[0] + "), dar nu o pagină de contact."; }
        r.emailuri = em.slice(0, 5);
      } else if (ind.special === "date_deschise") {
        var surse = ["buget", "executie", "salarii", "achizitii_program", "achizitii_contracte"];
        var editabile = [];
        items.forEach(function (it) {
          if (!EDITABIL.test(it.url)) return;
          if (surse.some(function (s) { var i2 = O.indicatori.filter(function (x) { return x.id === s; })[0]; return i2 && potriveste(i2, it); })) editabile.push({ url: it.url, text: it.text || it.url });
        });
        r.dovezi = editabile.slice(0, 5);
        r.stare = editabile.length ? "gasit" : "negasit";
        if (!editabile.length) r.nota = "Documentele financiare găsite sunt doar PDF sau pagini web.";
      }
    });
    var raport = {
      versiune: O.versiune, url: info.url, data: azi.toISOString().slice(0, 10), pagini: info.pagini, wp: !!info.wp,
      incredere: info.wp || info.pagini >= 20 ? "mare" : info.pagini >= 8 ? "medie" : "mică",
      zone: O.zone, note: O.note, indicatori: rezultate, completitudine: C
    };
    return calculeaza(raport, {});
  }

  // ---- scorul (și după corecțiile cetățeanului: {id: "gasit" | "negasit" | "nu_se_aplica"}) ----
  function calculeaza(raport, corectii) {
    corectii = corectii || {};
    var posibil = 0, obtinut = 0, numar = { gasit: 0, vechi: 0, partial: 0, negasit: 0, nu_se_aplica: 0 };
    raport.indicatori.forEach(function (r) {
      var st = corectii[r.id] || r.stare;
      r.stare_finala = st; r.corectat = !!corectii[r.id];
      if (r.informativ || !r.pondere) return;
      numar[st] = (numar[st] || 0) + 1;
      if (st === "nu_se_aplica") return;
      posibil += r.pondere; obtinut += r.pondere * (VALOARE[st] || 0);
    });
    var scor = posibil ? Math.round(100 * obtinut / posibil) : 0, N = raport.note || { A: 85, B: 70, C: 50, D: 30 };
    raport.scor = scor;
    raport.nota = scor >= N.A ? "A" : scor >= N.B ? "B" : scor >= N.C ? "C" : scor >= N.D ? "D" : "E";
    raport.numar = numar;
    raport.puncte = { obtinute: obtinut, posibile: posibil };
    return raport;
  }

  // ---- petiția: punctele lipsă, grupate pe zone, cu temeiul fiecăruia ----
  function lipsuri(raport, obligatii) {
    var dupa = {}; (obligatii.indicatori || []).forEach(function (i) { dupa[i.id] = i; });
    return raport.indicatori.filter(function (r) {
      var st = r.stare_finala || r.stare;
      return !r.informativ && r.pondere > 0 && (st === "negasit" || st === "vechi" || st === "partial") && dupa[r.id] && dupa[r.id].petitie;
    }).map(function (r) {
      var t = (r.petitie || dupa[r.id].petitie).replace(/\{an\}/g, r.an || "").replace(/\{termen\}/g, r.termen || "");
      return { id: r.id, zona: r.zona, titlu: r.titlu, pondere: r.pondere, stare: r.stare_finala || r.stare, text: t };
    });
  }
  function petitie(raport, obligatii, alese, date) {
    date = date || {};
    var toate = lipsuri(raport, obligatii).filter(function (l) { return !alese || alese.indexOf(l.id) >= 0; });
    var zone = {}, ordine = [];
    toate.forEach(function (l) { if (!zone[l.zona]) { zone[l.zona] = []; ordine.push(l.zona); } zone[l.zona].push(l.text); });
    var titluZona = {}; (obligatii.zone || []).forEach(function (z) { titluZona[z.id] = z.titlu; });
    var site = raport.url.replace(/^https?:\/\//, "").replace(/\/$/, "");
    var zi = date.data || new Date().toLocaleDateString("ro-RO");
    var cine = [date.nume || "[numele și prenumele]", date.adresa ? "cu adresa de corespondență " + date.adresa : "", date.email ? "e-mail " + date.email : ""].filter(Boolean).join(", ");
    return {
      catre: "Către: " + (date.autoritate || "Primăria [denumirea unității administrativ-teritoriale]"),
      titlu: "Petiție și cerere de informații de interes public",
      introducere: "Subsemnatul/Subsemnata " + cine + ", în temeiul art. 51 din Constituție, al Ordonanței Guvernului nr. 27/2002 și al art. 6 din Legea nr. 544/2001 privind liberul acces la informațiile de interes public, vă rog:",
      cerere1: "1. Să publicați pe pagina de internet a instituției (" + site + ") următoarele informații, pe care nu le-am găsit pe site la data de " + zi + ":",
      puncte: ordine.map(function (z) { return { zona: titluZona[z] || z, elemente: zone[z] }; }),
      cerere2: "2. Până la publicare, să-mi comunicați aceste informații în format electronic, la adresa de e-mail de mai sus, în termenul prevăzut de art. 7 din Legea nr. 544/2001.",
      cerere3: "Dacă unele dintre aceste informații sunt deja publicate, vă rog să-mi indicați adresa exactă a paginii. În cazul în care refuzați comunicarea unora dintre ele, vă rog să motivați refuzul, potrivit art. 7 alin. (2) din Legea nr. 544/2001.",
      final: [zi, date.nume || "[numele]", "Semnătura"],
      numar: toate.length
    };
  }

  // ---- după petiție: termenele și documentele pentru reclamație (art. 21) și plângere (art. 22) ----
  // Calculul urmează textul Legii nr. 544/2001; dacă ultima zi e nelucrătoare, termenul se prelungește până la
  // sfârșitul primei zile lucrătoare (art. 181 alin. (2) din Codul de procedură civilă). Modele orientative.
  function zi(d) { return ("0" + d.getDate()).slice(-2) + "." + ("0" + (d.getMonth() + 1)).slice(-2) + "." + d.getFullYear(); }
  function plus(d, n) { var x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate() + n); return x; }
  function dataRo(s) {
    if (!s) return null;
    if (s instanceof Date) return s;
    var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(s) || null;
    if (m) return new Date(+m[1], +m[2] - 1, +m[3]);
    m = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(s);
    return m ? new Date(+m[3], +m[2] - 1, +m[1]) : null;
  }
  function termene(o) {
    var inreg = dataRo(o.inregistrare); if (!inreg) return null;
    var t7 = plus(inreg, o.prelungit ? 30 : 10), rasp = dataRo(o.raspuns);
    return {
      raspuns: t7,                                            // art. 7 alin. (1)
      reclamatie: plus(rasp && o.situatie !== "tacit" ? rasp : t7, 30),   // art. 21 alin. (2): de la luarea la cunoștință
      plangere: plus(t7, 30)                                  // art. 22 alin. (1): de la expirarea termenului de la art. 7
    };
  }
  function listaCeruta(raport, obligatii, alese) {
    var L = lipsuri(raport, obligatii).filter(function (l) { return !alese || alese.indexOf(l.id) >= 0; });
    return L.map(function (l, i) { return { t: String.fromCharCode(97 + Math.min(i, 25)) + ") " + l.text + ";", jc: "both", stanga: 567, agatat: 283, dupa: 60 }; });
  }
  function cine(d) {
    return [d.nume || "[numele și prenumele]", d.adresa ? "cu domiciliul în " + d.adresa : "cu domiciliul în [adresa]", d.email ? "e-mail " + d.email : ""].filter(Boolean).join(", ");
  }
  function cerereaMea(d) {
    return "cererea înregistrată " + (d.nrInreg ? "cu nr. " + d.nrInreg + " " : "") + "din data de " + (dataRo(d.inregistrare) ? zi(dataRo(d.inregistrare)) : "[data]");
  }
  function reclamatie(raport, obligatii, alese, d) {
    d = d || {};
    var t = termene(d) || {}, rasp = d.nrRaspuns || d.raspuns ? "prin adresa " + (d.nrRaspuns ? "nr. " + d.nrRaspuns + " " : "") + (dataRo(d.raspuns) ? "din " + zi(dataRo(d.raspuns)) : "") : "prin răspunsul primit";
    var obiect = d.situatie === "refuz" ? "refuzului de a-mi comunica informațiile de interes public solicitate, comunicat " + rasp.trim()
      : d.situatie === "partial" ? "comunicării incomplete a informațiilor de interes public solicitate, " + rasp.trim()
      : "refuzului tacit de a-mi comunica informațiile de interes public solicitate";
    var B = [
      { t: "Către: " + (d.conducator || "Primarul [denumirea unității administrativ-teritoriale]"), b: true, dupa: 360 },
      { t: "RECLAMAȚIE ADMINISTRATIVĂ", b: true, jc: "center", dupa: 360 },
      { t: "Subsemnatul/Subsemnata " + cine(d) + ", formulez, în temeiul art. 21 alin. (2) din Legea nr. 544/2001 privind liberul acces la informațiile de interes public, reclamație administrativă împotriva " + obiect + ", în legătură cu " + cerereaMea(d) + ".", jc: "both" },
      { t: "Prin această cerere am solicitat publicarea pe pagina de internet a instituției și comunicarea în format electronic a următoarelor informații de interes public:", jc: "both" }
    ].concat(listaCeruta(raport, obligatii, alese));
    if (d.situatie === "refuz" || d.situatie === "partial")
      B.push({ t: "Informațiile solicitate sunt informații de interes public, iar o parte dintre ele trebuie comunicate din oficiu, potrivit art. 5 din Legea nr. 544/2001. " + (d.situatie === "refuz" ? "Refuzul nu se încadrează în excepțiile prevăzute de art. 12 din lege." : "Răspunsul primit nu cuprinde toate informațiile solicitate."), jc: "both" });
    else
      B.push({ t: "Termenul de răspuns prevăzut de art. 7 alin. (1) din Legea nr. 544/2001 a expirat la data de " + (t.raspuns ? zi(t.raspuns) : "[data]") + " fără să primesc vreun răspuns, ceea ce constituie un refuz tacit în sensul art. 21 alin. (1) din lege.", jc: "both" });
    B.push({ t: "Vă rog să dispuneți cercetarea administrativă și să-mi comunicați, în termenul de 15 zile prevăzut de art. 21 alin. (3) din Legea nr. 544/2001, informațiile solicitate inițial, precum și măsurile luate.", jc: "both", dupa: 240 },
      { t: "Anexez copia cererii" + (d.situatie !== "tacit" && d.situatie ? " și a răspunsului primit" : "") + ".", jc: "both", dupa: 360 },
      { t: "Data: " + (d.data || zi(new Date())), dupa: 240 }, { t: d.nume || "[numele]", jc: "right", dupa: 0 }, { t: "Semnătura", jc: "right" });
    return B;
  }
  function plangere(raport, obligatii, alese, d) {
    d = d || {};
    var t = termene(d) || {};
    var fapt = d.situatie === "refuz" ? "Prin adresa " + (d.nrRaspuns ? "nr. " + d.nrRaspuns + " " : "") + (dataRo(d.raspuns) ? "din " + zi(dataRo(d.raspuns)) + " " : "") + "pârâtul a refuzat comunicarea informațiilor."
      : d.situatie === "partial" ? "Prin adresa " + (d.nrRaspuns ? "nr. " + d.nrRaspuns + " " : "") + (dataRo(d.raspuns) ? "din " + zi(dataRo(d.raspuns)) + " " : "") + "pârâtul a comunicat doar o parte dintre informații."
      : "Termenul de răspuns prevăzut de art. 7 alin. (1) din Legea nr. 544/2001 a expirat la data de " + (t.raspuns ? zi(t.raspuns) : "[data]") + ", fără ca pârâtul să-mi răspundă.";
    var B = [
      { t: "Către: " + (d.tribunal || "Tribunalul [județul]") + " - Secția de contencios administrativ și fiscal", b: true, dupa: 360 },
      { t: "Domnule Președinte,", dupa: 240 },
      { t: "Subsemnatul/Subsemnata " + cine(d) + ", în calitate de reclamant, formulez, în temeiul art. 22 din Legea nr. 544/2001 privind liberul acces la informațiile de interes public,", jc: "both" },
      { t: "PLÂNGERE", b: true, jc: "center" },
      { t: "împotriva pârâtului " + (d.parat || "[autoritatea pârâtă, cu sediul]") + ", prin care vă rog să obligați pârâtul să-mi comunice informațiile de interes public solicitate prin " + cerereaMea(d) + ".", jc: "both", dupa: 240 },
      { t: "Motive", b: true },
      { t: "În fapt, prin " + cerereaMea(d) + " am solicitat pârâtului publicarea pe pagina de internet a instituției și comunicarea în format electronic a următoarelor informații de interes public:", jc: "both" }
    ].concat(listaCeruta(raport, obligatii, alese));
    B.push({ t: fapt + (d.nrReclamatie || d.dataReclamatie ? " Am formulat și reclamație administrativă, înregistrată " + (d.nrReclamatie ? "cu nr. " + d.nrReclamatie + " " : "") + (dataRo(d.dataReclamatie) ? "din " + zi(dataRo(d.dataReclamatie)) : "") + "." : ""), jc: "both" },
      { t: "Informațiile solicitate sunt informații de interes public în sensul art. 2 lit. b) din Legea nr. 544/2001, iar o parte dintre ele trebuie comunicate din oficiu, potrivit art. 5 din aceeași lege.", jc: "both" },
      { t: "În drept, îmi întemeiez plângerea pe art. 1, art. 6, art. 7 și art. 22 din Legea nr. 544/2001.", jc: "both" },
      { t: "Plângerea este scutită de taxa judiciară de timbru, potrivit art. 22 alin. (5) din Legea nr. 544/2001.", jc: "both" },
      { t: "În dovedire, solicit proba cu înscrisuri: cererea și dovada înregistrării ei, răspunsul primit (dacă există), reclamația administrativă (dacă a fost formulată).", jc: "both" },
      { t: "Solicit judecarea cauzei și în lipsă, potrivit art. 411 alin. (1) pct. 2 din Codul de procedură civilă.", jc: "both" },
      { t: "Depun plângerea în două exemplare, unul pentru instanță și unul pentru pârât.", jc: "both", dupa: 360 },
      { t: "Data: " + (d.data || zi(new Date())), dupa: 240 }, { t: d.nume || "[numele]", jc: "right", dupa: 0 }, { t: "Semnătura", jc: "right", dupa: 360 },
      { t: "Domnului Președinte al " + (d.tribunal || "Tribunalului [județul]").replace(/^Tribunalul\b/, "Tribunalului"), b: true, jc: "center" });
    return B;
  }
  function textDin(B) { return B.map(function (b) { return (b.stanga ? "   " : "") + b.t; }).join("\n\n").replace(/;\n\n(?=\s{3}[a-z]\))/g, ";\n"); }

  return { termene: termene, reclamatie: reclamatie, plangere: plangere, textDin: textDin, zi: zi,
    norm: norm, robots: robots, parseaza: parseaza, compileaza: compileaza, pentruConsiliu: pentruConsiliu, asteptat: asteptat, scaneaza: scaneaza, evalueaza: evalueaza, calculeaza: calculeaza, strange: strange, potrivesteStrict: potrivesteStrict, lipsuri: lipsuri, petitie: petitie, adresaStart: adresaStart };
});
