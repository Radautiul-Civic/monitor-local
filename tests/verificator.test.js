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

test("în ianuarie, bilanțul anului abia încheiat nu e cerut încă", () => {
  const b = { tip: "ultimii_ani", ani: 1 };
  assert.strictEqual(V.asteptat(b, new Date("2026-12-31T12:00")).an, 2025);
  assert.strictEqual(V.asteptat(b, new Date("2027-01-01T12:00")).an, 2025);
  assert.strictEqual(V.asteptat(b, new Date("2027-05-02T12:00")).an, 2026);
});

test("robots.txt: grupul potrivit, regula cea mai lungă, semnul invizibil de la început", () => {
  const r = V.robots("\ufeffUser-agent: *\nDisallow: /wp-admin/\nAllow: /wp-admin/admin-ajax.php\nDisallow: /*.zip$\n");
  assert.ok(r("https://x.ro/hotarari/"));
  assert.ok(!r("https://x.ro/wp-admin/a"));
  assert.ok(r("https://x.ro/wp-admin/admin-ajax.php"));
  assert.ok(!r("https://x.ro/a.zip") && r("https://x.ro/a.zip?x=1"));
  assert.ok(!V.robots("User-agent: *\nDisallow: /")("https://x.ro/"));
  assert.ok(V.robots("User-agent: Googlebot\nDisallow: /")("https://x.ro/"));
  assert.ok(V.robots("<html>404</html>")("https://x.ro/") && V.robots("")("https://x.ro/"));
});

test("cadrele și butoanele JavaScript se văd ca legături", () => {
  const p = V.parseaza(`<iframe src="/docs/buget-2026.pdf" title="Buget"></iframe><button onclick="window.open('/docs/raport-544.pdf')">Raport 544</button><a href="#" onclick="location.href='/pv/'">Procese-verbale</a><a href="#">Sus</a><iframe src="https://www.google.com/maps/embed?x"></iframe>`, "https://x.ro/");
  assert.deepStrictEqual(p.linkuri.map((l) => [l.url, l.text]), [["https://x.ro/docs/buget-2026.pdf", "Buget"], ["https://x.ro/docs/raport-544.pdf", "Raport 544"], ["https://x.ro/pv/", "Procese-verbale"]]);
});

test("a doua treaptă: confuziile din controlul notelor nu trec, iar nota dată înainte se strânge fără să se deschidă site-ul", () => {
  const O = V.compileaza(JSON.parse(JSON.stringify(OBLIGATII))), I = Object.fromEntries(O.indicatori.map((i) => [i.id, i]));
  const trece = (id, text, url) => V.potrivesteStrict(I[id], { text, url: "https://x.ro/" + (url || "a.pdf"), tip: "document" }) > 0;
  for (const [id, t, u] of [["urbanism", "Cerere pentru emiterea certificatului de urbanism"], ["urbanism", "F_A_04 (Autorizatie de construire,desfiintare)"], ["formular_cerere", "Formular cerere alocație de stat"], ["strategii", "Strategia de contractare iluminat II"],
    ["program", "Program de lucru autorecenzare 2021"], ["hcl", "Model proiect HCL aprobare SF"], ["organigrama", "HCL 22 – Organigrama Iluminat"], ["bilant", "Anexa-1-bilant-ter"], ["responsabil_544", "Comunicat sistare relatii cu publicul"], ["pv", "Proces verbal parcurgere etape de preemptiune"], ["petitii", "OG nr. 27 / 2002 privind reglementarea activităților de soluționare a petițiilor"]])
    assert.ok(!trece(id, t, u), id + ": " + t);
  for (const [id, t, u] of [["urbanism", "Lista certificatelor de urbanism eliberate în anul 2025"], ["formular_cerere", "Formular de solicitare", "legea-544/anexa_1.doc"], ["strategii", "Strategia de dezvoltare 2021-2027"], ["buget", "Buget local 2026", "proiecte/buget.pdf"],
    ["responsabil_544", "Responsabili Legea 544"], ["pv", "Procese verbale de sedinta"], ["executie", "Cont de executie - Venituri"]])
    assert.ok(trece(id, t, u), id + ": " + t);
  const r = V.evalueaza(JSON.parse(JSON.stringify(OBLIGATII)), [{ url: "https://x.ro/cerere.pdf", text: "Cerere certificat de urbanism 2026", tip: "document" }, { url: "https://x.ro/b.pdf", text: "Bilanț 2018", tip: "document" }, { url: "https://x.ro/b26.pdf", text: "Bilant ter 2026", tip: "document" }],
    { azi: new Date(AZI), url: "https://x.ro/", pagini: 1 });
  r.adanc = { gasite: ["urbanism", "bilant"], raman: 3 };
  const inainte = r.scor;
  assert.deepStrictEqual(V.strange(r, OBLIGATII), ["urbanism"]);
  const st = (id) => r.indicatori.find((i) => i.id === id);
  assert.strictEqual(st("urbanism").stare, "negasit"); assert.strictEqual(st("bilant").stare, "vechi"); assert.match(st("bilant").nota, /2018/);
  assert.ok(r.scor < inainte); assert.deepStrictEqual(r.adanc, { gasite: ["bilant"], raman: 4 });
  assert.deepStrictEqual(V.strange(r, OBLIGATII), []);
  const lege = { url: "https://descarcari.tntsoftware.ro/leg/ordonanta-nr-27-2002", text: "OG nr. 27/2002 privind petițiile", tip: "document" }, x = V.evalueaza(JSON.parse(JSON.stringify(OBLIGATII)), [lege], { azi: new Date(AZI), url: "https://x.ro/", pagini: 1 }).indicatori.find((i) => i.id === "petitii");
  assert.strictEqual(x.stare, "negasit", "textul legii nu e pagina de petiții");
  const p = r.indicatori.find((i) => i.id === "petitii"); p.stare = "gasit"; p.dovezi = [lege];
  assert.deepStrictEqual(V.strange(r, OBLIGATII), ["petitii"]);
});

test("site-urile făcute cu JavaScript: meniul din datele paginii și lista publică de articole", async () => {
  const nuxt = [["Reactive", 1], { slug: 2, model: 3, model_id: 4, name: 5 }, "buget-local-2026", "category", 12, "Buget local 2026", { slug: 7, title: 8 }, "raport-544", "Raport anual Legea 544", "/web/ro/content/declaratii-de-avere", { slug: 99 }];
  assert.deepStrictEqual(V.parseaza('<a href="/x">X</a><script type="application/json" id="__NUXT_DATA__" data-ssr="true">' + JSON.stringify(nuxt) + "</script>", "https://p.ro/").linkuri.map((l) => [l.url, l.text]),
    [["https://p.ro/x", "X"], ["https://p.ro/categories/12/view/buget-local-2026", "Buget local 2026"], ["https://p.ro/articles/raport-544", "Raport anual Legea 544"], ["https://p.ro/web/ro/content/declaratii-de-avere", "declaratii de avere"]]);
  assert.deepStrictEqual(V.parseaza('<script id="__NUXT_DATA__">[stricat</script>', "https://p.ro/").linkuri, []);
  const cerute = [], J = { "/api/categories?float=left": { categories: [{ slug: "consiliu", name: { ro: "Consiliul local" }, articles: [], children: [{ slug: "procese-verbale", name: { ro: "Procese-verbale" }, articles: [{ slug: "pv-2026", title: { ro: "Procese verbale 2026" } }, { slug: "casatorii", title: { ro: "Publicații" } }] }] }] },
    "/api/navigator-links": { navLinks: [{ url: "/ro/contact", name: { ro: "Contact" } }] }, "/api/articles/show?slug=pv-2026": { article: { media: [{ id: 7, name: "Proces verbal 12.11.2026", file_name: "PV 12.pdf", custom_properties: { original_id: 3 } }] } } };
  const ad = async (u) => { const c = new URL(u), k = c.pathname + c.search; cerute.push(k); return k === "/" ? { ok: true, status: 200, url: u, tip: "text/html", corp: '<title>P</title><script>window.routes={"articles.show":"api\\/articles\\/show"}</script>' } : J[k] ? { ok: true, status: 200, url: u, tip: "application/json", corp: JSON.stringify(J[k]) } : { ok: false, status: 404, url: u, tip: "text/html", corp: "" }; };
  const r = await V.scaneaza({ url: "https://p.ro/", obligatii: OBLIGATII, aduce: ad, azi: AZI });
  const pv = r.indicatori.find((i) => i.id === "pv");
  assert.strictEqual(pv.stare, "gasit"); assert.ok(pv.dovezi.some((d) => d.url === "https://p.ro/storage/3/PV%2012.pdf"));
  assert.ok(cerute.includes("/api/articles/show?slug=pv-2026") && !cerute.some((c) => /^\/ro\/(articol|category)/.test(c)));
});

test("429, prea multe cereri: așteptăm și mergem mai rar, nu renunțăm de la prima", async () => {
  let n = 0, deodata = 0, max = 0;
  const ad = async (u) => { const c = new URL(u).pathname; if (c === "/" && !n++) return { ok: false, status: 429, url: u, corp: "" }; deodata++; max = Math.max(max, deodata); await new Promise((g) => setTimeout(g, 2)); deodata--;
    return /^\/(p\d)?$/.test(c) ? { ok: true, status: 200, url: u, tip: "text/html", corp: "<title>x</title>" + [1, 2, 3, 4, 5, 6].map((i) => `<a href="/p${i}">Informații de interes public ${i}</a>`).join("") } : { ok: false, status: 404, url: u, corp: "" }; };
  const r = await V.scaneaza({ url: "https://x.ro/", obligatii: OBLIGATII, aduce: ad, azi: AZI, pauza429: 1, pauzaIncet: 5 });
  assert.ok(r.pagini >= 1); assert.ok(max <= 2, "cererile merg pe rând: " + max);
  await assert.rejects(V.scaneaza({ url: "https://x.ro/", obligatii: OBLIGATII, aduce: async (u) => ({ ok: false, status: 429, url: u, corp: "" }), azi: AZI, pauza429: 1, pauzaIncet: 1 }), /429/);
});

test("baza paginii scrisă scurt sau greșit nu pierde legăturile", () => {
  for (const [b, u] of [["/", "https://x.ro/p.php"], ["/ro/", "https://x.ro/ro/p.php"], ["http://", "https://x.ro/a/p.php"], ["https://y.ro/", "https://y.ro/p.php"]])
    assert.deepStrictEqual(V.parseaza(`<base href="${b}"><a href="p.php">P</a>`, "https://x.ro/a/b").linkuri.map((l) => l.url), [u], b);
});

test("monitorul oficial local pe alt site: spunem că nu am putut căuta acolo", () => {
  const P = V.parseaza('<a href="https://www.emol.ro/comuna-x-sv/">Monitorul oficial local</a>', "https://x.ro/").linkuri.map((l) => Object.assign({ tip: "link" }, l));
  const r = V.evalueaza(JSON.parse(JSON.stringify(OBLIGATII)), P, { azi: new Date(AZI), url: "https://x.ro/", pagini: 1 });
  assert.match(r.indicatori.find((i) => i.id === "pv").nota, /emol\.ro/);
  assert.strictEqual(r.indicatori.find((i) => i.id === "buget").nota, "");
});

test("a doua treaptă găsește ce stă pe pagini fără nume limpede; robots.txt se respectă", async () => {
  const cerute = [], P = {
    "/": '<title>Primăria X</title><a href="/diverse/">Diverse</a><a href="/ascuns/">Statutul comunei</a>',
    "/diverse/": '<title>Diverse</title><a href="/alte/">Altele</a>',
    "/alte/": '<title>Altele</title><a href="/d/c.pdf">Anunț concurs referent, relații cu publicul, informații de interes public</a><a href="/d/b.pdf">Bilanț 2018</a><a href="/d/bb.pdf">Bilanț</a><a href="/d/1.pdf">Proces-verbal al ședinței din 20.11.2026</a>',
    "/ascuns/": "<title>x</title>" };
  const ad = async (u) => { const c = new URL(u).pathname; cerute.push(c); if (c === "/robots.txt") return { ok: true, status: 200, url: u, tip: "text/plain", corp: "User-agent: *\nDisallow: /ascuns/" }; return P[c] ? { ok: true, status: 200, url: u, tip: "text/html", corp: P[c] } : { ok: false, status: 404, url: u, tip: "text/html", corp: "" }; };
  const st = (r) => r.indicatori.find((i) => i.id === "pv").stare;
  assert.strictEqual(st(await V.scaneaza({ url: "https://x.ro/", obligatii: OBLIGATII, aduce: ad, azi: AZI })), "negasit");
  const r = await V.scaneaza({ url: "https://x.ro/", obligatii: OBLIGATII, aduce: ad, azi: AZI, adanc: true });
  assert.strictEqual(st(r), "gasit");
  assert.deepStrictEqual(r.adanc.gasite, ["pv", "bilant", "concursuri"]);
  assert.strictEqual(r.indicatori.find((i) => i.id === "responsabil_544").stare, "negasit", "anunțul de angajare nu e numirea responsabilului");
  assert.strictEqual(r.indicatori.find((i) => i.id === "bilant").stare, "vechi", "la a doua treaptă, un document fără an nu face la zi unul vechi");
  assert.ok(!cerute.includes("/ascuns/"));
  await assert.rejects(V.scaneaza({ url: "https://x.ro/", obligatii: OBLIGATII, aduce: async (u) => ({ ok: true, status: 200, url: u, tip: "text/plain", corp: "User-agent: *\nDisallow: /" }), azi: AZI }), /robots/);
});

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
