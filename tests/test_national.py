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
