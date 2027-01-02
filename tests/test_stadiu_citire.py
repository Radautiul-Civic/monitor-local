"""Tabloul de bord al citirii (intern): fiecare localitate fără hotărâri are un motiv, iar totalurile se închid."""
import os

from monitor_colector import stadiu_citire as S

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_motivele():
    for s, c in (("ok", "gol"), ("hotărârile sunt publicate pe emol.ro, care nu permite citirea automată", "platforma"), ("hotărârile sunt publicate pe mol.edigitalizare.ro, unde lista nu arată numărul și data fiecăreia", "fara_numar"), ("hotărârile sunt publicate pe softpublic.ro, care cere dovada că ești om", "cheie"),
                 ("fără site oficial", "fara_site"), ("site-ul nu a răspuns la citirea automată", "tacut"), ("pagina de start nu se poate citi fără JavaScript", "js"), ("robots.txt interzice", "robot"), ("necitit", "necitit"), (None, "necitit"), ("ceva nou", "altele")):
        assert S.motiv(s)[0] == c and c in S.MOTIVE, s
    assert S.motiv("hotărârile sunt publicate pe emol.ro, care nu permite citirea automată")[1] == "emol.ro"


def test_totalurile_se_inchid():
    U = [{"slug": "a", "nume": "A", "site": "https://a.ro", "hcl": 5, "ani": {str(S.AN_VAZUT): 2}}, {"slug": "b", "nume": "B", "site": "https://b.ro", "hcl": 5, "ani": {"2019": 5}}, {"slug": "c", "nume": "C"}]
    t = S.totaluri({"x": {"uat": [S.randul(u) for u in U]}})
    assert (t["localitati"], t["la_zi"], t["in_urma"], t["nimic"]) == (3, 1, 1, 1) and t["motive"] == {"fara_site": 1}
    h = S.istoric({"2027-01-02": [2435, 1730]}, t, "2027-01-03")
    assert h["2027-01-03"] == [2, 1] and list(h) == sorted(h)


def test_tabloul_ramane_intern():
    """Pagina se urcă doar în folderul cu parolă și nu e legată din portalul public."""
    with open(os.path.join(RAD, "site_accessinfo", "index.html"), encoding="utf-8") as f:
        assert "stadiu/" not in f.read()
    with open(os.path.join(RAD, "monitor_colector", "uat_intern.py"), encoding="utf-8") as f:
        t = f.read()
    assert '{INTERN_AI}/stadiu/index.html' in t and "accessinfo/stadiu" not in t
