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
const R={nume:"Proba",consiliu_2024:[["A",10,60],["B",5,40]],hcl:[
 [9,2099,"2099-01-01","privind rectificarea bugetului local pe anul viitor","https://x.ro/9"],
 [8,2026,"2026-05-03","privind concesionarea unui teren către domnul Popescu Ion din localitate","https://x.ro/8"],
 [7,2026,"2026-05-02","privind rectificarea bugetului local al comunei pe anul 2026","https://x.ro/7"],
 [6,2026,"2026-05-01","privind <img src=x onerror=alert(1)> modernizarea drumului comunal","javascript:alert(1)"]]};
const D=C.date(R);
console.log(JSON.stringify({H:D.H.map(x=>x.nr),abs:D.abs,doua:D.doua,html:C.S.map(s=>C.fisa(s,D,true)).join("")+C.lectie(D,"a"),temei:C.S.every(s=>s.t&&s.f.length),
 gol:C.S.map(s=>C.fisa(s,C.date({nume:"G"}),true)).join(""),test:C.test(D,3).every(q=>q.v.indexOf(q.a)>=0&&new Set(q.v).size===4)}));
""" % json.dumps(os.path.join(RAD, "site", "assets", "civic.js"))
    d = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert d["H"] == [7, 6] and d["abs"] == 8 and d["doua"] == 10
    assert "Popescu" not in d["html"] and "<img" not in d["html"] and "javascript:" not in d["html"]
    assert d["temei"] and d["test"] and "undefined" not in d["html"] + d["gol"]
