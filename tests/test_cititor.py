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
            assert s["sursa"] and (s.get("start") or s.get("wp"))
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
