"""Contorul comun al misiunilor: în județele nelansate nu scrie nimic; în cele lansate numără, arată cifra de la prag în sus, refuză localitățile necunoscute și are limită pe oră."""
import json
import os
import shutil
import subprocess

import pytest

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(not shutil.which("php"), reason="fără php")


def cere(d, metoda, q, pornit=True, extra=""):
    php = f"""define('JUDETE_LANSATE', '{"suceava cluj" if pornit else "suceava"}');$_SERVER['REQUEST_METHOD']='{metoda}';$_GET=$_POST=json_decode('{json.dumps(q)}',true);{extra}require '{d}/misiuni.php';"""
    return json.loads(subprocess.run(["php", "-r", php], capture_output=True, text=True, check=True).stdout)


def test_contor(tmp_path):
    for n in ("misiuni.php", "lansare.php"):
        shutil.copy(os.path.join(RAD, "site_accessinfo", "judete", n), tmp_path)
    (tmp_path / "date/cluj/loc").mkdir(parents=True)
    (tmp_path / "date/cluj/loc/turda.json").write_text("{}")
    T = {"judet": "cluj", "loc": "turda"}
    assert cere(tmp_path, "POST", T, pornit=False) == {"pornit": False} and not (tmp_path / "contor").exists()
    for i in range(9):
        assert cere(tmp_path, "POST", T) == {"pornit": True}
    assert cere(tmp_path, "POST", T) == {"pornit": True, "n": 10} == cere(tmp_path, "GET", T)
    assert "eroare" in cere(tmp_path, "POST", {"judet": "cluj", "loc": "../x"}) and "eroare" in cere(tmp_path, "POST", {"judet": "cluj", "loc": "alta"})
    assert "eroare" in cere(tmp_path, "POST", T, extra="$_SERVER['HTTP_SEC_FETCH_SITE']='cross-site';")
    f = tmp_path / "contor/misiuni.json"
    d = json.loads(f.read_text())
    d["ora"]["cluj/turda"][1] = 60
    f.write_text(json.dumps(d))
    assert cere(tmp_path, "POST", T)["n"] == 10 and set(json.loads(f.read_text())) == {"ora", "n"}


def test_doar_judetele_aprobate():
    with open(os.path.join(RAD, "site_accessinfo", "judete", "lansare.php"), encoding="utf-8") as g:
        assert "define('JUDETE_LANSATE', 'suceava bacau botosani buzau cluj olt valcea')" in g.read()   # alt județ se adaugă doar cu acordul lui Luca


def test_lansarea_paginilor(tmp_path):
    """Doar județul lansat iese din noindex, cu o singură adresă principală pentru fiecare pagină."""
    J = tmp_path / "judete"
    J.mkdir()
    for n in ("index.php", "lansare.php", "judet.html"):
        shutil.copy(os.path.join(RAD, "site_accessinfo", "judete", n), J)
    shutil.copy(os.path.join(RAD, "surse", "judete", "index.json"), J / "judete.json")
    U = [("falticeni", "Fălticeni", "Suceava"), ("suceava", "Suceava", "Suceava"), ("radauti", "Rădăuți", "Suceava"), ("campulung", "Câmpulung Moldovenesc", "Suceava"), ("deva", "Deva", "Hunedoara")]
    (tmp_path / "uat").mkdir()
    (tmp_path / "uat/index.json").write_text(json.dumps({"uat": [{"slug": s, "nume": n, "judet": j} for s, n, j in U]}))
    for s, n, _ in U:
        (tmp_path / s).mkdir()
        (tmp_path / s / "index.html").write_text(f'<meta name="robots" content="noindex, nofollow"><title>{n}</title>')
    for j, L in {"suceava": [("arbore", ""), ("falticeni", "falticeni"), ("suceava", "suceava"), ("radauti", "radauti"), ("campulung-moldovenesc", "campulung")], "hunedoara": [("deva", "deva"), ("simeria", "")], "olt": [("corabia", "")]}.items():
        (J / "date" / j / "loc").mkdir(parents=True)
        (J / "date" / j / "judet.json").write_text(json.dumps({"uat": [{"slug": s, "inrolat": i} for s, i in L]}))
        for s, _ in L:
            (J / "date" / j / "loc" / f"{s}.json").write_text(json.dumps({"nume": s.title(), "hcl": []}))

    def ia(gazda, cale):
        php = f"$_SERVER['HTTP_HOST']='{gazda}.accessinfo.ro';$_SERVER['REQUEST_URI']='{cale}';$_SERVER['SCRIPT_NAME']='/judete/index.php';require '{J}/index.php';"
        return subprocess.run(["php", "-r", php], capture_output=True, text=True, check=True).stdout
    for g, c, a in (("suceava", "/", "suceava.accessinfo.ro/"), ("suceava", "/arbore/", "suceava.accessinfo.ro/arbore/"), ("suceava", "/suceava/", "suceava.accessinfo.ro/suceava/"),
                    ("suceava", "/falticeni/", "falticeni.accessinfo.ro/"), ("falticeni", "/", "falticeni.accessinfo.ro/"), ("suceava", "/campulung-moldovenesc/", "campulung.accessinfo.ro/"),
                    ("radauti", "/", "monitor.radautiulcivic.ro/"), ("suceava", "/consiliul-judetean/", "suceava.accessinfo.ro/consiliul-judetean/"), ("monitor", "/judete/suceava/arbore/", "suceava.accessinfo.ro/arbore/"), ("olt", "/corabia/", "olt.accessinfo.ro/corabia/")):
        t = ia(g, c)
        assert "noindex" not in t and t.count('rel="canonical"') == 1 and f'href="https://{a}"' in t, (g, c)
    for g, c in (("hunedoara", "/"), ("hunedoara", "/simeria/"), ("hunedoara", "/deva/"), ("deva", "/"), ("bucuresti", "/")):
        t = ia(g, c)
        assert "noindex, nofollow" in t and "canonical" not in t, (g, c)
    h = ia("suceava", "/sitemap.xml")
    assert "/arbore/" in h and "/suceava/</loc>" in h and "falticeni" not in h and "radauti" not in h
    assert "Sitemap:" in ia("suceava", "/robots.txt") and "Sitemap:" not in ia("hunedoara", "/robots.txt")
