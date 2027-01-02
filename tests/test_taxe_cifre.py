"""Comparatorul de taxe: cifrele din hotărâri (monitor_colector/taxe_cifre.py) și socoteala exemplelor. Textele sunt forme reale, scurtate."""
import json
import os
import subprocess

from monitor_colector import taxe_cifre as T
from monitor_colector.taxe_comparator import rang
from monitor_colector.taxe_sume import documentele_paginii, e_verificare, limpede

UMPLE = " Consiliul local, întrunit în ședință ordinară, având în vedere referatul de aprobare și raportul compartimentului de specialitate, hotărăște: " * 10
MASINI = """Motociclete, tricicluri și autoturisme cu capacitatea cilindrică de până la 1.600 cm3, inclusiv 19,5 18,8 17,6 16,5 16,2
Motociclete peste 1.600 cm3 22,1 21,3 19,9 18,7 18,4
Autoturisme între 1.601 și 2.000 cm3 29,7 28,5 26,7 25,1 24,6
Autoturisme între 2.001 și 2.600 cm3 92,2 88,6 82,8 77,8 76,3"""
CASA = "A. Clădire cu cadre din beton armat sau cu pereţi exteriori din cărămidă arsă 2.677 1.606 B. Clădire cu pereții exteriori din lemn 803 535 C. Clădire-anexă cu cadre din beton armat 535 469"
COTA = "Pentru clădirile rezidențiale și clădirile-anexă, aflate în proprietatea persoanelor fizice, impozitul pe clădiri se calculează prin aplicarea unei cote de 0,13% asupra valorii impozabile."


def marit(t, k):
    import re
    return re.sub(r"\d+,\d", lambda m: f"{float(m.group(0).replace(',', '.')) * k:.2f}".replace(".", ","), t)


def test_cota_locuintelor():
    assert T.cota(COTA)[0] == 0.13
    assert T.cota("Art. 457 alin. (1) Pentru cladirile rezidentiale 0,08% - 0,2% 0,1%")[0] == 0.1
    assert T.cota("prin aplicarea unei cote cuprinse între 0 . 08% - 0.2% pentru clădirile rezidențiale prin aplicarea cotei cuprinse intre 0 . 08% - 0.2% asupra valorii") is None   # doar limitele legii
    assert T.cota("Art. 457 clădiri rezidențiale 0,08% 0,1%") is None   # anul trecut și anul nou, fără să se știe care e care
    assert T.cota("Pentru clădirile rezidențiale aflate în proprietatea persoanelor juridice, cota este de 0,2%") is None
    assert T.cota("Clădirile rezidențiale și clădirile-anexă aferente, aflate în proprietatea sau 0,08% - 0,2% 0,2% deținute de persoanele juridice") is None
    assert T.cota("Art. 457 alin. (1) Clădiri rezidențiale PF pentru anul 2026 008%-0.2%") is None
    assert T.cota("clădiri cu destinație mixtă: când proprietarul nu declară suprafața folosită în scop rezidențial, 0,3%") is None


def test_tabelele_legii():
    assert [a for a, _ in T.cladire(CASA)] == [2677] and T.auto(MASINI)[0][1] == 1.0
    assert abs(T.auto(marit(MASINI, 1.2))[0][1] - 1.2) < 0.01
    assert not T.auto(MASINI.replace("18,8", "81,8").replace("21,3", "12,3").replace("28,5", "85,2").replace("19,5", "91,5").replace("16,5", "61,5").replace("18,7", "78,1").replace("22,1", "2,21"))   # scanare stricată: mai bine nimic


def test_cei_73_la_suta():
    nu = "Art. 2. Pentru anul fiscal 2027 nu se indexează și nu se aplică cota suplimentară de 7,3% asupra impozitului pe clădiri"
    da = "Art. 2. Se aprobă aplicarea unei cote suplimentare de 7,3% la impozitul pe clădiri, teren și mijloace de transport"
    assert T.cifre([UMPLE + nu + COTA + CASA + MASINI], 2027)["s"] == "nu" and T.cifre([UMPLE + da + COTA], 2027)["s"] == "da"
    x = T.cifre([UMPLE + COTA + CASA.replace("2.677 1.606", "2.677 1.606 2.872 1.723") + MASINI + marit(MASINI, 1.073)], 2027)   # două coloane, fără text: nu știm care se aplică
    assert "s" not in x and "v" not in x


def test_sumele():
    x = T.cifre([UMPLE + COTA + CASA + MASINI], 2026)
    assert T.sume(x, 2026, 4) == {"casa": 383, "mica": 132, "diesel": 285}
    y = {"c": 0.13, "s": "da"}
    assert T.sume(y, 2027, 4, x) == {"casa": 411, "mica": 142, "diesel": 306}
    assert T.sume(dict(x, ad="cm"), 2026, 4) == {} and T.sume(dict(x, ad="m"), 2026, 4) == {"casa": 383} and T.sume({"c": 0.1}, 2024, 2) == {} and T.sume({"c": 0.1}, 2027, 2) == {}
    assert rang("iasi", {"slug": "iasi", "tip": "municipiu"}) == 1 and rang("suceava", {"slug": "radauti", "tip": "municipiu"}) == 2 and rang("suceava", {"slug": "salcea", "tip": "oraș"}) == 3


def test_cotele_aditionale():
    assert T.aditional("La impozitul pe clădiri se stabilește o cotă adițională de 20% pentru toate categoriile de clădiri.") == "c"
    assert T.aditional("Cotele adiționale stabilite conform alin. (1) pot fi de până la 100% față de nivelurile maxime.") is None
    assert T.aditional("Nu se stabilesc cote adiționale. Impozitul pe teren se majorează cu 500% pentru terenul agricol nelucrat.") is None
    assert T.aditional("Se mențin cotele adiționale aplicate în anul 2026.") == "cm"
    assert T.aditional("Se stabilește o cotă adițională de 28% la autoturisme cu capacitatea cilindrică între 1.601 și 2.000 cm3; cota adițională de 50% la clădirile nerezidențiale.") == "m"
    assert T.aditional("Se stabilește o cotă adițională de 10% în cazul impozitului pe mijloacele de transport prevăzute de art. 470 alin. (5) din Legea nr. 227/2015.") is None
    assert T.aditional("Se stabilește o cotă adițională de 40% pentru clădirile persoanelor juridice.") is None


def test_hotararea_de_primavara_e_a_anului_urmator():
    from monitor_colector.taxe_comparator import alt_an
    assert alt_an({"v": 1350, "z": "2023-04-27"}, "2023") and alt_an({"v": 1186}, "2022")
    assert not alt_an({"v": 1187, "z": "2022-12-22"}, "2023") and not alt_an({"v": 1492, "z": "2024-12-20"}, "2025") and not alt_an({"c": 0.1}, "2023")


def test_gunoiul():
    assert T.gunoi("Taxa de salubrizare, persoane fizice: 14 lei/persoană/lună") == 14
    assert T.gunoi("Taxa de salubrizare pentru cei care nu au încheiat contract: 30 lei/persoană/lună") is None


def test_paginile_cu_documente():
    h = '<nav><a href="/x.pdf">Meniu</a></nav><main><a href="/a/HCL-59-2026.pdf">Hotărârea nr. 59</a><a href="/a/anexa-1-taxe.pdf">Anexa 1</a><a href="/a/Referat.pdf">Referat</a></main>'
    assert documentele_paginii(h, "https://p.ro/hcl") == ["https://p.ro/a/HCL-59-2026.pdf", "https://p.ro/a/anexa-1-taxe.pdf"]
    lista = "<main>" + "".join(f'<a href="/d/HCL-{i}.pdf">Hotărârea nr. {i}, impozite și taxe</a>' for i in range(50, 70)) + "</main>"
    assert documentele_paginii(lista, "https://p.ro/hotarari", 59) == ["https://p.ro/d/HCL-59.pdf"] and documentele_paginii(lista, "https://p.ro/hotarari", 12) == []
    assert e_verificare("<html><title>One moment, please...</title></html>") and not e_verificare('<script src="recaptcha.js"></script>' + '<a href="/x">x</a>' * 20)
    assert limpede("impozitul pe clădiri se stabilește de consiliul local pentru anul 2027") > 0.2 > 0.05 > limpede("zq | wr = 9x kk lm ]] vv pq rt") + 0.01


def test_comparatia_din_pagina():
    rad = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    js = open(os.path.join(rad, "site", "assets", "comparator.js"), encoding="utf-8").read()
    T27 = [["a", f"s{i}", f"Comuna {i}", "c", 2000 + 50 * i, {"2027": [300 + 10 * i, 132, 285, 0.1, "nu", None]}] for i in range(12)] + [["a", "o", "Orașul", "o", 2100, {"2027": [700, 132, 285, 0.1, "nu", None]}]]
    cod = "global.window={};global.document={};" + js + ";var C=window.Comparator,T=" + json.dumps(T27) + ";console.log(JSON.stringify([C.seamana(T,T[3],'casa',2027).map(x=>x[2]),C.fata(T,T[0],'casa',2027),C.fata(T,T[3],'mica',2027),C.ales({2027:{c:0.13,s:'vechi',z:'2026-05-29'}},2027)]))"
    S, v, e, a = json.loads(subprocess.run(["node", "-e", cod], capture_output=True, text=True, check=True).stdout)
    assert len(S) == 10 and "Orașul" not in S and "Comuna 3" not in S
    assert "mai puțin" in v and "la toate cele 10 comune" in v and "la fel" in e and "29.05.2026" in a and "A ales" not in a
