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
