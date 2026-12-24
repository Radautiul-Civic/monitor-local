"""„Localitatea mea”: temele din teme.js sunt cele din Python; anul, profilurile și misiunile se aleg corect."""
import json
import os
import shutil
import subprocess

import pytest

from monitor_colector import national as N

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(RAD, "site", "assets", "")


def node(js):
    baza = "global.window={};global.document={addEventListener(){},getElementById(){return null}};for(const f of ['titlu','teme','civic','localitate'])require(%s+f+'.js');" % json.dumps(A)
    return json.loads(subprocess.run(["node", "-e", baza + js], capture_output=True, text=True, check=True).stdout)


pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="fără node")


def test_temele_sunt_aceleasi():
    assert node("console.log(JSON.stringify(window.Teme.RX.map(x=>[x[0],x[1].source])))") == [[k, r.pattern.replace("/", "\\/")] for k, r in N.TEME]
    T = ["privind rectificarea bugetului local", "Stabilirea impozitelor și taxelor locale", "modernizarea străzii Principale", "alegerea președintelui de ședință", "iluminat public în cartierul Micro"]
    assert node("console.log(JSON.stringify(%s.map(t=>window.Teme.din(t))))" % json.dumps(T)) == [N.teme(t) for t in T]


def test_anul_si_profilul():
    js = """
const L=window.Localitate,z=n=>new Date(Date.now()-n*864e5).toISOString().slice(0,10),an=L.anul(new Date());
const H=(n,f)=>Array.from({length:n},(_,i)=>f(i+1)),R=h=>({nume:"Proba",consiliu_2024:[["A",9,60],["B",6,40]],hcl:h});
const p=h=>L.cifre(R(h)).profil,cu=i=>[i,an,z(30+i),"privind rectificarea bugetului local pe anul "+an+", etapa "+i,"https://x.ro/"+i];
const c=L.cifre(R(H(10,cu).concat([cu(3)])));
console.log(JSON.stringify({p:[p(H(10,cu)),p(H(3,cu)),p(H(9,i=>[i,an,null,"HCL "+i,"https://x.ro"])),p([])],put:[c.tot,L.cifre(R([cu(3)].concat([[267,an,z(5),"HCL 267","https://x.ro"]]))).putine],ian:[L.anul(new Date(2027,0,5)),L.anul(new Date(2027,5,5))],n:c.n}));"""
    d = node(js)
    assert d["p"] == ["vedere", "jumatate", "numere", "nevazuta"]
    assert d["put"] == [True, True]
    assert d["ian"] == [2026, 2027] and d["n"] == 10
