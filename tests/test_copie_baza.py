import os
import sqlite3
import tempfile
import unittest

from monitor_colector import copie_baza as cb


def _baza(p, hcl=3, docs=2):
    db = sqlite3.connect(p)
    db.execute("CREATE TABLE hcl (id INTEGER)")
    db.execute("CREATE TABLE documents (url TEXT, text_path TEXT)")
    db.executemany("INSERT INTO hcl VALUES (?)", [(i,) for i in range(hcl)])
    db.executemany("INSERT INTO documents VALUES (?, ?)", [(str(i), "t") for i in range(docs)])
    db.commit()
    db.close()


class TestCopieBaza(unittest.TestCase):
    def test_nu_salveaza_baza_subtire(self):
        ok, _ = cb.poate_salva({"hcl": 334, "documente": 900, "cu_text": 500}, None)
        self.assertFalse(ok)

    def test_nu_inlocuieste_copia_buna_cu_una_mai_mica(self):
        vechi = {"hcl": 4000, "documente": 20000, "cu_text": 15000}
        ok, motiv = cb.poate_salva({"hcl": 4000, "documente": 12000, "cu_text": 15000}, vechi)
        self.assertFalse(ok)
        self.assertIn("documente", motiv)
        ok, _ = cb.poate_salva({"hcl": 4010, "documente": 20100, "cu_text": 15200}, vechi)
        self.assertTrue(ok)

    def test_arhiva_ia_baza_si_textele_dar_nu_pdf_urile(self):
        with tempfile.TemporaryDirectory() as d:
            data = os.path.join(d, "data")
            os.makedirs(os.path.join(data, "docs", "2024"))
            os.makedirs(os.path.join(data, "raw"))
            db = os.path.join(data, "monitor.sqlite")
            _baza(db, hcl=5)
            open(os.path.join(data, "docs", "2024", "a.pdf"), "wb").write(b"%PDF")
            open(os.path.join(data, "docs", "2024", "a.pdf.txt"), "w").write("text OCR")
            open(os.path.join(data, "raw", "x.json"), "w").write("{}")
            arh = os.path.join(d, "b.tar.gz")
            n = cb.fa_arhiva(data, db, arh)
            self.assertEqual(n, 1)
            dest = os.path.join(d, "nou")
            cb.extrage(arh, dest)
            self.assertEqual(cb.numara(os.path.join(dest, "monitor.sqlite"))["hcl"], 5)
            self.assertTrue(os.path.exists(os.path.join(dest, "docs", "2024", "a.pdf.txt")))
            self.assertFalse(os.path.exists(os.path.join(dest, "docs", "2024", "a.pdf")))
            self.assertFalse(os.path.exists(os.path.join(dest, "raw")))

    def test_numara_baza_lipsa(self):
        self.assertEqual(cb.numara("/nu/exista.sqlite")["hcl"], 0)


if __name__ == "__main__":
    unittest.main()
