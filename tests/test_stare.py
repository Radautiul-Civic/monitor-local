import json
import os
import sqlite3
import tempfile
import unittest

from monitor_colector import stare


class TestStare(unittest.TestCase):
    def _baza(self, d, hcl):
        p = os.path.join(d, "m.sqlite")
        if os.path.exists(p):
            os.remove(p)
        db = sqlite3.connect(p)
        db.execute("CREATE TABLE hcl (id INTEGER)")
        db.executemany("INSERT INTO hcl VALUES (?)", [(i,) for i in range(hcl)])
        db.commit()
        db.close()
        return p

    def test_scaderea_da_alerta_cresterea_nu(self):
        with tempfile.TemporaryDirectory() as d:
            ist, ies = os.path.join(d, "i.json"), os.path.join(d, "s.json")
            open(os.path.join(d, "urbanism.json"), "w").write("x" * 1000)
            r1 = stare.ruleaza(self._baza(d, 2600), d, "2026-12-01", ist, ies)
            self.assertEqual(r1["alerte"], [])
            r2 = stare.ruleaza(self._baza(d, 2640), d, "2026-12-02", ist, ies)
            self.assertEqual(r2["alerte"], [])
            open(os.path.join(d, "urbanism.json"), "w").write("{}")
            r3 = stare.ruleaza(self._baza(d, 334), d, "2026-12-03", ist, ies)
            chei = [a["cheie"] for a in r3["alerte"]]
            self.assertIn("hcl", chei)
            self.assertIn("f_urbanism", chei)
            # a doua zi după pierdere alerta rămâne: reperul e cea mai bună valoare din ultimele 7 zile
            r4 = stare.ruleaza(self._baza(d, 340), d, "2026-12-04", ist, ies)
            self.assertIn("hcl", [a["cheie"] for a in r4["alerte"]])
            self.assertEqual(len(json.load(open(ist))), 4)

    def test_scaderea_acceptata_devine_reper(self):
        with tempfile.TemporaryDirectory() as d:
            ist, ies = os.path.join(d, "i.json"), os.path.join(d, "s.json")
            stare.ruleaza(self._baza(d, 2600), d, "2026-12-01", ist, ies)
            r = stare.ruleaza(self._baza(d, 2000), d, "2026-12-02", ist, ies, accepta=True)
            self.assertEqual(r["alerte"], [])
            self.assertEqual(stare.ruleaza(self._baza(d, 2000), d, "2026-12-02", ist, ies)["alerte"], [])   # a doua rulare din zi
            self.assertEqual(stare.ruleaza(self._baza(d, 2001), d, "2026-12-03", ist, ies)["alerte"], [])
            self.assertTrue(stare.ruleaza(self._baza(d, 1800), d, "2026-12-04", ist, ies)["alerte"])

    def test_aceeasi_zi_se_inlocuieste(self):
        with tempfile.TemporaryDirectory() as d:
            ist, ies = os.path.join(d, "i.json"), os.path.join(d, "s.json")
            stare.ruleaza(self._baza(d, 2600), d, "2026-12-01", ist, ies)
            stare.ruleaza(self._baza(d, 2601), d, "2026-12-01", ist, ies)
            self.assertEqual(len(json.load(open(ist))), 1)


if __name__ == "__main__":
    unittest.main()
