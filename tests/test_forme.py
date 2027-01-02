"""Formele de publicare găsite la 30.12.2026 (fără rețea): mutarea imediată, butoanele, datele paginii, tabelele cerute, listele din script, registrele din cadre."""
import json

from monitor_colector import forme as F, national as N, registre as R


def col(nume="X", site="https://x.ro/", ses=None):
    return N.Colectare({"slug": "x", "nume": nume, "tip": "comună", "judet": "Y", "site": site}, ses=ses or object())


class Raspuns:
    def __init__(self, x):
        self.x, self.text, self.status_code, self.encoding = x, x if isinstance(x, str) else json.dumps(x), 200, "utf-8"

    def json(self):
        return self.x

    def raise_for_status(self):
        pass


class Ses:
    """Răspunde cu ce i s-a dat, după o parte din adresă."""
    delay = 0

    def __init__(self, pagini):
        self.pagini, self.s, self.cookies, self.cereri = pagini, self, {"XSRF-TOKEN": "z"}, []

    def _da(self, u, p=None):
        self.cereri.append((u, p))
        x = next((v for k, v in self.pagini.items() if k in u), None)
        return Raspuns(x(p) if callable(x) else x)

    def get(self, u, params=None, **k):
        return self._da(u, params)

    def post(self, u, data=None, json=None, **k):
        return self._da(u, data or json)

    def html(self, u):
        return self._da(u).text


def test_mutarea_si_butoanele():
    h = '<html><head><meta http-equiv="refresh" content="0; url=/ro/"></head><p><a href="/ro/">Despre comună</a></p></html>'
    assert F.mutare(h, "https://x.ro/") == "https://x.ro/ro/" and F.mutare("<meta charset=utf-8>", "https://x.ro/") is None
    h = """<div onclick="window.location.href='ari2_5311-hotarari_consiliul_local_x_iasi_2024.html';">Vezi</div><button onclick="location.href = &quot;/contact&quot;">c</button>"""
    assert F.butoane(h, "https://x.ro/ari1_347.html")[0] == ("https://x.ro/ari2_5311-hotarari_consiliul_local_x_iasi_2024.html", "hotarari consiliul local x iasi 2024")
    c = col()
    for a, t in F.butoane(h, "https://x.ro/ari1_347.html"):
        c.link(a, t, "", "", "Hotărâri", None, True)
    assert [x[2] for x in c.coada] == ["https://x.ro/ari2_5311-hotarari_consiliul_local_x_iasi_2024.html"]


def test_documentul_pancarpatica():
    c = col()
    u = "https://x.ro/ari_afisare_document.php?document="
    c.link(u + "1", "Hot.6/31.01.2024 -privind retragerea dreptului de folosință", "Hotărâri Consiliul Local X ,2024", "Hotărâri Consiliul Local X ,2024 Hot. privind altceva " + "y" * 400, "", 2024, True)
    c.link(u + "2", "Hot. privind aprobarea indicatorilor", "Hotărâri Consiliul Local X ,2024", "", "", 2024, True)
    assert list(c.hcl) == [(2024, 6)] and c.hcl[(2024, 6)]["data"] == "2024-01-31" and not c.coada


def test_datele_paginii_nuxt():
    L = [{"a": 1}, {"slug": 2, "model": 3, "model_id": 4, "name": 5}, "hotarari-consiliul-local", "category", 14, "Hotărâri Consiliul Local",
         {"slug": 7, "title": 8, "id": 4}, "hotarari-consiliul-local-2026", "Hotărâri Consiliul Local 2026",
         {"slug": 10, "model": 11, "model_id": 4, "name": 12}, "hotarari-ale-bec", "category", "Hotărâri ale BEC",
         "https://www.x.ro/ro/monitor-oficial", "/ro/monitor-oficial/hotararile-autoritatii-deliberative", "/ro/monitor-oficial/hotararile-autoritatii-deliberative/232"]
    h = f'<script type="application/json" id="__NUXT_DATA__">{json.dumps(L)}</script>'
    assert [a for a, _ in F.nuxt(h, "https://www.x.ro/")] == ["https://www.x.ro/categories/14/view/hotarari-consiliul-local", "https://www.x.ro/articles/hotarari-consiliul-local-2026",
                                                             "https://www.x.ro/ro/monitor-oficial", "https://www.x.ro/ro/monitor-oficial/hotararile-autoritatii-deliberative"]
    assert F.nuxt("<p>nimic</p>", "https://x.ro/") == []


def test_tabelul_cerut_de_pagina():
    u = "https://x.ro/consiliul-local/hotarari-consiliu"
    h = '<table></table><script>$("#t").DataTable({"serverSide":true,"ajax":{"url":"https:\\/\\/x.ro\\/consiliul-local\\/hotarari-consiliu","type":"GET"},"columns":[{"data":"id"},{"data":"title"}]})</script>'
    s = Ses({"/consiliul-local/": {"data": [{"title": "HOTARAREA NR. 37 din 22.10.2026 - privind aprobarea Regulamentului", "file": '<a href="https:/x.ro/storage/a.pdf">a</a>', "date": "22-10-2026", "category": "Hotărâri ale Consiliului Local"},
                                            {"title": "Hotararea nr. 4 privind bugetul", "file": "/storage/b.pdf", "date": "11-02-2025", "category": "Hotărâri"},
                                            {"title": "Hotararea nr. 9 din 1.02.2025", "file": "/storage/c.pdf", "date": "01-02-2025", "category": "Proiecte de hotărâri"}]}})
    c = col(ses=s)
    c.permis = lambda a: True
    assert c.forme_ascunse(h, u, "X", None) == 1   # „nr. 4”, fără an în titlu: coloana cu data poate fi a urcării
    assert {k: (x["data"], x["url"]) for k, x in c.hcl.items()} == {(2026, 37): ("2026-10-22", "https://x.ro/storage/a.pdf")}
    assert F.randuri_tabel_cerut(s, h.replace("x.ro", "y.ro"), u, lambda a: True) == []   # doar de pe același site


def test_api_documente():
    u = "https://x.ro/consiliul-local/hotarari-consiliu-local"
    s = Ses({"/api/documente/": {"data": [{"titlu": "HCL 98 privind aprobarea Rețelei Școlare pentru anul școlar 2024-2025", "an": 2023, "document": "HCL_98_01.pdf"},
                                          {"titlu": "Hotărâre a Consiliului Local nr. 65 din 25.11.2026 privind bugetul", "an": 2026, "document": "HCL_65.pdf"}]}})
    c = col(ses=s)
    c.permis = lambda a: True
    assert c.forme_ascunse("<h3>Hotarâri ale Consiliului Local - Ultimele documente încărcate</h3><table><tr><th>Nr</th></tr></table>", u, "X", None) == 2
    assert c.hcl[(2023, 98)]["url"] == "https://x.ro/Documente/2023/hotarari-consiliu-local/HCL_98_01.pdf" and c.hcl[(2026, 65)]["data"] == "2026-11-25"


def test_lista_din_script():
    c = col()
    h = """<script>const F = ["hotararea-nr.-1-privind-aprobarea-asigurarii.pdf", "hotararea-nr.-62-privind-revocarea-hcl-nr-20-din-04-12.2024.pdf", "hotararea-nr.-3-privind-x.pdf"]</script>"""
    assert c.forme_ascunse(h, "https://x.ro/hotararile-consiliului-local-2025.html", "Primaria", 2025) == 3
    assert set(c.hcl) == {(2025, 1), (2025, 62), (2025, 3)} and c.hcl[(2025, 1)]["url"].startswith("https://x.ro/hotararile-consiliului-local-2025.html#hotararea-nr")


def test_legaturile_din_alt_cont_si_hcl_scurt():
    c = col()
    c.link("https://rasnovbv-my.sharepoint.com/:b:/g/personal/x", "HCL 73 din 27.04.2026", "", "HCL 73 din 27.04.2026 08.05.2026", "Hotărâri", None, True)
    c.link("https://drive.google.com/file/d/a/view", "HCL 53 din 18.12.2018", "", "HCL Nr. 44 / 29.08.2019 privind modificarea HCL 53 din 18.12.2018", "Hotărâri", None, True)
    c.link("https://drive.google.com/file/d/abc/view", "click aici", "", "click aici pentru HCL 5 din 2.03.2026", "Hotărâri", None, True)
    c.link("https://x.ro/hcl/hcl-nr11", "HCL nr.11", "", "31/01/2020 HCL nr.11", "Hotărâri", None, True)
    c.link("https://x.ro/hcl/hcl-nr12", "HCL nr.12", "", "17/02/2020 HCL nr.12", "Hotărâri", None, True)
    c.link("https://x.ro/hcl/hcl-nr80", "HCL nr.80", "", "10/01/2021 HCL nr.80", "Hotărâri", None, True)   # urcată în ianuarie: poate fi din decembrie
    assert {k: x["data"] for k, x in c.hcl.items()} == {(2026, 73): "2026-04-27", (2019, 44): "2019-08-29", (2020, 11): None, (2020, 12): None}


def test_hotararile_biroului_electoral_nu_intra():
    c = col()
    c.link("https://x.ro/a.pdf", "Hotărârea nr. 5 din 12.05.2024", "", "", "Alegeri locale 2024", None, True)
    c.link("https://x.ro/b.pdf", "Hotărârea nr. 6 din 12.05.2024", "Biroul electoral de circumscripție", "", "", None, True)
    assert not c.hcl


def test_adresele_noi(monkeypatch):
    g, i = {}, {}
    monkeypatch.setattr(R.prin_browser, "exista", lambda: False)   # fără browser pe mașină, edigitalizare nu se încearcă
    R.cauta("""<iframe src="https://primarii.aqpa.ro/hcl/formulare/list1.php?ic=GY~A6iw"></iframe><a href="https://sag.cityon.ro/MonitorulOficialLocal/DispozitiileAutoritatiiExecutive">d</a>
        <iframe src="https://app.primaria-v.ro/_Extern/listaHotarari.aspx?ID=899b-3"></iframe><iframe src="https://app.citymanager.online/_Extern/listaHotarari.aspx?ID=1-2"></iframe>
        <iframe src="https://www.emitent.ro/imitucitiu/site_shared/module.php?mod=monitor_hcl&amp;pag=hcl&amp;n=primaria_m&amp;an=2026&amp;g=15&amp;t=1"></iframe><a href="https://mol.edigitalizare.ro/TazlauNT">m</a>""", g, i)
    assert g == {"https://primarii.aqpa.ro/hcl/formulare/list1.php?ic=GY~A6iw": "aqpa", "https://sag.cityon.ro": "cityon",
                 "https://www.emitent.ro/imitucitiu/site_shared/module.php?mod=monitor_hcl&pag=hcl&n=primaria_m&g=15": "emitent"}
    assert i == {"app.primaria-v.ro": "https://app.primaria-v.ro/_Extern/listaHotarari.aspx?ID=899b-3", "citymanager.online": "https://app.citymanager.online/_Extern/listaHotarari.aspx?ID=1-2", "mol.edigitalizare.ro": "https://mol.edigitalizare.ro/TazlauNT"}


def test_aqpa():
    lista = "<div class='cap_tab'>Registru<br><span>Com.Diosig (BH)</span></div><input type='hidden' id='idd' value='GY~A'><input type='hidden' id='pag_tot8' value='2'/>"
    pag = """<h3 class='den_hcl'>&#350;edin&#355;&#259; extraordinar&#259; <i>30 Octombrie 2026</i></h3><div><p><a  href='../doc/386_K.pdf' target='_blank'><img src='../image/pdf16.gif'/> H.C.L. nr. 90</a><br>
        <b>&#8222;HCL privind aprobarea finalizarii proiectului&#8223;</b></p><p><a href='../doc/386_G.pdf'>Anexa H.C.L.</a><br><b>„Anexa la HCL 90”</b></p></div>"""
    s = Ses({"list1.php": lista, "hcl.php": lambda p: pag if p["p"] == 1 else ""})
    a = "https://primarii.aqpa.ro/hcl/formulare/list1.php?ic=GY~A"
    assert R.aqpa(s, a, lambda u: True, "2026-12-30", N.hotarare, 9e12, "Diosig") == [[90, 2026, "2026-10-30", "Hotărârea nr. 90/2026 privind aprobarea finalizarii proiectului", "https://primarii.aqpa.ro/hcl/doc/386_K.pdf"]]
    try:
        R.aqpa(s, a, lambda u: True, "2026-12-30", N.hotarare, 9e12, "Pomezeu")
        assert False
    except ValueError:
        pass


def test_cityon():
    x = {"titlu": "HCL 8/20.03.2026 privind însușirea", "numar": 8, "data": "2026-03-20T00:00:00", "stareDocumentText": "Nespecificat"}
    s = Ses({"RegistruHotarari": lambda p: {"result": {"items": [x] if p and p["an"] == "2026" else []}} if p else "<p>x</p>"})
    b = "https://strugari.cityon.ro/MonitorulOficialLocal/RegistruHotarari"
    assert R.cityon(s, "https://strugari.cityon.ro", lambda u: True, "2026-12-30", N.hotarare, 9e12, "Strugari") == [[8, 2026, "2026-03-20", "HCL 8/20.03.2026 privind însușirea", b + "#hcl-8-2026"]]
    assert R.rand_cityon(dict(x, stareDocumentText="Respins"), b, "2026-12-30") is None


def test_emitent():
    h = """<table><tr><td>HCL 66/08-12-2026 privind aprobarea Devizului general <a href="https://www.emitent.ro/filep.php?g=1&fis=HCL+DEVIZ.pdf&aan=2026"></a> <a href="https://www.emitent.ro/filep.php?g=1&fis=Anexa+7.pdf&aan=2026"></a></td></tr>
        <tr><td>Anexa la ceva <a href="https://www.emitent.ro/filep.php?g=1&fis=x.pdf"></a></td></tr></table>"""
    a = "https://www.emitent.ro/imitucitiu/site_shared/module.php?mod=monitor_hcl&n=primaria_mahmudia"
    L = R.emitent(Ses({"an=2026": h, "an=": "<p></p>"}), a, lambda u: True, "2026-12-30", N.hotarare, 9e12, "Mahmudia")
    assert L == [[66, 2026, "2026-12-08", "HCL 66/08-12-2026 privind aprobarea Devizului general", "https://www.emitent.ro/filep.php?g=1&fis=HCL+DEVIZ.pdf&aan=2026"]]


def test_anul_altui_act_nu_e_al_hotararii():
    h = N.hotarare
    assert h(("HCL 4 privind aprobarea planului de lucrări în aplicarea Legii nr.416.2001",), 2020) == (4, 2020, None)
    assert h(("Hotararea nr. 8 pentru modificarea Anexei la HCL nr. 12 din 2019",)) is None
    assert h(("Hotărârea nr. 8 privind bugetul pe anul 2024",)) == (8, 2024, None)
    assert h(("Registrul HCL nr.21-27/28.05.2026",)) is None and h(("HCL 1-10 2016",)) is None
    assert h(("HCL 13-30.04.2026",)) == (13, 2026, "2026-04-30")


def test_titlurile_curate():
    assert N.titlu_bun("Hotărârea nr. 37-2026- privind rectificare de buget.pdf", "", "") == "Hotărârea nr. 37-2026- privind rectificare de buget"
    c = col()
    c.link("https://x.ro/get-file?id=1", "hotararea-nr-49-din-2020", "", "49 31.08.2020 hotararea-nr-49-din-2020", "Hotărâri", None, True)
    c.link("https://d.net/HCL-5.pdf", "HCL 5/2020", "", "ÎnapoiAcasă Hotărâri Consiliul Local 16 ianuarie 2020 1 min citire", "Hotărâri", None, True)
    assert c.hcl[(2020, 49)]["data"] is None and c.hcl[(2020, 49)]["titlu"] == "hotararea nr 49 din 2020" and "Acas" not in c.hcl[(2020, 5)]["titlu"]
    p = "<h3>Ședință ordinară <i>21 Decembrie 2020</i></h3><a href='../doc/a.pdf'>H.C.L. nr. 1</a><br><b>„HCL 62 impozite‟</b><p><a href='../doc/b.pdf'>H.C.L. nr. 81</a><br><b>„HCL 81 privind documentația‟ |#| Pag. 1 ... 5 , 6</b>"
    assert R.randuri_aqpa(p, "https://primarii.aqpa.ro/hcl/formulare/hcl.php", "2026-12-30") == [[81, 2020, "2020-12-21", "Hotărârea nr. 81/2020 privind documentația", "https://primarii.aqpa.ro/hcl/doc/b.pdf"]]


def test_robots_cu_semn_invizibil():
    """app.primaria-vetel-hd.ro (30.12.2026): „User-agent: *, Disallow: /”, dar cu BOM în față; interdicția se pierdea."""
    from urllib.robotparser import RobotFileParser
    from monitor_colector.alte_orase import randuri_robots
    for t in ("\ufeffUser-agent: *\nDisallow: /", "ï»¿User-agent: *\r\nDisallow: /", "User-agent: *\nDisallow: /"):
        rb = RobotFileParser()
        rb.parse(randuri_robots(t))
        assert not rb.can_fetch("X", "https://x.ro/_Extern/lista.aspx"), t
    assert randuri_robots("<!doctype html><html>nu există</html>") == [] == randuri_robots(None)


def test_lista_publica_a_site_urilor_goale():
    """Culciu, Ardud (1.01.2027): pagina vine goală și își cere documentele de la /api; intră hotărârile, nu anunțurile de căsătorie."""
    from monitor_colector import forme
    assert forme.are_lista_publica('<script>window.routes = {"articles.show":"api\\/articles\\/show"}</script>') and not forme.are_lista_publica("<a href='/hotarari'>")
    cerute = []
    R = {"/api/categories?float=left": {"categories": [{"slug": "primaria", "name": {"ro": "Primăria"}, "articles": [], "children": [{"slug": "stare-civila", "name": {"ro": "Stare civilă"}, "articles": [{"slug": "publicatie-x", "title": {"ro": "Publicație"}}]}]},
                                                       {"slug": "consiliul-local", "name": {"ro": "Consiliul Local"}, "children": [{"slug": "hotarari-consiliul-local", "name": {"ro": "Hotărâri"}, "articles": [
                                                           {"slug": "hotarari-2024", "title": {"ro": "Hotărâri 2024"}}, {"slug": "hotarari-2025", "title": {"ro": "Hotărâri 2025"}}]}]}]},
         "/api/navigator-links": {"navLinks": [{"url": "https://x.mol-uat.ro/assets/registru"}]},
         "/api/articles/show?slug=hotarari-2025": {"article": {"media": [{"id": 7, "name": "Hotărârea nr. 40 din 29.12.2025 privind impozitele", "file_name": "H 40.pdf", "custom_properties": {"number": 1}},
                                                                        {"id": 8, "name": "Hotărârea nr. 39", "file_name": "H39.pdf", "custom_properties": {"original_id": 3}}]}}}

    def ia(cale):
        cerute.append(cale)
        return R.get(cale)
    L, text = forme.lista_publica(ia, "https://primaria.ro/", lambda: False)
    assert [x[0] for x in L] == ["https://primaria.ro/storage/7/H%2040.pdf", "https://primaria.ro/storage/3/H39.pdf"] and L[0][2] == "Hotărâri 2025"
    assert "mol-uat.ro" in text and not any("publicatie" in c for c in cerute) and cerute.index("/api/articles/show?slug=hotarari-2025") < cerute.index("/api/articles/show?slug=hotarari-2024")


def test_hotararile_altora_nu_trec_drept_locale():
    from monitor_colector import national as n
    assert not n.hotarare(("Hotararea nr. 1.154 din 2022 pentru aprobarea Normelor metodologice",)) and not n.hotarare(("Hotararea nr.4 privind stabilirea unor masuri pentru limitarea si prevenirea raspandirii virusului COVID-19 13.10.2020",))
    assert not n.hotarare(("P HCL nr. 22 din 20.02.2025",)) and n.hotarare(("HCL nr. 22 din 20.02.2025",)) == (22, 2025, "2025-02-20")


def test_numarul_inaintea_sau_in_numele_fisierului():
    from monitor_colector.national import hotarare
    assert hotarare(("4.-HCL-cotizatie-EURO-APA.odt",), 2026) == (4, 2026, None)
    assert hotarare(("4. HCL privind cotizatia",), 2026) is None and hotarare(("7.2.-Anexa-PROGRAM.odt",), 2026) is None   # un rând de listă își numără rândurile, nu hotărârile
