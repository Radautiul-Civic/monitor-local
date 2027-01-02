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
def test_registrul_hirama_se_vede_in_datele_paginii():
    g, i = {}, {}
    R.cauta('<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Comuna Hida","url":"https://comunahida.ro"}</script>'
            '<script id="__NUXT_DATA__">["https:\\u002F\\u002Fhida.regista.ro\\u002Fmonitorul-oficial-local","https:\\u002F\\u002Femol.ro\\u002Fhida-sj\\u002Fregistru-dp\\u002F","https:\\u002F\\u002Fhida.mol-uat.ro\\u002Fassets"]</script> apiprimarii.hirama.ro', g, i)
    assert g == {"https://comunahida.ro": "hirama", "https://hida.regista.ro": "regista", "https://hida.mol-uat.ro": "mol-uat"} and i == {"emol.ro": "https://emol.ro/hida-sj/"}


def test_rand_mol():
    h = N.hotarare
    assert R.rand_mol("125", "2026-10-30", "HCL_125_30.10.2026 privind aprobarea contractului", "f", "2026-12-29", h) == [125, 2026, "2026-10-30", "HCL 125 30.10.2026 privind aprobarea contractului", "f"]
    assert R.rand_mol(20, "2025-05-29", "privind salubrizarea", "f", "2026-12-29", h)[:3] == [20, 2025, "2025-05-29"]
    assert R.rand_mol(3, "2026-01-12", "Hotărârea nr. 3 din 30.01.2025 privind bugetul", "f", "2026-12-29", h)[:3] == [3, 2025, "2025-01-30"]
    assert R.rand_mol("7", "2026-02-01", "Proiect de hotărâre privind bugetul", "f", "2026-12-29", h) is None
    assert R.rand_mol("7", "2027-02-01", "privind bugetul", "f", "2026-12-29", h) is None and R.rand_mol("", "2026-02-01", "privind bugetul", "f", "2026-12-29", h) is None


class _Ses:
    """Un server fals: adresă (fără parametri) -> pagini de răspuns."""
    delay = 0

    def __init__(self, D):
        self.D, self.s, self.cerut = D, self, []

    def get(self, url, params=None, headers=None, timeout=0):
        self.cerut.append((url, params or {}, headers or {}))
        L = self.D[url]
        L = L[min((params or {}).get("page", 1), len(L)) - 1] if isinstance(L, tuple) else L
        return type("R", (), {"raise_for_status": lambda s: None, "json": lambda s: L})()


def test_hirama_si_mol_uat(monkeypatch):
    monkeypatch.setattr(R.time, "sleep", lambda s: None)
    a = R.API_HIRAMA
    rand = lambda i: {"id": i, "number": str(i), "date": "2026-10-30", "title": f"HCL {i} privind drumul", "gallery": [{"src": f"https://c.net/{i}.pdf"}]}   # noqa: E731
    s = _Ses({a + "/mol-categories": {"items": [{"id": 3, "key": "hotararile", "name": "Hotărârile Consiliului Local"}, {"id": 4, "key": "dispozitii", "name": "Dispozițiile primarului"}]},
              a + "/mol-registries/3": {"items": [{"id": 4, "key": "p", "name": "Proiecte de hotărâri", "table_type": "proiecteDeHotarari"}, {"id": 5, "key": "h", "name": "Registrul hotărârilor", "table_type": "hotarari"}]},
              a + "/mol-documents": ({"items": [rand(i) for i in range(1, 11)]}, {"items": [rand(11)]})})
    L = R.hirama(s, "https://x.ro", lambda u: True, "2026-12-29", N.hotarare, 9e12, "X")
    assert len(L) == 11 and L[0][:3] == [1, 2026, "2026-10-30"] and L[0][4] == "https://c.net/1.pdf"
    assert all(h["x-tenant"] == "x.ro" for _, _, h in s.cerut) and all(p["filter[show_on_home]"] == 1 for u, p, _ in s.cerut if u.endswith("documents"))
    assert R.hirama(s, "https://x.ro", lambda u: False, "2026-12-29", N.hotarare, 9e12, "X") == []
    b = "https://remeti.mol-uat.ro"
    s = _Ses({b + "/api/categories": [{"name": "Statutul Comunei Remeți"}], b + "/api/registries/registrul-pentru-evidenta-hotararilor-autoritatii-deliberative": [{"id": 5}],
              b + "/api/records/5": {"items": [{"id": 1, "number": 22, "display_date": "2025-06-25T21:00:00.000000Z", "state": "Aprobată", "name": "privind cariera", "src": "https://f/22.pdf"},
                                               {"id": 2, "number": 23, "display_date": "2025-06-25T21:00:00.000000Z", "state": "Respinsă", "name": "privind drumul", "src": "https://f/23.pdf"}]}})
    assert R.mol_uat(s, b, lambda u: True, "2026-12-29", N.hotarare, 9e12, "Remeți") == [[22, 2025, "2025-06-26", "privind cariera", "https://f/22.pdf"]]
    try:
        R.mol_uat(s, b, lambda u: True, "2026-12-29", N.hotarare, 9e12, "Bocicoiu Mare")
        assert False
    except ValueError:
        pass


def test_edigitalizare():
    from monitor_colector import registre as R
    from monitor_colector.national import hotarare
    L = [{"id": 1, "name": "HOTĂRÂREA NR. 45 din 18.12.2026 privind aprobarea taxei de salubrizare", "category": "Hotărârile Autorității Deliberative"},
         {"id": 2, "name": "HCL nr. 12/2025 privind rectificarea bugetului", "category": "Registru pentru evidența Hotărârilor autorității deliberative"},
         {"id": 3, "name": "Proiect de hotărâre nr. 9 din 01.12.2026", "category": "Registru pentru evidența proiectelor de hotărâri"},
         {"id": 4, "name": "DISPOZIȚIA nr. 7/2026", "category": "Dispozițiile Autorității Executive"}]
    O = R.randuri_edigitalizare(L, "https://mol.edigitalizare.ro/x", lambda T, an=None: hotarare(T, an, False))
    assert [(x[0], x[1], x[2]) for x in O] == [(45, 2026, "2026-12-18"), (12, 2025, None)] and O[0][4].endswith("#hcl-45-2026")
