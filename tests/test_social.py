import os
import tempfile
import unittest
from datetime import datetime

from monitor_colector import social as S


class TestSocial(unittest.TestCase):
    def test_de_publicat(self):
        C = [{"id": "a", "stare": "in_asteptare", "cand": ""}, {"id": "b", "stare": "in_asteptare", "cand": "2026-12-14T18:00"},
             {"id": "c", "stare": "anulat"}, {"id": "d", "stare": "in_asteptare"}, {"id": "e", "stare": "in_asteptare"}]
        st = {"d": {"stare": "publicat"}, "e": {"stare": "fara_acces"}}
        self.assertEqual([c["id"] for c in S.de_publicat(C, st, datetime(2026, 12, 14, 17, 0, tzinfo=S.RO))], ["a"])   # fara_acces nu pleacă singură
        self.assertEqual([c["id"] for c in S.de_publicat(C, st, datetime(2026, 12, 14, 18, 0, tzinfo=S.RO))], ["a", "b", "e"])

    def test_vertical(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            Image.new("RGB", (1080, 1080), (0, 0, 255)).save(os.path.join(t, "1.png"))
            v = S.vertical(os.path.join(t, "1.png"), os.path.join(t, "v.jpg"))
            im = Image.open(v)
            self.assertEqual(im.size, (1080, 1920))
            self.assertEqual(im.getpixel((540, 100))[:3], S.FUNDAL)


if __name__ == "__main__":
    unittest.main()
