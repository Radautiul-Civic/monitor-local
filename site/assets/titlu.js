/* Obiectul unei hotărâri, din titlul scos automat: fără număr, dată și resturi de pagină. Gol, dacă titlul nu spune despre ce e. */
(function () {
  "use strict";
  function curat(t, nr_) {
    t = String(t || "").replace(/\s*(permanent link|permalink) to.*$/i, "").replace(/\s*\(?(publicat|postat) (pe |la |în )?\d{1,2}[.\/-]\d{1,2}[.\/-]\d{4}\)?/i, "").replace(/\s+(postat pe \d|cite[sș]te mai (mult|departe)|prev articolul|articole similare).*$/i, "").replace(/\s+[|\u2013-]\s*(prim[aă]ria|comuna|consiliul local)\s[^|]{2,60}(\|.*)?$/i, "").replace(/^\W*(individual|normativ)\w*\s+\d{1,2}\.\d{1,2}\.\d{4}\s+((extra)?ordinar\S*\s+)?/i, "").replace(/\s*(document\s+pdf|deschide|descarc[aă]|vizualizeaz[aă]|\(site\))(\s+(document\s+pdf|deschide|descarc[aă]))*\s*$/i, "");
    t = t.replace(/(\s+20\d\d-\d\d-\d\d(\s+00:00:00)?)+\s*$/, "").replace(/\s*(\.pdf|…|\.{3})?\s*pdf nr\.?\s*\d+\S*\s*·.*$/i, "").replace(/\s*\.pdf(\s+nou)?\s*$/i, "").replace(/\s*(\.{3}|…)\s*detalii\s*$/i, "");   // „… .pdf Nou”, „… pdf nr. 13 · 27 mai 2026”, „… detalii”
    t = t.replace(/^\W*H\s+O\s+T\s+[AĂ]\s+R\s+[AÂÎ]\s+R\s+E(\s+A)?(?=\W)/, "Hotărârea");   // „H O T Ă R Â R E A Nr. 62 ...”
    if (/^\W*(facebook\s+|meniu\s+)*acas[aă]\s+([\/>»›|-]|consiliu|prim[aă]r|hot[aă]r|despre|informa|monitor|prezentar|transparen|legisla|documente)/i.test(t)) { var o_ = t.search(/\b(privind|referitoare la|cu privire la)\b/i); if (o_ < 0) return ""; t = t.slice(o_); }   // calea din meniul site-ului, luată drept titlu (Roman)
    if ((t.match(/\bh\.?c\.?l\.?\b/gi) || []).length > 3) return "";   // lista mai multor hotărâri, nu obiectul uneia
    var m_ = t.match(/hot[aă]r[aâ]re\w*\s+(?:nr\.?\s*)?(\d+)\s*[\/\-]?\s*(?:din\s+)?[\d.\/]*\s*(?=privind|pentru|referitoare|cu privire)/i);   // „Decembrie 2026 18 decembrie 2026 Hotărârea nr. 267/15.12.2026 privind … Hotărârea nr. 267/…”
    if (m_ && +m_[1] === +nr_ && m_.index > 0 && m_.index < 70) t = t.slice(m_.index);
    var d_ = m_ ? t.indexOf(m_[0], 12) : -1; if (d_ > 20) t = t.slice(0, d_);
    if (/^\W*anex[aeă]\S*\s[^a-z]{0,30}(la|si|și|1|2)?.{0,20}\b(hcl|h\.c\.l|hot[aă]r[aâ]re)/i.test(t) && !/privind|pentru|aprob/i.test(t)) return "";   // „Anexa la HCL nr. 312”: anexa, nu obiectul
    t = t.replace(/^(\W*hot[aă]r[aâ]re[a]?)\s+(a\s+)?consiliului\s+(local|jude[tț]ean)(\s+al\s+\S+\s+\S+)?\s+(?=nr)/i, "$1 ");
    var c = t.replace(/^\W*(\d+\s+)?(\d{1,2}[.\/]\d{1,2}[.\/]\d{4}\s+)?/, "").replace(/^[A-ZĂÂÎȘȚ][\wăâîșț]+,\s+(?=hcl)/i, "")
      .replace(/^(hot[aăâ]r[aâîăe]r?e\w*|h\.?\s?c\.?\s?[lj]\.?(\s?m\.?)?|hcgmb)[\s\-_]*(nr\.?|numărul)?[\s_\-]*\d+\s*([\/\-_]\s*|\s+)?((din|\/)?\s*(data de\s*)?[\d][\d.\/\- ]*(\s*(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s*\d{4})?)?\s*[:;,.\-–]*\s*/i, "")
      .replace(/^a\s+consiliului\s+(local|jude[tț]ean)[^:]{0,60}?\s+(?=privind|pentru|referitoare|cu privire)/i, "").replace(/^hot[aă]r[aâ]re[a]?\s+(?=privind|pentru|referitoare|cu privire)/i, "").replace(/^((a|în|din)\s+)?([sșş]edin[tțţ]e?i?a?\s+)?((extra)?ordinar\S*\s+|de îndată\s+)?(din\s+)?(data de\s+)?(\d{1,2}\s+)?(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s+20\d\d\s*[\u2013,:-]*\s*(?=privind|pentru|referitoare|cu privire)/i, "").replace(/^privind:?\s*["„”]?\s*/i, "").replace(/^([^"„”]*)["”]$/, "$1").replace(/^(privind|privitoare la|referitoare la|referitor la|cu privire la)\s+/i, "").replace(/^vezi (documentul|hot[aă]r[aâ]r\S*).*(aici|pdf)\W*$/i, "").replace(/^[„"']+|\s*\(?pdf\)?\s*$/gi, "").trim();
    c = c.replace(/\s*[;(\u2013-]\s*anex[aeă]\w*\s+(la\s+)?(hcl|hot[aă]r[aâ]re\w*)\b.*$/i, "").replace(/\s*\bpublicat[aă]?\s+([iî]n\s+data\s+de\b|(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s+20\d\d).*$/i, "").replace(/\s+anul 20\d\d\s*·?\s*$/i, function (x) { return /·/.test(x) ? "" : x; }).replace(/([_\s]*(compressed|redacted|semnat|signed)|\.(docx?|pdf|odt|rtf))+\s*$/i, "");   // „Publicat in data de: ... Categorie: ...”, „Anul 2026 · Publicat august 2026”
    if (+nr_) c = c.replace(new RegExp("[\\s,;-]*\\b(hcl|h\\.c\\.l\\.?|hot[aă]r[aâ]rea?)\\s*(nr\\.?\\s*)?0*" + +nr_ + "(\\s*(\u2197|anex|ghid|din\\s+\\d|\\/).*)?\\s*$", "i"), "");   // numărul ei, repetat la coadă: „… HCL 14”, „… hotărârea nr. 302 ↗ 11.12.2026”
    if (t.length > 235 && /[a-zăâîșț,]$/i.test(c)) c = c.replace(/[\s,]*\S*$/, "") + "…";   // titlu tăiat la strângere
    if (c.replace(/[\W\d_]/g, "").length < 10) return "";
    var L = c.replace(/[^A-Za-zĂÂÎȘȚăâîșțŞŢşţ]/g, ""); if (L.length > 14 && L.replace(/[a-zăâîșțşţ]/g, "").length > L.length * 0.8) c = c.toLocaleLowerCase("ro");   // SCRIS TOT CU MAJUSCULE
    return c.charAt(0).toLocaleUpperCase("ro") + c.slice(1);
  }
  window.Titlu = { curat: curat };
})();
