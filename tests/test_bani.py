"""Banii atrași: sumele, legarea de localități și verdictele. „Nu apare pe listă” nu devine niciodată „nu a cerut”."""
import gzip
import json
import os
import shutil
import subprocess

import pytest

from monitor_colector import finantari as F

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_lei():
    for a, b in (("10.586.586,59", 10586586.59), ("1 434 027.350", 1434027.35), ("731,084.71", 731084.71), ("1777263.63077869", 1777263.63), ("570.000", 570000), ("2.962.652,319", 2962652.32),
                 ("1 095 530.00 1 971 709.76", 0), ("20.000.000,00", 2e7), ("", 0), (None, 0), (12.5, 12.5)):
        assert abs(F.lei(a) - b) < .01, a


def test_lista_cea_mai_noua():
    p = F.SALIGNY.split("/resource/")[0]
    h = f'<a href="{p}/resource/1/download/stadiu-implementare-pni-anghel-saligny-30-septembrie-2026.xlsx">x</a><a href="{p}/resource/2/download/stadiu-implementare-pni-anghel-saligny-31-martie-2026.xlsx">y</a><a href="https://alt.ro/stadiu-implementare-31-decembrie-2026.xlsx">z</a>'
    assert F.stadiu_la(F.cea_mai_noua(F.SALIGNY, h.encode())) == "2026-09-30" and F.cea_mai_noua(F.SALIGNY, None) == F.SALIGNY


def test_titlul():
    assert F._titlu("REABILITARE SCOALA GIMNAZIALA ,,MIHAI EMINESCU,, RADAUTI", "-", "MUNICIPIUL RĂDĂUŢI") == "Reabilitare scoala gimnaziala „Mihai Eminescu” Radauti"
    assert F._titlu("Despăgubiri pentru domnul Popescu Ion", "Proiect") == "Proiect"


@pytest.fixture(scope="module")
def date(tmp_path_factory):
    d = tmp_path_factory.mktemp("brut")
    s = {"Județul": "Suceava", "Categorie Beneficiar": "COMUNA", "Beneficiar": "Bilca", "Siruta_nr": None, "Denumirea obiectivului de investiții": "Modernizare drumuri în comuna Bilca", "Domeniu_simplif": "Drumuri"}
    p = {"cod_componenta": "C15", "cod_masura": "I9", "titlu_contract": "Dotarea cu mobilier a școlilor din comuna Bilca", "denumire_beneficiar": "COMUNA BILCA", "judet_implementare": "SUCEAVA", "cui": "1", "valoare_neeligibil": 0,
         "stadiu": "ÎN IMPLEMENTARE", "progres_fizic": 1, "data_angajament": "2023-01-01", "sursa": "https://x/20261207-a", "id_angajament": 7}
    cap = ["Dosar Nr.", "Solicitant", "Județ", "Suma propusă spre finanțare"]
    capr = ["Dosar Nr.", "Solicitant", "Județ", "Motive respingere"]
    afm = [("respinse_2022_01_10", capr, ["IIPS01202200001", "COMUNA BILCA", "Suceava", "Certificat expirat."]), ("aprobate_2022_05_10", cap, ["IIPS01202200001", "COMUNA BILCA", "Suceava", "1.000.000,00"]),
           ("respinse_2023_01_10", capr, ["SRLO02202300009", "COMUNA BILCA", "Suceava", "Teren în litigiu."])]
    D = {"saligny": [dict(s, **{"Suma contractată (lei)": 1000000, "Suma alocată prin ordin - actualizat (lei)": 2000000, "Suma decontată (lei)": 500000}), dict(s, **{"Suma contractată (lei)": 0, "Suma alocată prin ordin - actualizat (lei)": 3000000})],
         "pndl": [], "pnrr": [dict(p, valoare_total=100000), dict(p, cod_masura="I11", valoare_total=300000, progres_fizic=0)], "masuri": [], "coeziune": [],
         "afm": [{"program": "iluminat" if i < 2 else "statii", "pagina": "", "titlu": "", "url": f"https://www.afm.ro/{n}.pdf", "randuri": [c, r]} for i, (n, c, r) in enumerate(afm)]}
    for n, x in D.items():
        with gzip.open(d / (n + ".json.gz"), "wt", encoding="utf-8") as f:
            json.dump(x, f)
    return F.prelucreaza(str(d))


def test_o_localitate(date):
    J, T = date
    d = J["suceava"]["bilca"]
    assert d["s"] == {"saligny": 1000000, "pnrr": 400000}   # fără ce e aprobat, dar necontractat; contractul PNRR cu două investiții, adunat o dată
    assert [p for p in d["p"] if p[0] == "pnrr"][0][6] == 0.25   # progresul, ponderat cu valoarea
    a = [p for p in d["p"] if p[0] == "afm"]
    assert len(a) == 1 and a[0][1] == "a-iluminat" and a[0][5] == 1000000   # aprobat după contestație bate respins
    assert [x[0] for x in d["r"]] == ["a-statii"]
    assert T["cota"]["a-iluminat|comună"][0] == 1 and T["grup"][d["b"]][1] > 100
    assert all(r["t"] and r["u"].startswith("https://") for r in T["putea"])


@pytest.mark.skipif(not shutil.which("node"), reason="fără node")
def test_verdictele(date):
    J, T = date
    js = "global.window={Civic:{}};global.document={addEventListener(){},getElementById(){return null}};require(%s);const B=window.Bani,x=%s;" % (json.dumps(os.path.join(RAD, "site", "assets", "bani.js")), json.dumps([J["suceava"]["bilca"], J["suceava"]["suceava"], T]))
    js += "const v=d=>Object.fromEntries(B.verdicte(d,x[2]).map(r=>[r.r.k,[r.s,r.pot]]));console.log(JSON.stringify([v(x[0]),v(x[1]),[1e6,23.9e6,184e6,999,5400,350000,1.5e9,12e6,47e9].map(B.bani)]))"
    a, b, s = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert a["saligny"] == ["primit", "da"] and a["a-statii"] == ["respins", "da"] and a["a-piste"] == ["lipsa", "da"] and a["ue"] == ["lipsa", "depinde"]
    assert b["p-cladiri"] == ["nu", "nu"]   # municipiile nu puteau cere renovarea clădirilor din Fondul Local
    assert s == ["1 milion de lei", "23,9 milioane de lei", "184 de milioane de lei", "o mie de lei", "5 mii de lei", "350 de mii de lei", "1,5 miliarde de lei", "12 milioane de lei", "47 de miliarde de lei"]
    with open(os.path.join(RAD, "site", "assets", "bani.js"), encoding="utf-8") as f:
        t = f.read()
    assert "nu a vrut" not in t and "Nu știm dacă a cerut." in t


def test_ce_apare_pe_google():
    """Luca a aprobat la 29.12.2026 doar pagina banilor; celelalte pagini naționale rămân ascunse până hotărăște el."""
    for d in ("", "hotarari", "invata", "localitatea-mea", "verifica", "bani"):
        with open(os.path.join(RAD, "site_accessinfo", d, "index.html"), encoding="utf-8") as f:
            t = f.read()
        assert ('content="index, follow"' in t and 'rel="canonical" href="https://monitor.accessinfo.ro/bani/"' in t) if d == "bani" else 'content="noindex, nofollow"' in t, d
