"""Ce a ieșit la proba dinaintea lansării (1.01.2027), pe 24 de localități din șase județe: titluri, exemple, anul hotărârilor, textele de la comune."""
import json
import os
import shutil
import subprocess

import pytest

from monitor_colector.national import indreapta, intregeste

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(RAD, "site", "assets", "")
node = pytest.mark.skipif(not shutil.which("node"), reason="fără node")


def js(cod):
    return json.loads(subprocess.run(["node", "-e", "global.window={};global.document={addEventListener(){},getElementById(){return null}};const A=%s;%s" % (json.dumps(ASSETS), cod)], capture_output=True, text=True, check=True).stdout)


def test_urcata_la_inceput_de_an():
    """Horezu: lista pune lângă titlu ziua urcării. Hotărârea 173, urcată pe 15 ianuarie 2026, e din 2025; 24, urcată pe 6 februarie, e din 2026."""
    u = "https://x.ro/sites/default/files/2026-02/"
    H = [[173, 2026, None, "HCL 173 aprobare taxe si impozite locale pt 2026 15 ianuarie 2026 Vezi document", u + "a.pdf"], [143, 2026, None, "HCL 143 actualizare indicatori 11 august 2026 Vezi document", u + "b.pdf"],
         [24, 2026, None, "HCL 24 declararea de uz si interes public 06 februarie 2026 Vezi document", u + "c.pdf"]]
    r = indreapta({"hcl": H})
    assert [(x[1], x[0]) for x in r["hcl"]] == [(2026, 143), (2026, 24), (2025, 173)] and indreapta(r) is r
    # „președinte de ședință ... 15 ianuarie 2026”: ziua urcării nu e ziua ședinței
    P = [199, 2026, "2026-01-15", "HCL 199 alegere presedinte de ședinta pt lunile ianuarie, februarie, martie 15 ianuarie 2026 Vezi document", u + "p.pdf"]
    assert intregeste(P[:2] + [None] + P[3:])[2] is None and indreapta({"hcl": [P]})["hcl"][0][:3] == [199, 2025, None]
    # un municipiu cu 600 de hotărâri pe an trece ușor de 30 în ianuarie
    M = [[60, 2026, None, "HCL 60 vanzare teren 30 ianuarie 2026 Vezi document", "u"], [600, 2025, "2025-12-20", "HCL 600 vanzare", "u"]]
    assert indreapta({"hcl": M})["hcl"] == M


def test_taxele_cu_numar_mare():
    """Concești: „HCL 78, impozite pentru anul 2026”, singura găsită, e votată în 2025. O modificare sau un număr mic rămân în anul lor."""
    f = lambda nr, t: indreapta({"hcl": [[nr, 2026, None, t, "https://x.ro/wp-content/uploads/2026/03/a.pdf"]]})["hcl"][0][1]   # noqa: E731
    assert f(78, "HOTĂRÂREA NR.78 privind stabilirea impozitelor si taxelor locale pentru anul 2026 și anexe.") == 2025
    assert f(78, "HOTĂRÂREA NR.78 privind modificarea hotărârii de stabilire a impozitelor si taxelor locale pentru anul 2026") == 2026
    assert f(12, "HOTĂRÂREA NR.12 privind stabilirea impozitelor si taxelor locale pentru anul 2026") == 2026


def test_hotararea_din_viitor():
    assert [x[0] for x in indreapta({"hcl": [[3, 2999, "2999-01-15", "HCL nr.3-15.01.2999-test", "u"], [2, 2026, "2026-01-15", "HCL 2", "u"]]})["hcl"]] == [2]
    d = indreapta({"hcl": [[194, 2027, None, "HCL 194 TAXA EXEC SILITA 2027", "https://x.ro/pp-content/atasamente/2026/12/HCL-194-TAXA-EXEC-SILITA-2027_edited.pdf"]]})
    assert d["hcl"][0][1] == 2026


def test_executarea_silita_nu_e_o_taxa():
    from monitor_colector.taxe_an import fel
    assert fel("Aprobarea sumelor ce constituie cheltuieli de executare silită, pentru anul 2027", "https://x.ro/HCL-194-TAXA-EXEC-SILITA-2027.pdf") is None


@node
def test_titlurile():
    T = [["HCL 198 Aprobare raport privind inventarierea bunurilor 15 ianuarie 2026 Vezi document", 198], ["privind aprobarea indicatorilor pentru obiectivul &quot; Reparatii Subsol Tehnic &quot;", 243], ["Aprobarea raportului. Vezi documentul", 4],
         ["2. Proiect de hotărâre din 16.12.2026 1. Proiect de hotărâre din 03.11.2026 Privind stabilirea impozitelor", 0]]
    r = js("require(A+'titlu.js');console.log(JSON.stringify(%s.map(x=>window.Titlu.curat(x[0],x[1]))))" % json.dumps(T))
    assert r[0] == "Aprobare raport privind inventarierea bunurilor" and "&" not in r[1] and "Reparatii Subsol Tehnic" in r[1] and "Vezi" not in r[2] and r[3] == "Proiect de hotărâre Privind stabilirea impozitelor"


@node
def test_exemplele():
    """Topana: hotărârea taxelor nu e exemplu de buget. Dărmănești, Săveni: un referat sau un amendament nu e „cel mai nou proiect”. Concești: taxele fără dată nu se spun „în 2026”."""
    r = js("""require(A+'titlu.js');require(A+'civic.js');const C=window.Civic,Z=n=>new Date(Date.now()-n*864e5).toISOString().slice(0,10),an=new Date().getFullYear(),
D=C.date({nume:'T',hcl:[[57,an,Z(3),'Stabilirea impozitelor, taxelor locale și a altor sume care se fac venit al bugetului local al comunei',''],[56,an,Z(4),'Rectificarea bugetului local al comunei pe anul în curs','']],
 proiecte:[[Z(1),'Referat de aprobare la proiectul de hotărâre privind taxele',''],[Z(2),'AMENDAMENT la Proiectul de hotarare nr. 152',''],[Z(5),'Proiect de hotărâre privind aprobarea bugetului','']]}),
E=C.date({nume:'C',hcl:[[78,an,null,'Stabilirea impozitelor si taxelor locale pentru anul '+an+' și anexe','']]}),F=C.date({nume:'S',proiecte:[[Z(2),'AMENDAMENT la Proiectul de hotarare nr. 152','']]}),l=(k,d)=>C.S.find(s=>s.k===k).l(d);console.log(JSON.stringify([l('buget',D),l('taxe',D),l('parere',D),E.H.length,l('parere',F)]))""")
    assert "nr. 56" in r[0] and "nr. 57" in r[1] and "aprobarea bugetului" in r[2].lower() and r[3] == 0
    assert r[4].startswith("Nu am găsit proiectul, doar un document despre el, la S") and "nu am găsit proiecte" not in r[4]


@node
def test_textele_de_la_comune():
    with open(ASSETS + "app.js", encoding="utf-8") as f:
        t = f.read()
    cod = t[t.index("  var COMUNA = "):t.index("  function textulComunei")]
    perechi = [("Aici afli ce se hotărăște în orașul tău.", "Aici afli ce se hotărăște în comuna ta."), ("Banii orașului", "Banii comunei"), ("regulile pentru tot orașul, adică", "regulile pentru toată comuna, adică"), ("Orașul dă bani asociațiilor", "Comuna dă bani asociațiilor"),
               ("Ce face orașul cu terenurile și clădirile lui: vânzări", "Ce face comuna cu terenurile și clădirile ei: vânzări"), ("instituțiile din oraș (12)", "instituțiile din comună (12)"), ("municipiul a investit", "comuna a investit"),
               ("drumul spre orașul Siret", "drumul spre orașul Siret"), ("Municipiul Rădăuți votează", "Municipiul Rădăuți votează"), ("orașele și comunele din județ", "orașele și comunele din județ"), ("spitalul municipal", "spitalul municipal")]
    r = js(cod + "console.log(JSON.stringify(%s.map(laComuna)))" % json.dumps([a for a, _ in perechi]))
    assert r == [b for _, b in perechi]
    assert 'if (ADMIN === "comunei") {' in t   # la Rădăuți și la orașe nu rulează nimic
