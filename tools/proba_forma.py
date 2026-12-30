"""Cum arată paginile cu hotărâri pe care colectorul le deschide, dar din care nu scoate nimic: textul, legăturile (fără meniu), fișierele puse în
cadre, în atribute sau în datele paginii. Doar citește, respectă robots.txt; titlurile care numesc persoane nu ajung în jurnal (depozitul e public).
  python tools/proba_forma.py <adresa paginii> [...]"""
import html as H
import os
import re
import sys
import time
import urllib.robotparser
from urllib.parse import unquote, urljoin, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector import config, national as n, registre   # noqa: E402

R_FIS = re.compile(r"[\"'(=]([^\"'()\s<>]{3,300}?\.(?:pdf|docx?|odt|rtf)[^\"'()\s<>]{0,80})", re.I)


def curat(t):
    return "[omis]" if n.PERSONALE.search(n.norm(t)) or n.numeste_persoana(t) else t


def una(ses, rob, u, meniu):
    if not rob.can_fetch(config.USER_AGENT, u):
        print("=====", u, "robots.txt nu permite", flush=True)
        return
    try:
        h = ses.html(u)
    except Exception as e:   # noqa: BLE001
        print("=====", u, type(e).__name__, str(e)[:120], flush=True)
        return
    L = [x for x in n.citeste(h, u) if x[0] not in meniu]
    print("=====", u, len(h), "car.", len(L), "legături în afara meniului; doc:", sum(1 for x in L if n.DOC.search(x[0])), flush=True)
    t = " ".join(H.unescape(re.sub(r"<(script|style|nav|header|footer)\b.*?</\1>|<[^>]+>", " ", h, flags=re.S | re.I)).split())
    m = [x.start() for x in re.finditer(r"hot[aă]r[aâ]r|\bHCL\b", t, re.I)]
    print("   text:", len(t), "|", curat(t[:200]), "| ...", curat(t[max(0, m[len(m) // 2] - 250):m[len(m) // 2] + 450]) if m else "")
    if len(h) < 3000:
        print("   toată pagina:", curat(" ".join(h.split())))
    k = [x for x in L if re.search(r"hot|hcl|20[12]\d|nr|document|desc", n.norm(x[1] + " " + unquote(x[0])))] or L
    for x in k[:8] + k[len(k) // 2:len(k) // 2 + 4] + k[-2:]:
        print("     ", curat(x[1])[:90], "~", curat(x[3])[:120], "| s:", curat(x[2])[:50], ">", curat(unquote(x[0]))[-140:])
    F = list(dict.fromkeys(H.unescape(x).replace("\\/", "/").replace("\\u002F", "/") for x in R_FIS.findall(h)))
    print("   fișiere în sursă:", len(F), [curat(unquote(x))[-120:] for x in F[:5] + F[len(F) // 2:len(F) // 2 + 2]])
    print("   cadre:", [x[:160] for x in re.findall(r"<(?:iframe|embed|object)[^>]+(?:src|data)=[\"']([^\"']+)", h, re.I)][:5], "| data-*:", list(dict.fromkeys(re.findall(r"\s(data-[\w-]*(?:url|src|file|href|pdf|id)[\w-]*=[\"'][^\"']{8,120})", h, re.I)))[:6],
          "| onclick:", list(dict.fromkeys(re.findall(r"onclick=[\"']([^\"']{5,140})", h, re.I)))[:4])
    c = re.sub(r"<(script|style|nav|header|footer)\b.*?</\1>", " ", h, flags=re.S | re.I)
    P = [x.start() for x in re.finditer(r"hot[aă]r[aâ]r\w*[^<>]{0,40}\d|\bHCL\W{0,4}(?:nr)?\W{0,3}\d|\d{1,3}\s*/\s*20[12]\d", c, re.I)]
    for i in ([P[len(P) // 3], P[2 * len(P) // 3]] if len(P) > 2 else P):   # sursa din jurul unei hotărâri, dacă nu numește pe cineva
        s = " ".join(c[max(0, i - 350):i + 650].split())
        print("   html:", s if curat(re.sub(r"<[^>]+>", " ", s)) != "[omis]" else re.sub(r">[^<]{3,}<", ">...<", s))
    J = [urljoin(u, x) for x in re.findall(r"<script[^>]+src=[\"']([^\"']+)", h) if "/_nuxt/" in x] + [urljoin(u, x) for x in re.findall(r"href=[\"']([^\"']*/_nuxt/[^\"']+\.js)", h)]
    if J:
        R = set()
        for x in list(dict.fromkeys(J))[:4]:
            try:
                R |= set(re.findall(r"path:[\"'`](/[^\"'`]{0,60})[\"'`]", ses.html(x)))
            except Exception as e:   # noqa: BLE001
                print("   ", type(e).__name__)
        print("   rutele aplicației:", sorted(R)[:80])
    if "_Extern/" in u or "tabel" in os.environ.get("CE", ""):
        for C, A in [x for x in registre.randuri_tabel(h, u) if x[0]][:6]:
            print("   rând:", [curat(c)[:70] for c in C], len(A))
    if "__NUXT_DATA__" in h or "window.__NUXT__" in h:
        S = [x.replace("\\u002F", "/") for x in re.findall(r'"((?:[^"\\]|\\.){3,200})"', h[h.find("__NUXT"):])]
        print("   nuxt:", [curat(x) for x in S if re.search(r"hotar|hcl|monitor", n.norm(x))][:40])


grup = {}
for a in sys.argv[1:]:
    grup.setdefault(urlparse(a).netloc, []).append(a)
for g, A in grup.items():
    ses, rob = n.Sesiune(delay=0.8), urllib.robotparser.RobotFileParser()
    baza = f"{urlparse(A[0]).scheme}://{g}/"
    try:
        r = ses.s.get(urljoin(baza, "/robots.txt"), timeout=15)
        rob.parse(r.text.splitlines() if r.status_code == 200 and "<html" not in r.text[:500].lower() else [])
    except Exception:   # noqa: BLE001
        rob.parse([])
    meniu = set()
    if len(A) > 1 or urlparse(A[0]).path.strip("/"):
        try:
            meniu = {x[0] for x in n.citeste(ses.html(baza), baza)} if rob.can_fetch(config.USER_AGENT, baza) else set()
        except Exception as e:   # noqa: BLE001
            print("prima pagină", baza, type(e).__name__)
    for u in A:
        una(ses, rob, u, meniu)
        time.sleep(0.5)
