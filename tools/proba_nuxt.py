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


def adanc(L, i, n=0):
    """Un obiect din datele paginii, desfăcut până la patru niveluri."""
    x = L[i] if isinstance(i, int) and 0 <= i < len(L) else i
    if n > 4:
        return "..."
    if isinstance(x, dict):
        return {k: adanc(L, v, n + 1) for k, v in x.items()}
    if isinstance(x, list):
        return [adanc(L, v, n + 1) for v in (x[1:] if x and isinstance(x[0], str) else x)[:3]]
    return x[:120] if isinstance(x, str) else x


def arata(s, u):
    r = s.s.get(u, timeout=60)
    print("=====", u, "->", r.url, r.status_code, len(r.text), flush=True)
    m = re.search(r"<script[^>]*id=\"__NUXT_DATA__\"[^>]*>(.*?)</script>", r.text, re.S)
    if m:
        L = json.loads(m.group(1))
        d = next((x for x in L if isinstance(x, dict) and any(k.startswith("$s") for k in x)), {})
        for k, i in d.items():
            if not re.search(r"i18n|auth|public-site|tenant", k):
                print("  ", k, json.dumps(adanc(L, i), ensure_ascii=False)[:2500])
        for x in L:
            if isinstance(x, dict) and {"slug", "id"} <= set(x) and re.search(r"hotar", str(L[x["slug"]])):
                print("   *", json.dumps(adanc(L, L.index(x), 2), ensure_ascii=False)[:300])
    else:
        t = re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", r.text, flags=re.S | re.I)
        print("   text:", " ".join(t.split())[:500])
        print("   legături:", re.findall(r"href=[\"']([^\"']+)", r.text)[:40])
        print("   scripturi:", re.findall(r"<script[^>]*src=[\"']([^\"']+)", r.text)[:10], [" ".join(x.split())[:600] for x in re.findall(r"<script[^>]*>(.*?)</script>", r.text, re.S) if len(x) > 40][:4])
        for js in re.findall(r"<script[^>]*src=[\"']([^\"']*softpublic[^\"']+)", r.text):
            t = s.s.get(urljoin(u, js), timeout=60).text
            print("   js", js, len(t), sorted(set(re.findall(r"[\"'`](/?(?:api|v\d|get|town|file|doc|page|menu)[\w/\-.?=&${}]{2,80})[\"'`]", t)))[:80], re.findall(r".{80}town_code.{120}", t)[:4], re.findall(r"https?://[\w./\-]+", t)[:20])


for u in sys.argv[1:]:
    try:
        arata(Sesiune(delay=0.6), u)
    except Exception as e:   # noqa: BLE001
        print("=====", u, type(e).__name__, str(e)[:200])
