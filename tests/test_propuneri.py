"""„Ce poți influența acum”: termenul din anunțuri, ce ajunge pe site și ce spune pagina. Formele de text vin din anunțuri reale (30.12.2026)."""
import json
import os
import shutil
import subprocess

import pytest

from monitor_colector import propuneri as P

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AZI = "2026-12-30"


def t(text, postat=None):
    return P.termen(text, postat, AZI)[0]


def test_termenul_scris_in_anunt():
    F = "Propuneri, sugestii, opinii cu valoare de recomandare privind proiectul de act normativ supus procedurii de transparență decizională se pot depune "
    assert t(F + "până la data de 08.01.2027, folosind formularul") == "2027-01-08"
    assert t(F + "în termen de 15 zile calendaristice, respectiv până la data de 11.01.2027, astfel:") == "2027-01-11"
    assert t(F + "până la data de 11 decembrie 2026, online") == "2026-12-11"
    assert t("Termenul limită pentru depunerea de propuneri, sugestii sau opinii cu valoare de recomandare: 02.12.2026.") == "2026-12-02"
    assert t("Termenul-limită, locul şi modalităţile prin care se pot transmite în scris propuneri, sugestii: 21.12.2026", "2026-12-11") == "2026-12-21"
    assert t("Persoanele interesate pot transmite în scris propuneri, în perioada 02.11.2026 - 01.12.2026, inclusiv", "2026-11-20") == "2026-12-01"
    assert t("Ca perioadă de transmitere a propunerilor, sugestiilor și opiniilor cu privire la proiect este 21.12.2026 - 28.12.2026, inclusiv") == "2026-12-28"
    assert t("începând cu data afișării - 14.12.2026 și până la data de 23.12.2026 se pot transmite în scris propuneri") == "2026-12-23"
    assert t("până pe data de 28.12.2026, propuneri; " + F + "până la data de 05.01.2027") == "2026-12-28"   # două termene: cel mai apropiat


def test_ce_nu_e_termen_de_propuneri():
    assert t("Potrivit OUG nr. 52/2026, hotărârea pentru anul 2027 trebuie adoptată până la 31 decembrie 2026 inclusiv. La propunerea primarului") is None
    assert t("Propuneri. Impozitul se plătește până la 31 martie 2027") is None and t("bonificație de 10% pentru plata până la 31.03.2027; propunerea compartimentului") is None
    assert t("Propunerile se discută în ședința publică ce va avea loc în data de 05.01.2027") is None
    assert t("Propunerile se depun până la data de 08.01.2026") is None   # dată trecută de mult: greșeală sau document vechi
    assert t("Propuneri în termen de 10 zile calendaristice de la publicarea anunțului") is None
    assert P.zile("Propuneri în termen de 10 zile calendaristice de la publicarea anunțului") == 10
    assert P.zile("anunțul se publică cu cel puțin 30 de zile lucrătoare înainte") is None


def test_adresa_si_obiectul():
    assert P.email("pe adresa de e-mail: primaria_x@yahoo.com") == "primaria_x@yahoo.com" and P.email("la contact@primaria-y.ro.") == "contact@primaria-y.ro"
    assert P.email("persoana de contact: ion.popescu@yahoo.com") is None and P.email("dpo@dataprotection.ro") is None
    assert P.obiect("ANUNȚ referitor la elaborarea unui proiect de hotărâre privind aprobarea Regulamentului piețelor din orașul Isaccea. În conformitate cu") == "privind aprobarea Regulamentului piețelor din orașul Isaccea"
    assert P.obiect("proiect de hotărâre privind acordarea unui ajutor de urgență domnului Popescu Ion din satul Vale.") is None
    assert P.titlu("Previzualizare", "privind aprobarea x") == "Proiect de hotărâre privind aprobarea x" and P.titlu("PHCL 128") == "Proiectul de hotărâre nr. 128" and P.titlu("Anunt elaborare proiect de hotarare") == ""
    assert P.titlu("24.11.2026 – Anunț rectificare buget") == "Anunț rectificare buget"
    assert P.titlu("Anunt PHCL taxa salubrizare 2027.pdf", "privind y") == "Anunt PHCL taxa salubrizare 2027"


def test_candidatii():
    r = {"proiecte": [["2026-12-20", "Anunț dezbatere publică taxe 2027", "https://x.ro/a.pdf"], ["2026-12-20", "Registru propuneri", "https://x.ro/r.pdf"], ["2026-06-01", "Anunț consultare", "https://x.ro/v.pdf"],
                      [None, "Proiect de hotărâre - regulament parcări", "https://x.ro/uploads/2026/12/p.pdf"], [None, "Proiect buget", "https://x.ro/uploads/2025/12/b.pdf"],
                      ["2026-12-21", "Anunț proiect privind acordarea unui ajutor d-lui Popescu Ion", "https://x.ro/n.pdf"], ["2026-12-22", "PHCL alegerea președintelui de ședință", "https://x.ro/s.pdf"]]}
    assert [x[2][-5:] for x in P.candidati(r, (), AZI)] == ["a.pdf", "p.pdf"]


def test_ce_ajunge_pe_site():
    F = {("alba", "sebes"): ("Sebeș", [["2026-12-20", "Anunț proiect taxe locale", "https://x/1", None], [None, "Proiect de hotărâre taxe locale", "https://x/2", None], ["2026-12-28", "Anunț PUZ strada Mare", "https://x/3", None],
                                       [None, "Anunț PUZ fără zi", "https://x/4", None], ["2026-12-01", "Anunț vechi regulament", "https://x/5", None]], [])}
    X = {"https://x/1": {"s": "termen", "t": "2027-01-04", "e": "a@primaria.ro"}, "https://x/2": {"s": "termen", "t": "2027-01-04"}, "https://x/3": {"s": "zile", "n": 10}, "https://x/4": {"s": "zile", "n": 10}, "https://x/5": {"s": "termen", "t": "2026-12-11"}}
    L = P.aranjeaza(F, X, AZI)
    assert [x[2][-1] for x in L["alba"]["sebes"]] == ["1", "3", "5"]   # același proiect o dată; „10 zile” doar când știm ziua publicării
    T = P.tara(L, {("alba", "sebes"): "Sebeș"}, AZI)
    assert [x[5][-1] for x in T["r"]] == ["1", "3"] and T["r"][0][:4] == ["2027-01-04", "alba", "sebes", "Sebeș"] and T["anunturi"] == 3
    assert [x[5][-1] for x in P.tara(L, {("alba", "sebes"): "Sebeș"}, "2027-01-05")["r"]] == ["3"]


def test_proiectul_deja_votat():
    # Sebeș, 30.12.2026: anunțul primea propuneri până pe 4 ianuarie, dar taxele erau votate pe 21 decembrie
    H = [[290, 2026, "2026-12-21", "privind stabilirea impozitelor și taxelor locale pentru anul 2027", "https://x/h"], [291, 2026, "2026-12-21", "privind aprobarea organigramei", "https://x/o"]]
    T_ = "Proiect de hotărâre privind nivelurile pentru valorile impozabile, impozitele și taxele locale aplicabile în anul fiscal 2027"
    assert P.votat(T_, "2026-12-01", H) == ["2026-12-21", "https://x/h"] and P.votat(T_, "2026-12-22", H) is None
    assert P.votat("Proiect de hotărâre privind aprobarea Strategiei Integrate de Dezvoltare Urbană", "2026-12-01", H) is None
    R_ = "Proiect de hotărâre privind aprobarea Regulamentului de Organizare și Funcționare a%s Municipiului Sebeș"
    C_ = [[343, 2026, "2026-12-21", "Hotărârea Nr.343/2026 a Consiliului Local al Municipiului Sebeș privind aprobarea Regulamentului de Organizare și Funcționare al serviciului social Centrul de Informare și Consiliere Socială", "https://x/c"]]
    assert P.votat(R_ % " Consiliului Local al", "2026-12-01", C_, "Sebeș") is None   # alt regulament, cu aceleași cuvinte obișnuite
    assert P.votat("Proiect de hotărâre privind aprobarea Regulamentului serviciului social Centru de Informare și Consiliere Socială Sebeș", "2026-12-01", C_, "Sebeș")
    F = {("alba", "sebes"): ("Sebeș", [[None, T_, "https://x/uploads/2026/12/1.pdf", None]], H)}
    L = P.aranjeaza(F, {"https://x/uploads/2026/12/1.pdf": {"s": "termen", "t": "2027-01-04"}}, AZI)
    assert L["alba"]["sebes"][0][6][0] == "2026-12-21" and P.tara(L, {("alba", "sebes"): "Sebeș"}, AZI)["r"] == []


@pytest.mark.skipif(not shutil.which("node"), reason="fără node")
def test_ce_spune_pagina():
    js = """global.window={};global.document={addEventListener(){},getElementById(){return null}};const A=%s;for(const f of ['titlu','civic','participa'])require(A+f+'.js');
    const W=window.Participa,x=(d,t,u,p,n)=>[d,t||'Proiect de hotărâre privind taxele',u||'https://x/1.pdf','a@primaria.ro',p||null,n||null],r=(V,z,w)=>W.raspuns('Bilca',V,z||'2026-12-30',w).replace(/<[^>]+>/g,' ').replace(/\\s+/g,' ');
    console.log(JSON.stringify([r([x('2027-01-11'),x('2026-12-20')]),r([x('2026-12-30')]),r([x('2026-12-20')]),r([],0,'https://bilca.ro'),r([x(null,'PUZ','https://x','2026-12-28',10)]),r([x(null,'PUZ','https://x','2026-12-10',10)]),r([x('2027-01-04').concat([['2026-12-21','https://x/h']])]),W.raspuns('<b>x',[x('2027-01-11','<img src=x>','javascript:alert(1)')],'2026-12-30'),W.model('Bilca',x('2027-01-11','PHCL 5 PRIVIND TAXELE LOCALE')),W.cerere('Bilca')]))""" % json.dumps(os.path.join(RAD, "site", "assets", ""))
    da, azi, trecut, gol, puz, puz_vechi, votat, xss, model, cerere = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert "Da, poți scrie la un proiect" in da and "mai sunt 12 zile" in da and "până pe 11 ianuarie 2027" in da and "Încheiate de curând" in da
    assert "azi, ultima zi" in azi and "Nu am găsit acum un anunț deschis" in trecut and "20 decembrie 2026" in trecut
    assert "nu înseamnă că primăria nu a publicat" in gol and "10 zile de la publicare" in puz and "mai sunt" not in puz and "Nu am găsit" in puz_vechi
    assert "Par deja votate" in votat and "din 21 decembrie 2026" in votat and "până pe 4 ianuarie 2027" in votat and "Da, poți scrie" not in votat
    assert "<img" not in xss and "javascript:" not in xss and "<b>x" not in xss
    assert "Proiect de hotărâre 5 privind taxele locale" in model and "art. 12 alin. (3)" in model and "art. 7 alin. (1)" in cerere
    for y in (da, azi, trecut, gol, puz, votat, model, cerere):
        assert "—" not in y and "vina" not in y


def test_pagina_ramane_ascunsa():
    with open(os.path.join(RAD, "site_accessinfo", "participa", "index.html"), encoding="utf-8") as f:
        p = f.read()
    assert '<meta name="robots" content="noindex">' in p and "—" not in p


def test_drumul_intreg_fara_retea(monkeypatch, capsys):
    from monitor_colector import intern_ftp, subiecte
    b = "accessinfo/judete/"
    D = {b + "date/alba/judet.json": {"slug": "alba", "uat": [{"slug": "sebes", "nume": "Sebeș", "proiecte": 2, "hcl": 1}, {"slug": "refuz", "nume": "Refuz", "proiecte": 1}]},
         b + "date/alba/loc/sebes.json": {"proiecte": [[P.AZI, "Anunț regulament parcări", "https://x.ro/1.pdf"], [P.AZI, "Anunț taxe și impozite locale 2027", "https://x.ro/2.pdf"]], "hcl": [[9, 2026, P.AZI, "privind impozitele și taxele locale", "https://x.ro/h.pdf"]]},
         b + "date/alba/loc/refuz.json": {"proiecte": [[P.AZI, "Anunț regulament", "https://refuz.ro/1.pdf"]]}}
    peste = (P.date.fromisoformat(P.AZI) + P.timedelta(days=9)).strftime("%d.%m.%Y")

    class Fals:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def json(self, p, implicit=None):
            return D.get(p, implicit)

        def scrie(self, p, x):
            D[p] = json.loads(json.dumps(x))

    def texte(self, u, adanc=True):
        if "refuz" in u:
            raise subiecte.Refuz("stare 403")
        yield "Propuneri, sugestii și opinii cu valoare de recomandare privind proiectul de act normativ se pot depune până la data de " + peste
    monkeypatch.setattr(intern_ftp, "Intern", Fals)
    monkeypatch.setattr(subiecte.Cititor, "texte", texte)
    monkeypatch.setattr(subiecte, "_cuvinte", lambda I: None)
    monkeypatch.setattr(P, "_judetele", lambda cerute=(): ["alba"])
    P.aduna()
    T = D[b + "propuneri.json"]
    assert [x[4] for x in T["r"]] == ["Anunț regulament parcări"] and T["anunturi"] == 2
    assert [bool(x[6]) for x in D[b + "date/alba/propuneri.json"]["loc"]["sebes"]].count(True) == 1
    citite = D[b + "propuneri-citite.json"]
    assert citite["_refuz"] == {} and citite["https://x.ro/1.pdf"]["s"] == "termen"   # jumătate au refuzat: ziua mașinii, nu a site-ului
    P.aduna(minute=0)   # „aseaza”: din ce s-a citit
    assert D[b + "propuneri.json"]["r"] == T["r"]
