"""Documentele cu mai multe hotărâri la un loc și registrele cu coloane (31.12.2026, grupa c). Exemplele sunt titluri publice, văzute la probă."""
import pytest

from monitor_colector import grupe, national as n

AZI = "2026-12-31"


@pytest.mark.parametrize("t,an,zi", [
    ("Hotarari CL nr. 80 – 81 din 02.11.2026", 2026, "2026-11-02"),
    ("Hotararile nr. 12-42 din 08.05.2026", 2026, "2026-05-08"),
    ("Hotarari NR. 43 – 48 din 2026", 2026, None),
    ("Craiesti – HCL de la nr. 39 la nr. 42 din 2025", 2025, None),
    ("HCL 1-7 SEDINTA 15.01.2024", 2024, "2024-01-15"),
    ("Hotarari sedinta CL 21.09.2026", 2026, "2026-09-21"),
    ("hotarari sedinta 20.11.2026", 2026, "2026-11-20"),
    ("hcl sedinta 04.05.2026", 2026, "2026-05-04"),
    ("hcl_29_12_2026", 2026, "2026-12-29"),
    ("HCL – 30.07.2026", 2026, "2026-07-30"),
    ("HCL de indata 06.03.2025", 2025, "2025-03-06"),
    ("HCL extraordinara 29.07.2025", 2025, "2025-07-29"),
    ("Hotarari MARTIE 2026", 2026, None),
    ("Hcl iunie 2026", 2026, None),
    ("HCL-uri Ianuarie – Februarie 2026", 2026, None),
    ("HCL IUNIE 2026 28 July 2026 Vezi document", 2026, None),
    ("Hotărârea din 30.01.2026 – Aprobarea Planului anual de acțiune privind serviciile sociale", 2026, "2026-01-30"),
])
def test_la_un_loc(t, an, zi):
    assert grupe.grupat((t,), AZI)[:2] == (an, zi)


@pytest.mark.parametrize("t", [
    "Proiect Hotarari sedinta CL 21.09.2026", "PHCL 30.07.2026", "Proces verbal sedinta CL 20 august 2026", "HCL Sedinta 16.03", "HCL 1- 7", "HCL IMPOZITE SI TAXE 2026",
    "Anunt sedinta Consiliu Local din data de 17.08.2026", "HCL organigramă 2027", "HCL nr. 12 din 28.02.2025", "Hotărârea nr. 5 din 30.01.2026 privind bugetul", "HCL 12-05.03.2026",
    "ANEXA II – HCL nr. 198 din 21.09.2026", "Hotărârile AGA din 12.03.2026", "Hotarari sedinta 12.05.2027", "hcl anexa paar 2025", "HCL 48-47 din 2026", "Disp. si HCL iulie",
])
def test_nu_e_la_un_loc(t):
    assert grupe.grupat((t,), AZI) is None


def test_fisierul_e_proces_verbal():
    assert grupe.grupat(("Hotarari Sedinta CL 13.07.2026", "PV-Sedinta-CL-13.07.2026", ""), AZI) is None
    assert grupe.grupat(("Vezi document", "SKM_C250i26072813560", "HCL IUNIE 2026 28 July 2026 Vezi document"), AZI) == (2026, None, "HCL IUNIE 2026")


def test_intervalul_nu_e_o_hotarare():
    assert n.hotarare(("HCL 1-7 SEDINTA 15.01.2024",)) is None and n.hotarare(("Hotărârile nr. 5-9 din 12.03.2026",)) is None
    assert n.hotarare(("HCL 12-05.03.2026",)) == (12, 2026, "2026-03-05")


def test_pagina_proiectelor():
    assert grupe.grupat(("HCL 30.07.2026",), AZI, "Proiecte de hotărâre") is None


@pytest.fixture
def col():
    def fa(nume="Sauceşti", site="https://x.ro/"):
        return n.Colectare({"slug": "x", "nume": nume, "tip": "comună", "judet": "Bacău", "site": site}, ses=object())
    return fa


def test_registrul_cu_caracter(col):
    c = col()
    c.link("https://x.ro/pp-content/atasamente/2026/12/123.pdf", "Descarcă 123.pdf Descarcă", "+", "+ 123 18/12/2026 [Caracter normativ ] privind stabilirea impozitelor şi taxelor locale Descarcă", "Registrul pentru evidența hotărârilor | Primăria")
    c.link("https://x.ro/pp-content/atasamente/2026/12/d9.pdf", "Descarcă d9.pdf", "+", "+ 9 18/12/2026 [Caracter normativ ] privind programul de lucru", "Registrul dispozițiilor | Primăria")
    c.link("https://x.ro/pp-content/atasamente/2026/12/p9.pdf", "Descarcă p9.pdf", "+", "+ 7 18/12/2026 [Caracter normativ ] privind programul de lucru", "Registrul proiectelor de hotărâri | Primăria")
    assert list(c.hcl) == [(2026, 123)]
    x = c.hcl[(2026, 123)]
    assert x["data"] == "2026-12-18" and x["titlu"] == "Hotărârea nr. 123/2026 privind stabilirea impozitelor şi taxelor locale"


def test_registrul_cu_an_in_fata(col):
    c = col()
    c.link("https://x.ro/images/RegistruHotarare/47_HCL__IMPOZITE.pdf", "https://x.ro/images/RegistruHotarare/47_HCL__IMPOZITE.pdf", "Registru hotarari", "Afiseaza 2025 47 24-12-2025 normativ Privind stabilirea impozitelor si taxelor locale", "Registrul pentru evidența hotărârilor")
    assert c.hcl[(2025, 47)]["data"] == "2025-12-24"


def test_dosarul_dbmol(col):
    c = col()
    c.link("https://x.ro/index.php?view=article&id=120&zPDF=/dbmol/files/hotarari/hcl/2026/020.pdf", "", "Hotărâri ale Consiliului Local", "02-04-2026 20 privind aprobarea Regulamentului de închiriere a spațiilor", "Hotărâri ale Consiliului Local")
    x = c.hcl[(2026, 20)]
    assert x["data"] == "2026-04-02" and x["titlu"] == "Hotărârea nr. 20/2026 privind aprobarea Regulamentului de închiriere a spațiilor"


def test_numarul_si_anul_in_locuri_diferite(col):
    c = col()
    c.link("http://x.ro/admin/documente/hotarari/32_2026_1783931261.pdf", "Hotarare privind aprobarea decontarii navetei", "Despre", "2026 32 Hotarare privind aprobarea decontarii navetei 08/07/2026", "Hotarari Comuna X")
    c.link("https://x.ro/tanacshatarozatok/2026/25_HCL_aprobare contract Caritas_2026.pdf", "25_HCL_aprobare contract Caritas_2026.pdf (145.02 Kb)", "2026", "25_HCL_aprobare contract Caritas_2026.pdf (145.02 Kb)", "Monitor")
    c.link("https://x.ro/?download=2841&file=H-01.pdf", "H 01 Utilizare excedent", "Hotărâri 2026", "Hotărâri 2026 H 01 Utilizare excedent H 02 Trecere pasuni", "Hotărâri 2026 - X")
    c.link("https://x.ro/download/abc.pdf", "hotarare-2026-0010.pdf", "Fișiere", "hotarare-2026-0010.pdf", "Hotărâri 2026 | Primăria")
    assert set(c.hcl) == {(2026, 32), (2026, 25), (2026, 1), (2026, 10)}
    assert c.hcl[(2026, 1)]["titlu"] == "Hotărârea nr. 1/2026 Utilizare excedent"
    assert c.hcl[(2026, 32)]["titlu"] == "Hotărârea nr. 32/2026 privind aprobarea decontarii navetei"
    assert "aprobare contract Caritas" in c.hcl[(2026, 25)]["titlu"]
    assert not any(x["data"] for x in c.hcl.values())


def test_numele_prescurtat(col):
    c = col("Gheorghe Doja")
    c.link("https://x.ro/download/zF.pdf", "hcl-gh-doja-nr-21-din-28-05-2026-privind-aprobarea-incheierii-unui-contract.pdf", "Fișiere", "", "Hotărâri")
    c.link("https://x.ro/download/zG.pdf", "HCL Blaj nr. 198 din 21.09.2026 sediu consorțiu", "Fișiere", "", "Hotărâri")
    assert [(k, x["data"]) for k, x in c.hcl.items()] == [((2026, 21), "2026-05-28")]


def test_grupele_raman_la_imbinare(col):
    c = col()
    c.link("https://x.ro/wp-content/uploads/2026/11/a.pdf", "Hotarari sedinta CL 21.09.2026", "", "")
    c.link("https://x.ro/wp-content/uploads/2026/11/b.pdf", "Hotarari nr. 5-9 din 12.03.2026", "", "")
    assert not c.hcl and [x[0] for x in n.randul_grupelor(c.grupe.values())] == ["2026-09-21", "2026-03-12"]
    vechi = {"v": n.VERSIUNE, "stare": "ok", "hcl": [], "grupe": [[None, "HCL mai 2026", "https://x.ro/c.pdf", 2026]]}
    nou = n.imbina(vechi, {"v": n.VERSIUNE, "stare": "ok", "hcl": [], "grupe": n.randul_grupelor(c.grupe.values())})
    assert len(nou["grupe"]) == 3
