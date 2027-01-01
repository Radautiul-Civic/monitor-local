"""Extragerea ușoară a hotărârilor, pentru toate localitățile (fără rețea)."""
import unittest
from monitor_colector import national as N


class T(unittest.TestCase):
    def test_hotarare(self):
        for t, asteptat in [("HCL nr. 12 din 28.02.2025", (12, 2025, "2025-02-28")), ("Hotărârea nr. 7/2024 privind bugetul", (7, 2024, None)),
                            ("hotarare-nr-12-din-28-02-2025", (12, 2025, "2025-02-28")), ("HCL_45_2023", (45, 2023, None)), ("H.C.L. 3/2022", (3, 2022, None)),
                            ("Hotărârea Consiliului Local nr. 5 din 3 martie 2021", (5, 2021, "2021-03-03"))]:
            self.assertEqual(N.hotarare((t,)), asteptat, t)
        self.assertEqual(N.hotarare(("hcl-12-noiembrie-2026",)), (12, 2026, None))
        self.assertEqual(N.hotarare(("HCL 24 – Validarea dispoziției nr.104 din 27 mai 2026 și rectificarea bugetului",)), (24, 2026, None))
        r = N.reciteste({"hcl": [[12, 2026, "2026-11-12", "hcl-12-noiembrie-2026", "https://x.ro/hcl-12-noiembrie-2026.pdf"]]})
        self.assertEqual(r["hcl"][0][2:4], [None, "hcl 12 noiembrie 2026"])
        for t in ("H.G. nr. 123/2002 pentru aprobarea Normelor", "Hotărârea nr. 18 din 23.05.2024 a BECC 47", "Hotărârea nr. 12 din 19.08.2020 a Biroului Electoral de Circumscripție",
                  "HCL.19.03.2018", "60 13.06.2025 privind actualizarea valorilor din art. 2 ale H.C.L. nr. 6/2024", "Buget aprobat prin HCL nr. 15 din 12.02.2024",
                  "Hotărârea nr. 77 31.12.2022 a asociatului unic", "Proces verbal de afișare a hotărârilor 7 și 8 2020"):
            self.assertIsNone(N.hotarare((t,)), t)
        self.assertEqual(N.fara_rest("hcl 16 Extensie fișier: pdf Mărime fișier: 1 MB"), "hcl 16")
        self.assertEqual(N.fara_rest("Descarcă Descarcă HCL 123 din 2009 [790.86 KB]"), "HCL 123 din 2009")
        for t in ("Proiect de hotărâre nr. 5/2024", "Lege privind modificarea HCL nr. 5/2020", "Hotărârea de Guvern", "HCL 5"):
            self.assertIsNone(N.hotarare((t,)), t)
        self.assertEqual(N.hotarare(("HCL 5",), 2020), (5, 2020, None))
        self.assertIsNone(N.hotarare(("HCL nr 9 din 2032",)))

    def test_pagina(self):
        h = """<h3>Hotărâri 2025</h3><table><tr><td>HCL nr. 4 din 30.01.2025 privind aprobarea bugetului local</td><td><a href="/doc/4.pdf">Descarcă</a></td></tr></table>
        <ul><li><a href="/u/Publicatie-casatorie.pdf">Publicație de căsătorie</a></li><li><a href="/u/pv-sedinta-30-01-2025.pdf">Proces verbal ședință 30.01.2025</a></li></ul>
        <a href="?page=2">2</a>"""
        c = N.Colectare({"slug": "x", "nume": "X", "tip": "comună", "judet": "Y", "site": "https://x.ro/"}, ses=object())
        for v, t, s, r in N.citeste(h, "https://x.ro/hotarari"):
            c.link(v, t, s, r, "Hotărâri", None, True)
        x = c.hcl[(2025, 4)]
        self.assertEqual((x["data"], x["url"]), ("2025-01-30", "https://x.ro/doc/4.pdf"))
        self.assertIn("bugetului", x["titlu"])
        self.assertEqual(len(c.pv), 1)
        self.assertEqual([u for _, _, u in c.coada], ["https://x.ro/hotarari?page=2"])

    def test_acelasi_document_sub_mai_multi_ani(self):
        c = N.Colectare({"slug": "x", "nume": "X", "tip": "comună", "judet": "Y", "site": "https://x.ro/"}, ses=object())
        for an in (2019, 2020, 2021):
            c.link("https://x.ro/hcl_7.doc", "Hotărârea nr. 7", "", "", "", an)
        self.assertEqual(c.hcl, {})
        c.link("https://x.ro/hcl_8.doc", "Hotărârea nr. 8", "", "", "", 2020)
        self.assertEqual(list(c.hcl), [(2020, 8)])

    def test_imbina(self):
        r = N.imbina({"hcl": [[1, 2024, None, "a", "u"]], "pv": [], "proiecte": []}, {"hcl": [[2, 2025, None, "b", "v"]], "pv": [], "proiecte": []})
        self.assertEqual(r["hcl_pe_ani"], {"2024": 1, "2025": 1})


if __name__ == "__main__":
    unittest.main()


def test_hotararea_din_dosarul_anului():
    assert N.din_dosar("https://www.cjc.ro/dyn_doc/Hotarari/2026/405.pdf", "405/23.12.")[:2] == (405, 2026)
    assert N.din_dosar("https://www.cjc.ro/dyn_doc/Hotarari/2025/346.pdf", "346/22.12.") == (346, 2025, "2025-12-22")
    assert N.din_dosar("https://www.cjsibiu.ro/wp-content/uploads/docman/hotarari/2026/H. 223.pdf")[:2] == (223, 2026)
    assert N.din_dosar("https://www.cjsibiu.ro/wp-content/uploads/docman/hotarari/2026/H. 223 A1, 2.pdf") is None
    assert N.din_dosar("https://www.cjc.ro/dyn_doc/Hotarari/2026/22_Minuta_23.12.2026.pdf") is None


def test_anul_adoptarii():
    from monitor_colector.national import an_scris, indreapta
    A = 2026
    assert an_scris(53, A, "Hotărârea nr. 53 din 29 octombrie 2026 privind aprobarea") and an_scris(36, A, "h36_2026") and an_scris(81, A, "Hcl-81-din-2026")
    assert not an_scris(244, A, "HCL-244-stabilire-taxe-si-impozite-2026") and not an_scris(4, A, "HCL 14 din 2026")
    b = "https://x.ro/wp-content/uploads/"
    H = [[244, A, None, "HCL 244 stabilire taxe si impozite 2026", b + "2025/12/HCL-244-stabilire-taxe-si-impozite-2026.pdf"],   # decembrie 2025
         [188, A, None, "Hotărârea nr. 188 privind volumul de masă lemnoasă care se poate recolta în anul 2026", "https://x.ro/188/"],   # mult peste ultima sigură
         [81, A, None, "Hcl 81 din 2026", b + "2020/07/Hcl-81-din-2026.pdf"],   # dosar fix, dar anul e scris
         [40, A, None, "HCL 40 privind rectificarea bugetului pe anul 2026", b + "2026/09/hcl-40.pdf"], [41, A, "2026-09-12", "HCL 41", "u"], [30, A, "2026-08-12", "HCL 30", "u"],
         [2, A, None, "Hotărârea nr. 2 C.L.S.U", "u"]]
    r = indreapta({"nume": "X", "hcl": H, "hcl_pe_ani": {"2026": 7}})
    assert [(x[1], x[0]) for x in r["hcl"]] == [(2026, 81), (2026, 41), (2026, 40), (2026, 30), (2025, 244), (2025, 188)]
    assert r["hcl_pe_ani"] == {"2025": 2, "2026": 4} and indreapta(r) is r
    # o rectificare de buget rămâne în anul ei, oricât de mare ar fi numărul; una mutată greșit înainte se întoarce
    B = [[60, A, None, "HCL 60 privind rectificarea bugetului local pe anul 2026", "https://x.ro/60.pdf"]] + [[n, A, f"2026-01-{n + 10}", f"HCL {n}", "u"] for n in (3, 2, 1)]
    assert indreapta({"hcl": B})["hcl"] == B
    # dosar fix: ține și o rectificare din anul curent, deci luna din adresă nu spune când s-a adoptat
    F = [[n, A, None, f"Hotarare nr. {n} privind {t} pentru anul 2026", b + f"2025/12/{n}.pdf"] for n, t in ((90, "rectificarea bugetului local"), (48, "aprobarea tarifelor"))]
    assert indreapta({"hcl": F})["hcl"] == F
    assert [x[:2] for x in indreapta({"hcl": [[60, A - 1] + B[0][2:]] + B[1:]})["hcl"]] == [[60, A], [3, A], [2, A], [1, A]]


def test_titlul_fara_resturi():
    import json, os, shutil, subprocess
    if not shutil.which("node"):
        return
    T = [["Aprobarea Metodologiei de calcul al pretului masei lemnoase HCL 14", 14], ["privind aprobarea documentației „branșamente la rețeaua de apă” hotărârea nr. 302 ↗anexele nr. 1-3 la hcl nr. 302 (26.11.2026) ↗ 11.12.2026", 302],
         ["Rectificarea bugetului local pe anul 2026. Publicat in data de: 30, 07, 2026 Categorie: Hotărâri 2026", 33], ["Aprobarea execuției bugetului la data de 30.06.2026 Anul 2026 · Publicat august 2026", 37],
         ["Bugetul local detaliat pe anul 2026 – Rectificare – Anexa la HCL nr. 39 din 20.10.2026", 39], ["Aprobarea modificării anexei la HCL nr. 53/2025 privind taxele locale", 60], ["Aprobarea contului de execuție – actualizare PAAP_compressed", 36], ["Rectificarea bugetului local pe anul 2026.docx", 29],
         ["Facebook Acasă Consiliul Local Hotărâri ale Consiliul Local 2026 Hotărâri Consiliului Local 2026 HCL nr. 324 din 29.12.2026", 324], ["Acasă Consiliul Local Hotărâri privind rectificarea bugetului local", 5],
         ["H O T Ă R Â R E A Nr. 62 din 27.10.2026 privind aprobarea indicatorilor tehnico-economici", 62], ["A ședinței extraordinare din 29 decembrie 2026 – privind modificarea Organigramei", 67], ["Acasă la noi, program cultural pentru copii", 3]]
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site", "assets", "titlu.js")
    js = "global.window={};require(%s);console.log(JSON.stringify(%s.map(x=>window.Titlu.curat(x[0],x[1]))))" % (json.dumps(p), json.dumps(T))
    R = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert R == ["Aprobarea Metodologiei de calcul al pretului masei lemnoase", "Aprobarea documentației „branșamente la rețeaua de apă”", "Rectificarea bugetului local pe anul 2026.",
                 "Aprobarea execuției bugetului la data de 30.06.2026", "Bugetul local detaliat pe anul 2026 – Rectificare", "Aprobarea modificării anexei la HCL nr. 53/2025 privind taxele locale", "Aprobarea contului de execuție – actualizare PAAP", "Rectificarea bugetului local pe anul 2026",
                 "", "Rectificarea bugetului local", "Aprobarea indicatorilor tehnico-economici", "Modificarea Organigramei", "Acasă la noi, program cultural pentru copii"]


def test_titlul_afisat():
    """Numărul rămas în față, textul paginii în loc de titlu, litera „Î” de la început; numele de persoane, recunoscute la fel în JS și în Python."""
    import json, os, shutil, subprocess
    if not shutil.which("node"):
        return
    from monitor_colector.national import PRENUME, numeste_persoana
    T = {"Înființarea serviciului public de salubrizare": None, "HCL – 156 / 2025 Privind stabilirea taxelor locale": "Stabilirea taxelor locale", "Hot. nr.40 din 29 .07.2021 privind rectificarea bugetului": "Rectificarea bugetului",
         "HCL acordarea mandatului special în adunarea generală": "Acordarea mandatului special în adunarea generală", "Hotarrea nr.106 din 14.12.2026 privind aprobarea Planului de achiziții": "Aprobarea Planului de achiziții",
         "Hotarare alocarea sumei de 45.000 lei pentru biserica din sat": "Alocarea sumei de 45.000 lei pentru biserica din sat", "37/27.11.2026 hotarare privind transformarea unor funcții": "Transformarea unor funcții",
         "Open Copy Link 2026-08-18 18 august 2026 2026-08-18": "", "R1XImE9FTkksIEhDTCAxOCBESU4gMTYuMDQuMjAyNg== GUȘOENI": "", "Hotărâre CL nr. 25 din 2026": "", "HCL Cuzdrioara 51 2021": "", "HCL nr. 34 – 38 din 29.08.2019 – luna august 2019": "",
         "HOTÃRÂREA Nr. 33 Privind modificarea organigramei": "Modificarea organigramei", "Aprobarea vânzării către Popescu Ion a unui teren": "",
         "Hota\u0306ra\u0302rea nr 72 din 22.09.2026 privind aprobarea acordului": "Aprobarea acordului", "Hotǎrârea Nr.69 – privind rectificarea bugetului local": "Rectificarea bugetului local", "Index of /primarie/hotarari/ Name Last Modified": "",
         "HCL 5/2026 Vizualizează fișierul (08 - Aprobarea Planului de lucrări.pdf)": "Aprobarea Planului de lucrări", "ează fișierul (08 - Aprobarea Planului de lucrări.pdf)": "Aprobarea Planului de lucrări",
         "Nr 71/22.12.2025 - HCL privind adoptarea impozitelor": "Adoptarea impozitelor", "Hotărârea Nr.87 – privind alegerea președintelui de ședință. Vizualizeaza aici Share Article": "Alegerea președintelui de ședință"}
    P = ["vânzarea terenului din strada Gării către Xulescu Ion", "Aprobarea vânzării către Popescu Ion a unui teren", "acordarea unui ajutor dlui. Xulescu", "Școala Gimnazială „Ion Creangă” Suceava", "strada Mihai Eminescu nr. 5", "Încheierea contractului cu numita Xuleasca", "expert evaluator Robu Doruț",
         "Aprobarea Planului Urbanistic Zonal", "amenajarea Parcului Nicolae Titulescu", "încetarea mandatului domnului consilier", "Ștefan Ion Xulescu, cetățean de onoare", "Consiliul Local Ștefan cel Mare", "Aprobarea rețelei școlare din comuna Mihai Eminescu"]
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site", "assets", "titlu.js")
    js = "global.window={};require(%s);console.log(JSON.stringify([%s.map(x=>window.Titlu.curat(x,1)),%s.map(x=>window.Titlu.nume(x))]))" % (json.dumps(p), json.dumps(list(T)), json.dumps(P))
    a, b = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert a == [k if v is None else v for k, v in T.items()]
    assert b == [numeste_persoana(x) for x in P] and b[0] and b[1] and b[2] and not b[-1] and not b[4]
    with open(p, encoding="utf-8") as f:
        assert " ".join(sorted(PRENUME)) in f.read()   # aceeași listă de prenume


def test_numarul_din_titlu():
    """Registrul care numără rândurile (Câțcău): numărul și data sunt cele din titlu."""
    from monitor_colector.national import indreapta
    H = [[48, 2026, "2026-12-22", "HCL NR. 45/22.12.2026 privind aprobarea impozitelor", "https://catcau.mol-uat.ro/storage/a.pdf"], [47, 2026, "2026-12-22", "HCL NR. 44/16.12.2026 privind rectificarea bugetului", "https://catcau.mol-uat.ro/storage/b.pdf"],
         [46, 2026, "2026-12-22", "HCL 43-16.12.2026 privind participarea", "https://catcau.mol-uat.ro/storage/c.pdf"], [41, 2026, "2026-11-03", "HCL NR. 38-2026 - PRIVIND ALEGEREA PREȘEDINTELUI", "https://catcau.mol-uat.ro/storage/d.pdf"], [30, 2026, "2026-06-01", "Regulament", "https://catcau.mol-uat.ro/storage/e.pdf"],
         [12, 2025, "2025-05-05", "HCL 12/2025 privind bugetul", "https://catcau.mol-uat.ro/storage/f.pdf"]]
    r = indreapta({"hcl": H})
    assert [x[:3] for x in r["hcl"]] == [[45, 2026, "2026-12-22"], [44, 2026, "2026-12-16"], [43, 2026, "2026-12-16"], [38, 2026, None], [12, 2025, "2025-05-05"]]
    assert indreapta(r) is r
    B = [[n, 2026, None, f"HCL {n}/2026 privind taxele", str(n)] for n in range(5)] + [[9, 2026, None, "HCL 3/2026 modificată", "z"]]
    assert len(indreapta({"hcl": B})["hcl"]) == 6
    L = [[n, 2026, None, "HCL 5 - 2026 HCL 6 - 2026 HCL 7 - 2026 HCL 8 - 2026", f"https://x.ro/HCL-{n}.pdf"] for n in (8, 7, 6, 5)]
    assert [x[0] for x in indreapta({"hcl": L})["hcl"]] == [8, 7, 6, 5]


def test_taxele_pe_anul_nou_raman_in_anul_votului(monkeypatch):
    """La 1 ianuarie, „taxe 2027” fără dată nu devine hotărâre din 2027; una votată chiar în ianuarie rămâne a anului nou."""
    from monitor_colector import national as N
    monkeypatch.setattr(N, "AN", 2027)
    monkeypatch.setattr(N, "LUNA", 1)
    alte = [[n, 2026, f"2026-{1 + n // 6:02d}-10", f"HCL {n}", f"https://x.ro/{n}.pdf"] for n in range(1, 60)]
    taxe = [63, 2026, None, "Hotărârea nr. 63 privind stabilirea impozitelor și taxelor locale pentru anul 2027", "https://x.ro/t.pdf"]
    masa = [61, 2027, None, "Hotărârea nr. 61 privind prețul masei lemnoase pe picior pentru anul 2027", "https://x.ro/m.pdf"]
    noua = [2, 2027, None, "Hotărârea nr. 2 privind rețeaua școlară pentru anul 2027", "https://x.ro/r.pdf"]
    r = N.indreapta({"hcl": [taxe, masa, noua] + alte})
    A = {x[3][:16]: x[1] for x in r["hcl"]}
    assert A["Hotărârea nr. 63"] == 2026 and A["Hotărârea nr. 61"] == 2026 and A["Hotărârea nr. 2 "] == 2027
    assert N.indreapta(r) is r
    monkeypatch.setattr(N, "LUNA", 6)   # mai târziu în an, regula veche
    assert not N.de_anul_trecut(63, 2027, [], [59])


def test_data_postarii():
    from monitor_colector.national import data_postarii as d
    assert d("Anunț proiect taxa de salubrizare pentru comuna Baia începând cu data de 1.01.2027") is None
    assert d("Proiect de hotărâre nr. 79 din 24.12.2026 privind taxa, începând cu 1 ianuarie 2027") == "2026-12-24"
    assert d("PHCL-nr.-46-din-22.12.2026-aprobare-executie") == "2026-12-22" and d("Procesul verbal al ședinței din 30 octombrie 2026") == "2026-10-30" and d(None) is None


def test_titlul_luna_si_numarul_din_fata():
    import json, os, shutil, subprocess
    if not shutil.which("node"):
        return
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site", "assets", "titlu.js")
    T = [["Decembrie.2026 cu privire la organizarea serviciului public de alimentare cu apă", 54], ["H. 120 Aprobarea documentației tehnice", 120], ["H. 12 Aprobarea documentației tehnice", 120],
         ["Aprobarea rectificării bugetului local pe anul 2026 de primariasiminicea 61-HCL-rectificare buget", 61]]
    js = "global.window={};require(%s);console.log(JSON.stringify(%s.map(x=>window.Titlu.curat(x[0],x[1]))))" % (json.dumps(p), json.dumps(T))
    assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == [
        "Organizarea serviciului public de alimentare cu apă", "Aprobarea documentației tehnice", "H. 12 Aprobarea documentației tehnice", "Aprobarea rectificării bugetului local pe anul 2026"]
