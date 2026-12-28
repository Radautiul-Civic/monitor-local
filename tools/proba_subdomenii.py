"""Toate subdomeniile de județ și de sector răspund cu https valid și cu pagina lor?"""
import json
import os
import re
import sys

import requests

with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "judete", "index.json"), encoding="utf-8") as f:
    S = [j["slug"] for j in json.load(f)["judete"] if not j.get("consilii")] + [f"sector{i}" for i in range(1, 7)] + "radauti bilca fratautiinoi fratautiivechi falticeni campulung vatradornei deva slobozia slatina ploiesti sfantugheorghe piatraneamt oltenita lugoj campulungmuscel".split()
rele, verif, gasibile = [], [], []
for s in S:
    try:
        r = requests.get(f"https://{s}.accessinfo.ro/", timeout=30, headers={"User-Agent": "MonitorLocal/1.0 (+https://monitor.accessinfo.ro)"})
        t = re.search(r"<title>(.*?)</title>", r.content.decode("utf-8", "replace"), re.S)
        if 'content="index, follow"' in r.text and 'rel="canonical"' in r.text:
            gasibile.append(s)
        if t and "One moment" in t[1]:   # certificatul e valid; pagina o ține protecția găzduirii, pe care nu o ocolim
            verif.append(s)
        elif r.status_code != 200 or not t or not re.search("AccessInfo|Monitor local", t[1]):
            rele.append(f"{s}: {r.status_code} {t and t[1][:60]}")
    except requests.RequestException as e:
        rele.append(f"{s}: {type(e).__name__} {str(e)[-90:]}")
print(len(S) - len(rele), "din", len(S), "bune")
print("\n".join(rele))
print("https valid, dar cu verificarea găzduirii:", " ".join(verif))
print("pot fi găsite pe Google (județele lansate):", " ".join(gasibile))
r = requests.get("https://suceava.accessinfo.ro/sitemap.xml", timeout=30, headers={"User-Agent": "MonitorLocal/1.0 (+https://monitor.accessinfo.ro)"})
print("harta site-ului, Suceava:", r.status_code, r.text.count("<loc>"), "pagini")
for c in ("", "bani/", "hotarari/", "invata/", "localitatea-mea/", "verifica/", "robots.txt"):   # paginile naționale: ce spun motoarelor de căutare
    r = requests.get("https://monitor.accessinfo.ro/" + c, timeout=30, headers={"User-Agent": "MonitorLocal/1.0 (+https://monitor.accessinfo.ro)"})
    m = re.search(r'name="robots" content="([^"]*)"', r.text)
    print("pagina națională /" + c, r.status_code, "|", m and m[1], "| antet:", r.headers.get("X-Robots-Tag"), "|", repr(r.text[:80]) if c == "robots.txt" else "")
sys.exit(0)
