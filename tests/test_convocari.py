import unittest
from datetime import date

from monitor_colector import convocari as C

POST = {"id": 10236, "date": "2026-12-09T16:40:00", "modified": "2026-12-10T08:41:34", "link": "https://primariaradauti.ro/dispozitia-870-din-2026/",
        "title": {"rendered": "Dispozitia nr. 870/09.12.2026 privind convocarea de îndată a Consiliului Local al Municipiului Rădăuți în ședință extraordinară în data de 10.12.2026 ora 10:00"},
        "content": {"rendered": '<object data="https:\\/\\/x.ro\\/a-1.pdf"></object><a href="https://x.ro/a-1.pdf">x</a>'}}


class TestConvocari(unittest.TestCase):
    def test_noua(self):
        (c,) = C.de_facut([POST, {"id": 1, "title": {"rendered": "Dispozitia nr. 1 privind numirea"}}], {}, date(2026, 12, 10))
        self.assertEqual((c["data"], c["ora"], c["tip"], c["nr_dispozitie"], c["pdf"]), ("2026-12-10", "10:00", "extraordinara_de_indata", "870", ["https://x.ro/a-1.pdf"]))

    def test_deja_procesata_sau_veche(self):
        self.assertEqual(C.de_facut([POST], {"10236": {"modificat": POST["modified"], "ordinea_de_zi": [{"nr": 1}]}}, date(2026, 12, 10)), [])
        self.assertEqual(C.de_facut([POST], {}, date(2026, 12, 20)), [])
        self.assertEqual(len(C.de_facut([dict(POST, modified="2026-12-10T09:00:00")], {"10236": {"modificat": POST["modified"], "ordinea_de_zi": [1]}}, date(2026, 12, 10))), 1)


if __name__ == "__main__":
    unittest.main()
