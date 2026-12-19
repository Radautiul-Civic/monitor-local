"""Colectorii comunelor (Bilca, Frătăuții Vechi, Frătăuții Noi), pe răspunsuri date, fără rețea."""
import unittest

from monitor_colector import alte_orase as A


class R:
    def __init__(self, j, cod=200):
        self._j, self.status_code = j, cod

    def json(self):
        return self._j

    def raise_for_status(self):
        pass


class S:
    delay = 0

    def __init__(self, f):
        self.s = type("X", (), {"get": staticmethod(f)})()


class TestComune(unittest.TestCase):
    def test_bilca(self):
        M = [{"id": 1, "date": "2026-12-18T09:51:11", "title": {"rendered": "Bilca, HCL 88 din 14 decembrie 2026"}, "source_url": "https://primaria-bilca.ro/wp-content/uploads/2026/12/Bilca-HCL-88-din-14-decembrie-2026.pdf", "post": 1556},
             {"id": 2, "date": "2026-12-10T13:53:30", "title": {"rendered": "Bilca, DP 357 din 08 decembrie 2026"}, "source_url": "https://primaria-bilca.ro/wp-content/uploads/2026/12/Bilca-DP-357.pdf", "post": 72},
             {"id": 3, "date": "2026-12-18T15:51:59", "title": {"rendered": "Publicatie de căsătorie X si Y"}, "source_url": "https://primaria-bilca.ro/wp-content/uploads/2026/12/Publicatie-de-casatorie.pdf", "post": 642},
             {"id": 4, "date": "2026-12-11T14:47:04", "title": {"rendered": "Oferta 142"}, "source_url": "https://primaria-bilca.ro/wp-content/uploads/2026/12/Oferta-142.pdf", "post": 6658}]
        out = A.bilca(S(lambda url, params=None, timeout=None: R(M if params["page"] == 1 else [], 200 if params["page"] == 1 else 400)))
        self.assertEqual([(o["sursa"], o.get("nr"), o.get("an"), o["data"]) for o in out], [("hcl", 88, 2026, "2026-12-14"), ("dispozitii", None, None, "2026-12-08")])

    def test_fratautiivechi(self):
        def get(url, params=None, timeout=None):
            if params["archiveYear"] != 2025:
                return R({"x": [], "pagination": {"last_page": 0}})
            if "adopted" in url:
                return R({"adopted_decisions": [{"id": 399, "title": "Hotărâre privind bugetul", "add_date": "2025-05-13", "adopted_number": 18,
                                                 "document": {"url": "/api/uploads/adopted_decision/document/399/HCL_18.pdf"}}], "pagination": {"last_page": 1}})
            if "verbal" in url:
                return R({"verbal_sessions": [{"id": 5, "title": "Proces verbal ședința din 13.05.2025", "add_date": "2025-05-20", "document": {"url": "/api/uploads/v/5/pv.pdf"}}], "pagination": {"last_page": 1}})
            return R({"x": [], "pagination": {"last_page": 0}})
        out = A.fratautiivechi(S(get), ani=[2025])
        self.assertEqual(out[0]["sursa"], "hcl")
        self.assertEqual((out[0]["nr"], out[0]["an"], out[0]["url"]), (18, 2025, "https://www.primariafratautiivechi.ro/api/uploads/adopted_decision/document/399/HCL_18.pdf"))
        self.assertEqual(out[1]["sursa"], "pv")

    def test_luna_an(self):
        self.assertEqual(A._luna_an("HCL luna august 2021"), "2021-08-01")


if __name__ == "__main__":
    unittest.main()
