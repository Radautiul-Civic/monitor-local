"""„Ce înseamnă” (site/assets/termeni.js): cuvântul potrivit la titluri reale, fără cele confundate la probă; explicații scurte, temei doar în forma stabilită."""
import json
import os
import re
import shutil
import subprocess

import pytest

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="fără node")

TITLURI = [   # titluri reale, scurtate, din proba de la 31.12.2026: ce trebuie să apară
    ("privind aprobarea studiului de fezabilitate si a indicatorilor tehnico-economici", ["indicatori", "sf"]),
    ("Hotărârea nr. 28/2025 privind aprobarea rectificarii nr. 3 a bugetului local pentru anul 2025", ["rectificare"]),
    ("privind modificarea organigramei si a statului de functii al aparatului de specialitate al primarului", ["statf", "organigrama"]),
    ("Acordarea unui mandat special reprezentantului comunei in Adunarea Generala a ADI „OLT-ECO”", ["mandat", "adi"]),
    ("trecerea din domeniul public al Comunei Aştileu în domeniul privat al Comunei Aştileu a imobilului înscris în CF nr. 53226", ["trecere", "cf"]),
    ("ALEGEREA PREŞEDINTELUI DE ŞEDINŢĂ", ["presedinte"]),
    ("privind validarea Dispozitiei primarului nr. 113 din 18.12.2025", ["validare"]),
    ("privind aprobarea bugetului local pe anul 2026 al municipiului", ["buget"]),
    # confundate la prima probă
    ("aprobarea dreptului de uz și a dreptului de servitute de trecere subterană asupra terenului aflat în domeniul public al comunei", ["servitute", "public"]),
    ("aprobarea Planului Urbanistic Zonal si a Regulamentului Local de Urbanism „Construire depozite”", ["puz"]),
    ("privind aprobarea Procesului-Verbal al ședinței AGA a A.D.I. „ECONORD Sibiu”", ["adi"]),
    ("privind respingerea plângerii prealabile având ca obiect revocarea Hotărârii Consiliului Local nr. 162/2026", []),
    ("Aprobarea unui împrumut din excedentul anului 2024", ["excedent"]),
    ("vânzarea fără licitație publică a unui teren", []),
    ("Reabilitarea bisericii SF. Gheorghe", []),
    ("aprob. Organigrama si SF pentru anul 2024", ["organigrama"]),   # SF: aici, stat de funcții
    ("privind modernizarea drumurilor de interes local în comuna Smârdan", []),
]


def node(js, *a):
    cap = "global.window={};global.document={addEventListener(){},body:{getAttribute(){return '../'}}};global.location={hostname:'x'};require(%s);const T=window.Termeni;" % json.dumps(os.path.join(RAD, "site", "assets", "termeni.js"))
    return json.loads(subprocess.run(["node", "-e", cap + js, *a], capture_output=True, text=True, check=True).stdout)


def test_titluri_reale():
    g = node("console.log(JSON.stringify(JSON.parse(process.argv[1]).map(t=>T.gaseste(t))))", json.dumps([t for t, _ in TITLURI]))
    assert g == [k for _, k in TITLURI]


def test_explicatiile():
    L = node("console.log(JSON.stringify(T.L.map(x=>[x.k,x.n,x.r,x.f||'',x.t||'',x.s||''])))")
    assert len({x[0] for x in L}) == len(L) > 55
    for k, n, r, f, t, _ in L:
        assert n and 20 < len(r) <= 230 and len(f) <= 130, k
        assert "—" not in r + f and "Rădăuți" not in r + f and r.endswith("."), k
        assert not t or re.search(r"art\. \d", t), k   # un temei spune articolul
        if re.search(r"\blege|două treimi|trei luni|nu se poate vinde|despăgubire", r):
            assert t, k   # o regulă din lege are temei


def test_randul():
    h = node("console.log(JSON.stringify([T.rand('Deviz general <b>'),T.rand('Fără nimic greu'),T.lista(),T.explica('pnrr')]))")
    assert h[0].count("<button") == 1 and 'data-tm="deviz"' in h[0] and "<b>" not in h[0] and h[1] == ""
    assert h[2].count('class="cu-i"') > 55 and "undefined" not in "".join(h) and "bani/" in h[3]
