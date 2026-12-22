from monitor_colector import transcriere_uat as t, uat_intern


def test_pasaje_si_pagina():
    segs = [[0, 5, "Bună ziua"], [5.5, 20, "<b>domnilor</b>"], [100, 110, "Votăm"]]
    p = t.pasaje(segs)
    assert len(p) == 2 and p[0][2] == "Bună ziua <b>domnilor</b>"
    h = t.pagina({"titlu": "Ședință", "url": "https://x.ro/"}, segs)
    assert "&lt;b&gt;" in h and "0:01:40" in h and "noindex" in h


def test_plan_si_legatura():
    class I:
        def lista(self, d): return []
    v = t.plan(I())
    assert v["uat"] == "suceava" and v["id"] == "2026-12-10-1163004556463085"
    toate = [{"slug": "suceava", "nume": "Suceava", "site": "https://x"}]
    assert "Transcrierile" in uat_intern.pagina_uat(toate[0], toate, "1", intern=True)
    assert "Transcrierile" not in uat_intern.pagina_uat(toate[0], toate, "1")
