"""Articolele scurte despre hotărâri: ciorna nu e publică, iar pe site ajunge doar ce a aprobat cineva în zona internă (docs/ARTICOLE.md)."""
import json
import os
import shutil
import subprocess

import pytest

from monitor_colector import articole as A

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = {"id": "suceava/arbore/45-2026", "loc": "Arbore", "data": "2026-12-18", "url": "https://x/45.pdf", "titlu": "Hotărârea nr. 45 privind taxa de salubrizare", "t": "Gunoiul costă 12 lei de persoană",
     "hot": ["Taxa de salubrizare e de 12 lei pe lună."], "cifre": [["De persoană, pe lună", "12 lei"]], "ins": ["O familie de trei plătește 36 de lei."], "fa": ["Întreabă primăria."], "citate": ["taxa este de 12 lei/persoană/lună"]}


def test_ciorna_intreaga():
    assert A.valideaza(dict(C)) and A.fara_dovada(C, "") == [] and A.fara_dovada(dict(C, hot=["Costă 1.250 de lei."]), "") == ["1250"]
    for stricat in (dict(C, id="../x/1-2026"), dict(C, citate=[]), dict(C, t="a" * 111), dict(C, hot=["una — alta"]), dict(C, url="javascript:x")):
        with pytest.raises(ValueError):
            A.valideaza(stricat)


@pytest.mark.skipif(not shutil.which("php"), reason="fără php")
def test_doar_ce_e_aprobat_ajunge_public(tmp_path):
    d, pub = tmp_path / "articole", tmp_path / "public"
    (d / "date").mkdir(parents=True)
    pub.mkdir()
    shutil.copy(os.path.join(RAD, "site_accessinfo", "articole", "api.php"), d)
    (d / "date" / "ciorne.json").write_text(json.dumps({C["id"]: C}))

    def cere(cerere, origine="https://monitor.accessinfo.ro"):
        php = (f"define('ARTICOLE_PUBLIC','{pub}');define('ARTICOLE_CERERE',base64_decode('{__import__('base64').b64encode(json.dumps(cerere).encode()).decode()}'));"
               f"$_SERVER['REQUEST_METHOD']='POST';$_SERVER['HTTP_ORIGIN']='{origine}';require '{d}/api.php';")
        return json.loads(subprocess.run(["php", "-r", php], capture_output=True, text=True, check=True).stdout)
    f = pub / "suceava" / "articole.json"
    art = {k: C[k] for k in ("t", "hot", "ins", "fa", "cifre")}
    assert "eroare" in cere({"id": C["id"], "stare": "aprobat", "art": art}, "https://alt.ro") and not f.exists()
    assert "eroare" in cere({"id": "suceava/arbore/99-2026", "stare": "aprobat", "art": art}) and "eroare" in cere({"id": C["id"], "stare": "aprobat", "art": dict(art, hot=[])}) and not f.exists()
    assert cere({"id": C["id"], "stare": "aprobat", "art": dict(art, t="Titlu corectat")})["publice"] == 1
    P = json.loads(f.read_text())
    assert P["arbore/45-2026"]["t"] == "Titlu corectat" and "citate" not in P["arbore/45-2026"] and "de" not in P["arbore/45-2026"]
    assert cere({"id": C["id"], "stare": "ciorna"})["publice"] == 0 and json.loads(f.read_text()) == {}


def test_panoul_e_doar_intern():
    with open(os.path.join(RAD, "monitor_colector", "uat_intern.py"), encoding="utf-8") as g:
        t = g.read()
    assert '{INTERN_AI}/articole/{n}' in t and t.index("intern_ai_protejat()") < t.index('{INTERN_AI}/articole/{n}')
    with open(os.path.join(RAD, "site_accessinfo", "articole", "index.html"), encoding="utf-8") as g:
        assert "noindex" in g.read()
