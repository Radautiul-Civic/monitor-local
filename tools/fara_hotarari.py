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


def lista_goale(stare=r"ok$"):
    """Din datele publicate: localitățile cu site și nicio hotărâre, a căror stare se potrivește („ok” = site citit)."""
    from monitor_colector.intern_ftp import Intern
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"] if not j.get("consilii")]

    def judet(j):
        out = []
        with Intern() as I:
            for u in (I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}).get("uat") or []:
                if not u.get("hcl") and not u.get("inrolat") and u.get("site"):
                    r = I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) or {}
                    if re.match(stare, r.get("stare") or ""):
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
        if r["hcl"]:
            H_ = r["hcl"]
            print("ok", cheie, r["hcl_pe_ani"], "din registru:", r.get("din_registru"), *(f"\n      {x[0]}/{x[1]} {x[2]} {curat(x[3])[:150]} > {x[4][:70]}" for x in H_[:2] + H_[len(H_) // 2:len(H_) // 2 + 2] + H_[-1:]), flush=True)
        return {"k": cheie, "nume": u["nume"], "site": u["site"], "stare": r["stare"], "hcl": len(r["hcl"]), "wp": r["wp_documente"], "pr": len(r["proiecte"]), "pv": len(r["pv"]), "coada": len(c.coada), "pagini": P}
    except Exception as e:   # noqa: BLE001
        return {"k": cheie, "nume": u["nume"], "site": u["site"], "stare": type(e).__name__, "hcl": 0, "pagini": P}


def curat(t):
    """În jurnal (public) nu ajung titluri care numesc persoane sau acte personale."""
    return "[omis]" if n.PERSONALE.search(n.norm(t)) or n.numeste_persoana(t) else t


def scurt(u, site):
    return re.sub(r"^https?://(www\.)?" + re.escape(re.sub(r"^www\.", "", urlparse(site).hostname or "")), "", u)[-120:]


def scrie(x):
    """Un site în câteva rânduri: ce pagini s-au deschis, ce legături utile și ce documente au."""
    s, P = x["site"], x["pagini"]
    print(f"## {x['k']} {s} [{x['stare']}] hcl {x['hcl']} wp {x.get('wp')} pr {x.get('pr')} pv {x.get('pv')} pagini {len(P)} coada {x.get('coada')} gen {P[0]['gen'][:25] if P else ''}")
    if x["hcl"]:
        return
    v = set()
    for i, p in enumerate(P):
        for a in p["afara"]:
            if a[1] not in v:
                v.add(a[1])
                print("   >>", curat(a[0])[:60], a[1][:130])
        for a in p["cadre"]:
            if a not in v and not re.search(r"youtube|google|facebook|recaptcha", a):
                v.add(a)
                print("   [cadru]", a[:130])
        if i == 0:
            print(f"   0: {p['car']} car. {p['leg']} leg. {p['doc']} doc. | " + " | ".join(f"{curat(a[0])[:32]}>{scurt(a[1], s)[:60]}" for a in p["meniu"][:9]))
        elif p["doc"] and i < 9:
            print(f"   {i}: {scurt(p['url'], s)[:80]} {p['doc']} doc. | " + " | ".join(f"{curat(e[0])[:45]} ~ {curat(e[1])[:45]} > {curat(n.nume_fisier(e[2]))[:50]}" for e in p["ex"][:3]))
        elif i < 6:
            print(f"   {i}: {scurt(p['url'], s)[:80]} {p['car']} car. {p['leg']} leg. 0 doc.")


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
    for x in R:
        scrie(x)


if __name__ == "__main__":
    main()
