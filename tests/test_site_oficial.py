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
