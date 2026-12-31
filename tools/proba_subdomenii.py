"""Toate subdomeniile de județ și de sector răspund cu https valid și cu pagina lor?
O pagină ținută de protecția găzduirii („One moment, please...”) nu e nici bună, nici rea: nu s-a văzut. La fel robots.txt și harta site-ului."""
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
print("văzute și bune:", len(S) - len(rele) - len(verif), "din", len(S), "| cu probleme:", len(rele), "| nevăzute, ținute de protecția găzduirii (certificatul e valid):", len(verif))
print("\n".join(rele))
print("nevăzute:", " ".join(verif))
print("pot fi găsite pe Google (județele lansate):", " ".join(gasibile))
UA = {"User-Agent": "MonitorLocal/1.0 (+https://monitor.accessinfo.ro)"}
ascuns = len(verif)
for u in ("https://suceava.accessinfo.ro/robots.txt", "https://suceava.accessinfo.ro/sitemap.xml") + tuple("https://monitor.accessinfo.ro/" + c for c in ("", "bani/", "hotarari/", "invata/", "localitatea-mea/", "participa/", "taxe/", "despre/", "verifica/")):
    r = requests.get(u, timeout=30, headers=UA)
    if "One moment" in r.text[:3000]:
        ascuns += 1
        print(u, r.status_code, "| NEVĂZUT: pagina de verificare a găzduirii")
        continue
    m = re.search(r'name="robots" content="([^"]*)"', r.text)
    print(u, r.status_code, "|", f"{r.text.count('<loc>')} pagini" if u.endswith(".xml") else repr(r.text[:80]) if u.endswith(".txt") else m and m[1], "| antet:", r.headers.get("X-Robots-Tag"))
if ascuns:
    print(f"::warning::{ascuns} pagini nu s-au putut vedea: protecția găzduirii (Romarg) cere verificare cititorilor automați")
sys.exit(1 if rele else 0)
