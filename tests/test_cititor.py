import json

from monitor_colector import cititor as c


class Ses:
    def __init__(self, P): self.P = P
    def html(self, u): return self.P[u]


def test_configuratia_e_valida():
    import re
    for o, C in c.configuratii().items():
        assert C["baza"].startswith("http") and C["sectiuni"], o
        for s in C["sectiuni"]:
            assert s["sursa"] and (s.get("start") or s.get("wp") or s.get("wp_tip") or "national" in s or s.get("numere"))
            [re.compile(x) for x in s.get("urmeaza", [])]


def test_pagini_si_titluri():
    P = {"https://a.ro/h": '<p><a href="/h/2026">2026</a></p><p><a href="/meniu.pdf">ROF</a></p>',
         "https://a.ro/h/2026": '<ul><li>Hotărârea nr. 12 din 25.11.2026 privind bugetul <a href="/f/H12.pdf">Descarcă</a></li></ul><a href="/meniu.pdf">ROF</a>'}
    L = c.pagini(Ses(P), {"sursa": "hcl", "start": ["https://a.ro/h"], "urmeaza": ["/h/20\\d\\d$"]}, {"https://a.ro/meniu.pdf"})
    assert len(L) == 1 and L[0]["nr"] == 12 and L[0]["data"] == "2026-11-25" and "bugetul" in L[0]["titlu"] and "escarc" not in L[0]["titlu"]


def test_registru_urbanism():
    d = c.element({"sursa": "cu"}, "https://a.ro/CU_11.2026.pdf", "CU 11.2026-PUBLICAT 07.12.2026", "", "", "", "https://a.ro/cu")
    assert d["perioada"][0].isoformat() == "2026-11-01"
    assert c.perioada("Listă autorizații de construire – NOIEMBRIE 2026")[1].isoformat() == "2026-11-30"


def test_convocare():
    from monitor_colector.cetateni import parse_convocare
    d = c.element({"sursa": "dispozitii", "titlu": "Convocare: "}, "https://a.ro/x.pdf", "Convocatorul sedintei ordinare a CLS3 din 16.12.2026", "", "", "", "https://a.ro/c")
    k = parse_convocare(d["titlu"])
    assert k["data"] == "2026-12-16" and k["tip"] == "ordinara"


def el(o, i, *a, **k):
    return c.element(c.configuratii()[o]["sectiuni"][i], *a, **k)


def test_formatele_sectoarelor():
    d = el("sector3", 0, "https://x/HCLS_3_nr._506_din_16_.12.2026.pdf", "HCLS 3 nr. 506 din 16.12.2026", "", "", "", "https://x/2026/12")
    assert (d["sursa"], d["nr"], d["an"], d["data"]) == ("hcl", 506, 2026, "2026-12-16")
    assert el("sector3", 0, "https://x/Lista.pdf", "Lista HCLS 3 nr. 471 - 506 din 16.12.2026", "", "", "", "") is None
    r = "Hotărâre pentru modificarea Anexei la Hotărârea Consiliului Local Sector 4 nr. 236/31.10.2024 privind Comisia nr. 1 216 22 Decembrie 2026 Descarcă"
    d = el("sector4", 0, "https://x/H_216-af.pdf", "Descarcă", r, "", "", "https://x/hotarari/")
    assert (d["nr"], d["an"], d["data"]) == (216, 2026, "2026-12-22") and d["titlu"].endswith("Comisia nr. 1")
    d = el("sector2", 0, "https://x/H442-2026.pdf", "Descărcare", "Descărcare", "", "2026 ( 442 Documente )", "https://x/2026")
    assert (d["nr"], d["an"]) == (442, 2026) and d["titlu"] == "Hotărârea nr. 442 din 2026"
    d = el("sector2", 1, "https://x/20261012_PV_sedinta.pdf", "Descărcare", "", "", "PV 2026 ( 19 Documente )", "https://x")
    assert d["data"] == "2026-10-12" and d["titlu"] == "Proces-verbal al ședinței din 12.10.2026"


def test_convocarea_primeste_data_si_punctele_devin_proiecte():
    d = el("sector5", 3, "https://x/Dispozitie-convocare.pdf", "Dispozitie convocare", "", "", "Ședința ordinară din 17.12.2026", "https://x")
    assert d["sursa"] == "dispozitii" and d["titlu"].endswith("17.12.2026")
    assert el("sector5", 3, "https://x/Punctul-1.pdf", "Punctul 1", "", "", "Ședința ordinară din 17.12.2026", "https://x")["sursa"] == "proiecte"
    assert c.perioada("LISTA_AUTORIZATII_CONSTRUIRE_NOV 2026")[0].month == 11 and c.perioada("LISTA_CERTIFICATE_URBANISM_IUN_2024")[0].month == 6


def test_obiectul_din_titlul_paginii():
    d = el("sector5", 0, "https://sector5.ro/x/HCL-150.pdf", "HCL nr. 150-17.12.2026", "", "", "Hotărârea nr. 150/17.12.2026 privind aprobarea Planului de acțiuni pentru anul 2027", "https://sector5.ro/x")
    assert (d["nr"], d["an"], d["data"]) == (150, 2026, "2026-12-17") and "Planului de acțiuni" in d["titlu"]


def test_registru_pe_portal():
    P = {"https://p.ro/R?Year=2026": '<table><tr><td>337</td><td><a href="/R/Details?type=hcl&Number=337&Year=2026">H O T Ă R Â R E privind aprobarea prelungirii duratei</a></td></tr></table>'}
    L = c.pagini(Ses(P), {"sursa": "hcl", "start": ["https://p.ro/R?Year=2026"], "pagina_act": "R/Details\\?type=hcl", "nr_url": "Number=(\\d+)&Year=(20\\d\\d)"}, set())
    assert [(d["nr"], d["an"], d["titlu"]) for d in L] == [(337, 2026, "Hotărârea nr. 337 din 2026: privind aprobarea prelungirii duratei")]


def test_actele_stiute_nu_se_redeschid():
    P = {"https://a.ro/h": '<a href="/h?p=2">2</a> <a href="/hotarare-1">Hotărârea 1</a>', "https://a.ro/h?p=2": '<a href="/hotarare-2">Hotărârea nr. 2</a>',
         "https://a.ro/hotarare-2": '<h1>Hotărârea nr. 2 din 03.02.2026 privind bugetul</h1><a href="/f/h2.pdf">Descarcă</a>'}
    L = c.pagini(Ses(P), {"sursa": "hcl", "start": ["https://a.ro/h"], "urmeaza": ["\\?p=\\d+$", "/hotarare-"], "detaliu": "/hotarare-"}, set(), {"https://a.ro/hotarare-1"})
    assert [d["url"] for d in L] == ["https://a.ro/f/h2.pdf"]


def test_perioada_in_interval():
    from datetime import date
    assert c.perioada("Certificate de Urbanism emise in perioada 01.11.2026 - 30.11.2026") == (date(2026, 11, 1), date(2026, 11, 30))


def test_date_si_numere_din_resedinte():
    from monitor_colector import cititor as C
    from monitor_colector.national import fara_persoane
    e = lambda sect, t, rand="", url="https://x.ro/a.pdf", s="", ctx="": C.element(sect, url, t, rand, s, ctx, "https://x.ro/p")
    d = e({"sursa": "hcl"}, "acordarea unei finanțări", "319 31-Aug-17 ORDINARA acordarea unei finanțări nerambursabile", "https://x.ro/319.pdf")
    assert (d["nr"], d["an"], d["data"]) == (319, 2017, "2017-08-31") and d["titlu"].startswith("Hotărârea nr. 319 din 31.08.2017: acordarea")
    d = e({"sursa": "hcl"}, "Descarcă", "581 22/12/2022 H O T Ă R Â R E privind aprobarea acordului", "https://x.ro/58.pdf")
    assert d["titlu"] == "Hotărârea nr. 581 din 22.12.2022: privind aprobarea acordului"
    sl = {"sursa": "hcl", "nr_fisier": r"^h_(\d+)_", "data_fisier": r"_(\d\d)(\d\d)(\d\d)$"}
    d = e(sl, "Hotărârea nr. 456/2026 - modificare HCL nr. 143/11.05.2026 referitoare la buget", url="https://x.ro/h_456_181226.pdf")
    assert (d["nr"], d["an"]) == (456, 2026) and d["data"] in ("2026-12-18", None)
    d = e({"sursa": "hcl", "nr_fisier": r"hcl[-\\s]*(?:nr[\\s.\\-]*)?(\d{1,3})(?!\d)"}, "8522 hcl nr 4 privind modificare Anexa 1 la HCL nr. 311/08.12.2021", url="https://x.ro/hcl-nr-4-privind-modificare.pdf", s="Hotărâri Consiliu Local în 2022")
    assert (d["nr"], d["an"], d["data"]) == (4, 2022, None)
    assert e({"sursa": "pv"}, "procesvb_20_01_2026.pdf")["data"] == "2026-01-20"
    d = e({"sursa": "hcl", "din_sectiune": True}, "Descarcă", url="https://x.ro/9.pdf", s="Hotărârea nr. 340 (2026.11.26) privind aprobarea bugetului")
    assert (d["nr"], d["an"], d["data"]) == (340, 2026, "2026-11-26")
    assert e({"sursa": "proiecte"}, "Proiect de hotărâre nr. 424", url="https://x.ro/MOL/2026/P_424.pdf")["titlu"].endswith("din 2026")
    assert "Alina" not in fara_persoane("acordarea unui sprijin financiar doamnei Popescu Alina-Maria, pentru centrală")
    assert "Marian" not in fara_persoane("ajutor de urgență d-lui Neagu Marian")


def test_numere(monkeypatch):
    from monitor_colector import cititor as C
    monkeypatch.setattr(C, "permis", lambda s, u: True)

    class Ses:
        cerute = []

        def html(self, u):
            self.cerute.append(u)
            nr = int(u.split("/")[-1])
            if nr > 3 or f"/{C.AN}/" not in u:
                raise ValueError("404")
            return f"<title>x</title><h1>HCL {nr} / {C.AN} privind aprobarea bugetului</h1>"
    s = Ses()
    L = C.numere(s, {"sursa": "hcl", "numere": "https://x.ro/hcl/{an}/{nr}", "de_la_an": C.AN, "nr_url": r"/hcl/(?=20\d\d/(\d+)$)(20\d\d)"}, {f"https://x.ro/hcl/{C.AN}/1"})
    assert [(d["nr"], d["an"]) for d in L] == [(2, C.AN), (3, C.AN)] and f"https://x.ro/hcl/{C.AN}/1" not in s.cerute
    assert "aprobarea bugetului" in L[0]["titlu"]


def test_pagina_hotararii(tmp_path, monkeypatch):
    from monitor_colector import config, documents as D
    monkeypatch.setattr(config, "ALT_UAT", True)
    a, b = D.local_path_for("https://p.ro:4443/R/Details?type=hcl&Number=1&Year=2026", "d"), D.local_path_for("https://p.ro:4443/R/Details?type=hcl&Number=2&Year=2026", "d")
    assert a != b and a.endswith(".html")
    assert D.local_path_for("https://t.ro/pv/index.php?dir=2016/&file=PV%201.pdf", "d").endswith(".pdf")
    assert D.local_path_for("https://x.ro/hotarari/hcl-597-2026/", "d").endswith("hcl-597-2026.html")
    p = tmp_path / "a.html"
    p.write_text('<!DOCTYPE html><html><nav><a href="/rof.pdf">Hotărâre ROF</a></nav><main><h1>HCL 597</h1><p>' + "text " * 80 + '</p><a href="/f/anexa-hcl-597.pdf">Anexa</a><a href="/f/HCL_597.pdf">Descarcă</a></main></html>', encoding="utf-8")
    assert D.e_html(p)
    u, t = D.din_pagina(p, "https://x.ro/hotarari/hcl-597-2026/")
    assert u == "https://x.ro/f/HCL_597.pdf" and "text text" in t and "ROF" not in t


def test_date_din_adresa():
    from monitor_colector import cititor as C
    e = lambda sect, t, rand="", url="https://x.ro/a.pdf", s="", ctx="": C.element(sect, url, t, rand, s, ctx, "https://x.ro/p")
    assert e({"sursa": "proiecte"}, "Proiect de hotărâre privind taxele", url="https://v.ro/sedinta-extraordinara-din-28-12-2026/proiect-de-hotarare-nr-1/")["data"] == "2026-12-28"
    assert e({"sursa": "pv"}, "Stenograma sedintei din 2026_11_26_ordinara .pdf")["data"] == "2026-11-26"
    r = "23/12/2026 extraordinara Proces verbal al ședinței extraordinare din data de 16.12.2026"
    assert e({"sursa": "pv"}, r, r)["data"] == "2026-12-16"
    d = e({"sursa": "hcl", "doar_context": True}, "DOCUMENT: hcl-328.docx", "DOCUMENT: hcl-328.docx", "https://s.ro/2026/328/hcl-328.docx", ctx="Hotărârea nr. 328 din 16.12.2026 privind rectificarea bugetului")
    assert (d["nr"], d["data"]) == (328, "2026-12-16") and "rectificarea" in d["titlu"]


def test_anexa_sau_hotarare():
    from monitor_colector import cititor as C
    assert C.e_anexa("Descarcă", "anexa la Hot nr 336") and C.e_anexa("DOCUMENT: anexa-1.docx", "x") and C.e_anexa("", "HCL_12_anexa_1")
    assert not C.e_anexa("modificarea Anexei nr. 2", "h_114_260423") and not C.e_anexa("", "Hot nr 311 modif anexa 1B") and not C.e_anexa("", "HCL-137-cu-anexa")
    d = C.element({"sursa": "hcl"}, "https://s.ro/h_459_081226.pdf", "Hotărârea nr. 459/2026 - aprobarea suportării din buget a amenzii", "", "", "", "p")
    assert (d["sursa"], d["nr"], d["an"]) == ("hcl", 459, 2026)
    d = C.element({"sursa": "hcl", "nr_fisier": r"^hcl[\s\-_.]*(\d{1,3})(?!\d)"}, "https://d.ro/hcl-319.pdf", "", "", "Hotărâri Consiliu Local în 2019", "Hotărâri Consiliu Local în 2019", "p")
    assert (d["nr"], d["an"], d["titlu"]) == (319, 2019, "Hotărârea nr. 319 din 2019")


def test_titluri_sector6_si_registre():
    from monitor_colector import cititor as C
    e = lambda sect, t, rand="", url="https://x.ro/a.pdf", s="", ctx="": C.element(sect, url, t, rand, s, ctx, "https://x.ro/p")
    d = e({"sursa": "hcl"}, "1. Proiect de h. majoare.blurat_1.pdf HCL nr. 267/22.12.2026")
    assert (d["nr"], d["an"], d["data"]) == (267, 2026, "2026-12-22") and d["titlu"].startswith("HCL nr. 267")
    d = e({"sursa": "hcl"}, "x", "232 07/12/2026 HCL 232")
    assert d["titlu"] == "Hotărârea nr. 232 din 07.12.2026"
    d = e({"sursa": "dispozitii", "titlu": "Convocare: "}, "07/12/2026 DISPOZIŢIE privind convocarea Consiliului Local în şedinţă")
    assert d["titlu"].startswith("Convocare: DISPOZIŢIE privind") and d["data"] == "2026-12-07"
    d = e({"sursa": "ac"}, "documentul.", url="https://x.ro/AC_11.2026.pdf")
    assert d["titlu"] == "Autorizații de construire, noiembrie 2026"


def test_fara_fisier():
    from monitor_colector.alte_orase import fara_fisier
    assert fara_fisier("1. Proiect de h. majoare.blurat_10.pdf HCL nr. 275/22.12.2026") == "HCL nr. 275/22.12.2026"
    assert fara_fisier("Hotărârea nr. 12 privind bugetul.pdf") == "Hotărârea nr. 12 privind bugetul.pdf"


def test_data_hotararii_din_text():
    from monitor_colector.alte_orase import data_hotararii as f
    assert f("ROMÂNIA\nMunicipiul Onești\nHOTĂRÂREA NR. 246 din 17.12.2026\nprivind bugetul", 246, 2026) == "2026-12-17"
    assert f("HOTĂRÂRE privind X\nAvând în vedere HCL nr. 12/10.01.2026\n" + "x " * 600 + "Sighișoara, 26 noiembrie 2026, Nr. 130", 130, 2026) == "2026-11-26"
    assert f("Hotărâre\n" + "y " * 900 + "Această hotărâre a fost adoptată în ședința ordinară a C.G.M.B. din data de 22.12.2026.", 570, 2026) == "2026-12-22"
    assert f("Hotărârea nr. 5 privind modificarea HCL nr. 77/10.02.2025", 5, 2026) is None
