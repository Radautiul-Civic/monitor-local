"""„Învață pe viu”: adresa fiecărui oraș în lista națională și exemplele din civic.js (fără persoane, fără date din viitor)."""
import json
import os
import re
import shutil
import subprocess

import pytest

from monitor_colector import uat_intern as U

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_adresa_fiecarui_oras():
    for u in U.inrolate():
        a = U.adresa_invata(u)
        if u.get("tip") == "capitala":
            assert a.endswith("/invata/")
        else:
            assert re.search(r"\?judet=[a-z-]+&amp;loc=[a-z0-9-]+$", a), u["slug"]


@pytest.mark.skipif(not shutil.which("node"), reason="fără node")
def test_exemplele():
    js = """
global.window={};global.document={addEventListener(){}};
require(%s);const C=window.Civic;
const Z=n=>new Date(Date.now()-n*864e5).toISOString().slice(0,10);
const R={nume:"Proba",consiliu_2024:[["A",10,60],["B",5,40]],hcl:[
 [9,2099,"2099-01-01","privind rectificarea bugetului local pe anul viitor","https://x.ro/9"],
 [8,2026,Z(20),"privind concesionarea unui teren în favoarea lui Popescu Adrian din localitate","https://x.ro/8"],
 [7,2026,Z(21),"privind rectificarea bugetului local al comunei pe anul 2026","https://x.ro/7"],
 [6,2026,Z(22),"privind modernizarea <img src=x onerror=alert(1)> drumului comunal","javascript:alert(1)"]]};
const D=C.date(R);
console.log(JSON.stringify({H:D.H.map(x=>x.nr),abs:D.abs,doua:D.doua,html:C.S.map(s=>C.fisa(s,D,true)).join("")+C.lectie(D,"a"),temei:C.S.every(s=>s.t&&s.f.length),
 gol:C.S.map(s=>C.fisa(s,C.date({nume:"G"}),true)).join(""),test:C.test(D,3).every(q=>q.v.indexOf(q.a)>=0&&new Set(q.v).size===4)}));
""" % json.dumps(os.path.join(RAD, "site", "assets", "civic.js"))
    d = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert d["H"] == [7, 6] and d["abs"] == 8 and d["doua"] == 10
    assert "Popescu" not in d["html"] and "<img" not in d["html"] and "javascript:" not in d["html"]
    assert d["temei"] and d["test"] and "undefined" not in d["html"] + d["gol"]


def test_numele_de_persoane():
    from monitor_colector.national import PRENUME, numeste_persoana as f
    assert f("prelungirea contractului de concesionare nr. 130/16.09.2003, în favoarea lui Bojan Adrian")
    assert f("aprobarea Raportului întocmit de către Expert Evaluator Robu Doruț") and f("contract cu avocatul Xulescu Zamfirel")
    assert not f("reabilitarea Liceului Arhitect Duiliu Marcu") and not f("contracte ale Primarului Comunei Gârbou")
    assert f("atribuirea unui teren către POPESCU ION") and f("privind acordarea unui ajutor numitului Ionescu V.")
    assert f("contractului de închiriere încheiat cu DL.XULEA OLIVIA-ALINA") and f("respingerea cererii depuse de numita, Xulescu A-C") and not f("aplicarea DL nr. 118/1990")
    assert not f("modernizarea străzii Mihai Eminescu din municipiul Turda") and not f("reabilitarea Școlii Gimnaziale Ion Creangă")
    assert not f("rectificarea bugetului local al Municipiului Turda pe anul 2026")
    with open(os.path.join(RAD, "site", "assets", "civic.js"), encoding="utf-8") as g:
        assert set(re.search(r'PRENUME = "([^"]+)"', g.read())[1].split()) == PRENUME


def test_intregeste():
    from monitor_colector.national import intregeste as f
    assert f([100, 2026, None, "HCL 100 Ședință Ordinară din 22.09.2026", "https://x.ro/a.pdf"], "2026-12-24")[2] == "2026-09-22"
    assert f([5, 2026, None, "Hotărârea nr. 5 privind modificarea HCL adoptate în ședința din 12.01.2025", "https://x.ro/a.pdf"], "2026-12-24")[2] is None
    a = "https://x.ro/984-hcl-nr86-privind-aprobare-rectificare-buget/viewdocument/984"
    assert f([86, 2026, None, "Click to view content of document", a])[3] == "Hotărârea nr. 86/2026 privind aprobare rectificare buget"
    assert "adrian" not in f([87, 2026, None, "Click to view content", "https://x.ro/hcl-87-privind-atribuire-teren-popescu-adrian"])[3]
    assert f(f([86, 2026, None, "HCL 86", a])) == f([86, 2026, None, "HCL 86", a])


@pytest.mark.skipif(not shutil.which("node"), reason="fără node")
def test_modelul_de_cerere():
    js = "global.window={};global.document={addEventListener(){}};require(%s);const C=window.Civic,G=C.date({nume:'G'});console.log(JSON.stringify([C.model(G,'lista hotărârilor din 2026'),C.model(G)]))" % json.dumps(os.path.join(RAD, "site", "assets", "civic.js"))
    cu, fara = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert "comunicați:\n\n- lista hotărârilor din 2026." in cu and "o copie a următorului document:" in fara and "undefined" not in cu + fara


@pytest.mark.skipif(not shutil.which("node"), reason="fără node")
def test_numele_localitatii_in_titlu():
    js = "global.window={};global.document={addEventListener(){}};require(%s+'titlu.js');require(%s+'civic.js');const f=(n,t)=>(window.Civic.date({nume:n,hcl:[[5,new Date().getFullYear(),null,t,'']]}).H[0]||{}).t;console.log(JSON.stringify([f('Lugoj','APROBAREA PRELUĂRII UNOR TERENURI ÎN PROPRIETATEA MUNICIPIULUI LUGOJ'),f('Târgu Mureș','APROBAREA BUGETULUI MUNICIPIULUI TARGU MURES ȘI A STAȚIEI')]))" % ((json.dumps(os.path.join(RAD, "site", "assets", "")),) * 2)
    assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == ["Aprobarea preluării unor terenuri în proprietatea municipiului Lugoj", "Aprobarea bugetului municipiului Târgu Mureș și a stației"]
