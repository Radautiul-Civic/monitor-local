"""Capturi ale paginilor noastre publice (calculator și telefon), pentru verificare: python tools/capturi.py URL..."""
import sys

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    for i, u in enumerate(sys.argv[1:]):
        for nume, w in (("mare", 1280), ("tel", 390)):
            pg = b.new_page(viewport={"width": w, "height": 1500 if w > 500 else 1300})
            er = []
            pg.on("pageerror", lambda e: er.append(str(e)[:200]))
            pg.goto(u, wait_until="load", timeout=90000)
            pg.wait_for_timeout(9000)
            rupte = pg.evaluate("[...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.src).slice(0, 5)")
            print(u, nume, "|", pg.title(), "| imagini:", pg.evaluate("document.images.length"), "rupte:", rupte, "| depășire:", pg.evaluate("document.documentElement.scrollWidth - innerWidth"), "| erori:", er)
            if w > 500 and "/invata/" in u:   # exemplele locale din „Învață pe viu”, pentru verificarea lor săptămânală
                for t in pg.evaluate("[...document.querySelectorAll('.cv')].map(c => c.id + ' | ' + ((c.querySelector('.cv-l') || {}).textContent || '-'))"):
                    print("   ", t)
            if "#" in u:   # pagina se umple după încărcare: mergem din nou la locul cerut
                pg.evaluate("id => { const e = document.getElementById(id); if (e) e.scrollIntoView(); }", u.split("#", 1)[1])
                pg.wait_for_timeout(700)
                print("   notă:", pg.evaluate("((document.querySelector('#lista > .note, #corp > .gol2') || {}).textContent || '-')"))
            pg.screenshot(path=f"captura{i}-{nume}.jpg", type="jpeg", quality=70)
            pg.close()
