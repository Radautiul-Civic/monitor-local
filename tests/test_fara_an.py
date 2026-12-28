"""Localitățile cu hotărâri, dar fără niciuna din anul în curs: formele găsite la 28.12.2026 (fără rețea)."""
from monitor_colector import national as N


def col(nume="X"):
    return N.Colectare({"slug": "x", "nume": nume, "tip": "comună", "judet": "Y", "site": "https://x.ro/"}, ses=object())


def test_anul_intre_hcl_si_numar():
    assert N.hotarare(("HCL 2026 NR.17",)) == (17, 2026, None)
    assert N.hotarare(("HCL 2026 NR.15-16",)) is None
    assert N.hotarare(("Hotărârea 2025 nr. 8 privind bugetul",)) == (8, 2025, None)


def test_anul_din_numele_fisierului():
    """Textul spune doar numărul, fișierul spune și anul: se iau împreună doar dacă numărul e același."""
    assert N.hotarare(("HCL 12", "HCL_12_2026")) == (12, 2026, None)
    assert N.hotarare(("HCL 12", "HCL_14_2026")) is None
    assert N.hotarare(("HCL 12",)) is None


def test_registrul_cu_data_si_numar():
    c = col()
    r = "26 aug. 2026 Data: 26 august 2026. Nr. 34 Hotărâre privind aprobarea indicatorilor tehnico-economici actualizați (PDF, se deschide într-o filă nouă)"
    c.link("https://x.ro/documente/82/8920.pdf", "Hotărâre privind aprobarea indicatorilor tehnico-economici actualizați (PDF, se deschide într-o filă nouă)", "", r)
    h = c.hcl[(2026, 34)]
    assert h["data"] is None and h["titlu"] == "Hotărâre privind aprobarea indicatorilor tehnico-economici actualizați"
    c.link("https://x.ro/documente/82/9.pdf", "Proiect", "", "26 aug. 2026 Data: 26 august 2026. Nr. 35 Proiect de hotărâre privind bugetul")
    assert len(c.hcl) == 1


def test_dosarul_pe_an_si_luna():
    def cu(L):
        c = col()
        for luna, nr in L:
            c.link(f"https://x.ro/doc/2026/{luna:02d}/HCL_{nr}.pdf", f"HOTĂRÂREA NR. {nr}", "", "")
        c.din_dosare()
        return c.hcl
    H = cu([(2, 20), (2, 25), (4, 60), (6, 110), (9, 180), (12, 259), (12, 260)])
    assert sorted(H) == [(2026, n) for n in (20, 25, 60, 110, 180, 259, 260)]
    assert not cu([(5, 1), (5, 40), (5, 90), (5, 7), (5, 8), (5, 12)])           # o arhivă urcată dintr-odată
    assert not cu([(2, 90), (3, 10), (4, 70), (6, 5), (9, 60), (12, 20)])        # numerele nu cresc odată cu lunile
    assert (2026, 270) not in cu([(1, 270), (2, 20), (4, 60), (6, 110), (9, 180), (11, 200), (12, 260)])   # din decembrie, urcată în ianuarie


def test_hotararea_guvernului_dupa_fisier():
    c = col()
    c.link("https://x.ro/documente/gov_hotararea-nr-150-2024-privind-aprobarea-schemei.pdf", "Hotărârea nr. 150/2024 privind aprobarea schemei", "", "")
    assert not c.hcl
    r = N.indreapta({"hcl": [[150, 2024, None, "Hotărârea nr. 150/2024 privind aprobarea schemei", "https://x.ro/gov_hotararea-nr-150-2024.pdf"], [3, 2024, None, "HCL 3/2024", "https://x.ro/a.pdf"]]})
    assert [h[0] for h in r["hcl"]] == [3] and r["hcl_pe_ani"] == {"2024": 1}


def test_anul_in_curs_se_citeste_primul():
    c = col()
    c.link("https://x.ro/hotarari-2019", "Hotărâri 2019", "", "")
    c.link(f"https://x.ro/hotarari-{N.AN}", f"Hotărâri {N.AN}", "", "")
    c.link("https://x.ro/hotarari?print=1", "Hotărâri", "", "")
    c.link("https://x.ro/hotarari/.../contact", "Hotărâri", "", "")
    assert [u for _, _, u in sorted(c.coada)] == [f"https://x.ro/hotarari-{N.AN}", "https://x.ro/hotarari-2019"]


def test_un_refuz_nu_sterge_ce_stiam():
    v = {"v": N.VERSIUNE, "stare": "hotărârile sunt publicate pe emol.ro, care nu permite citirea automată", "registru": "https://emol.ro/x-y/", "hcl": [], "pv": [], "proiecte": [], "sedinte": [], "actualizat": "2026-12-20"}
    n = {"v": N.VERSIUNE, "stare": "site-ul cere o verificare anti-robot", "hcl": [], "pv": [], "proiecte": [], "sedinte": [], "actualizat": "2026-12-28"}
    r = N.imbina(v, n)
    assert r["registru"] == v["registru"] and r["stare"] == v["stare"] and r["actualizat"] == "2026-12-20" and r["incercat"] == "2026-12-28"
    assert N.imbina(dict(v, stare="necitit"), n)["stare"] == n["stare"]
    assert N.imbina(n, dict(v))["registru"] == v["registru"]


def test_registrul_inchis_are_intaietate():
    c = col()
    c.registre, c.inchise = {"https://x.regista.ro": "regista"}, {"emol.ro": "https://emol.ro/x/"}
    c.din_registre, c.permis = lambda: 0, lambda u: False
    r = c.ruleaza()
    assert r["registru"] == "https://emol.ro/x/"


def test_registrul_cu_numar_data_si_linkul_hotarare():
    c = col()
    r = "33 18.08.2026 Se aprobă suportul alimentar acordat preșcolarilor și elevilor Hotărâre Anexa 1"
    c.link("https://x.ro/fisiere/hotarari/H2026.33.pdf", "Hotărâre", "Anul 2026", r)
    c.link("https://x.ro/fisiere/hotarari/A2026.33.pdf", "Anexa 1", "Anul 2026", r)
    c.link("https://x.ro/fisiere/anunturi/7.pdf", "Hotărâre", "Anul 2026", "34 18.08.2026 Se vinde un teren Hotărâre")
    assert [(h["nr"], h["an"], h["data"], h["titlu"]) for h in c.hcl.values()] == [(33, 2026, "2026-08-18", "Se aprobă suportul alimentar acordat preșcolarilor și elevilor")]


def test_numarul_inaintea_cuvantului_hcl():
    c = col()
    for luna, nr in ((2, 4), (3, 7), (5, 12), (9, 15), (9, 17), (11, 22)):
        c.link(f"https://x.ro/wp-content/uploads/2026/{luna:02d}/{nr}-HCL-ORGANIGRAMA.pdf", f"{nr} HCL ORGANIGRAMA", "", "")
    c.link("https://x.ro/wp-content/uploads/2026/09/3-DISPOZITIE.pdf", "3 DISPOZITIE ACORDARE VMI", "", "")
    c.din_dosare()
    assert sorted(n for _, n in c.hcl) == [4, 7, 12, 15, 17, 22]


def test_titlul_fara_vizualizare_pdf():
    assert N.fara_rest("Vizualizare PDF \u2013 Hotărâre privind rectificarea bugetului local pe anul 2026. (filă nouă)") == "Hotărâre privind rectificarea bugetului local pe anul 2026."
    assert N.intregeste([33, 2026, None, "PDF \u2013 Hotărâre privind rectificarea bugetului. (filă nouă)", "u"])[3] == "Hotărâre privind rectificarea bugetului."
    assert N.intregeste([33, 2026, None, "Rectificarea bugetului local pe anul 2026 Hotărâre Anexa 1 Anexa 2 03.08.2026 ora 09:51", "u"])[2:4] == [None, "Rectificarea bugetului local pe anul 2026"]
    assert N.intregeste([58, 2026, "2026-12-18", "58 2026 H.C.L.58/18.12.2026 privind alocarea sumelor", "u"])[3] == "H.C.L.58/18.12.2026 privind alocarea sumelor"
