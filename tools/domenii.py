"""Site-urile din surse/judete/ mai sunt ale primăriilor? (docs/PLAN.md, „Domenii expirate”)

    python tools/domenii.py [parte/total]

Un domeniu neplătit ajunge la vânzare sau la altcineva (29-30.12.2026: Curtea de Argeș și Heleșteni duceau la cazinouri). Pentru fiecare
localitate se deschide doar prima pagină, o dată, după robots.txt. Nu schimbă nicio listă: fiecare adresă cu probleme e un rând „@@{...}” în jurnal,
de citit de om sau de runda de dimineață. Un site care refuză sau nu răspunde azi nu e un domeniu pierdut.
"""
import collections
import concurrent.futures as cf
import json
import os
import re
import socket
import sys
from urllib import robotparser
from urllib.parse import urlparse

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import judete_lista as jl  # noqa: E402
from monitor_colector import domeniu  # noqa: E402
from monitor_colector.alte_orase import randuri_robots  # noqa: E402

ANTIROBOT = re.compile(r"captcha|imunify|one moment|just a moment|cf-chl", re.I)
SUSPENDAT = re.compile(r"account (?:has been )?suspended|cont(?:ul)? (?:a fost )?suspendat|site(?:-ul)? (?:este )?suspendat|domeniu(?:l)? (?:a )?expirat|domain (?:has )?expired", re.I)
GOL = re.compile(r"hello world|mindblown a blog|just another wordpress site|portalul primariilor din romania")
IMPLICITA = re.compile(r"welcome to nginx|apache2? (?:ubuntu |debian )?default page|it works!|index of /|default web site page|plesk|site (?:is )?under construction|in constructie", re.I)


def radacina(h):
    """Domeniul înregistrat: „www.primaria-x.ro” și „primaria-x.ro” sunt același."""
    return ".".join(h.split(":")[0].lower().split(".")[-2:])


def are_dns(h):
    """True, False (domeniul nu mai are adresă) sau None (serverul de nume nu a răspuns acum)."""
    nesigur = False
    for x in dict.fromkeys((h, h[4:] if h.startswith("www.") else "www." + h)):
        for _ in range(2):
            try:
                socket.getaddrinfo(x, 443, type=socket.SOCK_STREAM)
                return True
            except socket.gaierror as e:
                nesigur = nesigur or e.errno == socket.EAI_AGAIN
                if e.errno != socket.EAI_AGAIN:
                    break
    return None if nesigur else False


def voie(baza, url):
    """Lasă robots.txt să deschidem pagina? Fără răspuns sau fără fișier: da."""
    try:
        r = requests.get(baza + "/robots.txt", headers={"User-Agent": jl.UA}, timeout=(8, 15))
    except requests.RequestException:
        return True
    R = robotparser.RobotFileParser()
    R.parse(randuri_robots(r.text) if r.status_code == 200 else [])
    return R.can_fetch(jl.UA, url)


def judeca(u, f, t):
    """(verdict, dovezi) pentru o primă pagină citită: f = adresa la care s-a ajuns, t = pagina."""
    c, vechi, nou = jl.text_simplu(t), radacina(jl.gazda(u["site"])), radacina(jl.gazda(f))
    titlu = jl.text_simplu((re.findall(r"<title[^>]*>(.*?)</title>", t, re.S | re.I) or [""])[0])[:90]
    semne = sum(1 for s in jl.SEMNE if s.search(c))
    nume = jl.curat(u["nume"]).split(" ")
    are_nume = all(x in c for x in nume) or "".join(nume) in c.replace(" ", "") or jl.curat(u["nume"].replace("â", "î").replace("Â", "Î")) in c
    d = {"la": f, "titlu": titlu, "semne": semne, "nume": are_nume, "car": len(c)}
    if ANTIROBOT.search(t[:20000]) and len(c) < 1500:
        return "anti-robot", d
    if domeniu.pierdut(t):
        return "de vânzare sau ocupat", d
    if nou != vechi:
        return ("trimite la alt domeniu, al primăriei" if are_nume and semne >= 3 else "trimite la alt domeniu"), dict(d, text=c[:160])
    if SUSPENDAT.search(t[:60000]) and semne < 3:
        return "suspendat", dict(d, text=c[:160])
    if len(c) < 1500 and IMPLICITA.search(c) and semne < 2:
        return "pagină goală de server", dict(d, text=c[:120])
    if GOL.search(c) and semne < 2:   # WordPress abia instalat, cu numele localității: nu e site-ul primăriei
        return "pagină de probă, goală", dict(d, text=c[:160])
    if semne >= 3 or are_nume and (semne or re.search(r"primari|comuna|consiliu|polgarmester|kozseg", c)):
        return "bun", d
    if len(c) < 600:
        return "puțin text", dict(d, text=c[:160])
    return "nu pare primărie", dict(d, text=c[:200])


def una(u):
    if jl.NU_SITE.search(u["site"]):
        return "catalog", {}
    p = urlparse(u["site"])
    dns = are_dns(p.hostname or "")
    if dns is not True:
        return ("fără adresă în DNS" if dns is False else "serverul de nume nu a răspuns"), {}
    ultim = None
    g = p.netloc
    for url in dict.fromkeys((u["site"], "https://" + g + (p.path or "/"), "http://" + g + (p.path or "/"))):
        q = urlparse(url)
        if not voie(f"{q.scheme}://{q.netloc}", url):
            return "robots.txt", {}
        f, t, st = jl.pagina(url)
        if f:
            return judeca(u, f, t) if t.strip() else ("pagină goală", {"la": f})
        ultim = st
        if st in (403, 429, 503):
            break
    return ("refuz %s" % ultim if isinstance(ultim, int) else "nu a răspuns: " + str(ultim)), {}


def main(parte="1/1"):
    a, b = map(int, parte.split("/"))
    with open(os.path.join(jl.DIR, "index.json"), encoding="utf-8") as f:
        J = [j["slug"] for j in json.load(f)["judete"]]
    L = []
    for j in J:
        with open(os.path.join(jl.DIR, j + ".json"), encoding="utf-8") as f:
            L += [dict(u, js=j) for u in json.load(f)["uat"] if u.get("site")]
    V, L = collections.Counter(), L[a - 1::b]

    def sigur(u):
        try:
            return u, una(u)
        except Exception as e:   # noqa: BLE001 - o pagină stricată nu le oprește pe celelalte
            return u, ("eroare " + type(e).__name__, {})
    with cf.ThreadPoolExecutor(20) as ex:
        for u, (v, d) in ex.map(sigur, L):
            V[v] += 1
            if v != "bun":
                print("@@" + json.dumps(dict(d, k=u["js"] + "/" + u["slug"], site=u["site"], v=v, sursa=u.get("sursa_site")), ensure_ascii=False, separators=(",", ":")), flush=True)
    print("total:", sum(V.values()), V.most_common())


if __name__ == "__main__":
    main(*sys.argv[1:2])
