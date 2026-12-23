"""Căutarea în hotărârile din toată țara: ce intră în index, temele, legătura dintre index și rânduri."""
from monitor_colector.national import cautare, randuri_cautare, teme


def test_teme():
    assert teme("privind stabilirea impozitelor și taxelor locale pentru anul 2027")[0] == "taxe"
    assert teme("Modernizare drumuri comunale în comuna Marginea")[0] == "drumuri"
    assert teme("privind alegerea președintelui de ședință pentru luna decembrie") == []
    assert teme("privind aprobarea rețelei școlare") == ["scoli"]
    assert "sanatate" in teme("darea în administrare a dispensarului uman")


J = {"uat": [{"slug": "turda", "nume": "Turda"}]}
R = {"turda": {"hcl": [
    [10, 2026, "2026-12-01", "Hotărârea nr. 10 privind rectificarea bugetului local pe anul 2026", "https://e.ro/10.pdf"],
    [9, 2026, "2026-11-30", "HCL 9", "https://e.ro/9.pdf"],
    [8, 2026, "2026-11-20", "privind concesionarea unui teren către domnul Popescu Ion din Turda", "https://e.ro/8.pdf"],
    [7, 2026, None, "privind aprobarea bugetului local pe anul 2026 al municipiului", "https://e.ro/7.pdf"],
    [6, 2020, "2020-01-20", "privind aprobarea bugetului local pe anul 2020 al municipiului", "https://e.ro/6.pdf"],
    [5, 2026, "2026-10-20", "privind aprobarea taxei de salubritate în municipiul Turda", "https://e.ro/5.pdf"]]}}


def test_index():
    r = randuri_cautare(J, R, "2026-12-24")
    assert [x[2] for x in r] == [10, 5]   # fără titluri goale, fără persoane numite, fără dată necunoscută, fără cele vechi
    idx, dat, T = cautare({"cluj": r}, {"cluj": {"turda": "Turda"}}, "2026-12-24")
    for rand in idx.decode().splitlines():
        loc, zi, _ = rand.split(" ", 2)
        assert dat[int(loc):].split(b"\t", 1)[0].decode() == zi
    assert idx.decode().splitlines()[1].split(" ", 2)[2].startswith("|cluj|turda| #taxe#salubritate# turda privind aprobarea taxei")
    assert T["total"] == 2 and {x["k"]: x["n30"] for x in T["teme"]}["buget"] == 1
