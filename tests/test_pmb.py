from monitor_colector import pmb
from monitor_colector.national import hotarare


def test_hotarari_cgmb():
    b = ('<p><a href="//doc.pmb.ro/monitorul_oficial/2026/3_1/HCGMB_560.pdf">Hotărârea 560 privind validarea modificărilor</a></p>'
         '<p><a href="//doc.pmb.ro/monitorul_oficial/2026/3_1/HCGMB_03.pdf">HOTĂRÂREA NR. 3 privind încetarea mandatului</a></p>'
         '<p><a href="//doc.pmb.ro/monitorul_oficial/2026/3_1/HCGMB_12.pdf">HOTĂRÂREA NR. 13 privind altceva</a></p>'
         '<p><a href="/consiliu/menu-page/mof">Hotărârea nr. 5 privind</a></p>')
    h = pmb.hotarari(b, 2026)
    assert sorted(h) == [3, 560] and h[3][4].startswith("https://doc.pmb.ro/")


def test_registru_date():
    t = "REGISTRUL\n1 19.01.2026 19.01.2026 CIUCU\nal Municipiului 17\n2 29/01/2026 30/01/2026 x\n3 05.01.2020 06.01.2020 citare\n4 05.02.2026 06.02.2026 y"
    assert pmb.in_ordine(pmb.randuri_registru(t)) in ({1: "2026-01-19", 2: "2026-01-29", 4: "2026-02-05"},)


def test_subiectul_nu_exclude_hotararea():
    t = "Hotărârea nr. 88 din 28.04.2026 privind mandatarea reprezentantului în Adunarea Generală a Asociaților; adunarii generale"
    assert hotarare((t,), None, True) == (88, 2026, "2026-04-28")
    assert hotarare(("Hotărârea Adunării Generale nr. 4 din 28.04.2026 privind bugetul; adunarii generale",), None, True) is None
    assert hotarare(("Hotărârea Guvernului nr. 34 din 28.04.2026 privind bugetul",), None, True) is None


def test_titluri_si_date_noi():
    from monitor_colector.national import data_text, fara_rest
    assert data_text(" din 21.decembrie.2017") == "2017-12-21" and data_text(" din 20 dec 2022") == "2022-12-20" and data_text(" 23092019") == "2019-09-23"
    assert data_text(" 45 99992019") is None
    assert fara_rest("Hotărârea nr.147/2026 Hotărârea nr.147/2026") == "Hotărârea nr.147/2026"
    assert fara_rest("HOTĂR&Acirc;RE pentru buget") == "HOTĂRÂRE pentru buget"
    assert fara_rest("HCL NR 15 DIN 01.02.2023 (se deschide într-o filă nouă)") == "HCL NR 15 DIN 01.02.2023"
    t = fara_rest("HCL nr. 58 privind acordarea unui ajutor de urgență numitei Popescu Ana-Maria pentru tratament")
    assert "Popescu" not in t and "Ana" not in t and "tratament" in t
    assert "Popescu" in fara_rest("HCL nr. 5 privind alegerea domnului Popescu Ion ca președinte de ședință")


def test_nu_sunt_hotarari_ale_consiliului():
    for t in ("Hotararea nr. 20 din 25.03.2021 a CNSU masuri pandemie COVID 19", "Hotararea 52/01.04.2021 a Comitetului judetean pentru Situatii de Urgenta", "Hotărâre 525/1996",
              "Hotararea nr.5 din data de 27 aprilie adm.candit. PRIMAR PNL 2024", "Sedinta din 17.12.2026 : hotararile 369-400 - Minuta", "Hotarare 1 august 2017"):
        assert hotarare((t,), None, False) is None, t
    assert hotarare(("H.C.L. NR. 103 DIN 21.DECEMBRIE.2017 PRIVIND BUGETUL",), None) == (103, 2017, "2017-12-21")
    assert hotarare(("hcl-12-noiembrie-2026",), None)[0] == 12


def test_adrese_liferay_si_scurte():
    from monitor_colector.national import Colectare, DOC, nume_fisier
    u = "https://www.cjarges.ro/documents/10865/3310309/H.C.J_nr_167_din_28.05.2026.pdf/7eb346f3-3d9c-4e2f-93a5-9d0e02f06703"
    assert DOC.search(u) and hotarare((nume_fisier(u),), None, True) == (167, 2026, "2026-05-28")
    c = Colectare({"slug": "x", "nume": "x", "tip": "consiliu județean", "judet": "x", "site": "https://www.cjbotosani.ro/", "siruta": "cj-botosani"}, ses=object())
    c.link("https://www.cjbotosani.ro/files/H285_20261222.pdf", "Hotărâre privind desemnarea reprezentantului Consiliului Judeţean Botoşani în Consiliul de administrație", "Hotărâri", "")
    x = c.hcl[(2026, 285)]
    assert x["data"] == "2026-12-22" and x["titlu"].startswith("Hotărâre privind desemnarea")


def test_resturi_din_titluri():
    from monitor_colector.national import fara_rest
    assert fara_rest("Hotărârea nr.147/2026 mai departe") == "Hotărârea nr.147/2026"
    assert fara_rest('!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3.org/TR/x.dtd" Hotărârea nr. 5 privind bugetul') == "Hotărârea nr. 5 privind bugetul"
