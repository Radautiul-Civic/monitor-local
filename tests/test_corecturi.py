import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "tools"))
import corecturi  # noqa: E402

SPEC = {"titlu": "T", "fisier": "F", "data": "2026-12-10", "cartoane": [{"titlu": "Unu", "blocuri": [{"tip": "text", "text": "a"}]}], "postari": {"facebook": "x"}}


def test_corectura_pastreaza_cheile_tehnice_si_scoate_linia_lunga():
    def apel(sistem, continut):
        assert "Cererea de corectură" in continut and "text" in sistem
        return {"descriere": {"titlu": "T2 — nou", "fisier": "ALTUL", "cartoane": [{"titlu": "Unu", "blocuri": [{"tip": "text", "text": "b"}]}]},
                "schimbari": "am schimbat textul", "schimbat": True}
    nou, s = corecturi.corecteaza(SPEC, "schimbă textul", apel)
    assert nou["fisier"] == "F" and nou["data"] == "2026-12-10" and "—" not in nou["titlu"] and s == "am schimbat textul"


def test_corectura_neschimbata_si_bloc_necunoscut():
    assert corecturi.corecteaza(SPEC, "x", lambda a, b: {"schimbat": False, "schimbari": "neclar"}) == (None, "neclar")
    with pytest.raises(ValueError):
        corecturi.corecteaza(SPEC, "x", lambda a, b: {"descriere": {"cartoane": [{"titlu": "A", "blocuri": [{"tip": "nuexista"}]}]}, "schimbat": True})


def test_de_aplicat():
    c = [{"id": "a", "stare": "in_asteptare"}, {"id": "b", "stare": "in_asteptare"}, {"id": "c", "stare": "anulat"}]
    assert [x["id"] for x in corecturi.de_aplicat(c, {"b": {"stare": "gata"}})] == ["a"]
