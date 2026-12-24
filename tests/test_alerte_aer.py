import json
import os
import unittest
from datetime import date, datetime, timedelta

from monitor_colector import alerte_aer as A
from tests.test_social import InternFals, MetaFals, foto


def h(z, o):
    return datetime(2026, 12, z, o, tzinfo=A.RO)


def serie(**k):
    """{stație: {ora: valoare}} din nord=(zi, ora de început, [valori])"""
    return {n: {h(z, o) + timedelta(hours=i): v for i, v in enumerate(L) if v is not None} for n, (z, o, L) in k.items()}


class Regula(unittest.TestCase):
    def test_doua_statii_doua_ore(self):
        D = serie(nord=(28, 17, [95, 120]), est=(28, 17, [91, 150]), centru=(28, 17, [40, 45]))
        self.assertEqual(A.alerta(D, h(28, 18)), {"nord": 120, "est": 150, "centru": 45})
        self.assertIsNone(A.alerta(serie(nord=(28, 17, [95, 120]), est=(28, 17, [90, 150])), h(28, 18)))   # fix 90 nu e peste 90
        self.assertIsNone(A.alerta(serie(nord=(28, 17, [95, 120])), h(28, 18)))

    def test_doar_ziua(self):
        D = serie(nord=(28, 5, [200] * 19), est=(28, 5, [200] * 19))
        self.assertEqual([o for o in range(6, 24) if A.alerta(D, h(28, o))], list(range(9, 22)))

    def test_una_pe_zi(self):
        D = serie(nord=(28, 8, [200] * 10), est=(28, 8, [200] * 10))
        self.assertEqual(A.decide(D, h(28, 9), {})["tip"], "alerta")
        self.assertIsNone(A.decide(D, h(28, 12), {"alerte": {"2026-12-28": {}}}))

    def test_titlul(self):
        self.assertIn("foarte", A.texte_alerta({"nord": 140.2, "est": 95})[1])
        self.assertIn("extrem", A.texte_alerta({"nord": 141, "est": 95})[1])

    def test_mai_curat(self):
        D = serie(nord=(29, 17, [100, 180, 90] + [40] * 20), est=(29, 17, [90, 90, 90] + [30] * 20), centru=(29, 17, [60] * 3 + [10] * 20))
        Z = {"2026-12-28": {}, "2026-12-29": {}}
        d = A.decide(D, h(30, 10), {"alerte": Z})
        self.assertEqual(d["tip"], "curat")
        self.assertIn("Ieri, la ora 18:00, aparatul de la Bazar Auto arăta 180. Acum arată 40.", d["randuri"][0])
        self.assertIsNone(A.decide(D, h(30, 10), {"alerte": Z, "curat": ["2026-12-30"]}))   # o singură dată
        self.assertIsNone(A.decide(D, h(30, 10), {"alerte": {"2026-12-29": {}}}))            # o singură zi cu alertă
        self.assertIsNone(A.decide(D, h(30, 7), {"alerte": Z}))                              # noaptea
        D["est"][h(30, 9)] = 50
        self.assertIsNone(A.decide(D, h(30, 10), {"alerte": Z}))

    def test_varf_izolat(self):
        self.assertEqual(A.maxim_zi(serie(nord=(28, 10, [50, 400, 60, 90, 100, 95])), date(2026, 12, 28)), (100, "nord", 14))


class Date(unittest.TestCase):
    def test_raspunsul_iqair(self):
        j = {"historical": {"hourly": [{"ts": "2026-12-23T23:00:00.000Z", "pm25": {"conc": 84}}, {"ts": "2026-12-23T22:00:00.000Z", "p2_sum": 100, "p2_count": 8},
                                       {"ts": "2026-12-23T21:00:00.000Z", "tp": 1}]}}
        self.assertEqual(A.ore_din_raspuns(j), {h(24, 1): 84, h(24, 0): 12.5})
        self.assertEqual(A.ore_din_raspuns(None), {})

    def test_pagina(self):
        s = A.pagina({"nord": 120, "est": 60}, h(28, 18), *A.texte_alerta({"nord": 120, "est": 60}))
        self.assertIn("Rădăuți, luni, 28 decembrie<br>între orele 18 și 19", s)
        self.assertEqual(s.count("fără<br>date"), 3)
        self.assertFalse("—" in s or "–" in s)


class Publicare(unittest.TestCase):
    D = serie(nord=(28, 8, [200] * 10), est=(28, 8, [200] * 10))

    def desen(self, html, dest):
        return foto(dest, 1080, 1920)

    def test_publica_si_tine_minte(self):
        I, M, st = InternFals(), MetaFals(), {}
        r = A.publica(I, M, A.decide(self.D, h(28, 9), st), h(28, 9), st, self.desen)
        self.assertTrue(all(x["ok"] for x in r.values()))
        self.assertEqual(set(r), {"ig_story", "fb_story"})
        self.assertEqual(I.json(A.STARE)["alerte"]["2026-12-28"]["stare"], "publicat")
        self.assertEqual(list(I.f), [A.STARE])   # fotografia și folderul public s-au șters

    def test_esec_total_se_reia_de_trei_ori(self):
        class Picat(MetaFals):
            def _r(self, *a, **k):
                raise RuntimeError("Meta 500")
        I, st = InternFals(), {}
        for i in range(3):
            d = A.decide(self.D, h(28, 9 + i), st)
            self.assertIsNotNone(d)
            A.publica(I, Picat(), d, h(28, 9 + i), st, self.desen)
        self.assertIsNone(A.decide(self.D, h(28, 13), st))

    def test_nu_porneste_inainte_de_27(self):
        self.assertEqual(A.ruleaza(acum=h(26, 12), I=None, D={}), 0)

    def test_resurse(self):
        for f in ("harta.jpg", "sigla-completa.png", "BricolageGrotesque-ExtraBold.ttf"):
            self.assertTrue(os.path.exists(os.path.join(A.RES, f)))


if __name__ == "__main__":
    unittest.main()
