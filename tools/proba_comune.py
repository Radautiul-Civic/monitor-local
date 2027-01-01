"""Monitoarele publice, deschise ca un om, secțiune cu secțiune, cu aplicația din depozit și datele publicate: erori, texte stricate, iar la comune, cuvintele scrise pentru oraș.
   python tools/proba_comune.py                 comunele cu monitor public, plus Rădăuțiul și un oraș, ca martori
   python tools/proba_comune.py bilca radauti   --dosar D: datele dintr-un dosar local; --poze N: capturi ale primei pagini la primele N
Scrie fiecare text schimbat la comune („orașul tău” → „comuna ta”), ca să fie citit cu ochiul. Jurnalul e public: textele care numesc o persoană nu se scriu."""
import argparse
import os
import re
import sys
from urllib.parse import parse_qs, urlparse

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAD, os.path.join(RAD, "tools")]
from monitor_colector import uat_intern as U  # noqa: E402
from monitor_colector.national import numeste_persoana  # noqa: E402
from proba_localitate import BAZA, STRICAT, Dosar, ruta  # noqa: E402

ASCULTA = """(()=>{window.SCHIMBATE=[];const d=Object.getOwnPropertyDescriptor(Node.prototype,'nodeValue');
Object.defineProperty(Node.prototype,'nodeValue',{get:d.get,set(v){const o=d.get.call(this);if(/ora[sș]|municipi/i.test(o)&&/comun/i.test(v))window.SCHIMBATE.push([o,v,(this.parentNode.className||this.parentNode.tagName)+'']);d.set.call(this,v)}})})()"""

FARA_TITLURI = """(()=>{const w=document.createTreeWalker(document.body,4),L=[];let n;while(n=w.nextNode())if(!n.parentNode.closest('script,style,textarea,.doc .t,a[href^="http"]:not([href*="accessinfo.ro"])'))L.push(n.nodeValue);return L.join('\\n')})()"""   # titlurile documentelor rămân cum sunt


def main():
    a = argparse.ArgumentParser()
    a.add_argument("orase", nargs="*")
    a.add_argument("--dosar")
    a.add_argument("--poze", type=int, default=0)
    a = a.parse_args()
    from playwright.sync_api import sync_playwright
    from monitor_colector.intern_ftp import Intern
    T = U.inrolate(True)
    com = [u["slug"] for u in T if u.get("tip") == "comună"]
    cer, pe, tot, rele, vazute = a.orase or com + ["radauti", "deva"], {u["slug"]: u for u in T}, 0, 0, set()
    with (Dosar(a.dosar) if a.dosar else Intern()) as D, sync_playwright() as p:
        b, S = p.chromium.launch(), {"contor": 0, "cache": {}}
        alta = ruta(D, S)

        def f(r):
            c = urlparse(r.request.url)
            m = re.fullmatch(r"/([a-z0-9-]+)/", c.path)
            if r.request.url.startswith(BAZA) and m and m[1] in pe:
                return r.fulfill(status=200, content_type="text/html; charset=utf-8", body=U.pagina_uat(pe[m[1]], T, "1"))
            if c.path == "/date.php" and not parse_qs(c.query).get("f"):
                return r.fulfill(status=404, body="")
            return alta(r)
        for i, s in enumerate(cer):
            e_comuna = pe[s].get("tip") == "comună"
            pg, er = b.new_page(viewport={"width": 390, "height": 900}), []
            pg.add_init_script(ASCULTA)
            pg.on("pageerror", lambda e: er.append(str(e)[:200]))
            pg.route("**/*", f)
            pg.goto(f"{BAZA}{s}/", wait_until="load", timeout=90000)
            pg.wait_for_function("!/^-?$/.test((document.getElementById('actualizat')||{}).textContent||'')", timeout=60000)
            R = pg.evaluate("[...new Set([...document.querySelectorAll('a[href^=\"#\"]')].map(a=>a.getAttribute('href').split('?')[0]))].filter(h=>/^#[a-z-]+(\\/[a-z-]+)?$/.test(h))")
            for k in ["#acasa"] + [x for x in R if x != "#acasa"][:45]:
                n = len(er)
                pg.evaluate("h=>{location.hash=h}", k)
                pg.wait_for_timeout(700)
                t, rau = pg.inner_text("body"), []
                ramase = {m[0] for m in re.finditer(r"[^\n]{0,50}\b[Oo]raș(?:ul|ului)?\b(?!\s+[A-ZĂÂÎȘȚ„])[^\n]{0,40}", pg.evaluate(FARA_TITLURI))} if e_comuna else set()
                rau += ["rămas: " + x for x in ramase if not numeste_persoana(x)][:6]
                rau += ["text stricat: " + t[max(0, m.start() - 40):m.end() + 40].replace("\n", " ") for m in STRICAT.finditer(t) if m[0].lower() != "null" and "omis" not in m[0] and not re.match(r"<\d", m[0])][:3]
                if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                    rau.append("mai lată decât ecranul: " + pg.evaluate("[...document.querySelectorAll('main *, #app *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+1&&!e.closest('.tw,table,nav')}).slice(0,6).map(e=>e.tagName+'.'+e.className+(e.parentNode.className?'<'+e.parentNode.className:'')+' „'+e.textContent.slice(0,30)+'” '+Math.round(e.getBoundingClientRect().right)).join(', ')"))
                rau += er[n:]
                tot, rele = tot + 1, rele + bool(rau)
                print("RĂU" if rau else "bine", s, k, "|", pg.title(), "|", "; ".join(rau)[:900], flush=True)
                for o, v, c in pg.evaluate("window.SCHIMBATE.splice(0)"):
                    o, v = " ".join(o.split()), " ".join(v.split())
                    if not e_comuna:
                        print("   !! schimbat la un oraș:", o[:150])
                        rele += 1
                    elif v not in vazute:
                        vazute.add(v)
                        print(f"   [{c}]", "(numește o persoană)" if numeste_persoana(v) else v[:330])
                if a.poze > i and k == "#acasa":
                    for w in (390, 1280):
                        pg.set_viewport_size({"width": w, "height": 900})
                        pg.wait_for_timeout(300)
                        pg.screenshot(path=os.path.join(RAD, f"captura-monitor-{s}-{w}.png"), clip={"x": 0, "y": 0, "width": w, "height": 1500}, full_page=True)
                    pg.set_viewport_size({"width": 390, "height": 900})
            pg.close()
        b.close()
    print(tot, "pagini,", rele, "cu probleme")
    return 1 if rele else 0


if __name__ == "__main__":
    sys.exit(main())
