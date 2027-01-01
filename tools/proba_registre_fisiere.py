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
    print("=====", u)
    if "regista" in u and "registrul-pentru" not in u or "FisaDocument" in u:   # o pagină anume: legăturile ei
        h = C.ia(u).decode("utf-8", "replace")
        for a, x in list(dict.fromkeys(re.findall(r'<a[^>]*href="([^"#]{2,200})"[^>]*>(.{0,200}?)</a>', h, re.S)))[:90]:
            if re.search(r"hotar|descar|download|fisier|file|pdf|document", a + x, re.I):
                print("  ", a, "|", " ".join(re.sub(r"<[^>]+>", " ", x).split())[:60])
        print("   scripturi:", re.findall(r"""["'`](/?[\w/]*(?:[Dd]escarc|[Dd]ownload|[Ff]isier|[Ff]ile)[^"'`\s]{0,80})["'`]""", h)[:20])
        continue
    if "regista" in u:
        h = C.ia(u).decode("utf-8", "replace")
        print(re.findall(r"""["'](/[^"'\s]*(?:download|file|document|attachment|view)[^"'\s]*)["']""", h)[:12])
        i = h.find("var columns")
        print(re.sub(r"\s+", " ", h[i:i + 3500]))
        D = _tabel(C.ses, u, [c for c in re.findall(r'"data"\s*:\s*"([^"]*)"', h[i:])][:8], 0, 2).get("data") or []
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
