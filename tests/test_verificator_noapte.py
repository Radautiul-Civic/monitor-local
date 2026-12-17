import unittest

from monitor_colector.uat_intern import parola_in_htaccess
from monitor_colector.verificator_noapte import agrega, istoric_nou


class TestParola(unittest.TestCase):
    def test_regula_cpanel(self):
        t = 'AuthType Basic\nAuthName "Protected"\nAuthUserFile "/home/x/.htpasswds/public_html/accessinfo/passwd"\nrequire valid-user\n'
        self.assertTrue(parola_in_htaccess(t))

    def test_fara_parola(self):
        self.assertFalse(parola_in_htaccess("RewriteEngine On\n"))
        self.assertFalse(parola_in_htaccess("# AuthType Basic\n# AuthUserFile x\n# require valid-user\n"))


class TestIstoric(unittest.TestCase):
    def test_o_intrare_pe_zi(self):
        r = {"data": "2026-12-17", "scor": 90, "nota": "A", "numar": {"gasit": 40, "negasit": 6}}
        ist = istoric_nou([{"data": "2026-12-16", "scor": 89}, {"data": "2026-12-17", "scor": 1}], r)
        self.assertEqual([x["data"] for x in ist], ["2026-12-16", "2026-12-17"])
        self.assertEqual(ist[-1]["scor"], 90)
        self.assertEqual(ist[-1]["negasit"], 6)


class TestCorectii(unittest.TestCase):
    def test_agregare(self):
        a = agrega([{"site": "a.ro", "corectii": {"pv": {"automat": "negasit", "corectat": "gasit", "unde": "https://a.ro/pv"}}},
                    {"site": "b.ro", "corectii": {"pv": {"automat": "negasit", "corectat": "gasit"}, "rof": {"automat": "gasit", "corectat": "negasit"}}}])
        self.assertEqual(list(a)[0], "pv")
        self.assertEqual(a["pv"]["total"], 2)
        self.assertEqual(a["pv"]["site"], {"a.ro", "b.ro"})
        self.assertEqual(a["pv"]["unde"], ["https://a.ro/pv"])


if __name__ == "__main__":
    unittest.main()
