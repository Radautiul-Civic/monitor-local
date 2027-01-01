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


DESPRE = re.compile(r"hotar|hcl|consili|monitor|deliberat|proiect|proces")   # doar categoriile despre consiliu ajung în jurnal: celelalte (stare civilă, vânzări) numesc oameni, și în adrese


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
            print("  ", cale[:60], type(e).__name__, str(e)[:60])
            return None
        try:
            return json.loads(r)
        except ValueError:
            return r
    h = ia("/")
    if not isinstance(h, str):
        continue
    m = ia((re.findall(r'src="([^"]+manifest\.js[^"]*)"', h) or ["/js/manifest.js"])[0])
    bucati = sorted(set(re.findall(r'(?:js/)?[\w\-/]*(?:rticle|rticol|agina|page|ategor|mol|ol)[\w\-/]*(?:\.js)?', m))) if isinstance(m, str) else []
    print("   manifest:", m[-1800:] if isinstance(m, str) and "webpack" in m else type(m).__name__, bucati[:20])
    a = ia((re.findall(r'src="([^"]+/app\.js[^"]*)"', h) or ["/js/app.js"])[0])
    if isinstance(a, str):
        print("   api în app.js:", sorted({a[max(0, x.start() - 40):x.end() + 60] for x in re.finditer(r"axios|/api|baseURL", a)})[:25])
        print("   rute:", sorted(set(re.findall(r'path:"([^"]+)"', a)))[:40])
    K = ia("/api/categories?float=left")

    def umbla(L):
        for x in L or []:
            if DESPRE.search(x.get("slug") or ""):
                print("  ", x.get("slug"), "|", [str(y.get("slug"))[:60] for y in x.get("articles") or [] if re.fullmatch(r"(?:hotar|hcl|proiect|proces)[a-z\-]*\d{4}[\-\d]*", str(y.get("slug")))][:8])
            umbla(x.get("children"))
    if isinstance(K, dict):
        umbla(K.get("categories"))
