"""Domeniile primăriilor, expirate sau ocupate de altcineva (tools/domenii.py)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import domenii  # noqa: E402

U = {"nume": "Heleșteni", "judet": "Iași", "site": "https://www.comunahelesteni.ro/"}
PRIMARIE = "<title>Comuna Heleșteni</title><p>Primăria comunei Heleșteni, județul Iași. Hotărâri, declarații de avere, Legea 544, urbanism.</p>"


def v(f, t, u=U):
    return domenii.judeca(u, f, t)[0]


def test_primaria_ramane_buna():
    assert v("https://comunahelesteni.ro/", PRIMARIE) == "bun"
    # numele scris dezlipit sau despărțit: „Sânnicolau  Mare”
    assert v("https://x.ro/", "<p>Primăria orașului Sânnicolau Mare</p>", {"nume": "Sânnicolau Mare", "site": "http://x.ro"}) == "bun"


def test_domeniu_pierdut():
    assert v("https://comunahelesteni.ro/", "<title>Top Casino Online 2026</title><p>bonus</p>") == "de vânzare sau ocupat"
    assert v("https://www.nameshift.com/comunahelesteni.ro", "<title>comunahelesteni.ro</title><p>This domain is for sale</p>") == "de vânzare sau ocupat"
    assert v("https://altceva.ro/", "<p>Magazin de covoare</p>") == "trimite la alt domeniu"
    assert v("https://comunahelesteni.ro/", "<p>" + "Cele mai bune rețete de prăjituri pentru toată familia. " * 20 + "</p>") == "nu pare primărie"


def test_trimiterea_la_noul_site():
    assert v("https://primariahelesteni.ro/", PRIMARIE) == "trimite la alt domeniu, al primăriei"
    assert v("https://www.comunahelesteni.ro/ro/acasa", PRIMARIE) == "bun"


def test_ce_nu_e_domeniu_pierdut():
    assert v("https://comunahelesteni.ro/", "<title>One moment, please...</title>") == "anti-robot"
    assert v("https://comunahelesteni.ro/", "<div id=app></div>") == "puțin text"
