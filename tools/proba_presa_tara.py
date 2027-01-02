"""Ce se poate citi la publicațiile naționale: robots.txt, fluxuri, hărți de site cu știri. Doar arată: titluri publice, fără texte.

    python tools/proba_presa_tara.py site1 site2 ..."""
import re
import sys
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

import requests

sys.path.insert(0, ".")
from monitor_colector.alte_orase import randuri_robots  # noqa: E402
from monitor_colector.presa import UA, flux  # noqa: E402


def una(site):
    s, out = requests.Session(), [f"== {site}"]
    s.headers.update(UA)
    try:
        r = s.get(f"https://www.{site}/", timeout=25)
        baza = r.url
        out.append(f"acasă {r.status_code} {len(r.text)}")
        b = s.get(urljoin(baza, "/robots.txt"), timeout=20)
        R = urllib.robotparser.RobotFileParser()
        R.parse(randuri_robots(b.text) if b.status_code == 200 else [])
        out.append("robots: acasă " + str(R.can_fetch(UA["User-Agent"], baza)) + ", * articol " + str(R.can_fetch(UA["User-Agent"], urljoin(baza, "/stiri/un-articol-oarecare-123.html"))))
        H = re.findall(r"(?im)^sitemap:\s*(\S+)", b.text)
        out.append("hărți: " + " ".join(H[:8]))
        F = [urljoin(baza, u) for t in re.findall(r"<link[^>]+>", r.text) if re.search(r"application/(rss|atom)\+xml", t) for u in re.findall(r"href=[\"']([^\"']+)", t)][:3]
        for u in dict.fromkeys(F + [urljoin(baza, x) for x in ("/rss", "/feed/", "/rss.xml", "/feed")]):
            try:
                x = s.get(u, timeout=20)
                A = flux(x.content) if x.status_code == 200 else []
                if A:
                    out.append(f"flux {u}: {len(A)} articole, {min(a[2] for a in A):%d.%m %H:%M} - {max(a[2] for a in A):%d.%m %H:%M}")
                    break
            except Exception as e:  # noqa: BLE001
                out.append(f"  {u}: {type(e).__name__}")
        for h in H[:6]:
            try:
                x = s.get(h, timeout=25)
                L = re.findall(r"<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)", x.text)
                out.append(f"  harta {h} {x.status_code}: {len(L)} adrese, știri={'news:title' in x.text}; {' '.join(L[:2])} ... {' '.join(L[-2:])}")
            except Exception as e:  # noqa: BLE001
                out.append(f"  harta {h}: {type(e).__name__}")
    except Exception as e:  # noqa: BLE001
        out.append(f"{type(e).__name__}")
    return "\n".join(out)


with ThreadPoolExecutor(8) as ex:
    for t in ex.map(una, sys.argv[1:]):
        print(t, flush=True)
