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
    # ce e în pagină: textul, legăturile, unde își ține datele
    curat = re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", h, flags=re.S | re.I)
    print("  generator:", re.findall(r"<meta[^>]+generator[^>]+content=[\"']([^\"']+)", h, re.I)[:2], "| antete:", {k: v[:60] for k, v in r.headers.items() if k.lower() in ("server", "x-powered-by", "x-generator")})
    print("  text:", " ".join(curat.split())[:700])
    print("  legături:", len(re.findall(r"<a\s", h, re.I)), list(dict.fromkeys(re.findall(r"<a\s[^>]*href=[\"']([^\"']+)", h, re.I)))[:45])
    print("  adrese în scripturi:", list(dict.fromkeys(re.findall(r"[\"'`](/(?:api|_next/data|wp-json|storage|uploads|documente?|hotarari)[^\"'`\s]{0,100})", h)))[:20], list(dict.fromkeys(re.findall(r"https?://[a-z0-9.\-]+", h)))[:15])
    print("  scripturile, pe scurt:", [(len(x), " ".join(x.split())[:160]) for x in re.findall(r"<script[^>]*>(.*?)</script>", h, re.S) if len(x) > 40][:8])
