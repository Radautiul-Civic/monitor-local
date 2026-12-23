"""Un registru public care își aduce rândurile cu JavaScript: ce adrese cere pagina și ce răspund. Doar citește.
  python tools/proba_portal.py <adresa> [...]"""
import os
import re
import sys
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.national import Sesiune   # noqa: E402

for u in sys.argv[1:]:
    s = Sesiune(delay=0.6)
    try:
        r = s.s.get(u, timeout=60)
    except Exception as e:   # noqa: BLE001
        print("=====", u, type(e).__name__, str(e)[:150])
        continue
    h = r.text
    print("=====", u, r.status_code, r.headers.get("content-type"), len(h), "forme:", re.findall(r"<form[^>]*>", h)[:3])
    print("  câmpuri:", re.findall(r"<(?:input|select)[^>]*name=[\"']([^\"']+)", h)[:25])
    print("  tabele:", len(re.findall(r"<table", h)), "rânduri:", len(re.findall(r"<tr", h)), [" ".join(re.sub(r"<[^>]+>", " ", x).split())[:160] for x in re.findall(r"<tr.*?</tr>", h, re.S)[:3]])
    for x in re.findall(r"<script(?![^>]*src)[^>]*>(.*?)</script>", h, re.S):
        for m in re.finditer(r"(ajax|\burl\b|fetch\(|read\b|dataSource|transport)", x):
            print("   js:", " ".join(x[max(0, m.start() - 60):m.end() + 200].split())[:260])
            break
    print("  scripturi:", [urljoin(u, x) for x in re.findall(r"<script[^>]+src=[\"']([^\"']+)", h) if not re.search(r"jquery|bootstrap|google|popper", x)][:8])
