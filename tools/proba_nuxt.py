"""Site-urile făcute pe platforma cu Nuxt (apiprimarii.hirama.ro) și pe softpublic.ro: ce meniu și ce documente au în datele paginii. Doar citește.
  python tools/proba_nuxt.py <adresa> [...]"""
import json
import os
import re
import sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.national import Sesiune   # noqa: E402


def desfa(h):
    """Datele paginii (devalue): o listă în care valorile sunt numere de ordine. Întoarce toate obiectele, cu un nivel desfăcut."""
    m = re.search(r"<script[^>]*id=\"__NUXT_DATA__\"[^>]*>(.*?)</script>", h, re.S)
    L = json.loads(m.group(1)) if m else []
    v = lambda i: L[i] if isinstance(i, int) and 0 <= i < len(L) else i   # noqa: E731
    return [{k: v(i) for k, i in x.items()} for x in L if isinstance(x, dict)]


def arata(s, u, adanc=1):
    r = s.s.get(u, timeout=60)
    print("=====", u, r.status_code, len(r.text), flush=True)
    O = desfa(r.text)
    print("  obiecte:", len(O), "| chei:", sorted({tuple(sorted(x))[:14] for x in O}, key=len)[-6:])
    vazut, urm = set(), []
    for x in O:
        n, l = x.get("name") or x.get("title"), x.get("url") or x.get("link") or x.get("slug") or x.get("path")
        if isinstance(n, str) and isinstance(l, str) and (n, l) not in vazut:
            vazut.add((n, l))
            print("   ", x.get("model"), "|", n[:90], "|", x.get("url"), "|", x.get("slug"), "|", {k: str(w)[:80] for k, w in x.items() if k in ("file", "path", "original_url", "mime_type", "file_name", "date", "published_at")})
            if re.search(r"hotar", n.lower()):
                urm.append(x.get("url") or x.get("slug"))
    if not O:
        print("  scripturi:", re.findall(r"<script[^>]*src=[\"']([^\"']+)", r.text)[:6], re.findall(r"town_code[^,]+", r.text)[:1])
        for js in re.findall(r"<script[^>]*src=[\"']([^\"']*softpublic[^\"']+)", r.text):
            t = s.s.get(urljoin(u, js), timeout=60).text
            print("   js", js, len(t), sorted(set(re.findall(r"[\"'`](/?(?:api|v\d|get|town|file|doc|page|menu)[\w/\-.?=&${}]{2,80})[\"'`]", t)))[:80])
    for l in urm[:3] if adanc else []:
        if isinstance(l, str):
            try:
                arata(s, urljoin(u, l), adanc - 1)
            except Exception as e:   # noqa: BLE001
                print("   ", l, type(e).__name__)


for u in sys.argv[1:]:
    arata(Sesiune(delay=0.6), u)
