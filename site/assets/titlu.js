/* Obiectul unei hotărâri, din titlul scos automat: fără număr, dată și resturi de pagină. Gol, dacă titlul nu spune despre ce e. */
(function () {
  "use strict";
  function baza(t, nr_) {
    t = String(t || "").replace(/\s*(permanent link|permalink) to.*$/i, "").replace(/\s*\(?(publicat|postat) (pe |la |în )?\d{1,2}[.\/-]\d{1,2}[.\/-]\d{4}\)?/i, "").replace(/\s+(postat pe \d|cite[sș]te mai (mult|departe)|prev articolul|articole similare).*$/i, "").replace(/\s+[|\u2013-]\s*(prim[aă]ria|comuna|consiliul local)\s[^|]{2,60}(\|.*)?$/i, "").replace(/^\W*(individual|normativ)\w*\s+\d{1,2}\.\d{1,2}\.\d{4}\s+((extra)?ordinar\S*\s+)?/i, "").replace(/\s*(document\s+pdf|deschide|descarc[aă]|vizualizeaz[aă]|\(site\))(\s+(document\s+pdf|deschide|descarc[aă]))*\s*$/i, "");
    t = t.replace(/(\s+20\d\d-\d\d-\d\d(\s+00:00:00)?)+\s*$/, "").replace(/\s*(\.pdf|…|\.{3})?\s*pdf nr\.?\s*\d+\S*\s*·.*$/i, "").replace(/\s*\.pdf(\s+nou)?\s*$/i, "").replace(/\s*(\.{3}|…)\s*detalii\s*$/i, "");   // „… .pdf Nou”, „… pdf nr. 13 · 27 mai 2026”, „… detalii”
    t = t.replace(/^\W*H\s+O\s+T\s+[AĂ]\s+R\s+[AÂÎ]\s+R\s+E(\s+A)?(?=\W)/, "Hotărârea");   // „H O T Ă R Â R E A Nr. 62 ...”
    if (/^\W*(facebook\s+|meniu\s+|caut[aă]\s+)*acas[aă]\s+([\/>»›|-]|consiliu|prim[aă]r|hot[aă]r|despre|informa|monitor|prezentar|transparen|legisla|documente)/i.test(t)) { var o_ = t.search(/\b(privind|referitoare la|cu privire la)\b/i); if (o_ < 0) return ""; t = t.slice(o_); }   // calea din meniul site-ului, luată drept titlu (Roman)
    if ((t.match(/\bh\.?c\.?l\.?\b/gi) || []).length > 3) return "";   // lista mai multor hotărâri, nu obiectul uneia
    var m_ = t.match(/hot[aă]r[aâ]re\w*\s+(?:nr\.?\s*)?(\d+)\s*[\/\-]?\s*(?:din\s+)?[\d.\/]*\s*(?=privind|pentru|referitoare|cu privire)/i);   // „Decembrie 2026 18 decembrie 2026 Hotărârea nr. 267/15.12.2026 privind … Hotărârea nr. 267/…”
    if (m_ && +m_[1] === +nr_ && m_.index > 0 && m_.index < 70) t = t.slice(m_.index);
    var d_ = m_ ? t.indexOf(m_[0], 12) : -1; if (d_ > 20) t = t.slice(0, d_);
    if (/^\W*anex[aeă]\S*\s[^a-z]{0,30}(la|si|și|1|2)?.{0,20}\b(hcl|h\.c\.l|hot[aă]r[aâ]re)/i.test(t) && !/privind|pentru|aprob/i.test(t)) return "";   // „Anexa la HCL nr. 312”: anexa, nu obiectul
    t = t.replace(/^(\W*hot[aă]r[aâ]re[a]?)\s+(a\s+)?consiliului\s+(local|jude[tț]ean)(\s+al\s+\S+\s+\S+)?\s+(?=nr)/i, "$1 ");
    var c = t.replace(/^[^\p{L}\d]*(\d+\s+)?(\d{1,2}[.\/]\d{1,2}[.\/]\d{4}\s+)?/u, "").replace(/^[A-ZĂÂÎȘȚ][\wăâîșț]+,\s+(?=hcl)/i, "")
      .replace(/^(hot[aăâ]r[aâîăe]r?e\w*|h\.?\s?c\.?\s?[lj]\.?(\s?m\.?)?|hcgmb)[\s\-_]*(nr\.?|numărul)?[\s_\-]*\d+\s*([\/\-_]\s*|\s+)?((din|\/)?\s*(data de\s*)?[\d][\d.\/\- ]*(\s*(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s*\d{4})?)?\s*[:;,.\-–]*\s*/i, "")
      .replace(/^a\s+consiliului\s+(local|jude[tț]ean)[^:]{0,60}?\s+(?=privind|pentru|referitoare|cu privire)/i, "").replace(/^hot[aă]r[aâ]re[a]?\s+(?=privind|pentru|referitoare|cu privire)/i, "").replace(/^((a|în|din)\s+)?([sșş]edin[tțţ]e?i?a?\s+)?((extra)?ordinar\S*\s+|de îndată\s+)?(din\s+)?(data de\s+)?(\d{1,2}\s+)?(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s+20\d\d\s*[\u2013,:-]*\s*(?=privind|pentru|referitoare|cu privire)/i, "").replace(/^privind:?\s*["„”]?\s*/i, "").replace(/^([^"„”]*)["”]$/, "$1").replace(/^(privind|privitoare la|referitoare la|referitor la|cu privire la)\s+/i, "").replace(/^vezi (documentul|hot[aă]r[aâ]r\S*).*(aici|pdf)\W*$/i, "").replace(/^[„"']+|\s*\(?pdf\)?\s*$/gi, "").trim();
    c = c.replace(/\s*[;(\u2013-]\s*anex[aeă]\w*\s+(la\s+)?(hcl|hot[aă]r[aâ]re\w*)\b.*$/i, "").replace(/\s*\bpublicat[aă]?\s+([iî]n\s+data\s+de\b|(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s+20\d\d).*$/i, "").replace(/\s+anul 20\d\d\s*·?\s*$/i, function (x) { return /·/.test(x) ? "" : x; }).replace(/([_\s]*(compressed|redacted|semnat|signed)|\.(docx?|pdf|odt|rtf))+\s*$/i, "");   // „Publicat in data de: ... Categorie: ...”, „Anul 2026 · Publicat august 2026”
    if (+nr_) c = c.replace(new RegExp("[\\s,;-]*\\b(hcl|h\\.c\\.l\\.?|hot[aă]r[aâ]rea?)\\s*(nr\\.?\\s*)?0*" + +nr_ + "(\\s*(\u2197|anex|ghid|din\\s+\\d|\\/).*)?\\s*$", "i"), "");   // numărul ei, repetat la coadă: „… HCL 14”, „… hotărârea nr. 302 ↗ 11.12.2026”
    if (t.length > 235 && /[a-zăâîșț,]$/i.test(c)) c = c.replace(/[\s,]*\S*$/, "") + "…";   // titlu tăiat la strângere
    if (c.replace(/[\W\d_]/g, "").length < 10) return "";
    var L = c.replace(/[^A-Za-zĂÂÎȘȚăâîșțŞŢşţ]/g, ""); if (L.length > 14 && L.replace(/[a-zăâîșțşţ]/g, "").length > L.length * 0.8) c = c.toLocaleLowerCase("ro");   // SCRIS TOT CU MAJUSCULE
    return c.charAt(0).toLocaleUpperCase("ro") + c.slice(1);
  }

  /* Titlul numește o persoană? Aceeași regulă ca numeste_persoana din national.py (tests/test_national.py le compară). Un asemenea titlu nu se scrie pe pagină,
     fiindcă paginile județelor lansate se găsesc pe Google; documentul rămâne la o apăsare distanță. */
  var PRENUME = " adela adelina adina adrian adriana agata alex alexandra alexandru alin alina ana anca andra andreea andrei anton antonia aurel aurelia aurelian aurica avram beatrice bianca bogdan calin camelia carmen catalin catalina cecilia cezar ciprian claudia claudiu constantin corina cornel cornelia cosmin costel costica cristi cristian cristina cristinel dan daniel daniela danut darius david delia denisa diana dinu doina dorel dorin dorina doru dorut dragos dumitra dumitru ecaterina eduard elena eleonora elisabeta elvira emanuel emil emilia emilian eugen eugenia eva felicia felix filip flavius florentina florica florin florina gabi gabriel gabriela gavril george georgeta georgian georgiana gheorghe gheorghita grigore horatiu horia iacob ileana ilie ilinca ioan ioana ion ionel ionela ionica ionut irina istvan iulia iulian iuliana iuliu ivan janos jozsef lacramioara larisa laszlo laura laurentiu lavinia lenuta leontina lidia ligia liliana livia liviu loredana lorena lucia lucian luciana lucica ludovic luminita madalin madalina magda manuela marcel marcela maria marian mariana maricica marilena marin marinela marius marta matei mihaela mihai mihail mihaita mircea mirela miron miruna monica nadia narcisa natalia neculai nelu nicolae nicoleta nicu niculina nicusor oana octavian olga olimpia otilia ovidiu paraschiva patricia paul paula pavel petre petrica petronela petru radu raluca ramona rares raul razvan rebeca remus robert rodica romeo romulus roxana sabin sabina sanda sandor sandu sebastian septimiu serban sergiu silvia silviana silviu simina simion simona sofia sorin sorina stefan stefania stefanita stela stelian steliana tatiana teodor teodora teofil tiberiu titu toader toma traian tudor valentin valentina valer valeria valeriu vasile vasilica veronica veta victor vioara violeta viorel viorica virgil virginia vlad vladimir zamfir zoltan ";
  var LOC_NUMIT = /(?:^|[^a-z0-9_])(str(ada|azii|azile)?|bd|bulevard\w*|calea|aleea|piata|parc\w*|cartier\w*|scoal\w*|scolii|liceu\w*|colegiu\w*|gradini\w*|spital\w*|stadion\w*|teatr\w*|muzeu\w*|biblioteci\w*|casa|centru\w*|sala|salii|fundati\w*|monument\w*|bust\w*|satul\w*|localitat\w*|biseric\w*|parohi\w*|manastir\w*|premi\w*|festival\w*|concurs\w*|sf|sfant\w*|nr|nationale?)(?![a-z0-9_])(?:(?!\b(?:catre|beneficiar|proprietar|chirias|concesionar|in favoarea|mostenitor|cumparator))[^,;]){0,45}$|(?:^|[^a-z0-9_])(comun(?:a|ei)|com\.|uat|u\.a\.t\.?|primari(?:a|ei))$/;
  var NUMIT = /(?<![\p{L}\d_])(numit[\p{L}\d_]*,?|[Dd]-?[Ll]\.?|d-?n(?:ul|ei|ului|a|lui)?\.?|d-?lui\.?|d-?lor\.?|elev(?:ului|ei)|minor(?:ului|ei)|persoanei|domnul[\p{L}]*|doamn[\p{L}]*|familiei|fam\.)(?:\s+|(?<=[Ll]\.))[A-ZĂÂÎȘȚŞŢ]/u;
  var ROL = /(?<![\p{L}\d_])(?:[Ee]valuator(?:ul|ului)?(?:\s+[Aa]utorizat)?|[Aa]rhitect(?:ul|ului)?|[Aa]vocat(?:ul|ului|a|ei)?|[Dd]octor(?:ul|ului)?|[Ii]ng\.|[Aa]rh\.|[Aa]v\.)\s+[A-ZĂÂÎȘȚŞŢ][\p{L}\d_-]+\s+[A-ZĂÂÎȘȚŞŢ]/u;
  function fara(s) { return s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[\u2013\u2014]/g, "-").replace(/\s+/g, " ").trim().toLowerCase(); }
  function unde(t) {   // locul primului nume de persoană din titlu, sau -1
    t = String(t || "");
    var p = -1, m = t.match(NUMIT), r = /(?=(?<![\p{L}\d_])([A-ZĂÂÎȘȚŞŢ][\p{L}\d_-]+)\s+([A-ZĂÂÎȘȚŞŢ][\p{L}\d_-]+)(?![\p{L}\d_]))/gu;
    function loc(i) { return LOC_NUMIT.test(fara(t.slice(Math.max(0, i - 60), i))); }
    function pune(i) { if (p < 0 || i < p) p = i; }
    if (m) pune(m.index);
    m = t.match(ROL); if (m && !loc(m.index)) pune(m.index);
    while ((m = r.exec(t))) {
      r.lastIndex = m.index + 1;
      if ([fara(m[1]).split("-")[0]].concat(fara(m[2]).split("-")).some(function (x) { return x && PRENUME.indexOf(" " + x + " ") >= 0; }) && !loc(m.index)) { pune(m.index); break; }
    }
    return p;
  }
  function nume(t) { return unde(t) >= 0; }
  // titlul fără nume: ce e înaintea primului nume, fără cuvintele cu literă mare lipite de el („XULESCU POPA ION”); dacă rămâne prea puțin, doar trimiterea la document
  var MASCA = "Numește o persoană. Detaliile sunt în document.";
  function faraNume(t) {
    t = String(t == null ? "" : t).replace(/\[nume omis\][\s\S]*$/, "[nume omis]");   // numele scos la strângere: nici ce urmează după el („... și Olga”)
    var p = unde(t); if (p < 0) return t;
    var s = String(t).slice(0, p).replace(/(?:(?<![\p{L}])[A-ZĂÂÎȘȚŞŢ][\p{L}.-]*[\s,„"(]*)+$/u, "").replace(/[\s,;:„"(\u2013-]+$/, "");
    return s.length >= 25 && s.split(/\s+/).length >= 4 && !nume(s) ? s + " [nume omis]" : MASCA;
  }

  // de două ori: după ce cade numărul din față, se mai văd o dată resturile și numele
  function curat(t, nr_) { t = String(t || "").replace(/\[nume omis\][\s\S]*$/, "[nume omis]"); var r = trece(t, nr_); return r && trece(r, nr_); }
  function trece(t, nr_) {
    t = String(t || "").normalize("NFC").replace(/ǎ/g, "ă").replace(/Ǎ/g, "Ă").replace(/\ufffd/g, "").replace(/&(amp;)?(quot|#0?34|ldquo|rdquo|bdquo);/gi, '"').replace(/&(amp;)?(#0?39|apos|rsquo|lsquo);/gi, "’").replace(/&nbsp;/gi, " ").replace(/&amp;/gi, "&").replace(/Ã(?=[A-ZĂÂÎȘȚ])|(?<=[A-ZĂÂÎȘȚ])Ã/g, "Ă").replace(/(?<=\p{L})ã|ã(?=\p{L})/gu, "ă");
    if (/open copy link|posted on|sari la con[tț]inut|caut[aă] meniu|share on|pdf print|mdocs acas|autorit[aă][tț]ii deliberative|acas[aă] (informa|despre|institu|prim[aă]r)|prim[aă]riePrimar/i.test(t)) return "";   // textul paginii, nu titlul hotărârii
    if (/[A-Za-z0-9+\/]{30,}/.test(t) && !/privind|aprob/i.test(t)) return "";   // nume de fișier codat
    if ((t.match(/\bhot[aă]r\S*\s+(nr\.?\s*)?\d/gi) || []).length > 2 && !/privind|aprob|modific/i.test(t)) return "";   // lista mai multor hotărâri
    if (nume(t) || /^\W*index of \/|^documente publicate \d/i.test(t)) return "";
    t = t.replace(/^(vizualiz)?eaz[aă] fi[sș]ierul\s*\(\s*(\d+\s*-\s*)?(.*?)(\.pdf)?\)?\.?\s*$/i, "$3").replace(/[.\s]*vizualizeaz[aă]( aici)?(\s+share article)?\s*$/i, "").replace(/^\W*nr\.?\s*\d+\s*(\/|din)\s*\d{1,2}\s?\.\d{1,2}\.20\d\d\s*[\u2013-]?\s*(hcl\s+)?(?=privind|pentru|referitoare)/i, "");
    t = t.replace(/(\s+\d{1,2}\s+(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s+20\d\d)?\s+vezi document\S*\s*$/i, "");   // „… 15 ianuarie 2026 Vezi document”: ziua urcării și butonul (Horezu)
    t = t.replace(/^(\W*(\d{1,3}\.\s*)?proiect\w* de hot[aă]r\S*\s+(nr\.?\s*\d+\s*)?din\s+\d{1,2}\.\d{1,2}\.20\d\d\s*)+(?=privind|pentru|referito|cu privire)/i, "Proiect de hotărâre ");   // „2. Proiect de hotărâre din 16.12.2026 1. Proiect de hotărâre din 03.11.2026 privind ...” (Gherla)
    t = t.replace(/^\s*pdf:\s*(?:\d+(?:\.\d+)?[\s_.]+(?=\p{L}))?/iu, "").replace(/\s+(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s+\d{1,2},\s+20\d\d\s+de\s+.*$/i, "");   // „PDF: 6 HCL 62 ...”; „... decembrie 21, 2026 de Primăria”
    t = t.replace(/\bPprivind\b/g, "privind").replace(/^(\W*(?:\S+\s+){0,8}?)(privid|privnd|privin|prvind|pivind)(?=\s+\p{L}+(?:area|erea|irea)(?!\p{L}))/iu, "$1privind").replace(/\s+vezi hot[aă]r[aâ]rea\s*$/i, "").replace(/\s*-\s*\.pdf\s*$/i, "");
    if (!/\s/.test(t.trim()) && t.split("-").length > 4) t = t.replace(/-/g, " ");   // numele fișierului: „HCL-42-din-28.12.2017-aprobarea-retelei-...”
    t = baza(t.replace(/^\W*\d{1,3}\s*\/\s*\d{1,2}\.\d{1,2}\.20\d\d\s+(?=hot)/i, "").replace(/\s*\.pdf\s+\d{1,2}\/\d{1,2}\/20\d\d\s*$/i, ""), nr_);
    // numărul rămas în față: „HCL – 156 / 2025 Privind ...”, „Hot. nr.40 din 29 .07.2021 privind ...”, „HCL acordarea ...”, „HOTĂRÂRE cont de execuție”
    var c = t.replace(/^[^\p{L}\d]*(?:h\.?\s?c\.?\s?l\.?|hot[aăâ]?r\p{L}*|hot\.?)(?![\p{L}])(?:\s+(?:hot|hcl|cl|(?:a |ale )?consiliului local)(?![\p{L}]))*\s*[\u2013-]?\s*(?:nr\.?\s*)?(?:\d{1,3}(?!\d)(?:\s*[.\/\u2013-]?\s*20\d\d)?(?:\s*[\/\u2013-]?\s*(?:din\s*)?(?:data de\s*)?\d{1,2}\s?[.\/\s]\s?(?:\d{1,2}|\p{L}{3,10})\s?[.\/\s]\s?20\d\d)?)?[\s:;,.\u2013-]*/iu, "");
    if (c !== t) {
      c = c.replace(/^(privind|privitoare la|privitor la|referitoare la|referitor la|cu privire la)\s+/i, "").replace(/\s*pdf\s*\[\s*\]\s*$/i, "").trim();
      if (/^(prin care|pentru|anul|de (?!a)|a |ale? )/i.test(c) || !c) c = /^(prin care|pentru)/i.test(c) ? c : "";
      if (c.replace(/[\W\d_]/g, "").length < 10 || /^\S+ \d+([ \u2013-]+\d+)*( din anul \d+)?$/.test(c)) return "";   // „HCL Cuzdrioara 51 2021”
      t = c.charAt(0).toLocaleUpperCase("ro") + c.slice(1);
    }
    // „Decembrie.2026 cu privire la „...””, „H. 120 Aprobarea ...”, „... de primariasiminicea 61-HCL-rectificare buget”
    c = t.replace(/^(?:\d{1,2}[.\s]*)?(?:ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)[.\s]+20\d\d[\s,.:\u2013-]*(?=privind|pentru|referito|cu privire|aprob)/i, "")
      .replace(/^h\.\s*(\d+)[\s,.:\u2013-]+(?=\p{L})/iu, function (x, n) { return +n === +nr_ ? "" : x; }).replace(/\s+de primari[ae][a-z]{4,}(\s+\d.*)?$/, "");
    if (c !== t) { c = c.replace(/^(privind|referitoare la|referitor la|cu privire la)\s+/i, ""); t = c.charAt(0).toLocaleUpperCase("ro") + c.slice(1); }
    return /^(20\d\d\s+hcl|\d+ din \d)/i.test(t) ? "" : t;
  }
  window.Titlu = { curat: curat, nume: nume, faraNume: faraNume };
})();
