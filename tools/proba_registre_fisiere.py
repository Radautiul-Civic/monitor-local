"""Ce câmpuri are un rând din registrele regista.ro și cityon.ro (doar numele câmpurilor și cele care par identificatori sau adrese), ca să se ajungă la document."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.registre import _tabel  # noqa: E402
from monitor_colector.subiecte import Cititor  # noqa: E402


def campuri(x, p=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from campuri(v, f"{p}.{k}" if p else k)
    elif isinstance(x, list):
        yield p + "[]", len(x)
        for v in x[:1]:
            yield from campuri(v, p + "[0]")
    else:
        yield p, x


def arata(r):
    for k, v in campuri(r):
        v = str(v)
        print("  ", k, "=", v[:160] if re.search(r"id$|url|file|path|uuid|ext|mime|token|key|link|action", k, re.I) and "@" not in v or re.match(r"(https?:/)?/\S+$", v) else f"<{len(v)}>", ("| " + "; ".join(re.findall(r'(?:href|data-[\w-]+)="([^"]{1,120})"', v))[:300]) if "<" in v else "")


C = Cititor()
for u in sys.argv[1:]:
    print("=====", u, flush=True)
    if u.startswith("vezi:"):   # legăturile unei pagini oarecare
        from monitor_colector.national import citeste
        try:
            h = C.ia(u[5:])
            print(len(h), h[:8])
            for a, x, _, _ in citeste(h.decode("utf-8", "replace"), u[5:])[:120]:
                print("  ", a, "|", " ".join(x.split())[:80])
        except Exception as e:   # noqa: BLE001
            print("   ", type(e).__name__, str(e)[:200])
        continue
    if "emitent" in u:
        b = C.ia(u); print(len(b), b[:30], re.sub(r"\s+", " ", b[:100000].decode("utf-8", "replace"))[:900]); continue
    if "regista" in u and "registrul-pentru" not in u or "FisaDocument" in u:   # o pagină anume: legăturile ei
        h = C.ia(u).decode("utf-8", "replace")
        from monitor_colector.national import citeste
        for a, x, _, _ in citeste(h, u)[:160]:
            print("  ", a.replace(u, "~"), "|", " ".join(x.split())[:70])
        print("   scripturi:", re.findall(r"""["'`](/?[\w/]*(?:[Dd]escarc|[Dd]ownload|[Ff]isier|[Ff]ile)[^"'`\s]{0,80})["'`]""", h)[:20])
        continue
    if "regista" in u:
        h = C.ia(u).decode("utf-8", "replace")
        print(re.findall(r"""["'](/[^"'\s]*(?:download|file|document|attachment|view)[^"'\s]*)["']""", h)[:12])
        i = h.find("var columns")
        print(re.sub(r"\s+", " ", h[i:i + 3500]))
        D = _tabel(C.ses, u, [c for c in re.findall(r'"data"\s*:\s*"([^"]*)"', h[i:])][:8], 0, 100).get("data") or []
        from collections import Counter
        print("   acțiuni:", Counter(re.sub(r"\d+", "N", re.sub(r"\s+", " ", str(r.get("5"))))[:400] for r in D).most_common(6), Counter(re.sub(r"\d+", "N", str(r.get("sg_datatables_actions")))[:300] for r in D).most_common(4))
    else:
        from urllib.parse import urlparse
        b = "https://" + urlparse(u).hostname
        h = C.ia(b + "/MonitorulOficialLocal/RegistruHotarari").decode("utf-8", "replace")
        print(re.findall(r'<script[^>]*src="([^"]+)"', h)[-12:])
        for s in [x for x in re.findall(r'<script[^>]*src="([^"]+)"', h) if "egistru" in x or "onitorul" in x][:3]:
            j = C.ia(b + s if s.startswith("/") else s).decode("utf-8", "replace")
            print(s, re.findall(r'.{80}(?:[Dd]escarca|[Dd]ownload|/File|[Vv]izualiz).{120}', j)[:6])
        r = C.ses.s.post(b + "/api/services/app/RegistruMonitorulOficialLocal/IncarcaRegistruHotarari", json={"filter": "", "deLaData": None, "panaLaData": None, "an": "2026", "idCategorieDocument": 6, "maxResultCount": 2, "skipCount": 0},
                         headers={"X-Requested-With": "XMLHttpRequest", "X-XSRF-TOKEN": C.ses.s.cookies.get("XSRF-TOKEN") or ""}, timeout=40)
        D = (r.json().get("result") or {}).get("items") or []
    for r in D[:1]:
        arata(r)
        if "cityon" in u:
            f = f"{b}/MonitorulOficialLocal/FisaDocumentGeneral/{r['id']}"
            h = C.ia(f).decode("utf-8", "replace")
            print("   fișa:", f, len(h), re.findall(r"""["'`(](/?[\w/.:-]*(?:[Dd]escarc|[Dd]ownload|[Ff]isier|[Ff]ile|pdf)[^"'`\s)]{0,120})["'`)]""", h)[:25])
