"""Știrile localităților: cui aparține un articol și ce nu se preia."""
from monitor_colector import presa as p


def test_localitatea_numita_limpede():
    J = p.Judet("suceava")
    assert J.localitati("Drum modernizat în comuna Marginea", "") == ["marginea"]
    assert J.localitati("Primăria Rădăuți scoate la licitație parcările", "") == ["radauti"]
    assert J.localitati("Proiect nou în județul Suceava", "") == []
    assert J.localitati("Primăria Suceava aprobă bugetul", "") == ["suceava"]
    assert J.localitati("Turist din Baia Mare, impresionat de Bucovina", "") == []
    assert J.localitati("La marginea pădurii", "") == []
    assert J.localitati("Festival la Slatina, județul Olt", "") == []


def test_faptele_diverse_nu_se_preiau():
    assert not p.potrivit("Accident grav la Vama: un mort", "")
    assert not p.potrivit("Bărbat reținut pentru furt la Siret", "")
    assert p.potrivit("Primarul din Siret anunță asfaltarea a trei străzi", "")


def test_flux_rss():
    x = b"""<?xml version="1.0"?><rss version="2.0"><channel><item><title>Titlu &amp;#8211; unu</title><link>https://x.ro/a</link>
    <pubDate>Wed, 23 Dec 2026 10:00:00 +0200</pubDate><description><![CDATA[<p>La Marginea</p>]]></description></item></channel></rss>"""
    a = p.flux(x)
    assert a[0][1] == "https://x.ro/a" and a[0][2].strftime("%H:%M") == "08:00" and a[0][3] == "La Marginea"


def test_imbinarea_fara_dubluri():
    n = {"t": "Știre", "u": "https://x.ro/1", "d": p.datetime.now().strftime("%Y-%m-%d"), "s": "X"}
    assert p.imbina([n], [dict(n), dict(n, u="https://x.ro/2")]) and len(p.imbina([n], [dict(n)])) == 1


def test_acelasi_subiect_la_doua_publicatii():
    z = p.datetime.now().strftime("%Y-%m-%d")
    a = {"t": "Copiii din Corocăieşti au colindat pentru şcoala din sat", "u": "https://x.ro/1", "d": z, "s": "X"}
    b = {"t": "Copiii din Corocăiești au colindat pentru școala lor din sat", "u": "https://y.ro/2", "d": z, "s": "Y"}
    assert len(p.imbina([a], [b])) == 1
    assert p.Judet("bucuresti").localitati("PMB aprobă bugetul", "") == ["bucuresti"]


def test_articolul_isi_gaseste_localitatea_si_fara_ea_in_titlu():
    T = p.Tara()
    titlu = "Un oraș cu 4.500 de oameni și-a pus luminițe de 18.000 € de la un consilier"
    text = "La primăria orașului Isaccea, din județul Tulcea, s-au cheltuit 18.000 de euro. La Isaccea trăiesc 4.500 de oameni."
    assert p.LOCAL.search(p.fara_diacritice(titlu).lower()) and p.potrivit(titlu, "")
    assert T.gaseste(titlu, text) == [("tulcea", "isaccea")] and p.importanta(titlu, text, True) >= 3
    assert T.gaseste("Primarul comunei Unirea a cerut bani", "") == []   # sunt mai multe comune Unirea
    assert T.gaseste("Primarul comunei Unirea a cerut bani", "Comuna Unirea, județul Călărași") == [("calarasi", "unirea")]
    assert T.gaseste("Ninge la Suceava", "în Suceava ninge") == []


def test_faptele_diverse_scapate():
    for t in ("Nepotul de 25 de ani și-a pălmuit bunica", "Ciocnire între două mașini la Milișăuți", "Doi conducători auto fără permis, la Todirești"):
        assert not p.potrivit(t, "")
    assert p.potrivit("Scandal la primăria Siret pe banii pentru asfalt", "")


def test_pagina_articolului():
    h = '<meta property="og:title" content="Luminițe la oraș | Observator"><script>{"datePublished":"2026-12-12T18:00:00"}</script><p>' + "La Isaccea s-au cheltuit 18.000 de euro pe luminițe. " * 2 + "</p>"
    t, d, x = p.textul(h)
    assert t == "Luminițe la oraș" and d == "2026-12-12" and "Isaccea" in x
