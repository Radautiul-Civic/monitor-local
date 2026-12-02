import unittest

from monitor_colector import inregistrari as ir

FB = "https://www.facebook.com/61559725245078/videos/"


class _Intern:
    def __init__(self, video, ev=None):
        self.f = {"intern/date/video.json": video, ir.EVIDENTA: ev or {}}
        self.urcate = []

    def json(self, p, implicit=None):
        return self.f.get(p, implicit)

    def scrie(self, p, d):
        self.f[p] = d

    def urca(self, local, p):
        self.urcate.append(p)


class TestArhivaInregistrari(unittest.TestCase):
    def test_cele_noi_intai_si_fara_cele_arhivate(self):
        v = [{"data": "2026-10-22", "url": FB + "1"}, {"data": "2026-11-27", "url": FB + "2"}, {"data": "2026-09-24", "url": FB + "3"}]
        ev = {"arhivate": {"2026-09-24-3": {}}}
        self.assertEqual([x["id"] for x in ir.de_arhivat(v, ev)], ["2026-11-27-2", "2026-10-22-1"])

    def test_si_sedintele_transcrise_inainte_de_arhiva(self):
        v = [{"data": "2026-11-27", "url": FB + "2"}]
        ciorne = {"2026-11-27-2": {"url": FB + "2"}, "2026-09-24-5": {"url": FB + "5", "data_sedinta": "2026-09-24"}}
        self.assertEqual([x["id"] for x in ir.de_arhivat(v, {}, ciorne)], ["2026-11-27-2", "2026-09-24-5"])

    def test_link_mort_se_reincearca_pana_la_limita(self):
        v = [{"data": "2026-10-22", "url": FB + "1"}]
        ev = {"esuate": {"2026-10-22-1": {"url": FB + "1", "incercari": ir.MAX_INCERCARI}}}
        self.assertEqual(ir.de_arhivat(v, ev), [])
        ev["esuate"]["2026-10-22-1"]["incercari"] = 3
        self.assertEqual(len(ir.de_arhivat(v, ev)), 1)

    def test_arhiveaza_si_noteaza_esecurile(self):
        I = _Intern([{"data": "2026-11-27", "url": FB + "2"}, {"data": "2026-10-30", "url": FB + "9"}])

        def desc(url, dest):
            if url.endswith("9"):
                raise RuntimeError("ERROR: [facebook] 9: This video is unavailable")
            open(dest, "wb").write(b"OggS" * 10)
            return 7200

        st = ir.arhiveaza(I, minute=5, descarca=desc)
        self.assertEqual((st["arhivate"], st["esuate"]), (1, 1))
        self.assertEqual(I.urcate, ["intern/inregistrari/2026-11-27-2.opus"])
        ev = I.f[ir.EVIDENTA]
        self.assertEqual(ev["arhivate"]["2026-11-27-2"]["secunde"], 7200)
        self.assertIn("unavailable", ev["esuate"]["2026-10-30-9"]["eroare"])
        self.assertEqual(ev["esuate"]["2026-10-30-9"]["incercari"], 1)
        ir.arhiveaza(I, minute=5, descarca=desc)
        self.assertEqual(I.f[ir.EVIDENTA]["esuate"]["2026-10-30-9"]["incercari"], 2)


if __name__ == "__main__":
    unittest.main()
