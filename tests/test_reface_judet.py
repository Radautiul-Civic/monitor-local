import json

from monitor_colector import intern_ftp, national as N


def test_reface_judet(monkeypatch):
    b = "accessinfo/judete/date/x/"
    F = {b + "judet.json": {"judet": "X", "slug": "x", "uat": [{"slug": "a", "nume": "Alfa", "hcl": 1, "ani": {"2026": 1}}, {"slug": "b", "nume": "Beta"}]},
         b + "loc/a.json": {"slug": "a", "hcl_pe_ani": {"2026": 1}, "hcl": [[7, 2026, None, "HCL 7", "https://a.ro/7.pdf"]]},
         b + "subiecte.json": {"a": {"https://a.ro/7.pdf": {"nr": 7, "s": "ok", "z": "2026-06-20", "o": "privind aprobarea taxelor speciale pentru anul 2027"}}}}
    scrise = []

    class I:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def json(self, p, implicit=None):
            return json.loads(json.dumps(F.get(p, implicit)))

        def scrie(self, p, d):
            scrise.append(p)
            F[p] = d
    monkeypatch.setattr(intern_ftp, "Intern", I)
    N.reface_judet("x")
    assert F[b + "loc/a.json"]["hcl"][0][2:4] == ["2026-06-20", "Hotărârea nr. 7/2026 privind aprobarea taxelor speciale pentru anul 2027"]
    assert F[b + "judet.json"]["uat"][0]["ultima"] == "2026-06-20"
    assert len(F[b + "cautare.json"]["r"]) == 1
    scrise.clear()
    N.reface_judet("x")   # a doua oară nu mai are ce schimba
    assert b + "loc/a.json" not in scrise and b + "judet.json" not in scrise


def test_reluarea(monkeypatch, tmp_path):
    """Recitirea în afara rândului: nota rămâne dacă site-ul e același; la un site care era al altei localități se șterg și hotărârile, și nota."""
    b = "accessinfo/judete/date/x/"
    F = {b + "judet.json": {"judet": "X", "slug": "x", "uat": [{"slug": "a", "nume": "Alfa", "tip": "comună", "site": "https://a.ro/", "scor": 70, "nota": "B", "loc": 2},
                                                                {"slug": "b", "nume": "Beta", "tip": "comună", "site": "https://beta-dinaltjudet.ro/", "hcl": 9, "scor": 80, "nota": "B", "loc": 1}]},
         b + "loc/b.json": {"slug": "b", "site": "https://beta-dinaltjudet.ro/", "hcl": [[1, 2026, None, "HCL 1 a altora", "u"]], "hcl_pe_ani": {"2026": 1}},
         "accessinfo/clasament/x.json": {"uat": [{"slug": "b", "nume": "Beta", "tip": "comună", "scor": 80, "loc": 1}, {"slug": "a", "nume": "Alfa", "tip": "comună", "scor": 70, "loc": 2}]}}

    class I:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def json(self, p, implicit=None):
            return json.loads(json.dumps(F.get(p, implicit)))

        def scrie(self, p, d):
            F[p] = json.loads(json.dumps(d)) if isinstance(d, dict) else d
    monkeypatch.setattr(intern_ftp, "Intern", I)
    monkeypatch.setattr(N, "lista", lambda j: {"judet": "X", "uat": [{"slug": "a", "nume": "Alfa", "tip": "comună", "judet": "X", "siruta": "1", "site": "https://www.a.ro"}, {"slug": "b", "nume": "Beta", "tip": "comună", "judet": "X", "siruta": "2", "site": None}]})
    assert [u["slug"] for u in N.de_reluat("goale", "x", I())] == ["a", "b"]
    assert [u["slug"] for u in N.de_reluat("necitite", "x", I())] == ["a", "b"]   # „a” nu are fișă: necitită; „b” și-a schimbat site-ul
    F[b + "loc/a.json"] = {"stare": "hotărârile sunt publicate pe emol.ro, care nu permite citirea automată"}
    assert [u["slug"] for u in N.de_reluat("necitite", "x", I())] == ["b"]
    del F[b + "loc/a.json"]
    assert N.acelasi_site({"site": "http://www.vechi.ro/"}, {"site": "https://nou.ro/", "alias": ["vechi.ro"]}) and not N.acelasi_site({"site": "http://vechi.ro/"}, {"site": "https://nou.ro/"})
    gol = {"v": N.VERSIUNE, "tip": "comună", "judet": "X", "actualizat": N.AZI, "pv": [], "proiecte": [], "sedinte": []}
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "a.loc.json").write_text(json.dumps(dict(gol, slug="a", nume="Alfa", site="https://www.a.ro", stare="ok", hcl_pe_ani={"2026": 1}, hcl=[[3, 2026, "2026-02-03", "HCL 3 privind bugetul", "https://a.ro/3.pdf"]])))
    (tmp_path / "x" / "b.loc.json").write_text(json.dumps(dict(gol, slug="b", nume="Beta", site=None, stare="fără site oficial găsit", hcl_pe_ani={}, hcl=[])))
    N.scrie_reluate(str(tmp_path))
    A, B = F[b + "judet.json"]["uat"]
    assert A["hcl"] == 1 and A["scor"] == 70 and A["ultima"] == "2026-02-03" and not B.get("hcl") and "scor" not in B and "site" not in B
    assert F[b + "loc/b.json"]["hcl"] == [] and "scor" not in F["accessinfo/clasament/x.json"]["uat"][0] and F["accessinfo/clasament/x.json"]["uat"][1]["loc"] == 1
