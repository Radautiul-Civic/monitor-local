import json
import os
import tempfile
import unittest
from datetime import datetime

from monitor_colector import social as S
from tools import posteaza as T


class InternFals:
    """Zona internă, în memorie."""
    def __init__(self, f=None):
        self.f = dict(f or {})

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def json(self, p, implicit=None):
        return json.loads(self.f[p]) if p in self.f else implicit

    def scrie(self, p, d):
        self.f[p] = json.dumps(d)

    def urca(self, local, p):
        with open(local, "rb") as g:
            self.f[p] = g.read()

    def descarca(self, p, dest):
        if p not in self.f:
            return False
        with open(dest, "wb") as g:
            g.write(self.f[p])
        return True

    def sterge(self, p):
        return self.f.pop(p, None) is not None

    def sterge_folder(self, p):
        return True


class MetaFals(S.Meta):
    """Notează cererile către Graph API, fără rețea."""
    def __init__(self):
        super().__init__("PAG", "tok", "IG", object())
        self.cereri = []

    def _r(self, metoda, cale, **d):
        self.cereri.append((metoda, cale, d))
        return {"id": f"x{len(self.cereri)}", "status_code": "FINISHED", "permalink": "https://www.instagram.com/p/abc/"}


def foto(p, w, h):
    from PIL import Image
    Image.new("RGB", (w, h), (200, 30, 30)).save(p, "JPEG")
    return p


IDC = "chat-20261221-190000-abcdef"


class TestSocial(unittest.TestCase):
    def test_de_publicat(self):
        C = [{"id": "a", "stare": "in_asteptare", "cand": ""}, {"id": "b", "stare": "in_asteptare", "cand": "2026-12-14T18:00"},
             {"id": "c", "stare": "anulat"}, {"id": "d", "stare": "in_asteptare"}, {"id": "e", "stare": "in_asteptare"}]
        st = {"d": {"stare": "publicat"}, "e": {"stare": "fara_acces"}}
        self.assertEqual([c["id"] for c in S.de_publicat(C, st, datetime(2026, 12, 14, 17, 0, tzinfo=S.RO))], ["a"])   # fara_acces nu pleacă singură
        self.assertEqual([c["id"] for c in S.de_publicat(C, st, datetime(2026, 12, 14, 18, 0, tzinfo=S.RO))], ["a", "b"])

    def test_vertical(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            Image.new("RGB", (1080, 1080), (0, 0, 255)).save(os.path.join(t, "1.png"))
            v = S.vertical(os.path.join(t, "1.png"), os.path.join(t, "v.jpg"))
            im = Image.open(v)
            self.assertEqual(im.size, (1080, 1920))
            self.assertEqual(im.getpixel((540, 100))[:3], S.FUNDAL)

    def test_postare_libera(self):
        """Fotografii de orice proporție: Facebook le ia întregi, Instagram în aceeași proporție permisă, story 9:16."""
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            I = InternFals()
            for n, (w, h) in {"1.jpg": (900, 1600), "2.jpg": (3000, 1000)}.items():
                I.urca(foto(os.path.join(t, n), w, h), f"intern/postari/{IDC}/{n}")
            c = T.valideaza({"id": IDC, "cartoane": ["1.jpg", "2.jpg"], "formate": ["ig_story", "fb_postare", "ig_carusel"], "texte": {"facebook": "Salut\ntuturor", "instagram": "Salut"}})
            self.assertEqual((c["titlu"], c["story"], c["formate"]), ("Salut", ["1.jpg"], ["fb_postare", "ig_carusel", "ig_story"]))
            f = S.pregateste(I, c, t)
            dim = lambda k, n: Image.open(f[k][n]).size   # noqa: E731
            self.assertEqual([dim("ig", n) for n in c["cartoane"]], [(1080, 1350)] * 2)
            self.assertEqual([dim("patrat", n) for n in c["cartoane"]], [(900, 1600), (2048, 683)])
            self.assertEqual(dim("vertical", "2.jpg"), (1080, 1920))
            M = MetaFals()
            rez = S.publica_cerere(I, M, c, t)
            self.assertTrue(all(r["ok"] for r in rez.values()), rez)
            self.assertEqual(S.linkuri(rez["ig_story"]), ["https://www.instagram.com/p/abc/"])
            self.assertFalse([p for p in I.f if p.startswith("media-social/")])   # nimic public rămas
            S.curata(I, c)
            self.assertEqual(I.f, {})

    def test_doar_text(self):
        c = T.valideaza({"id": IDC, "formate": ["fb_postare"], "texte": {"facebook": "Articol nou"}, "link": "https://www.radautiulcivic.ro/x"})
        M = MetaFals()
        with tempfile.TemporaryDirectory() as t:
            self.assertTrue(S.publica_cerere(InternFals(), M, c, t)["fb_postare"]["ok"])
        self.assertEqual(M.cereri, [("POST", "PAG/feed", {"message": "Articol nou", "link": "https://www.radautiulcivic.ro/x"})])

    def test_primul_comentariu(self):
        """Linkul merge în primul comentariu; dacă acesta pică, postarea rămâne publicată."""
        c = T.valideaza({"id": IDC, "formate": ["fb_postare"], "texte": {"facebook": "Salut", "comentariu": "https://www.radautiulcivic.ro/x"}})
        M = MetaFals()
        with tempfile.TemporaryDirectory() as t:
            r = S.publica_cerere(InternFals(), M, c, t)["fb_postare"]
            self.assertEqual(M.cereri[-1], ("POST", "x1/comments", {"message": "https://www.radautiulcivic.ro/x"}))
            self.assertTrue(r["ok"] and r["comentariu"])
            M.fb_comentariu = lambda *a: (_ for _ in ()).throw(RuntimeError("Meta 403"))
            r = S.publica_cerere(InternFals(), M, c, t)["fb_postare"]
        self.assertTrue(r["ok"])
        self.assertIn("403", r["comentariu_eroare"])
        with self.assertRaises(ValueError):
            T.valideaza({"id": IDC, "cartoane": ["1.jpg"], "formate": ["ig_carusel"], "texte": {"instagram": "a", "comentariu": "b"}})

    def test_validare(self):
        bun = {"id": IDC, "cartoane": ["1.jpg"], "formate": ["fb_postare"], "texte": {"facebook": "a"}}
        T.valideaza(bun)
        for rau in ({"id": "../x"}, {"cartoane": ["../1.jpg"]}, {"cartoane": ["1.jpg", "1.jpg"]}, {"formate": ["altceva"]}, {"formate": []}, {"texte": {}},
                    {"cartoane": [], "formate": ["ig_story"]}, {"formate": ["ig_carusel"], "texte": {"instagram": "a" * 2201}},
                    {"link": "https://exemplu.ro"}, {"cartoane": [], "link": "javascript:alert(1)"}, {"cand": "mâine"}):
            with self.assertRaises(ValueError, msg=str(rau)):
                T.valideaza({**bun, **rau})

    def test_din_chat(self):
        """Drumul din discuția cu Claude: pachet criptat, coadă, fără dublură, probă, anulare."""
        with tempfile.TemporaryDirectory() as t:
            c = T.valideaza({"id": IDC, "cartoane": ["1.jpg"], "formate": ["fb_postare"], "texte": {"facebook": "Secret până mâine"}, "cand": "2030-01-01T10:00"})
            b = T.impacheteaza(c, [foto(os.path.join(t, "poza.jpg"), 4000, 3000)], "cheia")
            self.assertNotIn(b"Secret", b)
            pk, ev = os.path.join(t, "pachet.bin"), os.path.join(t, "ev.json")
            with open(pk, "wb") as g:
                g.write(b)

            def ruleaza(I, **i):
                with open(ev, "w") as g:
                    json.dump({"inputs": {"id": IDC, "cheie": "cheia", **i}}, g)
                os.environ["GITHUB_EVENT_PATH"] = ev
                try:
                    return T.preia(I, pk)
                finally:
                    del os.environ["GITHUB_EVENT_PATH"]
            I = InternFals()
            self.assertEqual(ruleaza(I, proba="true"), "proba")
            self.assertEqual(I.f, {})   # proba nu lasă nimic în urmă
            with self.assertRaises(RuntimeError):
                ruleaza(I, cheie="alta")
            self.assertEqual(ruleaza(I), "programat")
            self.assertEqual(ruleaza(I), "programat")
            self.assertEqual(len(S.toate_cererile(I)), 1)
            self.assertIn(f"intern/postari/{IDC}/1.jpg", I.f)
            self.assertEqual(S.de_publicat(S.toate_cererile(I), {}), [])
            self.assertEqual(ruleaza(I, anuleaza="true"), "anulat")
            self.assertNotIn(f"intern/postari/{IDC}/1.jpg", I.f)
            with self.assertRaises(ValueError):
                ruleaza(I, anuleaza="true")


if __name__ == "__main__":
    unittest.main()
