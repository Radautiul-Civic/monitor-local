#!/usr/bin/env node
/* A doua citire a site-urilor de primărie, înainte ca asociația să scrie că un document lipsește.
 * Verificatorul (motor.js) se oprește la 80 de pagini și caută tipare precise; aici se citesc până la 350 de pagini și, la WordPress, toată lista
 * fișierelor încărcate, iar tiparele sunt largi dinadins: un document lipsește doar dacă nici măcar ceva asemănător nu apare.
 * robots.txt se respectă; un refuz rămâne refuz. În rezultat rămân doar linkurile temelor de mai jos, fără nume de persoane.
 *   node tools/a_doua_citire.js surse/judete/suceava.json 1/10 dosar */
"use strict";
const fs = require("fs"), path = require("path");
const UA = "MonitorLocal-Verificator/1.0 (+https://monitor.accessinfo.ro; Asociatia Radautiul Civic)";
const DOC = /\.(pdf|docx?|xlsx?|odt|ods|csv|zip|rar|rtf|jpe?g|png)(\?|#|$)/i, INUTIL = /\/(feed|wp-login|wp-admin|cart|checkout|tag|author)\b|replytocom|\.(css|js|ico|svg|webp|mp4|mp3)(\?|$)|(calendar|month|ical)=|\/(events?|evenimente|galerie|turism)\//i;
const norm = (s) => { try { s = decodeURIComponent(s); } catch (e) { /* rămâne așa */ } return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); };
const TEME = {
  raport_544: (t) => /raport|evaluare/.test(t) && /\b544\b|interes public|acces\w* la informati/.test(t),
  raport_52: (t) => /raport|evaluare/.test(t) && /\b52\b|transparent|decizional/.test(t),
  raport_activitate: (t) => /raport|dare de seama/.test(t) && /activitat|primar|starea|anual/.test(t),
  buget: (t) => /buget|\bbvc\b|venituri si cheltuieli/.test(t),
  executie: (t) => /executi\w*|cont\w* de exec/.test(t),
  bilant: (t) => /bilant|situati\w* financiar/.test(t),
  salarii: (t) => /salar|fonduri publice|list\w* (tuturor )?functi|veniturilor|drepturi\w* banes|salariz|venituri\w* brut|\b153\b|sporuri/.test(t),
  pv: (t) => /proces\w* ?verbal|\bpv\b|minut[ae]\b/.test(t) && !/concurs|selecti|recrut|licitati|receptie|promov|post\b|proba/.test(t),
  convocare: (t) => /convoc|ordin\w* de zi/.test(t),
  buletin: (t) => /buletin\w* inform|buletin\w* 544|buletin/.test(t),
  responsabil_544: (t) => /responsabil|persoan\w* desemnat|persoan\w* respons/.test(t) && /544|interes public|informat|relati/.test(t),
  contestare: (t) => /reclamati|contest|refuz/.test(t) && !/concurs|recrut|proba|examen|rezultat/.test(t),
  formular: (t) => /formular|model|cerere/.test(t) && /544|interes public|informati/.test(t),
  hcl: (t) => /hotar\w*|\bhcl\w*/.test(t),
  dispozitii: (t) => /dispoziti\w*/.test(t),
  registre: (t) => /registr\w*/.test(t),
  mol: (t) => /monitor\w* oficial/.test(t),
  achizitii: (t) => /achiziti\w*|\bpaap\b|\bpaas\b/.test(t),
  proiecte: (t) => /proiect\w* (de )?(hot|hcl|act)|consultare publica|dezbatere|transparent\w* deciz|\b52 2003\b/.test(t),
  strategie: (t) => /strategi/.test(t), organigrama: (t) => /organigram|stat\w* de funct/.test(t), rof: (t) => /\brof\b|regulament\w* de organizare/.test(t), statut: (t) => /\bstatut/.test(t),
  accesibilitate: (t) => /accesibilit/.test(t), audiente: (t) => /audient/.test(t), larg: (t) => !!process.env.DOAR && /rapo?art|evaluare|\b544\b|\bl?52\b|salar|functii|venitur|drepturi|fonduri publice|bilant|situati\w* fin|buletin|responsabil|reclamat|contestat|achizit|verbal|\bpv\b|minuta/.test(t), program: (t) => /program\w* (de )?(lucru|functionare|cu publicul)|orar/.test(t)
};
const IMPORTANT = /informati\w* de interes|interes public|transparen|monitor\w* oficial|hotar|hcl|sedint|consiliul? local|dispozit|buget|financ|bilant|executie|salar|raport|buletin|544|\b52\b|achizit|declarat|organiz|primar|document|anunt|registr|acte|legisl|regulament|convoc|proces|cariera|contact|20(1|2)\d/;
const ent = (s) => s.replace(/&#(\d+);/g, (m, c) => String.fromCodePoint(+c)).replace(/&#x([0-9a-f]+);/gi, (m, c) => String.fromCodePoint(parseInt(c, 16))).replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&[a-z]+;/g, " ");
const curat = (h) => ent(h.replace(/<(script|style|noscript)[\s\S]*?<\/\1>/gi, " ").replace(/<[^>]+>/g, " ")).replace(/\s+/g, " ").trim();
const somn = (ms) => new Promise((r) => setTimeout(r, ms));
async function ia(u, mare) {
  const c = new AbortController(), t = setTimeout(() => c.abort(), 25000);
  try {
    const r = await fetch(u, { headers: { "User-Agent": UA, "Accept": "text/html,application/json;q=0.9,*/*;q=0.5" }, redirect: "follow", signal: c.signal });
    const tip = r.headers.get("content-type") || "";
    if (!/html|xml|json|text/i.test(tip) && tip) { try { await r.body.cancel(); } catch (e) { /* nimic */ } return { s: r.status, u: r.url, doc: true, h: "" }; }
    const b = Buffer.from(await r.arrayBuffer()), m = /charset=["']?([\w-]+)/i.exec(tip) || /<meta[^>]+charset=["']?([\w-]+)/i.exec(b.slice(0, 4096).toString("latin1"));
    let h; try { h = new TextDecoder(m ? m[1] : "utf-8").decode(b.subarray(0, 4e6)); } catch (e) { h = b.toString("utf8"); }
    return { s: r.status, u: r.url || u, h, total: +(r.headers.get("x-wp-totalpages") || 0) };
  } catch (e) { return { s: 0, u, h: "", e: String(e.cause && e.cause.code || e.message || e).slice(0, 80) }; } finally { clearTimeout(t); }
}
function reguli(txt) {   // grupul „*”; cea mai lungă regulă câștigă
  let in_ = false, urm = false; const R = [];
  txt.split(/\r?\n/).forEach((l) => { const m = /^\s*(user-agent|allow|disallow)\s*:\s*([^#]*)/i.exec(l); if (!m) return; const k = m[1].toLowerCase(), v = m[2].trim(); if (k === "user-agent") { if (!urm) in_ = false; if (v === "*") in_ = true; urm = true; } else { urm = false; if (in_ && v) R.push([k === "allow", new RegExp("^" + v.replace(/[.+?^{}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\\?\$$/, "$")), v.length]); } });
  return (p) => { let b = [true, -1]; R.forEach(([a, x, n]) => { if (x.test(p) && (n > b[1] || n === b[1] && a)) b = [a, n]; }); return b[0]; };
}
async function unul(U, max) {
  const O = { slug: U.slug, site: U.site, pagini: 0, wp: false, media: 0, stari: {}, teme: {}, emailuri: [], stare: "ok" }, em = {};
  let r = await ia(U.site); if (!r.h && /^https:/.test(U.site)) r = await ia(U.site.replace(/^https:/, "http:"));
  if (r.s !== 200 || !r.h) { O.stare = "nu răspunde (" + (r.s || r.e) + ")"; return O; }
  if (/one moment, please|just a moment|cf-chl|captcha/i.test(r.h.slice(0, 5000)) && r.h.length < 30000) { O.stare = "verificare anti-robot"; return O; }
  const B = new URL(r.u), gazda = B.hostname.replace(/^www\./, ""), rb = await ia(B.origin + "/robots.txt"), voie = rb.s === 200 && !/<html/i.test(rb.h) ? reguli(rb.h) : () => true;
  if (!voie(B.pathname)) { O.stare = "robots.txt nu permite"; return O; }
  const vaz = new Set(), coada = [], L = new Map(), cheie = (u) => u.replace(/^https?:\/\/(www\.)?/i, "").replace(/#.*$/, "").replace(/\/+$/, "");
  const pune = (text, url, pe) => { const k = cheie(url) + "|" + norm(text).slice(0, 80); if (!L.has(k)) L.set(k, { t: text.slice(0, 220), u: url, pe }); };
  const pagina = (x, adresa) => {
    O.pagini++; const h = x.h, ti = curat((/<title[^>]*>([\s\S]*?)<\/title>/i.exec(h) || [, ""])[1]).slice(0, 120), h1 = curat((/<h1[^>]*>([\s\S]*?)<\/h1>/i.exec(h) || [, ""])[1]).slice(0, 120), P = h1 || ti;
    (h.match(/[\w.+-]+@[\w-]+\.[\w.-]{2,}/g) || []).forEach((e) => { e = e.toLowerCase().replace(/\.+$/, ""); if (!/\.(png|jpe?g|webp|gif)$|sentry|example|wixpress/.test(e)) em[e] = (em[e] || 0) + 1; });
    const corp = curat(h.replace(/<(nav|header|footer)[\s\S]*?<\/\1>/gi, " "));
    pune("PAGINA: " + P, x.u, ""); const nt = norm(corp.slice(0, 200000));
    O.text = O.text || {}; [["responsabil_544", /(responsabil\w*|persoan\w* (?:desemnat\w*|responsabil\w*)|functionar\w*)[^.]{0,120}(544|informati\w* (?:de interes )?public\w*|liberul acces)/], ["contestare", /reclamati\w* administrativ\w*|plangere[^.]{0,80}(tribunal|contencios)/], ["program", /(program\w*|orar\w*)[^.]{0,60}(public|functionare|lucru)[^.]{0,80}\d{1,2} ?(00|30)/], ["audiente", /audient\w*[^.]{0,120}(luni|marti|miercuri|joi|vineri)/], ["buget", /buget\w*[^.]{0,40}2026/]].forEach(([k, re]) => { if (re.test(nt)) (O.text[k] = O.text[k] || []).push(x.u); });
    const re = /<(a|iframe|embed|object|option)\b([^>]*)>([\s\S]*?)(?:<\/\1>|(?=<))/gi; let m;
    while ((m = re.exec(h))) {
      const a = /(?:href|src|data|value)\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(m[2]); if (!a) continue;
      let u; try { u = new URL(ent((a[2] || a[3] || a[4] || "").trim()), x.u); } catch (e) { continue; }
      if (!/^https?:$/.test(u.protocol)) continue; u.hash = "";
      const ti2 = /title\s*=\s*"([^"]*)"/i.exec(m[2]), text = (curat(m[3]) || (ti2 && ent(ti2[1])) || "").slice(0, 300), us = u.href, ho = u.hostname.replace(/^www\./, ""), intern = ho === gazda || ho.endsWith("." + gazda);
      pune(text, us, P); if (!intern || DOC.test(us) || INUTIL.test(us) || vaz.has(cheie(us)) || !voie(u.pathname + u.search)) continue;
      vaz.add(cheie(us)); const n = norm(text + " " + u.pathname + u.search), im = IMPORTANT.test(n) || IMPORTANT.test(norm(P)) && /\b(20[12]\d|pagina|page|urmat|arhiv|[2-9]|ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\b/.test(n);
      const s = (im ? 2 : 0) + (/raport|buget|bilant|544|salar|buletin|interes public|proces/.test(n) ? 2 : 0) + (/2025|2026/.test(n) ? 1 : 0) - (/20(0\d|1\d)\b/.test(n) ? 1.5 : 0) - u.pathname.split("/").length * .1;
      coada.push({ u: us, s });
    }
  };
  vaz.add(cheie(U.site)); vaz.add(cheie(r.u)); pagina(r, r.u);
  for (const f of ["pages", "posts", "media"]) {   // la WordPress, listele deschise ale paginilor, articolelor și fișierelor
    if (!voie("/wp-json/")) break;
    for (let p = 1; p <= (f === "media" ? 60 : 20); p++) {
      const x = await ia(`${B.origin}/wp-json/wp/v2/${f}?per_page=100&page=${p}&_fields=${f === "media" ? "source_url,title,date" : "link,title,date"}`); await somn(300);
      let J; try { J = JSON.parse(x.h); } catch (e) { break; } if (!Array.isArray(J) || !J.length) break;
      O.wp = true; J.forEach((e) => { if (f === "media") O.media++; pune(curat(String(e.title && e.title.rendered || "")) + " [încărcat " + String(e.date || "").slice(0, 10) + "]", e.source_url || e.link, f); if (f !== "media" && !vaz.has(cheie(e.link)) && IMPORTANT.test(norm(e.title && e.title.rendered)) && voie(new URL(e.link).pathname)) { vaz.add(cheie(e.link)); coada.push({ u: e.link, s: f === "pages" ? 3 : .5 }); } });
      if (p >= x.total) break;
    }
  }
  let rau = 0; const t0 = Date.now();
  while (coada.length && O.pagini < max && Date.now() - t0 < (+process.env.MINUTE || 14) * 60e3 && rau < 12) {
    coada.sort((a, b) => b.s - a.s); const c = coada.shift(), x = await ia(c.u); await somn(350);
    O.stari[x.s] = (O.stari[x.s] || 0) + 1; if (x.s === 403 || x.s === 429 || x.s === 0) { rau++; continue; } rau = 0;
    if (x.s === 200 && x.h && /<(html|body|div|a)\b/i.test(x.h)) pagina(x, c.u);
  }
  if (rau >= 12) O.stare = "oprit: site-ul a început să refuze"; O.ramase = coada.length;
  O.emailuri = Object.entries(em).sort((a, b) => b[1] - a[1]).slice(0, 8);
  O.linkuri = L.size;
  for (const it of L.values()) { let cale = ""; try { cale = new URL(it.u).pathname + new URL(it.u).search; } catch (e) { /* nimic */ } const propriu = norm(it.t + " " + cale), cu = norm(it.t + " " + cale + " " + it.pe); for (const k in TEME) { const d = TEME[k](propriu); if (d || TEME[k](cu)) (O.teme[k] = O.teme[k] || []).push([it.t, it.u, it.pe, d ? 1 : 0]); } }
  return O;
}
module.exports = { TEME, norm, reguli };
if (require.main === module) (async () => {
  const [f, parte, dosar] = process.argv.slice(2), [i, n] = parte.split("/").map(Number); fs.mkdirSync(dosar, { recursive: true });
  const U = JSON.parse(fs.readFileSync(f, "utf8")).uat.filter((u) => u.site && (!process.env.DOAR || process.env.DOAR.split(/[ ,]+/).includes(u.slug))).filter((u, k) => k % n === i - 1); let q = 0;
  await Promise.all([0, 1, 2].map(async () => { while (q < U.length) { const u = U[q++]; let r; try { r = await unul(u, +process.env.MAX || 350); } catch (e) { r = { slug: u.slug, stare: "eroare: " + String(e.message).slice(0, 80), teme: {} }; } fs.writeFileSync(path.join(dosar, u.slug + ".json"), JSON.stringify(r)); console.log(u.slug, r.stare, r.pagini, "pagini,", r.linkuri, "linkuri,", r.media || 0, "fișiere"); } }));
  process.exit(0);
})();
