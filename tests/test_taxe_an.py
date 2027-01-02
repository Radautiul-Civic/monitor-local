"""„Taxele pe anul viitor”: ce e hotărârea despre impozite și taxe, pentru ce an, și ce NU e. Titlurile sunt reale, din datele de la 29.12.2026."""
import json
import os
import shutil
import subprocess

import pytest

from monitor_colector import taxe_an as X

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AZI = "2026-12-29"


def h(nr, zi, t, u="https://x.ro/a.pdf"):
    return [nr, 2026, zi, t, u]


def test_anul():
    assert [X.anul_tinta(z) for z in ("2026-12-29", "2027-01-05", "2027-04-30", "2027-05-01")] == [2027, 2027, 2027, 2028]


def test_felul():
    toate = ["Hotărârea nr. 158 - Stabilirea impozitelor si taxelor locale pentru anul 2027", "HCL nr. 53 Taxe impozite si amenzi pentru anul 2027.pdf", "privind indexarea cu 7,3 % a impozitelor și taxelor din anul 2026 pentru anul 2027",
             "HCL nr.49 impozite 2027 1.pdf", "Hotărâre privind revocarea H.C.L. nr. 43/30.10.2026 si aprobarea impozitelor și taxelor locale pentru anul fiscal 2027",
             "privind stabilirea impozitelor și taxelor locale, aplicabile în anul fiscal 2027, și abrogarea Hotărârii Consiliului Local nr.29/07.05.2026"]
    nu = ["Hotărârea nr. 195/2026 privind majorarea cu 200% a impozitului pe clădire, aferent anului 2027, pentru clădirea în suprafață", "HCL 493 din 17.12.2026 privind revocarea HCL 474 din 10.12.2026 privind stabilirea impozitelor si taxelor locale pentru 2027",
          "privind acordarea scutirii integrale de la plata impozitului/taxei pe clădiri, pentru anul fiscal 2027", "privind unele măsuri pentru stimularea încasării impozitelor și taxelor locale datorate bugetului local, în anul 2027",
          "privind inventarierea masei impozabile pt anul 2027", "privind aprobarea organigramei"]
    tone = ["Cu privire la stabilirea impozitelor şi taxelor locale pentru autovehiculele de transport de marfa cu masa totală egală sau mai mare de 12 tone pentru anul 2027"]
    assert [X.fel(t) for t in toate] == ["toate"] * len(toate)
    assert [X.fel(t) for t in nu] == [None] * len(nu)
    assert [X.fel(t) for t in tone] == ["tone"]
    assert X.fel("privind aprobarea taxei de salubrizare pentru anul 2027") == "altele"


def test_pentru_ce_an():
    assert X.pentru_an("stabilirea impozitelor și taxelor locale pentru anul 2027", "", 2027)
    assert X.pentru_an("Hotărârea nr. 20", "https://x.ro/hcl-20-impozite-2027.pdf", 2027)
    assert not X.pentru_an("Hotărârea nr. 12/2027 privind indexarea impozitelor și taxelor locale pentru anul 2028", "", 2027)   # 2027 e anul hotărârii
    assert not X.pentru_an("stabilirea impozitelor și taxelor locale, 15.01.2027", "", 2027)
    assert not X.pentru_an("impozite și taxe locale pentru anul 2026", "https://x.ro/2027.pdf", 2027)


def test_localitatea():
    T = "privind stabilirea impozitelor si taxelor locale pentru anul 2027"
    # Zărnești: 474 revocată prin 493, apoi 494
    r = X.localitate([h(474, "2026-12-10", "HCL 474 din 10.12.2026 " + T), h(493, "2026-12-17", "HCL 493 din 17.12.2026 privind revocarea HCL 474 din 10.12.2026 " + T), h(494, "2026-12-17", "HCL 494 din 17.12.2026 " + T)], [], 2027, AZI)
    assert r["s"] == "votat" and [x[1] for x in r["h"]] == [494]
    # Mădulari: hotărârea a fost revocată, nu a rămas nimic
    assert X.localitate([h(21, "2026-10-06", "Hotărârea nr. 21/2026 privind indexarea impozitelor si taxelor locale pe anul 2027"), h(35, "2026-10-06", "Hotărârea nr. 35/2026 pRIVIND revocarea H.C.L Nr.21/2026 privind indexarea impozitelor si taxelor locale pe anul 2027")], [], 2027, AZI)["s"] == ""
    # o modificare și hotărârea ei
    r = X.localitate([h(45, "2026-12-03", T), h(52, "2026-12-21", "privind modificarea Hotărârii Consiliului Local nr. 45/03.12.2026 pentru stabilirea impozitelor și taxelor locale pentru anul 2027")], [], 2027, AZI)
    assert [(x[1], x[2]) for x in r["h"]] == [(52, "m"), (45, "n")]
    # titlul nu spune anul; o modificare a taxelor pe 2026 nu e pentru 2027
    assert X.localitate([h(102, "2026-12-08", "HCL 102 privind stabilirea impozitelor și taxelor locale")], [], 2027, AZI)["s"] == "posibil"
    assert X.localitate([h(204, "2026-11-18", "Hotărâre pentru modificarea și completarea H.C.L. nr. 290/2025 privind stabilirea impozitelor și taxelor locale pentru anul 2026")], [], 2027, AZI)["s"] == ""
    # proiectul trecut printre hotărâri rămâne proiect; proiectul se arată înaintea raportului
    assert X.localitate([h(79, "2026-11-11", "P.H.C.L. nr. 79 din 11.11.2026 " + T)], [], 2027, AZI)["s"] == "proiect"
    r = X.localitate([], [["2026-12-20", "Raport de specialitate la proiectul " + T, "https://x/r.pdf"], ["2026-12-01", "Proiect de hotărâre " + T, "https://x/p.pdf"]], 2027, AZI)
    assert r["s"] == "proiect" and r["p"][0][2] == "https://x/p.pdf"
    # numele unei persoane nu ajunge pe pagină
    assert X.localitate([h(5, "2026-12-08", "privind stabilirea impozitelor și taxelor locale pentru anul 2027, cererea d-lui Popescu Ion")], [], 2027, AZI)["s"] == ""


def test_judetul_si_tara():
    J = {"slug": "olt", "uat": [{"slug": "a", "nume": "A", "site": "https://a.ro"}, {"slug": "b", "nume": "B", "site": "https://b.ro"}, {"slug": "c", "nume": "C"}]}
    R = {"a": {"stare": "ok", "hcl": [h(1, "2026-12-18", "stabilirea impozitelor și taxelor locale pe anul 2027")]}, "b": {"stare": "hotărârile sunt publicate pe emol.ro, care nu permite citirea automată", "registru": "https://emol.ro/b", "hcl": []}}
    T = X.judet(J, R, None, AZI)
    assert T["an"] == 2027 and T["loc"]["a"]["u"] == "2026-12-18" and T["loc"]["b"]["w"] == "https://emol.ro/b" and T["loc"]["c"]["x"] == "fara"
    B = X.judet({"slug": "bucuresti", "uat": [{"slug": "sectorul-1", "nume": "Sectorul 1"}]}, {"sectorul-1": {"hcl": [h(9, "2026-12-18", "taxe și impozite locale pe anul 2027")]}},
                {"bucuresti": {"hcl": [{"nr": 7, "an": 2026, "data": "2026-12-19", "titlu": "privind impozitele și taxele locale pentru anul 2027", "pdf": "https://pmb/7.pdf"}]}}, AZI)
    assert B["loc"]["sectorul-1"]["h"][0][1] == 7 and B["loc"]["sectorul-1"]["cg"] == 1   # taxele Capitalei le votează Consiliul General
    N = X.tara({"olt": T, "bucuresti": B, "x": None}, AZI)
    assert N["votat"] == 1 and N["judete"]["olt"] == [1, 0, 0, 3]


@pytest.mark.skipif(not shutil.which("node"), reason="fără node")
def test_ce_spune_pagina():
    js = """global.window={};global.document={addEventListener(){},getElementById(){return null}};const A=%s;for(const f of ['titlu','civic','taxe'])require(A+f+'.js');
    const r=(x,z)=>window.Taxe.raspuns(Object.assign({n:'Bilca'},x),2027,z||'2026-12-29').replace(/<[^>]+>/g,' '),H=(d,k,c)=>[d,7,k||'n',c||'','Stabilirea impozitelor și taxelor locale pentru anul 2027','https://x/1.pdf'];
    console.log(JSON.stringify([r({s:'votat',h:[H('2026-12-18')]}),r({s:'votat',h:[H('2026-05-07','n','indexate')]}),r({s:'votat',h:[H('2026-12-21','m'),H('2026-12-03')]}),r({s:'proiect',p:[[null,'Proiect',"javascript:alert(1)"]]}),r({s:'proiect',p:[[null,'Proiect','https://x']]},'2027-01-03'),
      r({s:'',u:'2026-12-10'}),r({s:'',x:'registru',w:'https://emol.ro/b'}),window.Taxe.raspuns({n:'<b>x',s:'',x:'fara'},2027,'2026-12-29')]))""" % json.dumps(os.path.join(RAD, "site", "assets", ""))
    v, vechi, modif, pr, pr27, gol, reg, xss = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert "Da, taxele pe 2027 sunt votate" in v and "18 decembrie 2026" in v and "dinainte" not in v
    assert "indexate" in vechi and "Votul e dinainte de 11 decembrie 2026" in vechi and "mai poate modifica" in vechi
    assert "pe 3 decembrie 2026" in modif and "a modificat-o pe 21 decembrie 2026" in modif
    assert "mai poate vota până pe 31 decembrie 2026" in pr and "Termenul de vot a fost" in pr27
    assert "nu înseamnă că nu s-a votat" in gol and "10 decembrie 2026" in gol and "nu permite citirea automată" in reg and "<b>x" not in xss
    for t in (pr, gol, reg):
        assert "nu a votat" not in t and "—" not in t and "vina" not in t


def test_votul_verificat_de_om():
    """Rădăuți: consiliul a votat la 23.12.2026, dar pe site e încă doar proiectul. Pagina nu spune că nu am găsit votul."""
    R = {"radauti": {"stare": "ok", "hcl": [], "proiecte": [["2026-12-21", "Proiect de hotărâre privind stabilirea impozitelor și taxelor locale pentru anul 2027", "https://x/1"]]}}
    x = X.judet({"slug": "suceava", "uat": [{"slug": "radauti", "nume": "Rădăuți", "site": "https://x"}]}, R, None, "2027-01-02")["loc"]["radauti"]
    assert x["s"] == "votat" and x["v"] == "2026-12-23" and x["p"]
    if shutil.which("node"):
        js = """global.window={};global.document={addEventListener(){},getElementById(){return null}};const A=%s;for(const f of ['titlu','civic','taxe'])require(A+f+'.js');
        console.log(window.Taxe.raspuns(%s,2027,'2027-01-02').replace(/<[^>]+>/g,' '))""" % (json.dumps(os.path.join(RAD, "site", "assets", "")), json.dumps(x))
        t = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
        assert "sunt votate" in t and "pe 23 decembrie 2026" in t and "nu și votul" not in t


def test_pagina_ramane_ascunsa():
    with open(os.path.join(RAD, "site_accessinfo", "taxe", "index.html"), encoding="utf-8") as f:
        t = f.read()
    assert '<meta name="robots" content="noindex">' in t and "—" not in t


def test_felul_documentului():
    """Antete reale, din documentele deschise la 2.01.2027."""
    rest = " privind stabilirea impozitelor și taxelor locale pentru anul 2027. Consiliul local, întrunit în ședință ordinară, având în vedere proiectul de hotărâre nr. 12 și referatul de aprobare al primarului, " + "text " * 60
    for a in ("PROIECT DE H O T A R Â R E nr.65 din data de 10.11.2026", "ROMÂNIA JUDETUL BOTOŞANI HOTĂRÂRE PROIECT Nr. din 30.12.2026", "Date: 2026.08.20 PROIECT DEHOTARARE Nr. 27"):
        assert X.felul_documentului(a + rest) == "proiect"
    assert X.felul_documentului("CONSILIUL LOCAL HOTĂRÂREA NR. 45 din 22.12.2026" + rest) == ""
    assert X.felul_documentului("CONSILIUL LOCAL HOTĂRÂRE privind aprobarea Programului anual al achizițiilor publice pe anul 2027" + " text" * 90) == "alta"
    assert X.felul_documentului("Anexa nr. 1 la HCL 134, clădiri" + " cote" * 90) == "" and X.felul_documentului("") == ""


def test_dupa_document():
    T = "Hotărârea nr. 128/2026 privind stabilirea impozitelor si taxelor locale in anul fiscal 2027"
    J = {"slug": "bacau", "uat": [{"slug": "hemeius", "nume": "Hemeiuș", "site": "https://x"}]}
    f = lambda hcl, D: X.judet(J, {"hemeius": {"stare": "ok", "hcl": hcl}}, None, "2027-01-02", D)["loc"]["hemeius"]   # noqa: E731
    a, b = h(128, "2026-11-27", T, "https://x/p.pdf"), h(130, "2026-12-20", T, "https://x/h.pdf")
    x = f([a], {"https://x/p.pdf": "proiect"})
    assert x["s"] == "proiect" and "h" not in x and x["p"] == [["2026-11-27", T, "https://x/p.pdf", 1]]
    x = f([a, b], {"https://x/p.pdf": "proiect"})
    assert x["s"] == "votat" and [y[5] for y in x["h"]] == ["https://x/h.pdf"]
    alta = f([a], {"https://x/p.pdf": "alta"})
    assert alta["s"] == "votat" and alta["h"][0][6] == "alta" and f([a], {})["h"][0][6:] == []
    if shutil.which("node"):
        js = """global.window={};global.document={addEventListener(){},getElementById(){return null}};const A=%s;for(const f of ['titlu','civic','taxe'])require(A+f+'.js');
        for(const x of %s)console.log(window.Taxe.raspuns(x,2027,'2027-01-02').replace(/<[^>]+>/g,' '))""" % (json.dumps(os.path.join(RAD, "site", "assets", "")), json.dumps([f([a], {"https://x/p.pdf": "proiect"}), alta]))
        p, d = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout.strip().split("\n")
        assert "nu și votul" in p and "scrie „proiect de hotărâre”" in p and "sunt votate" not in p
        assert "pare să fie altul" in d


def test_taxe_imp_alt_an():
    u = "https://www.judetularges.ro/documents/Hotararea_nr_61_din_17.11.2026_Taxe_imp_2026.pdf/0b9a75ab"   # modifică taxele pe 2026 (Căldăraru)
    assert X.localitate([h(61, "2026-11-17", "Hotararea nr 61 din 17.11.2026 Taxe imp 2026", u)], [], 2027, AZI)["s"] == ""


def test_comparatorul_nu_ia_cifre_din_proiecte():
    from monitor_colector.taxe_comparator import aduna
    C = {"bacau/hemeius": {"2027": {"c": 0.1, "v": 2677, "m": 1.0, "s": "nu", "u": "https://x/p.pdf", "nr": 128, "z": "2026-12-27"}}}
    assert aduna(C)[1]["bacau"]["hemeius"]["2027"]["casa"] and not aduna(C, {"https://x/p.pdf": "proiect"})[1]
