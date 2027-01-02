import sys
sys.path[:0] = [".", "tools"]
from monitor_colector import national as N
from proba_dubluri import perechi

B = "https://www.primariacilieni.ro/portal-administratie-publica/{}/monitorul-oficial-local/hotararile-autoritatii-deliberative/458/x"


def test_hotararea_altei_localitati_de_pe_aceeasi_platforma():
    assert N.al_altei_localitati(B.format("giuvarasti"), "cilieni", "Olt")
    assert not N.al_altei_localitati(B.format("cilieni"), "cilieni", "Olt")
    assert not N.al_altei_localitati(B.format("gircov"), "garcov", "Olt")   # scrierea veche a aceluiași nume
    assert not N.al_altei_localitati("https://x.ro/hcl/giuvarasti/1.pdf", "cilieni", "Olt")


def test_hotararile_straine_ies_din_datele_stranse():
    r = {"slug": "cilieni", "judet": "Olt", "hcl": [[77, 2026, "2026-12-30", "Hotărârea nr. 77/2026 privind aprobarea impozitelor", B.format("giuvarasti")],
                                                 [69, 2025, "2025-12-31", "Hotărârea nr. 69/2025 privind aprobarea rețelei", B.format("cilieni")]]}
    n = N.indreapta(r)
    assert [x[0] for x in n["hcl"]] == [69] and n["hcl_pe_ani"] == {"2025": 1}


def test_linkul_strain_nu_se_urmeaza():
    C = N.Colectare({"slug": "cilieni", "nume": "Cilieni", "judet": "Olt", "site": "https://www.primariacilieni.ro/"}, ses=object())
    assert C.link(B.format("giuvarasti"), "Hotărârea nr. 77 din 30.12.2026", "", "") == 0 and not C.hcl and not C.coada
    assert C.link(B.format("cilieni"), "Hotărârea nr. 77 din 30.12.2026", "", "") == 1


def test_perechi():
    t = "Hotărârea nr. 5 privind aprobarea bugetului local al comunei"
    R = [(l, n, 2026, "2026-05-05", t, f"https://{l}.ro/a") for l in ("a", "b") for n in (1, 2, 3)] + [("c", 1, 2026, "2026-05-05", t + " altul", "")]
    assert [x[:3] for x in perechi(R)] == [(3, "a", "b")]


def test_sablonul_altei_comune_si_proiectul_scris_gresit():
    assert N.al_altei_localitati("https://primariaslobozia-conachi.ro/dbmol/files/hotarari/hcl/2023/139.pdf", "slobozia-conachi", "Galați")
    assert N.al_altei_localitati("https://primariaslobozia-conachi.ro/dbmol/files/buget/20231027_buget.pdf", "slobozia-conachi", "Galați")
    assert not N.al_altei_localitati("https://primariaslobozia-conachi.ro/wp-content/uploads/2024/10/HCL-78-82.pdf", "slobozia-conachi", "Galați")
    r = {"slug": "hemeius", "judet": "Bacău", "hcl": [[128, 2026, "2026-11-27", "Hotărârea nr. 128/2026 privind impozitele", "https://x.ro/Proeiect-de-hotarare-nr.128-din-27.11.2026.pdf"]]}
    assert N.indreapta(r)["hcl"] == []
    assert N.intregeste([30, 2026, None, "Hotărârea nr. 30 din 28.04. 2026 privind indexarea impozitelor", "u"])[2] == "2026-04-28"
    assert N.intregeste([62, 2026, None, "6b3215801a136dc6e33ec859 6b32151408eaf905b1f0b087 PR HCL Nr62 Impozite si taxe locale 2027", "u"])[3] == "PR HCL Nr62 Impozite si taxe locale 2027"
