"""„Ziarul” localității: titlul scurt spune același lucru ca titlul oficial, iar în față nu ajung hotărârile de procedură (site/assets/ziar.js)."""
import json
import os
import shutil
import subprocess

import pytest

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="fără node")


def node(js):
    baza = "global.window={};" + "".join(open(os.path.join(RAD, "site", "assets", f), encoding="utf-8").read() + ";" for f in ("titlu.js", "teme.js", "ziar.js"))
    return json.loads(subprocess.run(["node", "-e", baza + "console.log(JSON.stringify(" + js + "))"], capture_output=True, text=True, check=True).stdout)


def test_titlul_scurt():
    T = [("HCL nr. 169 din 30.12.2026 privind aprobarea taxei speciale de salubrizare pentru anul 2027 în Orașul Salcea", 169, "Salcea", "Taxa specială de salubrizare pentru anul 2027"),
         ("HCL nr. 168 din 30.12.2026 privind stabilirea impozitelor și taxelor locale, precum și a taxelor speciale pentru anul 2027 în Orașul Salcea", 168, "Salcea", "Impozitele și taxele locale pentru anul 2027"),
         ("Aprobarea încheierii Acordului de asociere între Orașul Salcea și Asociația Sportivă Unirea Salcea", 1, "Salcea", "Încheierea Acordului de asociere între Orașul Salcea și Asociația Sportivă Unirea Salcea"),
         ("Aprobarea indicatorilor tehnico-economici pentru modernizarea străzilor", 2, "X", "Indicatorii tehnico-economici pentru modernizarea străzilor"),
         ("Stabilirea valorilor impozabile pentru anul 2027", 3, "X", "Valorile impozabile pentru anul 2027"),
         ("Aprobarea bugetului local și a listei de investiții", 4, "X", "Aprobarea bugetului local și a listei de investiții"),   # nesigur: rămâne cum e
         ("Hotărârea nr. 107/2026 privind stabilirea impozitelor și taxelor locale, precum și a unor taxe speciale pentru anul 2027, la nivelul comunei Oituz, județul Bacău Anexă 1", 107, "Oituz", "Impozitele și taxele locale pentru anul 2027"),
         ("Hotărârea nr. 12 din 20.12.2026 Privid majorarea taxei speciale de salubrizare", 12, "Z", "Majorarea taxei speciale de salubrizare"),
         ("Stabilirea impozitelor si taxelor locale pentru anul 2027 Vezi hotărârea", 13, "Z", "Impozitele si taxele locale pentru anul 2027"),
         ("Caută Acasă › HCL 37 – Profil Administratori – Societatea APA CANAL 12/06/2026 anunt", 37, "Z", ""),
         ("PDF: 6 HCL 62 modificare retea scolara 2025-2026", 62, "Y", "Modificare retea scolara 2025-2026")]
    assert node("%s.map(x=>window.Ziar.titlu(window.Titlu.curat(x[0],x[1]),x[2]))" % json.dumps([t[:3] for t in T])) == [t[3] for t in T]


def test_numele_nu_trec():
    assert node("window.Ziar.titlu(window.Titlu.faraNume('Acordarea unui sprijin financiar familiei [nume omis] și Olga'),'X')").find("Olga") < 0


def test_ce_e_in_fata():
    L = [{"t": "Alegerea președintelui de ședință", "d": "2026-12-31", "an": 2026, "nr": 9}, {"t": "Rectificarea bugetului local", "d": "2026-12-30", "an": 2026, "nr": 8},
         {"t": "Aprobarea taxei de salubrizare pentru anul 2027", "d": "2026-12-20", "an": 2026, "nr": 7}, {"t": "Taxe în viitor", "d": "2027-05-01", "an": 2027, "nr": 1}]
    assert [x["nr"] for x in node("window.Ziar.alege(%s,'2027-01-01',4)" % json.dumps(L))] == [7, 8]


def test_paginile_au_stilul_comun():
    for d in ("", "hotarari", "taxe", "invata", "participa", "bani", "localitatea-mea", "despre", "verifica"):
        t = open(os.path.join(RAD, "site_accessinfo", d, "index.html"), encoding="utf-8").read()
        assert "assets/stil.css" in t and 'class="comut"' in t and "Nunito" not in t, d
    t = open(os.path.join(RAD, "site_accessinfo", "judete", "judet.html"), encoding="utf-8").read()
    assert "assets/stil.css" in t and "assets/ziar.js" in t
    assert "stil-oras" not in open(os.path.join(RAD, "site", "index.html"), encoding="utf-8").read()   # monitor.radautiulcivic.ro rămâne cum e
