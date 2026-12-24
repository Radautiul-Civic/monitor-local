"""Contorul comun al misiunilor: oprit nu scrie nimic; pornit numără, arată cifra de la prag în sus, refuză localitățile necunoscute și are limită pe oră."""
import json
import os
import shutil
import subprocess

import pytest

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(not shutil.which("php"), reason="fără php")


def cere(d, metoda, q, pornit=True, extra=""):
    php = f"""{"define('CONTOR_PORNIT', true);" if pornit else ""}$_SERVER['REQUEST_METHOD']='{metoda}';$_GET=$_POST=json_decode('{json.dumps(q)}',true);{extra}require '{d}/misiuni.php';"""
    return json.loads(subprocess.run(["php", "-r", php], capture_output=True, text=True, check=True).stdout)


def test_contor(tmp_path):
    shutil.copy(os.path.join(RAD, "site_accessinfo", "judete", "misiuni.php"), tmp_path)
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


def test_oprit_in_depozit():
    with open(os.path.join(RAD, "site_accessinfo", "judete", "misiuni.php"), encoding="utf-8") as g:
        assert "define('CONTOR_PORNIT', false)" in g.read()   # pornirea e hotărârea lui Luca, la lansare
