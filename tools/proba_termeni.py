"""„Ce înseamnă”: cuvintele grele din titlurile hotărârilor (site/assets/termeni.js), probate pe date publicate, fără să treacă prin site.
   python tools/proba_termeni.py 4                          titluri reale din căutarea națională (cel mult 4 de localitate) și cele mai dese expresii, pentru reguli
   python tools/proba_termeni.py pagini 12                  paginile a 12 localități din județe diferite, în browser: apasă pe fiecare cuvânt și scrie titlul lângă explicație
   python tools/proba_termeni.py pagini cluj/turda ...      localitățile numite; --dosar D: datele dintr-un dosar local; --poze N: capturi pentru primele N
Perechile titlu - explicație se citesc cu ochiul: sub 9 bune din 10, regula se strânge sau cuvântul se scoate. Doar date publice; nu deschide niciun site.
Jurnalul e public: titlurile care numesc o persoană nu se scriu. La „pagini” se compară întâi fișierele de pe hosting cu cele din depozit."""
import argparse
import collections
import json
import os
import random
import re
import sys
from urllib.parse import parse_qs, urlparse

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAD, os.path.join(RAD, "tools")]
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.national import numeste_persoana  # noqa: E402
from monitor_colector.parse import norm  # noqa: E402
from proba_localitate import BAZA, STRICAT, Dosar, ruta  # noqa: E402

DAT = "accessinfo/judete/hotarari.dat"
PUBLICATE = ["site/assets/" + x for x in ("termeni.js", "meniu.js", "judet.js", "ziar.js", "titlu.js", "hotarari.js", "invata.js", "civic.css", "stil.css", "stil-oras.css", "acasa.js", "taxe.js", "comparator.js")] + ["site_accessinfo/" + x for x in ("judete/judet.html", "judete/index.php", "hotarari/index.html", "invata/index.html", "taxe/index.html")]


def randuri(D):
    return [x for x in (r.split("\t") for r in (D.citeste(DAT) or b"").decode("utf-8", "replace").split("\n")) if len(x) >= 8]


def titluri(cate):
    with Intern() as I:
        L = randuri(I)
    print("rânduri", len(L), flush=True)
    G, N = collections.defaultdict(list), collections.Counter()
    for x in L:
        G[x[1], x[2]].append(x)
        c = re.findall(r"[a-z]+", norm(x[6]))
        N.update({" ".join(c[i:i + n]) for n in (1, 2, 3) for i in range(len(c) - n + 1)})
    print("##N" + json.dumps(N.most_common(9000), ensure_ascii=False, separators=(",", ":")))
    random.seed(31)
    for k in sorted(G):
        G[k] = [x for x in G[k] if not numeste_persoana(x[6])]
        for x in random.sample(G[k], min(cate, len(G[k]))):
            print("@@" + json.dumps([x[1], x[2], x[3], int(x[4] or 0), x[0], x[6]], ensure_ascii=False, separators=(",", ":")))


def pagina(judet, nume, loc):
    """judet.html, completată ca în judete/index.php."""
    with open(os.path.join(RAD, "site_accessinfo", "judete", "judet.html"), encoding="utf-8") as f:
        t = f.read()
    b = f"{BAZA}judete/{judet}/"
    for k, v in {"BAZA": b, "SUS": b, "JUDET": judet, "NUME": nume, "NUME_LUNG": "județul " + nume, "LOC": loc, "TITLU": loc or nume, "ADRESA": b, "MENIU": "Documente", "V": "1"}.items():
        t = t.replace("{{" + k + "}}", v)
    return re.sub(r"\{\{[A-Z_]+\}\}", "", t)


def ruta_paginii(D, S, J):
    alta = ruta(D, S)

    def f(r):
        u = urlparse(r.request.url)
        c = u.path.lstrip("/")
        m = re.fullmatch(r"judete/([a-z-]+)/([a-z0-9-]*)/?", c)
        if not r.request.url.startswith(BAZA):
            return r.abort()
        if m:
            return r.fulfill(status=200, content_type="text/html; charset=utf-8", body=pagina(m[1], J[m[1]], m[2]))
        if c in ("hotarari/", "invata/"):
            with open(os.path.join(RAD, "site_accessinfo", c, "index.html"), encoding="utf-8") as g:
                return r.fulfill(status=200, content_type="text/html; charset=utf-8", body=g.read())
        if c == "judete/cauta.json":   # ca judete/cauta.php, pe scurt: cuvântul căutat, în titlu
            q = norm((parse_qs(u.query).get("q") or [""])[0])
            S["r"] = S.get("r") or randuri(D)
            L = [[x[0], x[1], x[2], x[3], int(x[4] or 0), int(x[5] or 0), x[6], x[7]] for x in S["r"] if q in norm(x[6])]
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"total": len(L), "localitati": len({x[2] for x in L}), "sar": 0, "judete": {}, "r": L[:30]}))
        m = re.fullmatch(r"judete/[a-z-]+/(assets/.*)", c)
        p = os.path.join(RAD, "site", m[1]) if m else ""
        if m and os.path.isfile(p):
            return r.fulfill(status=200, path=p)
        return r.fulfill(status=404, body="") if m else alta(r)
    return f


def apasa(pg, cate):
    """Apasă pe primele „cate” cuvinte din pagină; întoarce [titlul, cuvântul, explicația] și ce nu merge."""
    V, rau, B = [], [], pg.locator(".tm-r button")
    for i in range(min(cate, B.count())):
        b = B.nth(i)
        if not b.is_visible():
            continue
        b.click()
        x = b.evaluate("b=>{const r=b.parentNode,u=r.nextElementSibling;return [r.parentNode.innerText.split('Ce înseamnă')[0].replace(/\\s+/g,' ').trim(),b.textContent,u&&u.className==='tm-x'?u.innerText.replace(/\\s+/g,' ').trim():'',b.offsetHeight,u?u.scrollWidth>u.clientWidth+1:false]}")
        if len(x[2]) < 40 or STRICAT.search(x[2]):
            rau.append(f"explicația lipsește sau e stricată: {x[1]}")
        if x[3] < 32 or x[4]:
            rau.append(f"„{x[1]}”: buton prea mic sau text ieșit din casetă")
        V.append(x[:3])
        if i % 2:
            b.click()
            if b.evaluate("b=>!!b.parentNode.parentNode.querySelector('.tm-x')"):
                rau.append("nu se închide: " + x[1])
    return V, rau


def publicate(D):
    """Fișierele de pe hosting sunt chiar cele din depozit?"""
    alt = 0
    for f in PUBLICATE:
        with open(os.path.join(RAD, f), "rb") as g:
            la_fel = g.read() == D.citeste("accessinfo/" + f.split("/", 1)[1])
        alt += not la_fel
        print("publicat la fel" if la_fel else "RĂU: altul pe hosting", f, flush=True)
    return alt


def pagini(D, cer, poze):
    from playwright.sync_api import sync_playwright
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        J = {j["slug"]: j.get("nume") or j["slug"] for j in json.load(f)["judete"]}
    if len(cer) == 1 and cer[0].isdigit():   # județe diferite; pe rând un municipiu, un oraș, două comune
        n, cer, T = int(cer[0]), [], ["municipiu", "oraș", "comună", "comună"]
        for i, j in enumerate(random.sample([k for k in J if k not in ("consilii-judetene", "bucuresti")], n)):
            U = [u for u in (D.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}).get("uat") or [] if (u.get("hcl") or 0) > 15 and not u.get("inrolat")]
            U = [u for u in U if u.get("tip") == T[i % 4]] or U
            if U:
                cer.append(j + "/" + random.choice(U)["slug"])
    S, tot, rele = {"cache": {}, "contor": 0}, 0, 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        ce = [(f"judete/{c}/", c) for c in cer] + [(f"judete/{cer[0].split('/')[0]}/", "județul " + cer[0].split("/")[0]), ("hotarari/?q=deviz", "căutarea"), ("invata/#cuvinte", "invata")]
        for i, (adr, nume) in enumerate(ce):
            for ec, w in (("tel", 390), ("mare", 1280)):
                pg, er = b.new_page(viewport={"width": w, "height": 1000}), []
                pg.on("pageerror", lambda e: er.append(str(e)[:200]))
                pg.on("console", lambda m: er.append(m.text[:200]) if m.type == "error" and "Failed to load resource" not in m.text else None)
                pg.route("**/*", ruta_paginii(D, S, J))
                pg.goto(BAZA + adr, wait_until="load", timeout=90000)
                gata = {"căutarea": "#rz .dz", "invata": ".cu-i"}.get(nume, "#app h1")   # prima citire a datelor durează
                try:
                    pg.wait_for_selector(gata, state="attached", timeout=60000)
                except Exception:   # se vede mai jos, la „bine” sau „RĂU”
                    er.append("pagina nu s-a umplut")
                pg.wait_for_timeout(800)
                if nume == "invata":
                    n = pg.locator(".cu-i").count()
                    pg.fill("#cu-q", "organigrama")
                    k = pg.locator(".cu-i:visible").count()
                    pg.fill("#cu-q", "")
                    V, rau = [], [] if n > 50 and 0 < k < 6 else [f"lista cuvintelor: {n}, la căutare {k}"]
                else:
                    V, rau = apasa(pg, 60 if w < 500 else 6)
                if pg.evaluate("document.documentElement.scrollWidth > innerWidth"):
                    rau.append("mai lată decât ecranul")
                if adr.startswith("judete/"):   # secțiunile din meniu și o hotărâre, cu întrebarea ei
                    for v in ("acasa", "hotarari", "bani", "consiliul", "localitati", "implica", "h/"):
                        if v != "h/" and not pg.locator(f'[data-v="{v}"]').count():
                            continue   # orașele cu monitor complet au primele trei secțiuni în el
                        h = v if v != "h/" else pg.evaluate("(document.querySelector('#app a[href^=\"#h/\"]')||{hash:''}).hash.slice(1)")
                        if not h:
                            continue
                        pg.evaluate("h=>{location.hash=h}", h)
                        pg.wait_for_timeout(250)
                        t = pg.inner_text("#app")
                        m = re.search(r".{0,40}(?:undefined|\bNaN\b|\[object|Invalid Date).{0,40}", t)
                        if m or len(t) < 200:
                            rau.append(f"vederea {v}: {m[0] if m else 'goală'}")
                        if v == "acasa":
                            f = pg.locator("#decizii h2").first
                            f = f.inner_text() if f.count() else ""
                            print("   titlul zilei |", "[titlu care numește o persoană]" if numeste_persoana(f) else f or "LIPSEȘTE")
                        if pg.evaluate("document.documentElement.scrollWidth > innerWidth"):
                            rau.append(f"vederea {v}: mai lată decât ecranul")
                tot, rele = tot + 1, rele + bool(rau or er)
                print("RĂU" if rau or er else "bine", nume, w, "|", len(V), "cuvinte |", "; ".join(rau + er), flush=True)
                for t, c, x in V if w < 500 else []:
                    print(f"   {c} | {'[titlu care numește o persoană]' if numeste_persoana(t) else t[:260]}")
                if poze > i or i >= len(cer) and poze:
                    for z in ("decizii", "corp", "sr", "cuvinte"):
                        L = pg.locator("#" + z)
                        if L.count():
                            k = L.bounding_box()
                            pg.screenshot(path=os.path.join(RAD, f"captura-termeni{i}-{z}-{ec}.png"), full_page=True, clip={**k, "y": k["y"] + pg.evaluate("scrollY"), "height": min(k["height"], 1700)})
                pg.close()
        b.close()
    print(tot, "pagini,", rele, "cu probleme")
    return 1 if rele else 0


def main():
    a = argparse.ArgumentParser()
    a.add_argument("ce", nargs="*", default=["4"])
    a.add_argument("--dosar")
    a.add_argument("--poze", type=int, default=0)
    a = a.parse_args()
    if a.ce[0] != "pagini":
        return titluri(int(a.ce[0]))
    with (Dosar(a.dosar) if a.dosar else Intern()) as D:
        alt = 0 if a.dosar else publicate(D)
        return pagini(D, a.ce[1:] or ["12"], a.poze) or int(alt > 0)


if __name__ == "__main__":
    sys.exit(main())
