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


def test_wordpress_gol_cu_numele_localitatii():
    u = {"nume": "Petrova", "site": "http://petrova.ro/"}
    assert v("http://petrova.ro/", "<title>Petrova Maramures - Just another WordPress site</title><p>Sample Page. Hello world!</p>", u) == "pagină de probă, goală"


def test_pierdut_la_colectare():
    from monitor_colector.domeniu import pierdut
    assert pierdut("<title>Cele mai bune cazinouri online, casino 2026</title>" + PRIMARIE)
    assert pierdut("<title>x.ro</title><p>Buy this domain</p>")
    assert pierdut("<title>x</title><script src='//www.nameshift.com/a.js'></script>")
    assert pierdut("<title>Petrova Maramureș - Just another WordPress site</title><p>Sample Page. Hello world!</p>")
    assert not pierdut(PRIMARIE)
    assert not pierdut("")
    # o primărie care scrie despre jocuri de noroc sau despre un domeniu
    assert not pierdut("<title>Primăria Slobozia</title><p>Hotărâri, declarații de avere, urbanism. Taxa pentru casino, slots, poker, betting, jackpot. Domain for sale</p>")


def test_colectorul_se_opreste_la_un_domeniu_pierdut():
    from monitor_colector import national

    class Ses:
        cerute = []

        class s:
            @staticmethod
            def get(*a, **k):
                return type("R", (), {"status_code": 404, "text": "", "json": lambda self: []})()

        def html(self, u):
            self.cerute.append(u)
            return "<title>Casino online</title><a href='/hotarari'>Hotărâri</a>"
    u = {"slug": "x", "nume": "X", "tip": "comună", "judet": "Iași", "site": "https://comunax.ro/", "siruta": "1"}
    r = national.Colectare(u, ses=Ses()).ruleaza()
    assert r["pierdut"] and r["stare"] == national.PIERDUT and len(Ses.cerute) == 1
    x = national.rand(u, r, None)
    assert x["pierdut"] and x["refuz"]
    # ce știam rămâne, iar când site-ul revine, semnul dispare
    vechi = dict(r, hcl=[[1, 2026, "2026-01-10", "HCL 1", "https://comunax.ro/1.pdf"]])
    assert national.imbina(vechi, r)["hcl"] and national.imbina(vechi, r)["pierdut"]
    bun = {k: v for k, v in r.items() if k != "pierdut"}
    assert "pierdut" not in national.imbina(vechi, dict(bun, stare="ok"))
