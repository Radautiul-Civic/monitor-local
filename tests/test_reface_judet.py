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
