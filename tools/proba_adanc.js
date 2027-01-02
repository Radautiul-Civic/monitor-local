#!/usr/bin/env node
/* A doua treaptă a verificatorului, probată pe site-uri reale înainte să schimbe vreo notă: ce a găsit în plus și unde, ca să se poată deschide și judeca.
 *   node tools/proba_adanc.js "bacau:3 olt/potcoava" 1/6     # trei localități la întâmplare din Bacău și una anume, partea 1 din 6
 * Nu scrie nimic pe site. Jurnalul e public: un titlu sau o adresă care pare să numească o persoană nu se scrie. */
"use strict";
const fs = require("fs"), path = require("path"), RAD = path.join(__dirname, "..");
global.window = {}; require("../site/assets/titlu.js");
const V = require("../site_accessinfo/verifica/motor.js"), { aduce } = require("./verifica_site.js");
const O = JSON.parse(fs.readFileSync(path.join(RAD, "site_accessinfo/verifica/obligatii.json"), "utf8"));
const lista = (j) => JSON.parse(fs.readFileSync(path.join(RAD, "surse/judete", j + ".json"), "utf8")).uat.filter((u) => u.site).map((u) => Object.assign({ j }, u));
let sam = +process.env.ZAR || Math.floor(Date.now() / 864e5);   // aceleași localități toată ziua
const zar = () => (sam = (sam * 16807 + 11) % 2147483647) / 2147483647;
const citibil = (s) => { try { s = decodeURIComponent(s); } catch (e) { /* rămâne așa */ } return s; };
const arata = (d) => { const c = citibil(d.url).replace(/[-_/.%+]+/g, " "); return window.Titlu.nume(d.text || "") || window.Titlu.nume(c) ? "[nume ascuns]" : String(d.text || "").slice(0, 90) + " | " + d.url.slice(0, 170); };
(async () => {
  const [cerute, parte] = process.argv.slice(2), [i, n] = (parte || "1/1").split("/").map(Number), L = [];
  for (const c of cerute.split(/[\s,]+/).filter(Boolean)) {
    if (c.includes("/")) { const [j, s] = c.split("/"); L.push(...lista(j).filter((u) => u.slug === s)); continue; }
    const [j, k] = c.split(":"), U = lista(j);
    for (let q = 0; q < (+k || 3) && U.length; q++) L.push(U.splice(Math.floor(zar() * U.length), 1)[0]);
  }
  for (const u of L.filter((_, k) => k % n === i - 1)) {
    const t0 = Date.now();
    try {
      const r = await V.scaneaza({ url: u.site, obligatii: O, aduce, adanc: true }), noi = (r.adanc || {}).gasite || [], scor = r.scor;
      const inainte = V.calculeaza(r, Object.fromEntries(noi.map((x) => [x, "negasit"]))).scor;
      if (r.pagini <= 3) {   // de ce nu se vede nimic: câte legături are pagina și câte rămân după fiecare curățare
        const h = (await aduce(u.site)).corp || "", cate = (x) => (x.match(/<a\s/gi) || []).length, fc = h.replace(/<!--[\s\S]*?-->/g, " ");
        console.log(`   pagina de start: ${h.length} car., ${cate(h)} legături; fără comentarii ${cate(fc)}; ` + ["script", "style", "noscript", "svg", "template"].map((t) => { const y = fc.replace(new RegExp("<(" + t + ")\\b[\\s\\S]*?<\\/\\1\\s*>", "gi"), " "); return t + " " + cate(y); }).join(", ") + `; citite ${V.parseaza(h, u.site).linkuri.length}`,
          "| cum arată:", (h.match(/<a\s[^>]*>/gi) || []).slice(20, 24).join(" ").slice(0, 500), "| comentarii:", (h.match(/<!--/g) || []).length, (h.match(/-->/g) || []).length);
      }
      console.log(`== ${u.j}/${u.slug} ${u.site} | scor ${inainte} -> ${scor} | ${r.pagini} pagini, ${Math.round((Date.now() - t0) / 1000)} s | în plus ${noi.length}, rămase ${(r.adanc || {}).raman || 0}${(r.adanc || {}).oprita ? " | a început să refuze" : ""}`);
      noi.forEach((id) => { const x = r.indicatori.find((y) => y.id === id); console.log(`   ${id} (${x.stare}): ${(x.dovezi || []).slice(0, 2).map(arata).join("  ||  ")}`); });
    } catch (e) { console.log(`== ${u.j}/${u.slug} ${u.site} | ${String(e.message || e).slice(0, 120)}`); }
  }
})();
