#!/usr/bin/env node
/* Verificatorul de transparență din linia de comandă: același motor ca pagina monitor.accessinfo.ro/verifica,
 * dar cu cereri directe (fără scanare.php). Folosit de fluxul „Verificator - test pe site-uri”.
 *
 *   node tools/verifica_site.js https://www.primariaradauti.ro          # tabelul în terminal
 *   node tools/verifica_site.js --toate --dosar rezultate                # toate UAT-urile din surse/uat/uat.json
 *   node tools/verifica_site.js --lista surse/uat/judet-suceava.json --parte 1/8 --dosar r   # o parte dintr-un județ
 *   node tools/verifica_site.js URL --json raport.json --md raport.md
 *   node tools/verifica_site.js URL --azi 2026-12-16                     # altă dată de referință (teste)
 *   VERIFICA_PROXY=http://127.0.0.1:8099/scanare.php node tools/verifica_site.js URL   # prin proxy-ul PHP
 */
"use strict";
const fs = require("fs");
const path = require("path");
const V = require("../site_accessinfo/verifica/motor.js");

const RADACINA = path.join(__dirname, "..");
const OBLIGATII = JSON.parse(fs.readFileSync(path.join(RADACINA, "site_accessinfo/verifica/obligatii.json"), "utf8"));
const UA = "MonitorLocal-Verificator/1.0 (+https://monitor.accessinfo.ro; Asociatia Radautiul Civic)";
const MAX = 3 * 1024 * 1024;
const ADANC = process.argv.includes("--adanc");   // și a doua treaptă, pentru ce nu s-a găsit din prima
const PAUZA = +(process.env.VERIFICA_PAUZA || 250);

function charset(tip, buf) {
  let m = /charset=([\w-]+)/i.exec(tip || "");
  if (!m) m = /<meta[^>]+charset=["']?([\w-]+)/i.exec(buf.slice(0, 4096).toString("latin1"));
  const c = (m ? m[1] : "utf-8").toLowerCase();
  return c === "iso-8859-2" || c === "windows-1250" || c === "windows-1252" || c === "iso-8859-1" ? c : "utf-8";
}

// VERIFICA_PROXY=http://127.0.0.1:8099/scanare.php: cererile trec prin proxy-ul PHP, exact ca în pagină
const PROXY = process.env.VERIFICA_PROXY || "";
async function prinProxy(url) {
  const r = await fetch(PROXY + "?u=" + encodeURIComponent(url));
  const j = await r.json().catch(() => ({ ok: false, status: r.status }));
  return j;
}

let ultima = 0;
async function aduce(url) {
  if (PROXY) return prinProxy(url);
  const asteapta = ultima + PAUZA - Date.now();
  if (asteapta > 0) await new Promise((r) => setTimeout(r, asteapta));
  ultima = Date.now();
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 20000);
  try {
    const r = await fetch(url, { headers: { "User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml,application/json;q=0.9,*/*;q=0.5" }, redirect: "follow", signal: ctl.signal });
    const tip = r.headers.get("content-type") || "";
    let corp = "";
    if (/html|xml|json|text\/plain/i.test(tip) || !tip) {
      const buf = Buffer.from(await r.arrayBuffer());
      corp = new TextDecoder(charset(tip, buf)).decode(buf.length > MAX ? buf.subarray(0, MAX) : buf);
    } else {
      try { await r.body?.cancel(); } catch (e) { /* nimic */ }
    }
    return { ok: r.ok, status: r.status, url: r.url || url, tip, corp };
  } finally {
    clearTimeout(t);
  }
}

const SEMN = { gasit: "găsit", vechi: "vechi", partial: "parțial", negasit: "nu am găsit", nu_se_aplica: "nu se aplică" };
function markdown(nume, r) {
  const L = [`### ${nume}: ${r.scor}/100 (nota ${r.nota})`, "",
    `${r.url} · ${r.data} · ${r.pagini} pagini citite · ${r.cereri || "?"} cereri · WordPress: ${r.wp ? "da" : "nu"} · încredere: ${r.incredere}`, "",
    "| Zona | Obligația | Pondere | Stare | Dovadă / notă |", "|---|---|---|---|---|"];
  const zone = Object.fromEntries((r.zone || []).map((z) => [z.id, z.titlu]));
  for (const i of r.indicatori) {
    const d = i.dovezi[0];
    const dov = d ? `[${(d.text || d.url).replace(/[|\]\[]/g, " ").slice(0, 70)}](${d.url})` : "";
    L.push(`| ${zone[i.zona] || i.zona} | ${i.titlu} | ${i.informativ ? "info" : i.pondere} | ${SEMN[i.stare] || i.stare} | ${[dov, i.nota].filter(Boolean).join(" · ").replace(/\|/g, "/")} |`);
  }
  return L.join("\n") + "\n";
}

async function unul(url, azi, tip) {
  const oblig = tip === "consiliu județean" || tip === "primăria capitalei" ? V.pentruConsiliu(OBLIGATII, tip !== "consiliu județean") : OBLIGATII;
  const r = await V.scaneaza({ url, obligatii: oblig, aduce, azi, cuItemi: true, adanc: ADANC, secundeAdanc: +process.env.ADANC_SECUNDE || 180, progres: (p) => process.stderr.write(`  ${p.text}\n`) });
  return r;
}

async function main() {
  const a = process.argv.slice(2);
  const opt = (n) => { const i = a.indexOf(n); return i >= 0 ? a[i + 1] : null; };
  const azi = opt("--azi") || undefined;
  if (a.includes("--toate") || opt("--lista")) {
    // --lista surse/uat/judet-suceava.json --parte 2/8: o parte din UAT-urile unui județ (fluxul clasamentului)
    const dosar = opt("--dosar") || "rezultate-verificator";
    fs.mkdirSync(dosar, { recursive: true });
    let uat = JSON.parse(fs.readFileSync(opt("--lista") ? path.resolve(opt("--lista")) : path.join(RADACINA, "surse/uat/uat.json"), "utf8")).uat;
    const parte = /^(\d+)\/(\d+)$/.exec(opt("--parte") || "");
    if (parte) uat = uat.filter((u, i) => i % +parte[2] === +parte[1] - 1);
    const faraSite = uat.filter((u) => !u.site);
    uat = uat.filter((u) => u.site);
    for (const u of faraSite) fs.writeFileSync(path.join(dosar, `${u.slug}.eroare.json`), JSON.stringify({ slug: u.slug, eroare: "fără site oficial găsit" }));
    const rezumat = ["## Verificatorul de transparență: testul pe UAT-urile înrolate", "", "| UAT | Scor | Nota | Găsit | Vechi | Parțial | Nu am găsit | Pagini | Încredere |", "|---|---|---|---|---|---|---|---|---|"];
    const detalii = [];
    for (const u of uat) {
      process.stderr.write(`\n== ${u.nume} (${u.site})\n`);
      try {
        const r = await unul(u.site, azi, u.tip);
        fs.writeFileSync(path.join(dosar, `${u.slug}-linkuri.json`), JSON.stringify(r.itemi || []));
        delete r.itemi;
        fs.writeFileSync(path.join(dosar, `${u.slug}.json`), JSON.stringify(r, null, 1));
        const n = r.numar;
        if (r.adanc) process.stderr.write(`  a doua treaptă: găsite ${r.adanc.gasite.join(", ") || "nimic în plus"}; rămase ${r.adanc.raman}; ${r.pagini} pagini${r.adanc.oprita ? "; site-ul a început să refuze" : ""}\n`);
        rezumat.push(`| ${u.nume} | ${r.scor} | ${r.nota} | ${n.gasit} | ${n.vechi} | ${n.partial} | ${n.negasit} | ${r.pagini} | ${r.incredere} |`);
        detalii.push(markdown(u.nume, r));
      } catch (e) {
        rezumat.push(`| ${u.nume} | - | - | - | - | - | - | - | eroare: ${String(e.message || e).replace(/\|/g, "/")} |`);
        fs.writeFileSync(path.join(dosar, `${u.slug}.eroare.json`), JSON.stringify({ slug: u.slug, eroare: String(e.message || e) }));
      }
    }
    const md = rezumat.join("\n") + "\n\n" + detalii.join("\n");
    fs.writeFileSync(path.join(dosar, "rezumat.md"), md);
    process.stdout.write(md);
    return;
  }
  const url = a.find((x) => !x.startsWith("--") && a[a.indexOf(x) - 1] !== "--json" && a[a.indexOf(x) - 1] !== "--md" && a[a.indexOf(x) - 1] !== "--azi");
  if (!url) { console.error("folosire: node tools/verifica_site.js <adresa> [--json f] [--md f] | --toate [--dosar d]"); process.exit(2); }
  const r = await unul(url, azi);
  if (opt("--linkuri")) fs.writeFileSync(opt("--linkuri"), JSON.stringify(r.itemi || []));
  delete r.itemi;
  if (opt("--json")) fs.writeFileSync(opt("--json"), JSON.stringify(r, null, 1));
  const md = markdown(url, r);
  if (opt("--md")) fs.writeFileSync(opt("--md"), md);
  process.stdout.write(md);
}

if (require.main === module) main().catch((e) => { console.error(e.stack || e); process.exit(1); });
module.exports = { aduce, markdown };
