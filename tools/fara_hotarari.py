"""Localitățile al căror site s-a citit fără să găsim vreo hotărâre: unde le țin? Doar citește, câteva pagini din fiecare site.

  python tools/fara_hotarari.py <dosar> [parte/total] [județ/localitate ...]

Pentru fiecare: paginile deschise, documentele văzute (câteva exemple), cadrele (iframe) și legăturile către alte site-uri
care par monitorul oficial local. Rezultatul e un JSON, din care se vede ce reguli lipsesc colectorului (docs/PLAN.md, grupa a).
"""
import collections
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector import national as n  # noqa: E402

n.MAX_PAGINI, n.MAX_SECUNDE = 12, 60
CHEIE = re.compile(r"hotar|\bhc[lj]|monitor|consili|deliberat|sedint|transparen|legislat|acte\b|documente")


def lista_goale():
    """Din datele publicate: localitățile cu site citit („ok”) și nicio hotărâre."""
    from monitor_colector.intern_ftp import Intern
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"] if not j.get("consilii")]

    def judet(j):
        out = []
        with Intern() as I:
            for u in (I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}).get("uat") or []:
                if not u.get("hcl") and not u.get("inrolat") and u.get("site"):
                    r = I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) or {}
                    if r.get("stare") == "ok":
                        out.append(f"{j}/{u['slug']}")
        return out
    with ThreadPoolExecutor(3) as ex:
        return [x for L2 in ex.map(judet, L) for x in L2]


def una(cheie):
    j, s = cheie.split("/")
    u = next((x for x in n.lista(j)["uat"] if x["slug"] == s), None)
    if not u or not u.get("site"):
        return None
    c, P = n.Colectare(u), []
    vechi = c.ses.html

    def html(url):
        r = vechi(url)
        L = n.citeste(r, url)
        d = [x for x in L if n.DOC.search(x[0])]
        P.append({"url": url, "car": len(r), "leg": len(L), "doc": len(d), "ex": [[x[1][:110], x[3][:140], x[0]] for x in d[:2] + d[len(d) // 2:len(d) // 2 + 3]],
                  "cadre": [urljoin(url, x) for x in re.findall(r"<i?frame[^>]+src=[\"']([^\"']+)", r)][:6],
                  "gen": (re.findall(r"<meta[^>]+generator[^>]+content=[\"']([^\"']{3,60})", r, re.I) or [""])[0],
                  "meniu": list({x[0]: [x[1][:80], x[0]] for x in L if CHEIE.search(n.norm(x[1] + " " + x[0]))}.values())[:25],
                  "afara": list({x[0]: [x[1][:80], x[0]] for x in L if not c.al_nostru(x[0]) and re.search(r"hotar|\bhc[lj]|monitor|consili|deliberat|sedint|\bmol\b", n.norm(x[1] + " " + x[0]))}.values())[:8]})
        return r
    c.ses.html = html
    try:
        r = c.ruleaza()
        return {"k": cheie, "nume": u["nume"], "site": u["site"], "stare": r["stare"], "hcl": len(r["hcl"]), "wp": r["wp_documente"], "pr": len(r["proiecte"]), "pv": len(r["pv"]), "coada": len(c.coada), "pagini": P}
    except Exception as e:   # noqa: BLE001
        return {"k": cheie, "nume": u["nume"], "site": u["site"], "stare": type(e).__name__, "hcl": 0, "pagini": P}


def main():
    dosar, rest = sys.argv[1], sys.argv[2:]
    parte = rest.pop(0) if rest and re.fullmatch(r"\d+/\d+", rest[0]) else "1/1"
    L = rest or lista_goale()
    k, t = map(int, parte.split("/"))
    print("de citit:", len(L), "localități; partea", parte, flush=True)
    os.makedirs(dosar, exist_ok=True)
    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        R = [x for x in ex.map(una, L[k - 1::t]) if x]
    with open(os.path.join(dosar, f"goale-{k}.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False)
    print(len(R), "citite în", int(time.time() - t0), "s; cu hotărâri la proba de acum:", sum(1 for x in R if x["hcl"]))
    A = collections.Counter(re.sub(r"^www\.", "", urlparse(y).hostname or "") for x in R for y in {a[1] for p in x["pagini"] for a in p["afara"]})
    print("alte site-uri:", A.most_common(40))


if __name__ == "__main__":
    main()
