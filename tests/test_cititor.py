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
            assert s["sursa"] and (s.get("start") or s.get("wp") or s.get("wp_tip") or "national" in s)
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
