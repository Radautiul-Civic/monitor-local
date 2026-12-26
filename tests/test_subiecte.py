from monitor_colector import subiecte as S

SCANAT = """ROMÂNIA
JUDEȚUL CLUJ
COMUNA FLOREȘTI
CONSILIUL LOCAL

HOTĂRÂREA NR. 124
din 26 noiembrie 2026

privind aprobarea rectificării bugetului local al comunei
Florești pe anul 2026

Consiliul local al comunei Florești, întrunit în ședința ordinară din data de 26 noiembrie 2026,
Având în vedere referatul de aprobare nr. 5511/20.11.2026 și procesul-verbal al ședinței din 30 octombrie 2026
"""


def test_antet_scanat():
    o, s = S.antet(SCANAT, 124, "Florești")
    assert (o, s) == ("privind aprobarea rectificării bugetului local al comunei Florești pe anul 2026", "ok")
    assert S.data_actului(SCANAT, 124, 2026) == ("2026-11-26", 2026)
    assert S.antet(SCANAT, 125) == (None, "alt")   # alt număr decât cel de pe site: documentul nu e al hotărârii


def test_antet_majuscule_si_litere_rasfirate():
    t = "R O M Â N I A\nJUDEŢUL ILFOV\nH O T Ă R Â R E\n\nPRIVIND APROBAREA DOCUMENTAŢIEI PUZ PENTRU\n\nCOMUNA GRUIU ȘI A CONTRACTULUI CU SRL\n\nConsiliul Local al comunei Gruiu, judeţul Ilfov"
    assert S.antet(t, 3, "Gruiu") == ("privind aprobarea documentației PUZ pentru comuna Gruiu și a contractului cu SRL", "ok")


def test_persoanele_nu_se_preiau():
    for o in ("privind acordarea unui ajutor de urgență numitei Popescu Ileana din comuna Alfa", "PRIVIND VALIDAREA MANDATULUI DE CONSILIER AL DOMNULUI IONESCU VASILE",
              "privind închirierea locuinței din strada Morii nr. 4, bl. A, ap. 12", "privind desemnarea consilierului local Zbârcea Anghel în comisia de evaluare"):
        assert S.antet(f"HOTĂRÂREA nr. 8\n{o}\nAvând în vedere raportul", 8) == (None, "persoana"), o


def test_antetul_nu_ia_acte_citate():
    t = "RAPORT DE SPECIALITATE\nla proiectul\nîn conformitate cu\nHotărârea Guvernului nr. 907/2016 privind etapele de elaborare a documentațiilor tehnico-economice\nAvând în vedere"
    assert S.antet(t, 907)[0] is None
    assert S.antet("HOTARAREA nr. 5\nprivind apr0b@re@ bug3t| | |ui l0c@l §§ al c0mun3i ~~ 2o26\nAvând în vedere", 5)[1] in ("stricat", "fara")


def test_sfarsitul_obiectului():
    o = S.antet("HOTĂRÂRE nr. 3\nprivind: stabilirea impozitelor și taxelor locale pentru anul 2026, raportul de specialitate al Serviciului Taxe\nAvând în vedere", 3)[0]
    assert o == "privind stabilirea impozitelor și taxelor locale pentru anul 2026"
    assert S.antet("HOTĂRÂREA nr. 3\nprivind alegerea președintelui de ședință din data de\n\nCONSILIUL LOCAL ALFA, JUDEȚUL OLT\n\nAvând în vedere", 3)[0] is None


def test_resturi_la_coada():
    assert S._curat("privind majorarea capitalului social, prin aport în numerar .p rim ar ia co va sn a .ro") == "privind majorarea capitalului social, prin aport în numerar"
    assert S._curat("privind alegerea președintelui de ședință al Consiliului local Alfa, județul") == "privind alegerea președintelui de ședință al Consiliului local Alfa"


def test_antetul_pe_randuri():
    t = "ROMÂNIA\nCOMUNA ALFA\nCONSILIUL LOCAL\n\nHOTĂRÂREA\n\nnr. 21 din 16.12.2026\nprivind privind rectificarea bugetului de venituri și cheltuieli\nConsiliul local al comunei Alfa,\nAvând în vedere:"
    assert S.antet(t, 21) == ("privind rectificarea bugetului de venituri și cheltuieli", "ok")
    assert S.antet("HOTĂRÂREA NR. 114\nCONSILIUL LOCAL SINAIA JUDEŢUL PRAHOVA ROMÂNIA\nPrivind rectificarea bugetului de venituri si cheltuieli pe anul 2026\nAvând în vedere", 114)[1] == "ok"
    fara_titlu = "Romania\nCONSILIUL LOCAL\n{}privind virarea creditelor bugetare aprobate pentru anul 2026\nConsiliul Local al Comunei Ip,\nAvând în vedere"
    assert S.antet(fara_titlu.format(""), 69)[1] == "ok" and S.antet(fara_titlu.format("Nr. 70\n"), 69)[1] == "alt"
    assert S.antet(fara_titlu.format(""), 69, "", True)[1] == "alt"   # document cu mai multe hotărâri: fără număr nu se știe care e
    assert S.antet("CONSILIUL LOCAL\nRAPORT DE SPECIALITATE\nprivind virarea creditelor bugetare aprobate pentru anul 2026\nAvând în vedere", 69)[0] is None


def test_data():
    assert S.data_actului("HOTĂRÂREA nr. 12 din 28.02.2026 privind", 12, 2026) == ("2026-02-28", 2026)
    assert S.data_actului("Hotărârea nr. 244 din 18.12.2025 privind taxele pentru 2026", 244, 2026) == ("2025-12-18", 2025)
    assert S.data_actului("Hotărârea nr. 86 din 30.06.2022 privind rectificarea bugetului pe anul 2022", 86, 2026) == ("2022-06-30", 2022)
    assert S.data_actului("Hotărârea nr. 86 din 30.06.2022, ședința din 2026, 2022", 86, 2026) == (None, None)
    assert S.data_actului("Hotărârea nr. 9. Pentru aprobarea procesului-verbal al ședinței ordinare din 30.01.2026", 9, 2026) == (None, None)
    assert S.data_actului("HOTĂRÂREA NR. 9 din 30.01.2099", 9, 2099) == (None, None)


def test_ce_se_citeste():
    r = {"hcl": [[5, 2026, None, "HCL 5 / 2026", "https://a.ro/5.pdf"], [4, 2026, "2026-03-01", "Hotărârea nr. 4 privind aprobarea bugetului local pe anul 2026", "https://a.ro/4.pdf"],
                 [3, 2026, None, "HCL 3", "https://a.ro/x.pdf"], [2, 2026, None, "HCL 2", "https://a.ro/x.pdf"], [1, 2020, None, "HCL 1", "https://a.ro/1.pdf"]]}
    assert [x[0] for _, x in S.de_citit(r, {}, "2026-12-26")] == [5]
    ok = {"https://a.ro/5.pdf": {"nr": 5, "s": "ok", "d": "2026-12-01", "v": 0}}
    assert S.de_citit(r, ok, "2026-12-26") == []
    er = {"https://a.ro/5.pdf": {"nr": 5, "s": "eroare", "d": "2026-12-01", "v": 1, "n": 1}}
    assert len(S.de_citit(r, er, "2026-12-26")) == 1


def test_aplica():
    r = {"slug": "a", "hcl": [[7, 2026, None, "HCL 7 / 2026", "u7"], [6, 2026, None, "HCL 6 / 2026", "u6"], [5, 2026, "2026-05-10", "HCL 5", "u5"], [3, 2026, "2026-03-10", "Hotărârea 3 privind aprobarea bugetului local", "u3"]]}
    sub = {"a": {"u7": {"nr": 7, "s": "ok", "z": "2026-06-20", "o": "privind aprobarea taxelor speciale pentru anul 2027"},
                 "u6": {"nr": 6, "s": "ok", "z": "2026-01-20", "o": "privind modificarea organigramei primăriei"},   # data nu se potrivește cu numerele vecine
                 "u3": {"nr": 9, "s": "ok", "o": "alt document"}}}
    x = S.aplica(r, sub)
    assert x["hcl"][0] == [7, 2026, "2026-06-20", "Hotărârea nr. 7/2026 privind aprobarea taxelor speciale pentru anul 2027", "u7"]
    assert x["hcl"][1][2] is None and "organigramei" in x["hcl"][1][3]
    assert x["hcl"][2:] == r["hcl"][2:]
    assert S.aplica(x, sub)["hcl"] == x["hcl"]   # de oricâte ori
    assert S.aplica(r, None) is r and S.aplica(r, {"b": {}}) is r


def test_anul_din_document():
    r = {"slug": "a", "hcl": [[79, 2026, None, "HCL nr. 79 privind modificarea taxelor locale pentru anul 2026", "u"], [78, 2026, None, "HCL 78", "v"]]}
    sub = {"a": {"u": {"nr": 79, "s": "ok", "an": 2025, "z": "2025-12-17"}}}
    x = S.aplica(r, sub)
    assert [y[:3] for y in x["hcl"]] == [[78, 2026, None], [79, 2025, "2025-12-17"]] and x["hcl_pe_ani"] == {"2025": 1, "2026": 1}
    assert S.aplica(x, sub) is x
    assert S.aplica(dict(x, hcl=r["hcl"][:1] + x["hcl"]), sub)["hcl"] == x["hcl"]   # la recolectare rândul vechi nu se dublează


def test_recunoastere_gresita():
    bune = ["privind aprobarea rectificarii bugetului local de venituri si cheltuieli", "privind modificarea si completarea organigramei"]
    S.invata_cuvinte({"x": [[0, f"loc{i}", 0, 0, t] for i in range(30) for t in bune]})
    try:
        assert S.stricate("privind aprobarea rectificării bugetului local") == 0
        assert S.stricate("privind aprobarea rectiticarii bugetului loaal") >= 1
        assert S.antet("HOTĂRÂREA nr. 5\nprivind aprobarea rectiticarii bugetului local\nAvând în vedere", 5) == (None, "stricat")
        assert S.antet("HOTĂRÂREA nr. 5\nprivind aprobarea rectificării bugetului local\nAvând în vedere", 5)[1] == "ok"
    finally:
        S.CUVINTE.clear()
        S.DESE.clear()


def test_randul_din_registru():
    from monitor_colector.national import intregeste
    assert intregeste([53, 2026, None, "1554 53 30.06.2026 Privind modificarea organigramei", "https://a.ro/f"], "2026-12-26")[2] == "2026-06-30"
    assert intregeste([15, 2026, None, "15 28/01/2026 Hotarare privind acordarea unui drept", "https://a.ro/f"], "2026-12-26")[2] == "2026-01-28"
    x = intregeste([28, 2026, None, "Hotărârea nr. 28/2026 pentru evidenta proiectelor de hotarari", "https://a.ro/registrul-pentru-evidenta-proiectelor-de-hotarari/28"], "2026-12-26")
    assert x[3] == "Hotărârea nr. 28/2026"


def test_se_poate_retrage():
    r = {"slug": "a", "hcl": [[7, 2026, "2026-06-20", "HCL 7", "u7"]]}
    L = {"u7": {"nr": 7, "s": "ok", "o": "privind acordarea unui ajutor domnului Ionescu Vasile din comuna Alfa"}}
    x = S.aplica(r, {"a": L})   # preluat cu reguli mai vechi
    assert "Ionescu" in x["hcl"][0][3]
    assert S.revizuieste(L) == 1 and "o" not in L["u7"] and "Ionescu" not in str(L)
    assert S.aplica(x, {"a": L})["hcl"][0][3] == "Hotărârea nr. 7/2026"


def test_an_nesigur():
    r = {"slug": "a", "hcl": [[86, 2026, None, "Hotărârea nr. 86/2026 privind aprobare rectificare buget venituri si cheltuieli", "u"]]}
    x = S.aplica(r, {"a": {"u": {"nr": 86, "s": "ok", "o": "privind rectificarea bugetului local pentru anul 2022"}}})
    assert x["hcl"][0][3].endswith("pentru anul 2022")   # „Învață pe viu” lasă deoparte hotărârile fără dată despre ani trecuți
    assert S.aplica(x, {"a": {"u": {"nr": 86, "s": "ok", "o": "privind rectificarea bugetului local pentru anul 2022"}}}) is x
