"""Monitorul oficial local ținut pe alt site și formele de registru găsite la 27.12.2026 (fără rețea)."""
from monitor_colector import national as N, registre as R


def col(nume="X"):
    return N.Colectare({"slug": "x", "nume": nume, "tip": "comună", "judet": "Y", "site": "https://x.ro/"}, ses=object())


def test_regista():
    r = {"approvedRegistrationNumberPattern": "88", "councilDecisionMetadata": {"approvedCouncilDecisionTitle": "Aprobarea inventarierii materiei impozabile, V&acirc;lcea",
         "debateDate": "<script>moment.unix(1795730400).format(\"L\")</script>"}}
    assert R.rand_regista(r, "https://p.regista.ro/r/1", "2026-12-27", N.hotarare) == [88, 2026, "2026-11-27", "Aprobarea inventarierii materiei impozabile, Vâlcea", "https://p.regista.ro/r/1#hcl-88-2026"]
    v = {"registrationIdWithPattern": "29", "otherDetails": "HCL 29-31.05.2021-valorificarea materialelor", "registrationDate": "moment.unix(1622621172)"}
    assert R.rand_regista(v, "u", "2026-12-27", N.hotarare)[:3] == [29, 2021, "2021-05-31"]
    assert R.rand_regista(dict(v, otherDetails="rectificarea bugetului"), "u", "2026-12-27", N.hotarare)[:3] == [29, 2021, None]
    assert R.rand_regista(dict(r, councilDecisionMetadata={"approvedCouncilDecisionTitle": "Proiect de hotărâre privind bugetul", "debateDate": "unix(1795730400)"}), "u", "2026-12-27", N.hotarare)[3] == "Hotărârea nr. 88/2026 privind bugetul"
    for t, a in (("PROIECT DE H O T Ă R Â R E Nr. 43 din 26.09.2025 privind desemnarea unui reprezentant", "Hotărârea nr. 5/2025 privind desemnarea unui reprezentant"),
                 ("Proiect de hot.nr.27 privind devizul", "Hotărârea nr. 5/2025 privind devizul"), ("Proiect de hot nr 49 privind taxele", "Hotărârea nr. 5/2025 privind taxele"),
                 ("PR HOT 39 RECTIFIC BUGET", "Hotărârea nr. 5/2025 RECTIFIC BUGET"), ("pr de hot privind: ajutoare", "Hotărârea nr. 5/2025 privind: ajutoare"), ("PH privind transferul", "Hotărârea nr. 5/2025 privind transferul"),
                 ("Proiectul „Dotarea școlii”", "Proiectul „Dotarea școlii”"), ("Predarea unui teren", "Predarea unui teren")):
        assert R.fara_proiect(t, 5, 2025) == a, R.fara_proiect(t, 5, 2025)


def test_adresele_registrelor():
    g, i = {}, {}
    R.cauta('<a href="https://pietrari.regista.ro/monitorul-oficial-local">M</a> <a href="https://www.regista.ro/">r</a> <a href="http://greaca.regis-online.ro/monitorul-oficial-local">x</a>'
            '<a href="https://emol.ro/silistea-br/">e</a><a href="https://emol.ro/">e</a><iframe src="https://app.citymanager.online/_Extern/listaSedinteConsiliuLocal.aspx?ID=e98fbf38-2f9b"></iframe>', g, i)
    assert g == {"https://pietrari.regista.ro": "regista", "https://greaca.regis-online.ro": "regis-online"}
    assert i == {"emol.ro": "https://emol.ro/silistea-br/", "citymanager.online": "https://app.citymanager.online/_Extern/listaSedinteConsiliuLocal.aspx?ID=e98fbf38-2f9b"}


def test_regis_online():
    h = """<tr><td>52</td><td><span>11/12/2026</span></td><td>HOTARARE NR 52 PRIVIND STABILIREA IMPOZITELOR</td><td>x</td><td><ul><li><a href="/?q=ro/file/1/download&amp;token=a">HCL 52.pdf</a></li></ul></td><td><a href="/?q=ro/node/7">afişează</a></td></tr>
    <tr><td>54</td><td>09/12/2026</td><td>PROIECT HCL NR 54 PRIVIND X</td><td>PH</td><td><a href="/f">f</a></td></tr>"""
    L = [R.rand_regis(C, A, N.hotarare) for C, A in R.randuri_tabel(h, "https://s.regis-online.ro/?q=ro/mol")]
    assert L == [[52, 2026, None, "HOTARARE NR 52 PRIVIND STABILIREA IMPOZITELOR", "https://s.regis-online.ro/?q=ro/node/7"], None]


def test_fisierul_in_parametru():
    c = col()
    u = "https://www.emitent.ro/filep.php?g=1&fis=HCL+nr-+13+din+24-03-2026+radierea.docx&aan=2026&t=2&an=2026"
    c.link(u, "", "", "HCL 13/31-03-2026 privind radierea debitelor 09-04-2026 -", "", None, True)
    c.link(u.replace("HCL+nr-+13", "anexa+HCL+14"), "", "", "HCL 14/31-03-2026 privind altceva", "", None, True)
    c.link("https://www.emitent.ro/filep.php?fis=hcl+85.docx&an=2026", "", "", "", "", None, True)
    c.link("https://www.emitent.ro/filep.php?fis=H+8+revocare+HCL+57+din+2025.docx&an=2026", "", "", "", "", None, True)
    c.link("https://www.emitent.ro/filep.php?fis=HOT+81.doc&an=2026", "", "", "HOT 81.doc ANEXA NR- 1 HOT 81.doc ANEXA NR- 2 HOT 81.doc", "", None, True)
    assert sorted(c.hcl) == [(2026, 13), (2026, 81), (2026, 85)] and c.hcl[(2026, 13)]["data"] == "2026-03-31"
    assert c.hcl[(2026, 13)]["titlu"] == "HCL 13/31-03-2026 privind radierea debitelor" and "ANEXA" not in c.hcl[(2026, 81)]["titlu"]


def test_servefile():
    c, b = col("Balaciu"), "https://cbn-aplicatie-comune.appspot.com/download/ServeFile?blobKey=cbn/"
    c.link(b + "a", "Vizualizare", "Hotărâri de C.L.", "Balaciu HCL nr.5 din 29.01.2021 privind abrogarea Hotărârii nr.28 din 09.09.2020 " + "x" * 300, "", None, True)
    c.link(b + "b", "Vizualizare", "Hotărâri de C.L.", "privind aprobarea vanzarii unui teren Nr: 9 (Adaugat la data 25.02.2014) Vizualizare", "", None, True)
    c.link(b + "c", "Vizualizare", "Hotărâri de C.L.", "anexa ROF CONSILIU LOCAL Vizualizare", "", None, True)
    c.link(b + "d", "Vizualizare", "Hotărâri de C.L.", "Subiecte de sezina Nr: 554 (Adaugat la data 02.12.2004)", "", None, True)
    assert "Adaugat" not in c.hcl[(2014, 9)]["titlu"]
    assert {k: x["data"] for k, x in c.hcl.items()} == {(2021, 5): "2021-01-29", (2014, 9): None}


def test_numele_localitatii_si_registrul():
    c = col("Priboieni")
    c.link("https://x.ro/a.pdf", "HOTARAREA-CONSILIULUI-LOCAL-PRIBOIENI-nr.-62-pe-anul-2023", "", "", "", None, True)
    c.link("https://x.ro/b.pdf", "Hotărâre pentru modificarea Hotărârii Consiliului Local Priboieni nr. 5/2022", "", "", "", None, True)
    assert list(c.hcl) == [(2023, 62)]
    c = col("Orbeasca")
    c.link("https://x.ro/HCL-Orbeasca-13-30.04.2026.pdf", "HCL Orbeasca 13-30.04.2026", "", "", "", None, True)
    assert c.hcl[(2026, 13)]["data"] == "2026-04-30"
    c = col("Ulmeni")
    c.link("https://x.ro/u.pdf", "HCL Ulmeni nr.106 din 21.12.2026 aprobare deviz indicatori proiect", "", "", "", None, True)
    assert c.hcl[(2026, 106)]["titlu"] == "HCL nr.106 din 21.12.2026 aprobare deviz indicatori proiect"
    c = col("Runcu Salvei")
    c.link("https://x.ro/documente/hcl/uat_runcu_hcl.nr.24_30.10.2026.pdf", "", "Hotărârile autorității deliberative", "24 30.10.2026 privind aprobarea contractării unui împrumut", "", None, True)
    c.link("https://x.ro/documente/HCL%2060.pdf", "", "", "60 30.12.2025 privind stabilirea impozitelor", "", None, True)
    assert {k: x["data"] for k, x in c.hcl.items()} == {(2026, 24): "2026-10-30", (2025, 60): "2025-12-30"}
    assert N.rand_registru("60 13.06.2025 privind actualizarea valorilor", "Descarcă", "document") is None


def test_registrul_e_al_localitatii():
    h = "<h2>Registrele Publice pentru Roznov</h2><script>Cândești</script>"
    assert R.al_localitatii(h, "Roznov") and not R.al_localitatii(h, "Cândești") and not R.al_localitatii(h, "Roz")
