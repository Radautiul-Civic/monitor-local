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
