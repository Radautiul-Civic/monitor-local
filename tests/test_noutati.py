from datetime import date, timedelta

from monitor_colector import national as N


def test_convocare():
    viitor = (date.today() + timedelta(days=5)).strftime("%d.%m.%Y")
    z = N.convocare(f"Convocarea ședinței ordinare a consiliului local din {viitor}, ora 16:00")
    assert z == ((date.today() + timedelta(days=5)).isoformat(), "16:00")
    assert N.convocare(f"Procesul-verbal al ședinței ordinare din {viitor}") is None
    assert N.convocare(f"Hotărârea nr. 12 din {viitor} privind convocarea") is None
    assert N.convocare("Convocare ședință") is None   # fără dată nu se pune în calendar


def test_noutati():
    azi = "2026-12-20"
    J = {"uat": [{"slug": "a", "nume": "Alfa"}, {"slug": "b", "nume": "Beta"}]}
    fise = {"a": {"hcl": [[3, 2026, "2026-12-10", "HCL 3", "u3"], [2, 2026, "2026-12-10", "HCL 2", "u2"], [1, 2024, "2024-01-10", "HCL 1", "u1"], [9, 2027, "2027-01-10", "greșit", "u9"]],
                  "pv": [["2026-12-10", "PV", "pv1"]], "proiecte": [["2026-12-18", "Proiect", "p1"], ["2025-01-01", "vechi", "p0"]], "sedinte": [["2026-12-29", "14:00", "Convocare", "c1"]]},
            "b": None}
    n = N.noutati(J, fise, {"b": [{"data": "2026-12-22", "ora": "10:00", "pagina": "javascript:x"}]}, azi)
    assert [x[2] for x in n["decizii"]] == [3, 2]   # nici cele vechi, nici cele cu data din viitor
    assert [x[3] for x in n["proiecte"]] == ["p1"]
    assert n["sedinte"] == [{"d": "2026-12-10", "s": "a", "n": 2, "pv": "pv1"}, {"d": "2026-12-22", "s": "b", "n": 0, "ora": "10:00"},
                            {"d": "2026-12-29", "s": "a", "n": 0, "ora": "14:00", "u": "c1"}]


def test_vreme():
    from datetime import date as D
    from monitor_colector import vreme as V

    def ora(t, grade, simbol=None, mm=0, o=1):
        d = {"instant": {"details": {"air_temperature": grade}}}
        if simbol:
            d[f"next_{o}_hours"] = {"summary": {"symbol_code": simbol}, "details": {"precipitation_amount": mm}}
        return {"time": t, "data": d}
    J = {"properties": {"timeseries": [ora("2026-12-23T08:00:00Z", -4.4, "lightsnow", .5), ora("2026-12-23T09:00:00Z", 1.6, "snow", .9), ora("2026-12-23T10:00:00Z", 1, "cloudy"),
                                       ora("2026-12-24T06:00:00Z", -6, "clearsky_day", 0, 6), ora("2026-12-24T12:00:00Z", 3, "fair_day", 0, 6)]}}
    L = V.zile(J, D(2026, 12, 23))
    assert L[0] == [73, 2, -4, 1.4, None] and L[1][0] in (0, 1) and L[1][1:3] == [3, -6] and L[2][0] is None
    n = V.cu_dimineata({"a": [[3, 1, 0, 0, None]]}, {"zile": ["2026-12-23"], "loc": {"a": [[73, 2, -9, 0, None]]}}, "2026-12-23")
    assert n["a"][0][:3] == [3, 2, -9]


def test_azi_in_tara():
    azi = "2026-12-20"
    x = lambda d, s, nr, t: [d, s, nr, 2026, t, f"u{nr}"]
    t = "Hotărârea nr. 1 privind aprobarea rectificării bugetului local al comunei pe anul 2026"
    N_ = {"alba": {"nume": {"a": "Alfa", "b": "Beta"}, "decizii": [x("2026-12-19", "a", 1, t), x("2026-12-19", "a", 2, t), x("2026-12-18", "b", 3, "HCL 3"), x("2026-12-10", "b", 4, t)],
                   "sedinte": [{"d": "2026-12-19", "s": "a", "n": 2}, {"d": "2026-12-22", "s": "b", "n": 0, "ora": "10:00"}]}, "cluj": None}
    T = N.azi_in_tara(N_, {"alba": {"stiri": [{"d": "2026-12-19", "t": "Titlu", "s": "P", "u": "https://p", "l": ["a"]}, {"d": "2026-10-01", "t": "vechi", "s": "P", "u": "x", "l": ["a"]}]}}, azi)
    assert [d[4] for d in T["decizii"]] == [1, 4] and T["total"] == {"hotarari7": 2, "sedinte": 1, "stiri": 1} and T["judete"] == {"alba": 2}
    assert T["sedinte"] == [["2026-12-22", "10:00", "alba", "b", "Beta"]] and T["stiri"][0][3] == "Alfa"


def test_materialele_de_sedinta_nu_sunt_consultare(monkeypatch):
    from monitor_colector import cetateni, config
    monkeypatch.setattr(config, "ALT_UAT", True)
    assert cetateni.de_pe_ordinea_de_zi("Proiect de hotărâre privind X - ședința din 22.12.2026", "https://x.ro/a")
    assert cetateni.de_pe_ordinea_de_zi("Punctul 14 din 16.12.2026", "")
    assert not cetateni.de_pe_ordinea_de_zi("Anunț: proiect de hotărâre privind taxele locale pe 2027", "https://x.ro/dezbateri-publice/")
    monkeypatch.setattr(config, "ALT_UAT", False)
    assert not cetateni.de_pe_ordinea_de_zi("Punctul 14 din 16.12.2026", "")
