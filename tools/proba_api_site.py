"""Site-urile de primărie care vin goale și își iau conținutul din lista publică de pe același site (/api/categories, platforma veche Hirama): ce categorii, ce articole și
ce registre au. Citește ca orice pagină: cu numele nostru, după robots.txt; la o verificare anti-robot se oprește. Titlurile care numesc persoane nu ajung în jurnal.
  python tools/proba_api_site.py <județ/localitate> [...]"""
import json
import os
import re
import sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector import national as n   # noqa: E402


def curat(t):
    return "[omis]" if n.PERSONALE.search(n.norm(t)) or n.numeste_persoana(t) else t


def forma(x, k=0):
    if isinstance(x, dict):
        return {a: forma(b, k + 1) for a, b in list(x.items())[:25]} if k < 6 else "{}"
    if isinstance(x, list):
        return [forma(b, k + 1) for b in x[:1]] + [len(x)]
    return curat(x[:90]) if isinstance(x, str) else x


for cheie in sys.argv[1:]:
    j, s = cheie.split("/")
    c = n.Colectare(next(x for x in n.lista(j)["uat"] if x["slug"] == s))
    print("=====", cheie, c.site, flush=True)

    def ia(cale):
        u = urljoin(c.site, cale)
        if not c.permis(u):
            print("   robots.txt nu permite", cale)
            return None
        try:
            r = c.ses.html(u)
        except Exception as e:   # noqa: BLE001
            print("  ", cale, type(e).__name__, str(e)[:100])
            return None
        try:
            return json.loads(r)
        except ValueError:
            print("  ", cale, "nu e JSON:", len(r), " ".join(re.sub(r"<[^>]+>", " ", r).split())[:120])
            return r
    h = ia("/")
    if not isinstance(h, str):
        continue
    js = [x for x in re.findall(r'src="([^"]+\.js[^"]*)"', h) if c.al_nostru(urljoin(c.site, x))]
    for x in js[:4]:
        t = ia(x)
        if isinstance(t, str):
            print("   cereri în", x[:80], sorted(set(re.findall(r'["\'`](/?api/[\w/\-?=&${}.]{3,70})', t)))[:80])
    K = ia("/api/categories?float=left")
    if isinstance(K, dict):
        def umbla(L, k=0):
            for x in L or []:
                A = x.get("articles") or []
                print("   " + "  " * k, x.get("slug"), "|", len(A), "articole |", [curat(str((a.get("title") or {}).get("ro") or ""))[:70] + " > " + str(a.get("slug"))[:50] + " " + str(a.get("type")) for a in A[:3]])
                umbla(x.get("children"), k + 1)
        umbla(K.get("categories"))
    for q in ("/api/navigator-links", "/api/mol", "/api/articles"):
        x = ia(q)
        if isinstance(x, (dict, list)):
            print("  ", q, json.dumps(forma(x), ensure_ascii=False)[:1800])
