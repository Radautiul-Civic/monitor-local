"""Ce răspunde un site când îl citește colectorul (doar pagina de start): stare, server, titlu, mărime, câte linkuri, robots.txt.
    python tools/proba_site.py https://comuna-x.ro ...
"""
import os
import re
import sys

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector import config   # noqa: E402

VERIF = "MonitorLocal-Verificator/1.0 (+https://monitor.accessinfo.ro; Asociatia Radautiul Civic)"
for u, ua in [(u, ua) for ua in (config.USER_AGENT, VERIF) for u in sys.argv[1:]]:
    try:
        print("[verificator]" if ua == VERIF else "[colector]", end=" ")
        r = requests.get(u, headers={"User-Agent": ua}, timeout=30)
        t = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.S | re.I)
        print(u, "->", r.url, r.status_code, "|", r.headers.get("server"), "|", {k: v[:80] for k, v in r.headers.items() if re.match(r"x-|cf-|retry|set-cookie", k, re.I)})
        print("   titlu:", t and " ".join(t.group(1).split())[:120], "| octeți:", len(r.content), "| linkuri:", len(re.findall(r"<a\s", r.text)))
        if len(re.findall(r"<a\s", r.text)) < 3:
            print("   text:", " ".join(re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", r.text, flags=re.S | re.I).split())[:400])
    except requests.RequestException as e:
        print(u, "->", type(e).__name__, str(e)[:200])
