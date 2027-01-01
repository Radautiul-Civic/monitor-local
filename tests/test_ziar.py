"""Hotărârea pe înțeles: titlul scurt spune același lucru ca titlul oficial, iar în față nu ajung hotărârile de procedură (site/assets/ziar.js)."""
import json
import os
import re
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
        assert "assets/stil.css" in t and 'class="meniu"' in t and "Ziarul" not in t and ">Monitorul<" not in t and "Nunito" not in t, d
    t = open(os.path.join(RAD, "site_accessinfo", "judete", "judet.html"), encoding="utf-8").read()
    assert "assets/stil.css" in t and "assets/ziar.js" in t
    assert "stil-oras" not in open(os.path.join(RAD, "site", "index.html"), encoding="utf-8").read()   # monitor.radautiulcivic.ro rămâne cum e


def test_indicatorul_doar_la_localitati():
    """Cerut de Luca la 1.01.2027: indicatorul rutier e al localităților; România și județul au hartă, iar județul se numește „Monitorul județean”."""
    acasa = open(os.path.join(RAD, "site_accessinfo", "index.html"), encoding="utf-8").read()
    assert 'class="semn"' not in acasa and 'class="erou"' in acasa and "assets/harta.js" in acasa
    for k in re.findall(r'data-k="(\w+)"', acasa):
        assert os.path.isfile(os.path.join(RAD, "site", "assets", "img", "teme", k + ".svg")), k
    js = open(os.path.join(RAD, "site", "assets", "judet.js"), encoding="utf-8").read()
    jud = js[js.index("function judet(J"):]
    assert "indicator(" not in jud and jud.count("scena(") == 1 and "CAPJ ? scena(" in jud and '"Monitorul județean"' in jud   # scena: doar Bucureștiul


def test_explicatiile_consiliului_judetean():
    for t in ("Aprobarea taxelor pentru anul 2027", "Modernizarea drumului județean DJ 209", "Rețeaua școlară de învățământ special", "Organigrama spitalului județean"):
        a = node("window.Ziar.inseamna(%s,true)" % json.dumps(t))
        assert "jude" in a and "localității" not in a, (t, a)


def test_cei_trei_pasi():
    """Fiecare hotărâre are o explicație și un pas de făcut, chiar când în titlu nu e niciun cuvânt din dicționar."""
    for t in ("Aprobarea taxei de salubrizare", "Modernizarea străzii Morii", "Acordarea unui mandat special", ""):
        a, b = node("[window.Ziar.inseamna(%s),window.Ziar.face(%s)]" % (json.dumps(t), json.dumps(t)))
        assert a.endswith(".") and b.endswith(".") and "undefined" not in a + b


def test_cautarea_pe_intelesul_omului():
    T = "aprobarea taxei speciale de salubrizare 169"
    assert node("[window.Ziar.potrivit('%s','gunoi'),window.Ziar.potrivit('%s','gunoi 169'),window.Ziar.potrivit('%s','strada'),window.Ziar.potrivit('reparatii pe strazile din oras','strada')]" % (T, T, T)) == [True, True, False, True]


def test_meniul_acelasi_peste_tot():
    from monitor_colector import uat_intern
    m = uat_intern.meniu({"slug": "deva", "nume": "Deva", "judet": "Hunedoara"})
    for x in ("Acasă", "Hotărâri", "Bani", "Consiliul", "Implică-te"):
        assert ">" + x + "<" in m
    php = open(os.path.join(RAD, "site_accessinfo", "judete", "index.php"), encoding="utf-8").read()
    assert all("'" + x + "'" in php for x in ("Acasă", "Hotărâri", "Bani", "Consiliul", "Implică-te")) and "/detalii/" in php


def test_logoul_accessinfo_e_acelasi_peste_tot():
    semn = "assets/img/accessinfo.svg\" alt=\"\" width=\"46\" height=\"38\"><span class=\"nm\"><b>AccessInfo</b><small>Monitor local</small></span>"
    n = 0
    for d, _, F in os.walk(os.path.join(RAD, "site_accessinfo")):
        for f in F:
            t = open(os.path.join(d, f), encoding="utf-8").read() if f.endswith(".html") else ""
            if "<header" in t:
                n += 1
                assert semn in t and "accessinfo-icon.png" in t and "logo.js" not in t, f
    assert n >= 10 and semn in open(os.path.join(RAD, "monitor_colector", "uat_intern.py"), encoding="utf-8").read()
