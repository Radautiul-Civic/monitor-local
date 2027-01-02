import importlib.util
import json
import os

from monitor_colector import clasament, national as n

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = importlib.util.spec_from_file_location("jl", os.path.join(R, "tools", "judete_lista.py"))
jl = importlib.util.module_from_spec(S)
S.loader.exec_module(jl)


def test_oficial():
    assert jl.oficial("<a>Hotărâri</a><a>Declarații de avere</a><p>Legea 544</p>")
    assert jl.oficial("Polgármesteri hivatal Alpolgármester Anyakönyv Urbanisztika határozatok")
    assert not jl.oficial("<h1>Târgu Jiu</h1> Primăria recomandă: Coloana Infinitului, hoteluri, restaurante, traseu")


def test_corecteaza():
    U = [{"slug": "a", "nume": "A", "site": "https://a-turism.ro/", "hcl": 5, "scor": 60, "nota": "C"}, {"slug": "b", "nume": "B", "site": "https://www.b.ro/", "hcl": 7, "scor": 80, "loc": 2},
         {"slug": "c", "nume": "C", "site": "https://c.ro/", "scor": 2, "nota": "F"}, {"slug": "d", "nume": "D", "inrolat": "d", "site": "https://x.ro/", "scor": 10}]
    s, sch = n.corecteaza(U, {"a": {"site": None}, "b": {"site": "https://b.ro/"}, "c": {"site": "https://c.ro/"}, "d": {"site": "https://y.ro"}})
    assert s == ["a"] and sch and "hcl" not in U[0] and "scor" not in U[0] and U[1]["hcl"] == 7 and U[1]["loc"] == 1 and "scor" not in U[2] and U[3]["scor"] == 10


def test_nota_nesigura(tmp_path):
    L = tmp_path / "l.json"
    L.write_text(json.dumps({"judet": "Vrancea", "uat": [{"slug": "x", "nume": "X", "tip": "comună", "site": "https://x.ro"}]}))
    (tmp_path / "x.json").write_text(json.dumps({"scor": 2, "nota": "F", "numar": {"gasit": 1}, "data": "2026-12-22"}))
    C, r = clasament.construieste(str(tmp_path), str(L))
    assert "scor" not in C["uat"][0] and C["uat"][0]["eroare"] == clasament.NESIGUR and not r


def test_alt_judet():
    p = "<p>Primăria Valea Lungă, județul Dâmbovița</p><a>Consiliul Județean Dâmbovița</a> tel. 0245 123 456, fax 0245/123457"
    assert jl.judete_pomenite(p)["dambovita"] == 6
    assert jl.alt_judet(p, "Alba") == "dambovita" and jl.alt_judet(p, "Dâmbovița") is None
    assert jl.alt_judet("Comuna X, județul Alba. Tel 0258 111 222. Parteneri: județul Cluj, județul Cluj, județul Cluj, județul Cluj", "Alba") is None   # și ale noastre sunt acolo
    assert jl.alt_judet("Primăria X", "Alba") is None


def test_lista_pastreaza_nu_site():
    u = {"siruta": "1", "slug": "x", "nume": "X", "tip": "comună", "site": None, "nu_site": ["x.ro"]}
    jl.pagina, vechi = (lambda url: ("https://x.ro/", "<a>Primăria X</a> județul Alba " * 3 + "hotărâri declarații de avere 544", 200)), jl.pagina
    try:
        assert jl.unul(dict(u), "Alba", {})["site"] is None
    finally:
        jl.pagina = vechi


def test_domeniu_ocupat():
    p = "<p>Primăria Nucșoara, județul Argeș, hotărâri 544 declarații de avere</p>"
    assert jl.e_primaria("<title>Primăria Nucșoara</title>" + p, "Nucșoara", "Argeș") and not jl.e_primaria("<title>Zinx Casino site oficial</title>" + p, "Nucșoara", "Argeș")
    assert jl.e_primaria("<p>COMUNA B&#194;RS&#258;U, primăria, județul Satu Mare</p>", "Bârsău", "Satu Mare")


def test_adresele_stiute(monkeypatch):
    u = {"siruta": "9", "slug": "x", "nume": "X", "tip": "comună", "site": None}
    pag = {}
    monkeypatch.setattr(jl, "pagina", lambda url: pag.get(url.split("//")[1].split("/")[0].replace("www.", ""), (None, "", "ConnectTimeout")))
    monkeypatch.setattr(jl, "ADRESE", {"9": {"adrese": ["bun.ro"], "sigur": 1}})
    assert jl.unul(dict(u), "Alba", {})["site"] == "https://bun.ro/"   # nu răspunde azi, dar e confirmată
    pag["bun.ro"] = ("https://bun.ro/", "<title>Royal Casino</title> primăria X județul Alba", 200)
    assert jl.unul(dict(u), "Alba", {})["site"] is None
    monkeypatch.setattr(jl, "ADRESE", {"9": {"adrese": ["bun.ro"], "de_confirmat": 1}})
    pag["bun.ro"] = (None, "", 403)
    assert jl.unul(dict(u), "Alba", {})["site"] is None
    pag["bun.ro"] = ("https://bun.ro/", "Primăria X", 200)
    assert jl.unul(dict(u), "Alba", {})["site"] is None
    pag["bun.ro"] = ("https://bun.ro/", "Primăria X, județul Alba", 200)
    assert jl.unul(dict(u), "Alba", {})["site"] == "https://bun.ro/"


def test_site_aflat_dar_necitit():
    vechi = {"v": n.VERSIUNE, "site": None, "stare": "fără site oficial găsit", "hcl": []}
    nou = {"v": n.VERSIUNE, "site": "https://a.ro/", "stare": "site-ul nu a răspuns (HTTPError)", "hcl": [], "actualizat": "2026-12-29"}
    assert n.imbina(vechi, nou)["site"] == "https://a.ro/"   # înainte rămânea „fără site oficial găsit”
    U = [{"slug": "a", "nume": "A"}, {"slug": "b", "nume": "B"}]
    s, sch = n.corecteaza(U, {"a": {"site": "https://a.ro/"}, "b": {"site": None}})
    assert s == ["a"] and sch and U[0]["site"] == "https://a.ro/" and "site" not in U[1]


def test_fisa_cu_site_aflat():
    r, c = {"site": None, "stare": "fără site oficial găsit", "hcl": []}, {"site": "https://a.ro/", "stare": "site-ul nu a răspuns (HTTPError)", "hcl": [], "actualizat": "2026-12-29"}
    assert not n.site_aflat(dict(r), c, {"site": None}) and not n.site_aflat(dict(r, stare="ok"), c, {"site": "https://a.ro/"})
    assert n.site_aflat(r, c, {"site": "https://a.ro/"}) and r["site"] == "https://a.ro/" and r["stare"].startswith("site-ul nu a răspuns")


def test_nota_unui_site_citit_pe_jumatate():
    v = {"scor": 83, "pagini": 80}
    assert clasament.citit_pe_jumatate({"scor": 59, "pagini": 68}, v)
    assert clasament.citit_pe_jumatate({"scor": 59, "pagini": 120, "adanc": {"oprita": True}}, v)
    assert not clasament.citit_pe_jumatate({"scor": 59, "pagini": 120}, v)   # citit până la capăt: chiar a scăzut
    assert not clasament.citit_pe_jumatate({"scor": 70, "pagini": 20}, v)
    assert not clasament.citit_pe_jumatate({"scor": 59, "pagini": 68}, None)


def test_notele_date_se_strang_si_se_urca(tmp_path):
    import sys
    sys.path.insert(0, "tools")
    import control_note as c
    ind = [{"id": "urbanism", "pondere": 1, "stare": "gasit", "nota": "", "dovezi": [{"url": "https://x.ro/c.pdf", "text": "Cerere certificat de urbanism", "an": None, "tip": "document"}]},
           {"id": "buget", "pondere": 3, "stare": "gasit", "nota": "", "dovezi": []}]
    r = {"scor": 100, "nota": "A", "data": "2027-01-01", "url": "https://x.ro/", "pagini": 90, "numar": {}, "indicatori": ind, "adanc": {"gasite": ["urbanism"], "raman": 0}}
    v = {"scor": 83, "nota": "B", "data": "2026-12-29", "url": "https://www.y.ro/", "pagini": 80, "numar": {"gasit": 9}, "indicatori": ind[1:]}
    n = dict(v, scor=59, data="2027-01-01", pagini=68)
    F = {"accessinfo/clasament/z.json": {"uat": [{"slug": "a", "nume": "A", "tip": "comună", "scor": 100, "loc": 1}, {"slug": "b", "nume": "B", "tip": "municipiu", "scor": 59, "loc": 2}, {"slug": "d", "nume": "D", "tip": "comună", "eroare": "x"}]},
         "accessinfo/clasament/z/a.json": r, "accessinfo/clasament/z/b.json": n, "accessinfo/clasament/z-istoric.json": {"b": [{"data": "2026-12-29", "scor": 83}, {"data": "2027-01-01", "scor": 59}]},
         "accessinfo/judete/date/z/judet.json": {"uat": [{"slug": "a", "hcl": 3, "scor": 100, "nota": "A", "loc": 1}, {"slug": "b"}, {"slug": "d", "scor": 30, "nota": "D", "loc": 3}]}}

    class I:
        def json(self, p, implicit=None):
            return F.get(p, implicit)

        def scrie(self, p, x):
            F[p] = x
    c.indreapta(I(), "z", {"a": {"slug": "a", "nume": "A", "tip": "comună"}, "b": {"slug": "b", "nume": "B", "tip": "municipiu"}}, {"b": v})
    C = F["accessinfo/clasament/z.json"]
    assert [(x["slug"], x.get("scor"), x.get("loc")) for x in C["uat"]] == [("b", 83, 1), ("a", 75, 2), ("d", None, None)]
    assert C["uat"][0]["anterior"] and [h["scor"] for h in F["accessinfo/clasament/z-istoric.json"]["b"]] == [83]
    assert F["intern/clasament/z/a.json"]["indicatori"][0]["stare"] == "negasit" and F["accessinfo/clasament/z/b.json"]["din_rularea_anterioara"]
    assert F["accessinfo/judete/date/z/judet.json"]["uat"] == [{"slug": "a", "hcl": 3, "scor": 75, "nota": "B", "loc": 2}, {"slug": "b", "scor": 83, "nota": "B", "loc": 1}, {"slug": "d"}]


def test_ce_note_se_recitesc():
    import sys
    sys.path.insert(0, "tools")
    from reia_note import de_recitit
    L = [{"slug": s, "site": "https://x.ro"} for s in "abcde"] + [{"slug": "f"}]
    C = {"uat": [{"slug": "a", "scor": 80, "pagini": 90}, {"slug": "b", "scor": 40, "pagini": 90}, {"slug": "c", "scor": 70, "pagini": 20}, {"slug": "d", "eroare": "Am găsit prea puțin"}, {"slug": "e", "eroare": "Site-ul nu permite citirea automată (robots.txt)."}]}
    assert [u["slug"] for u in de_recitit(C, L)] == ["b", "c", "d"]


def test_urcarea_notelor_recitite(tmp_path, monkeypatch):
    import json
    import sys
    sys.path.insert(0, "tools")
    import reia_note as c
    from monitor_colector import intern_ftp
    r = {"scor": 84, "nota": "B", "data": "2027-01-02", "url": "https://x.ro/", "pagini": 250, "numar": {"gasit": 30}, "indicatori": [{"id": "buget"}]}
    (tmp_path / "z").mkdir()
    for n, x in {"a.json": r, "b.json": dict(r, scor=40, pagini=10), "d.eroare.json": {"eroare": "Site-ul cere o verificare anti-robot, pe care nu o ocolim."}, "a-linkuri.json": []}.items():
        (tmp_path / "z" / n).write_text(json.dumps(x))
    F = {"accessinfo/clasament/z.json": {"uat": [{"slug": "b", "nume": "B", "tip": "comună", "scor": 90, "loc": 1}, {"slug": "a", "nume": "A", "tip": "comună", "eroare": "x"}, {"slug": "d", "nume": "D", "tip": "comună", "eroare": "x"}]},
         "accessinfo/clasament/z/b.json": dict(r, scor=90, pagini=80)}

    class I:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def json(self, p, implicit=None):
            return F.get(p, implicit)

        def scrie(self, p, x):
            F[p] = x
    monkeypatch.setattr(intern_ftp, "Intern", I)
    monkeypatch.setattr(c, "lista", lambda j: {"uat": [{"slug": s, "nume": s.upper(), "tip": "comună"} for s in "abd"]})
    c.urca(str(tmp_path))
    assert [(x["slug"], x.get("scor"), x.get("loc")) for x in F["accessinfo/clasament/z.json"]["uat"]] == [("b", 90, 1), ("a", 84, 2), ("d", None, None)]
    assert "anti-robot" in F["accessinfo/clasament/z.json"]["uat"][2]["eroare"] and F["accessinfo/clasament/z/a.json"]["scor"] == 84
