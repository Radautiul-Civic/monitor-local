// Testele verificatorului de transparență (motor.js): node --test tests/
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const V = require("../site_accessinfo/verifica/motor.js");
const { aduce } = require("../tools/verifica_site.js");

const OBLIGATII = JSON.parse(fs.readFileSync(path.join(__dirname, "../site_accessinfo/verifica/obligatii.json"), "utf8"));
const AZI = "2026-12-16";

// un site de primărie simulat: meniu cu Monitorul Oficial Local, informații de interes public, contact
const SITE = {
  "/": `<html><head><title>Primăria Orașului Test</title></head><body><nav><ul>
    <li><a href="/mol/">Monitorul Oficial Local</a><ul>
      <li><a href="/mol/statut/">Statutul unității administrativ-teritoriale</a></li>
      <li><a href="/hcl/">Hotărârile autorității deliberative</a></li>
      <li><a href="/dispozitii/">Dispozițiile autorității executive</a></li>
      <li><a href="/mol/financiare/">Documente și informații financiare</a></li></ul></li>
    <li><a href="/informatii/">Informații de interes public</a></li>
    <li><a href="/contact/">Contact</a></li>
    <li><a href="https://www.facebook.com/primaria">Facebook</a></li></ul></nav>
    <p>Program cu publicul: luni-vineri 8-16</p></body></html>`,
  "/hcl/": `<html><head><title>Hotărâri</title></head><body><h2>Hotărâri 2026</h2>
    <a href="/wp-content/uploads/2026/11/HCL-nr-120-din-27.11.2026.pdf">HCL nr. 120/2026</a>
    <a href="/registru-hcl/">Registrul pentru evidența hotărârilor</a></body></html>`,
  "/informatii/": `<html><head><title>Informații de interes public</title></head><body>
    <a href="/docs/raport-544-2024.pdf">Raport privind aplicarea Legii 544/2001 - anul 2024</a>
    <a href="/docs/buletin-2026.pdf">Buletin informativ 2026</a>
    <a href="/docs/cerere.docx">Formular cerere informații de interes public</a>
    <a href="/docs/reclamatie.docx">Reclamație administrativă</a>
    <a href="/docs/venituri-salariale-30.09.2026.xlsx">Venituri salariale la 30.09.2026</a>
    <a href="/docs/organigrama-2026.pdf">Organigrama 2026</a>
    <a href="/docs/buget-2026.pdf">Bugetul local 2026</a></body></html>`,
  "/contact/": `<html><head><title>Contact</title></head><body><h1>Contact</h1>
    <a href="mailto:registratura@primaria-test.ro">registratura@primaria-test.ro</a> Tel. 0230 000 000</body></html>`,
};

function server() {
  return new Promise((ok) => {
    const s = http.createServer((req, res) => {
      const p = req.url.split("?")[0];
      if (SITE[p]) { res.writeHead(200, { "content-type": "text/html; charset=utf-8" }); res.end(SITE[p]); return; }
      if (p.endsWith("/") && SITE[p.replace(/\/$/, "")]) { res.writeHead(200, { "content-type": "text/html" }); res.end(SITE[p.replace(/\/$/, "")]); return; }
      res.writeHead(404, { "content-type": "text/html" }); res.end("<html><title>Nu există</title></html>");
    });
    s.listen(0, "127.0.0.1", () => ok(s));
  });
}

test("normalizarea textului scoate diacriticele și semnele", () => {
  assert.strictEqual(V.norm("Legea nr. 52/2003 privind Transparența"), "legea nr 52 2003 privind transparenta");
  assert.strictEqual(V.norm("Hotărârea Ș ș ţ"), "hotararea s s t");
});

test("anul așteptat ține cont de termene", () => {
  const d = new Date("2026-12-16");
  assert.strictEqual(V.asteptat({ tip: "an_curent" }, d).an, 2026);
  assert.strictEqual(V.asteptat({ tip: "an_curent" }, new Date("2026-01-20")).an, 2025);
  assert.strictEqual(V.asteptat({ tip: "an_anterior", termen: "04-30" }, d).an, 2025);
  assert.strictEqual(V.asteptat({ tip: "an_anterior", termen: "04-30" }, new Date("2026-03-01")).an, 2024);
  assert.deepStrictEqual(V.asteptat({ tip: "semestrial" }, d), { an: 2026, termen: "30 septembrie 2026" });
  assert.deepStrictEqual(V.asteptat({ tip: "semestrial" }, new Date("2026-02-01")), { an: 2025, termen: "30 septembrie 2025" });
});

test("linkurile din meniu primesc contextul meniului părinte", () => {
  const p = V.parseaza(SITE["/"], "https://primaria-test.ro/");
  const h = p.linkuri.find((l) => l.url.endsWith("/hcl/"));
  assert.match(h.ctx, /Monitorul Oficial Local/);
});

test("scanarea unui site simulat", async () => {
  const s = await server();
  const url = `http://127.0.0.1:${s.address().port}/`;
  try {
    const r = await V.scaneaza({ url, obligatii: OBLIGATII, aduce, azi: AZI });
    const st = Object.fromEntries(r.indicatori.map((i) => [i.id, i.stare]));
    assert.strictEqual(st.mol, "gasit");
    assert.strictEqual(st.mol_statut, "gasit");
    assert.strictEqual(st.hcl, "gasit");
    assert.strictEqual(st.registru_hcl, "gasit");
    assert.strictEqual(st.raport_544, "vechi", "raportul pe 2024 e vechi în decembrie 2026");
    assert.strictEqual(st.salarii, "gasit");
    assert.strictEqual(st.date_deschise, "gasit", "lista de salarii e XLSX");
    assert.strictEqual(st.contact, "gasit");
    assert.strictEqual(st.pv, "negasit");
    assert.strictEqual(st.https, "negasit");
    assert.ok(r.scor > 0 && r.scor < 100, "scor " + r.scor);
    assert.ok(r.pagini >= 4);

    // corecțiile cetățeanului schimbă scorul
    const inainte = r.scor;
    V.calculeaza(r, { pv: "gasit" });
    assert.ok(r.scor > inainte);
    V.calculeaza(r, {});

    // petiția cere doar ce lipsește, cu anul potrivit
    const p = V.petitie(r, OBLIGATII, null, { nume: "Ion Popescu", email: "ion@example.ro", data: "16.12.2026" });
    const tot = p.puncte.map((z) => z.elemente.join(" ")).join(" ");
    assert.match(tot, /procesele-verbale ale ședințelor consiliului local din anul 2026/);
    assert.match(tot, /Legii nr\. 544\/2001 pentru anul 2025/);
    assert.doesNotMatch(tot, /statutul unității/);
    assert.doesNotMatch(tot, /declarațiile de avere/i);
  } finally {
    s.close();
  }
});

test("termenele de după cerere", () => {
  const t = V.termene({ inregistrare: "2026-12-01" });
  assert.strictEqual(V.zi(t.raspuns), "11.12.2026");
  assert.strictEqual(V.zi(t.reclamatie), "10.01.2027");
  assert.strictEqual(V.zi(t.plangere), "10.01.2027");
  const p = V.termene({ inregistrare: "01.12.2026", prelungit: true, situatie: "refuz", raspuns: "2026-12-20" });
  assert.strictEqual(V.zi(p.raspuns), "31.12.2026");
  assert.strictEqual(V.zi(p.reclamatie), "19.01.2027");
  assert.strictEqual(V.zi(p.plangere), "30.01.2027");
});

test("reclamația și plângerea folosesc aceleași puncte ca petiția", () => {
  const raport = V.evalueaza(V.compileaza(JSON.parse(JSON.stringify(OBLIGATII))), [], { azi: new Date(AZI), url: "https://primaria-test.ro/", pagini: 1 });
  const d = { nume: "Ion Popescu", adresa: "Rădăuți", email: "ion@example.ro", inregistrare: "2026-12-01", nrInreg: "1234", situatie: "tacit", tribunal: "Tribunalul Suceava", parat: "UAT Municipiul Test, prin Primar" };
  const r = V.textDin(V.reclamatie(raport, OBLIGATII, ["pv", "raport_544"], d));
  assert.match(r, /art\. 21 alin\. \(2\)/);
  assert.match(r, /refuzului tacit/);
  assert.match(r, /a expirat la data de 11\.12\.2026/);
  assert.match(r, /procesele-verbale/);
  assert.doesNotMatch(r, /statutul/);
  const p = V.textDin(V.plangere(raport, OBLIGATII, ["pv"], d));
  assert.match(p, /Tribunalul Suceava - Secția de contencios administrativ și fiscal/);
  assert.match(p, /scutită de taxa judiciară de timbru/);
  assert.match(p, /Tribunalului Suceava/);
  assert.match(p, /cu nr\. 1234 din data de 01\.12\.2026/);
});

// o comună care pune hotărârile pe site în loturi, fără numere, și nu anunță toate ședințele
const COMUNA = {
  "/": `<html><head><title>Primăria Comunei Test</title></head><body><nav><ul>
    <li><a href="/mol">Monitorul Oficial Local</a><ul>
      <li><a href="/posts/hotarari-autoritati-deliberative">Hotărârile autorității deliberative</a></li></ul></li>
    <li><a href="/posts/proiecte-sedinte">Proiecte ședințe</a></li></ul></nav></body></html>`,
  "/posts/hotarari-autoritati-deliberative": `<html><head><title>Hotărârile autorității deliberative</title></head><body>
    <a href="/posts/hotarari-autoritati-deliberative?an=2026">2026</a> <a href="/posts/hotarari-autoritati-deliberative?an=2025">2025</a></body></html>`,
  "/posts/hotarari-autoritati-deliberative?an=2026": `<html><head><title>Hotărârile autorității deliberative 2026</title></head><body>
    <h3>Ședința ordinară, ianuarie 2026 (10.03.2026)</h3><a href="/uploads/1/HCL-nr-1-2026.pdf">HCL nr. 1/2026 buget</a><a href="/uploads/2/HCL-nr-2-2026.pdf">HCL nr. 2/2026 taxe</a>
    <h3>Ședința ordinară, februarie 2026 (10.03.2026)</h3><a href="/uploads/3/HCL-nr-3-2026.pdf">HCL nr. 3/2026</a><a href="/uploads/5/HCL-nr-5-2026.pdf">HCL nr. 5/2026</a>
    <h3>Ședința ordinară, iunie 2026 (04.11.2026)</h3><a href="/uploads/6/HCL-nr-6-2026.pdf">HCL nr. 6/2026</a>
    <h3>Ședința ordinară, septembrie 2026 (04.11.2026)</h3><a href="/uploads/7/HCL-nr-7-2026.pdf">HCL nr. 7/2026</a><a href="/uploads/9/HCL-nr-9-2026.pdf">HCL nr. 9/2026</a>
    <h3>Ședința ordinară, octombrie 2026 (04.11.2026)</h3><a href="/uploads/10/HCL-nr-10-2026.pdf">HCL nr. 10/2026</a><a href="/uploads/11/HCL-nr-11-2026.pdf">HCL nr. 11/2026</a><a href="/uploads/12/HCL-nr-12-2026.pdf">HCL nr. 12/2026</a></body></html>`,
  "/posts/proiecte-sedinte": `<html><head><title>Proiecte ședințe</title></head><body>
    <a href="/uploads/20/convocare.pdf">Dispoziție convocare ședință ordinară 28.01.2026</a>
    <a href="/uploads/21/convocare.pdf">Dispoziție convocare ședință ordinară 25.02.2026</a></body></html>`,
};

test("completitudinea: hotărâri lipsă, luni fără hotărâri, ședințe neanunțate, publicare târzie", async () => {
  const s = await new Promise((ok) => { const x = http.createServer((req, res) => {
    const k = req.url; if (COMUNA[k]) { res.writeHead(200, { "content-type": "text/html; charset=utf-8" }); res.end(COMUNA[k]); return; }
    res.writeHead(404, { "content-type": "text/html" }); res.end("<title>404</title>"); }); x.listen(0, "127.0.0.1", () => ok(x)); });
  try {
    const r = await V.scaneaza({ url: `http://127.0.0.1:${s.address().port}/`, obligatii: OBLIGATII, aduce, azi: AZI });
    const C = r.completitudine, z = C.hcl.ani[2026];
    assert.deepStrictEqual(z.lipsa, [4, 8]);
    // doar golurile dintre prima și ultima lună găsită (ianuarie-octombrie), nu și noiembrie
    assert.deepStrictEqual(z.luni_lipsa, [3, 4, 5, 7, 8], JSON.stringify(z));
    assert.ok(C.hcl.intarzieri.some((x) => x.sedinta === "iunie 2026" && x.publicat === "04.11.2026"));
    assert.deepStrictEqual(C.ordine.luni_fara.map((x) => x.luna), [6, 9, 10]);
    const h = r.indicatori.find((i) => i.id === "hcl"), o = r.indicatori.find((i) => i.id === "ordine_zi");
    assert.strictEqual(h.stare, "partial");
    assert.match(h.nota, /lipsesc nr\. 4, 8/);
    assert.match(h.nota, /au apărut la 04\.11\.2026/);
    assert.strictEqual(o.stare, "partial");
    const p = V.petitie(r, OBLIGATII, null, {});
    const tot = p.puncte.map((x) => x.elemente.join(" ")).join(" ");
    assert.match(tot, /hotărârile nr\. 4, 8 din 2026/);
    assert.match(tot, /ordinii de zi pentru ședințele consiliului local din lunile iunie, septembrie, octombrie 2026/);
  } finally { s.close(); }
});

test("completitudinea nu acuză: titluri fără număr la început, date ale hotărârilor citate", async () => {
  let li = "";
  for (let k = 1; k <= 12; k++) li += `<li><a href="/wp-content/uploads/2026/hotarare-privind-aprobarea-${k}.pdf">Hotărâre privind aprobarea documentației ${k}</a></li>`;
  for (let k = 13; k <= 40; k++) li += `<li><a href="/wp-content/uploads/2026/hcl-${k}-2026.pdf">HCL nr. ${k}/2026 privind modificarea HCL nr. 8/19.01.2026</a></li>`;
  const SITE = { "/": `<html><body><nav><a href="/registrul-hotararilor/">Hotărâri adoptate</a></nav></body></html>`,
    "/registrul-hotararilor/": `<html><body><h2>Registrul pentru evidența hotărârilor autorității deliberative 2026</h2><ul>${li}</ul></body></html>` };
  const s = await new Promise((ok) => { const x = http.createServer((req, res) => {
    if (SITE[req.url]) { res.writeHead(200, { "content-type": "text/html; charset=utf-8" }); res.end(SITE[req.url]); return; }
    res.writeHead(404, { "content-type": "text/html" }); res.end("<title>404</title>"); }); x.listen(0, "127.0.0.1", () => ok(x)); });
  try {
    const r = await V.scaneaza({ url: `http://127.0.0.1:${s.address().port}/`, obligatii: OBLIGATII, aduce, azi: AZI });
    const z = r.completitudine.hcl.ani[2026];
    assert.ok(!z.lipsa, JSON.stringify(z));
    assert.ok(!z.luni_lipsa, JSON.stringify(z));
  } finally { s.close(); }
});
