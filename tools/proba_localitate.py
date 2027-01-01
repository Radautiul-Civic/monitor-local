"""„Localitatea mea”, probată ca un om pe localități reale: paginile din depozit și datele publicate, deschise în browser fără să treacă prin site.
   python tools/proba_localitate.py 10                 câte 10 localități din fiecare profil, la întâmplare
   python tools/proba_localitate.py cluj/turda ...     localitățile numite
   python tools/proba_localitate.py --dosar D ...      datele dintr-un dosar local (pentru teste), nu de pe hosting
Verifică singură cifrele (socotite încă o dată, din datele brute), cele cinci misiuni (le face pe toate), pașaportul, afișul pe o pagină A4 și lățimea pe telefon;
scrie exemplele, ca să fie citite cu ochiul. Contorul comun nu se atinge: cererile lui sunt oprite aici."""
import argparse
import collections
import json
import os
import random
import re
import sys
from datetime import date
from urllib.parse import parse_qs, urlparse

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAD, os.path.join(RAD, "tools")]
from monitor_colector.uat_intern import _slug as fara  # noqa: E402

BAZA = "https://proba.invalid/"
PROFIL = {"la-vedere": "vedere", "pe-jumatate": "jumatate", "doar-numere": "numere", "nevazuta": "nevazuta"}
TIP = {"html": "text/html", "js": "text/javascript", "css": "text/css", "json": "application/json", "png": "image/png", "jpg": "image/jpeg", "svg": "image/svg+xml", "woff": "font/woff", "woff2": "font/woff2"}
MISIUNI = {"vedere": {"cauta", "consiliu", "test", "pv", "document", "sedinta", "vecin"}, "numere": {"deschide", "site", "consiliu", "test", "sedinta", "document", "vecin"},
           "nevazuta": {"avizier", "site", "consiliu", "test", "document", "vecin"}}
MISIUNI["vedere"].add("site")
MISIUNI["jumatate"] = MISIUNI["vedere"]
STRICAT = re.compile(r"undefined|\bNaN\b|\bnull\b|\[object|Invalid Date|nume omis|<\w+|&\w+;|\ufffd|Ã|Äƒ|È™", re.I)


class Dosar:
    """Aceeași citire ca Intern, dintr-un dosar local."""
    def __init__(self, d):
        self.d = d

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def citeste(self, p):
        try:
            with open(os.path.join(self.d, p), "rb") as f:
                return f.read()
        except OSError:
            return None

    def json(self, p, implicit=None):
        b = self.citeste(p)
        return json.loads(b) if b else implicit


def alege(D, n):
    """Câte n localități din fiecare profil, din județe amestecate."""
    from profil_localitati import profil
    azi = date.today()
    de_la = azi.replace(year=azi.year - 1, day=min(azi.day, 28)).isoformat()
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        J = [j["slug"] for j in json.load(f)["judete"] if j["slug"] != "consilii-judetene"]
    G = collections.defaultdict(list)
    M = {(fara(u["judet"]), fara(u["nume"])) for u in (D.json("accessinfo/uat/index.json", None) or {}).get("uat") or []}
    for j in J:
        d, c = D.json(f"accessinfo/judete/date/{j}/judet.json", None), D.json(f"accessinfo/judete/date/{j}/cautare.json", None) or {"r": []}
        k = collections.Counter(x[1] for x in c["r"] if x[0] and x[0] >= de_la)
        for u in (d or {}).get("uat") or []:
            G["la-vedere" if u.get("inrolat") or (j, fara(u["nume"])) in M else profil(u, k[u["slug"]], azi.year)].append(j + "/" + u["slug"])
    return [x for p in PROFIL for x in random.sample(G[p], min(n, len(G[p])))]


def socoteste(R, liste):
    """Cifrele anului, socotite altfel decât în pagină: din datele brute."""
    azi = date.today()
    an = azi.year - 1 if azi.month < 3 else azi.year
    H = [(h["nr"], h["an"], h.get("data")) for h in (liste or {}).get("hcl") or []] or [(x[0], x[1], x[2]) for x in R.get("hcl") or []]
    N = {n for n, a, z in H if a == an and not (z and z > azi.isoformat())}
    return {"an": an, "n": len(N), "max": max(N or [0]), "cons": sum(int(p[1] or 0) for p in R.get("consiliu_2024") or [])}


def ruta(D, pagini):
    """Răspunde la cererile paginii: fișierele din depozit și datele publicate."""
    def f(r):
        u = urlparse(r.request.url)
        c = u.path.lstrip("/")
        if not r.request.url.startswith(BAZA):
            return r.abort()
        if "misiuni." in c:
            pagini["contor"] += r.request.method == "POST"
            return r.fulfill(status=200, content_type="application/json", body='{"pornit":false}')
        if c.startswith("assets/"):
            p = os.path.join(RAD, "site", c)
        elif c.split("/")[0] in ("localitatea-mea", "participa", "taxe", "bani") and not c.endswith(".json"):
            p = os.path.join(RAD, "site_accessinfo", c.split("/")[0], "index.html")
        else:
            c = "date/" + (parse_qs(u.query).get("f") or [""])[0].split("?")[0] if c == "date.php" else "accessinfo/" + re.sub(r"^judete/([a-z-]+)/date/", r"judete/date/\1/", c)   # date.php: datele Rădăuțiului; index.php duce județul la date/<județ>/
            if c not in pagini["cache"]:
                pagini["cache"][c] = D.citeste(c)
            b = pagini["cache"][c]
            return r.fulfill(status=200, content_type="application/json", body=b) if b else r.fulfill(status=404, body="")
        if not os.path.isfile(p):
            return r.fulfill(status=404, body="")
        with open(p, "rb") as g:
            return r.fulfill(status=200, content_type=TIP.get(p.rsplit(".", 1)[-1], "application/octet-stream"), body=g.read())
    return f


def fa_misiunile(pg):
    """Face misiunile ca un om, pe rând; întoarce ce n-a mers."""
    rau = []
    for k in pg.evaluate("[...document.querySelectorAll('.ms')].map(x=>x.dataset.k)"):
        m = pg.locator("#m-" + k)
        if not m.locator("details").evaluate("d=>d.open"):
            m.locator("summary").click()
        if k == "cauta":
            nr = pg.evaluate("Localitate.stare().tinta.nr")
            m.locator("[data-nr]").fill(str(nr + 1))
            m.locator("[data-ver]").click()
            if "da" in (m.get_attribute("class") or "").split():
                rau.append("„cauta” primește și un număr greșit")
            m.locator("[data-nr]").fill(str(nr))
            m.locator("[data-ver]").click()
        elif k == "consiliu":
            V = m.locator("[data-v]")
            v = [int(x) for x in V.evaluate_all("L=>L.map(b=>b.dataset.v)")]
            if len(set(v)) != 3 or min(v) < 5:
                rau.append(f"variantele la „câți consilieri”: {v}")
            V.nth(0).click()
            m.locator("[data-gata]").click()
        elif k == "deschide":
            m.locator("[data-tema]").first.click()
        elif k == "sedinta" and m.locator("[data-zi]").count():
            m.locator("[data-ics]").click()
        elif k == "sedinta":
            m.locator("[data-ics]").click()
            if "Alege întâi ziua" not in m.locator(".ras").inner_text():
                rau.append("„sedinta” nu cere ziua")
            m.locator("[data-z]").fill(m.locator("[data-z]").get_attribute("min"))
            m.locator("[data-ics]").click()
        elif k == "vecin":
            m.locator("[data-trimite]").click()
            pg.wait_for_timeout(150)
        else:
            m.locator("[data-gata]").click()
        if "da" not in (m.get_attribute("class") or "").split():
            rau.append(f"misiunea „{k}” nu se bifează")
    if pg.locator("#dip").count() != 1 or "Implicat" not in pg.locator("#pas .tr").inner_text():
        rau.append("după cinci misiuni nu apare diploma")
    return rau


def proba(b, D, loc, S, poze):
    j, l = loc.split("/")
    er, rau, P = [], [], {"contor": 0, "cache": S["cache"]}
    cx = b.new_context(viewport={"width": 390, "height": 900}, accept_downloads=True, locale="ro-RO")
    cx.grant_permissions(["clipboard-read", "clipboard-write"], origin=BAZA)
    cx.route("**/*", ruta(D, P))
    pg = cx.new_page()
    pg.on("pageerror", lambda e: er.append(str(e)[:200]))
    pg.on("dialog", lambda d: d.dismiss())
    try:
        pg.goto(f"{BAZA}localitatea-mea/?judet={j}&loc={l}", wait_until="load", timeout=60000)
        pg.wait_for_function("document.querySelectorAll('.ms').length || /Nu am găsit/.test(document.getElementById('st').textContent)", timeout=30000)
        if not pg.locator(".ms").count():
            return print("##", loc, "| FĂRĂ DATE") or ["fără date"]
        pg.wait_for_timeout(300)
        X = pg.evaluate("(()=>{const x=Localitate.stare(),Z=x.Z,D=Z.D,s=Localitate.surpriza(Z);return {nume:D.nume,profil:Z.profil,an:Z.an,n:Z.n,max:Z.max,putine:Z.putine,tot:Z.tot,cuD:Z.cuD,luni:Z.luni,teme:Z.teme,cons:D.cons,bune:D.H.length,A:x.A,V:x.V,"
                        "tinta:x.tinta&&[x.tinta.nr,x.tinta.d,x.tinta.t],deschis:x.deschis&&[x.deschis[0],x.deschis[1],x.deschis[4]],s:s&&s[1]+': '+s[0].t,viit:D.viit||null,pv:D.pv||null,inrolat:x.R.inrolat||''}})()")
        R = json.loads(P["cache"][f"accessinfo/judete/date/{j}/loc/{l}.json"])
        s = X["inrolat"]
        L = json.loads(P["cache"].get("date/liste.json" if s == "radauti" else f"accessinfo/uat/{s}/date/liste.json") or b"{}") if s else None
        c = socoteste(R, L)
        for k in ("an", "n", "max"):
            if c[k] != X[k]:
                rau.append(f"{k}: pagina {X[k]}, datele {c[k]}")
        if X["cons"] not in (0, c["cons"]) or X["cons"] and not 9 <= X["cons"] <= 55:
            rau.append(f"consilieri: pagina {X['cons']}, datele {c['cons']}")
        if len(set(X["A"])) != 5 or not set(X["A"]) <= MISIUNI[X["profil"]]:
            rau.append(f"misiuni: {X['A']}")
        t = pg.evaluate("document.getElementById('dupa').innerText + ' ' + document.title + ' ' + [...document.querySelectorAll('.ms .cv-c')].map(x=>x.textContent).join(' ')")
        for m in STRICAT.finditer(t):
            rau.append("text stricat: …" + " ".join(t[max(0, m.start() - 40):m.end() + 40].split()) + "…")
        cart = [" ".join(x.split()) for x in pg.locator("#cart > li").all_inner_texts()]
        for w in (390, 1280):
            pg.set_viewport_size({"width": w, "height": 900})
            d = pg.evaluate("[document.documentElement.scrollWidth-innerWidth,[...document.querySelectorAll('#cart > li')].filter(c=>c.scrollHeight>c.clientHeight+2||c.scrollWidth>c.clientWidth+2).map(c=>c.innerText.slice(0,40))]")
            if d[0] > 0 or d[1]:
                rau.append(f"la {w} px iese din pagină: {d}")
            if poze:
                pg.screenshot(path=f"captura-{l}-{w}.jpg", type="jpeg", quality=70, full_page=True)
        A = [" ".join(x.split()) for x in pg.locator(".af li").all_inner_texts()]
        pdf = pg.pdf(prefer_css_page_size=True, print_background=True)
        k = len(re.findall(rb"/Type\s*/Page\b", pdf))
        if k != 1:
            rau.append(f"afișul tipărit are {k} pagini")
        pg.set_viewport_size({"width": 390, "height": 900})
        rau += fa_misiunile(pg)
        with pg.expect_download(timeout=20000) as dl:
            pg.locator("#desc").click()
        if poze:
            dl.value.save_as(f"captura-{l}-imagine.png")
            with open(f"captura-{l}-afis.pdf", "wb") as f:
                f.write(pdf)
        rau += ["eroare: " + e for e in er] + (["a atins contorul comun"] if P["contor"] else [])
        print(f"## {loc} | {X['nume']} | {X['profil']}{' (monitor complet)' if s else ''} | {X['an']}: {X['n']} hotărâri, ultima nr. {X['max']}, cu dată {X['cuD']}, bune de exemplu {X['bune']} | consilieri {X['cons']} | {' '.join(X['A'])}")
        for x in cart[1:-1]:
            print("   cartonaș |", x[:330])
        print("   de găsit |", X["tinta"], "| de deschis |", X["deschis"], "| ședința |", X["viit"], "| pv |", X["pv"] and X["pv"][0])
        for x in A:
            print("   afiș |", x[:230])
        for x in rau:
            print("   !!", x)
        return rau
    except Exception as e:   # o localitate care nu merge nu le oprește pe celelalte
        print("##", loc, "\n   !! nu s-a putut proba:", str(e)[:400])
        return ["neprobată"]
    finally:
        cx.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ce", nargs="*", default=["10"])
    p.add_argument("--dosar")
    p.add_argument("--poze", type=int, default=0, help="capturi pentru primele atâtea localități din fiecare profil")
    a = p.parse_args()
    from playwright.sync_api import sync_playwright
    if a.dosar:
        D = Dosar(a.dosar)
    else:
        from monitor_colector.intern_ftp import Intern
        D = Intern()
    with D, sync_playwright() as w:
        n = int(a.ce[0]) if len(a.ce) == 1 and a.ce[0].isdigit() else 0
        L, S = alege(D, n) if n else a.ce, {"cache": {}}
        b, rele, tot = w.chromium.launch(), [], 0
        for i, x in enumerate(L):
            r = proba(b, D, x, S, (i % n if n else i) < a.poze)
            tot += 1
            if r:
                rele.append((x, r))
            sys.stdout.flush()
        b.close()
    print(f"\n=== {tot} localități probate, {len(rele)} cu probleme")
    for x, r in rele:
        print("  ", x, "|", "; ".join(r)[:500])
    return 1 if rele else 0


if __name__ == "__main__":
    sys.exit(main())
