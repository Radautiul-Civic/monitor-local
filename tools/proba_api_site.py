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
    if re.search(r"este verificat|one moment|just a moment|checking your browser|imunify", h[:20000], re.I):
        print("   verificare anti-robot: ne oprim aici")
        continue
    print("   pagina:", len(h), "car.")
    print("   scripturi:", re.findall(r'<script[^>]*src="([^"]+)"', h)[:8], "| platforma:", sorted(set(re.findall(r"[\w.\-]*softpublic[\w.\-/]*", h)))[:5], re.findall(r'<meta name="(?:generator|author|application-name)"[^>]*>', h)[:3])
    if "api" not in h:
        continue
    txt = h.replace("\\/", "/")
    print("   adresele din pagină:", sorted({x for x in re.findall(r'"([\w.\-]+":\s*"[^"]{1,90})"', txt) if re.search(r"articl|page|mol|media|categor|attach|registr|record", x)})[:60])
    a = ia((re.findall(r'src="([^"]+/app\.js[^"]*)"', h) or ["/js/app.js"])[0])
    if isinstance(a, str):
        print("   fișierul:", [a[max(0, x.start() - 500):x.end() + 30] for x in re.finditer(r"/storage/images/", a)][:2])
    m = ia("/api/client/mol/article/attachments?slug=hotararile-autoritatii-deliberative&page=1")
    print("   mol:", json.dumps(forma(m), ensure_ascii=False)[:1500] if isinstance(m, (dict, list)) else m and m[:100])
    for s in ("hotarari-consiliu-local-2025", "hotarari-consiliul-local-2023"):
        m = ia("/api/articles/show?slug=" + s)
        print("   articol:", json.dumps(forma(m), ensure_ascii=False)[:1800] if isinstance(m, (dict, list)) else m and m[:100])
    continue
    for b in ("page", "article", "mol", "category"):
        a = ia(f"/js/{b}.js")
        if isinstance(a, str):
            print("  ", b, "cere:", sorted({a[x.start():x.end() + 110] for x in re.finditer(r"axios\.(?:get|post)", a)})[:10], "| fișiere:", sorted({a[max(0, x.start() - 60):x.end() + 70] for x in re.finditer(r"getMediaUrl|file_name|/storage", a)})[:6])
    K = ia("/api/categories?float=left")

    def umbla(L):
        for x in L or []:
            if DESPRE.search(x.get("slug") or ""):
                print("  ", x.get("slug"), "|", [str(y.get("slug"))[:60] for y in x.get("articles") or [] if re.fullmatch(r"(?:hotar|hcl|proiect|proces)[a-z\-]*\d{4}[\-\d]*", str(y.get("slug")))][:8])
            umbla(x.get("children"))
    if isinstance(K, dict):
        umbla(K.get("categories"))
