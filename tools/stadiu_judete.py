"""Stadiul colectării pe județe, din datele publicate: când s-a trecut ultima dată, câte localități au site, hotărâri și notă, și de ce lipsesc restul."""
import collections
import json
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.national import AN_VAZUT  # noqa: E402


def motiv(s, http):
    s = s or ""
    m = re.search(r"publicate pe (\S+), care (?:nu permite|își arată)", s)
    if m and "cheie" in s:
        return "hotărârile sunt pe " + m.group(1) + ", cu cheie de acces"
    if m:
        return "hotărârile sunt pe " + m.group(1) + ", care nu permite citirea automată"
    for k, m in (("fără site", "fără site oficial găsit"), ("anti-robot", "verificare anti-robot"), ("robots", "robots.txt"), ("nu a răspuns", "site-ul nu a răspuns"), ("necitit", "necitit încă")):
        if k in s:
            return m
    return "citit, dar fără hotărâri de găsit" if s == "ok" else "altele: " + re.sub(r"\d+", "#", s)[:60]


PAG = []   # citite fără nicio hotărâre: câte pagini s-au deschis și unde


def judet(j):
    with Intern() as I:
        d, c = I.json(f"accessinfo/judete/date/{j['slug']}/judet.json", None), I.json(f"accessinfo/clasament/{j['slug']}.json", None)
        if not d:
            return j["slug"], None, c, {}
        M = collections.Counter()
        for u in d["uat"]:
            if not u.get("hcl") and not u.get("inrolat"):
                r = I.json(f"accessinfo/judete/date/{j['slug']}/loc/{u['slug']}.json", None) or {}
                m = motiv(r.get("stare"), None)
                M[m] += 1
                if m.startswith("citit"):
                    PAG.append((r.get("pagini_citite") or 0, r.get("wp_documente"), j["slug"] + "/" + u["slug"], u.get("site")))
        return j["slug"], d, c, M


def main():
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        L = [j for j in json.load(f)["judete"]]
    pierdute = []
    an, T, E, tot = AN_VAZUT, collections.Counter(), collections.Counter(), collections.Counter()
    print("județ | trecut la | localități | cu site | cu hotărâri | cu hotărâri din", an, "| cu notă | clasament din")
    with ThreadPoolExecutor(3) as ex:
        for s, d, c, M in ex.map(judet, L):
            U = (d or {}).get("uat") or []
            a = [len(U), sum(1 for u in U if u.get("site")), sum(1 for u in U if u.get("hcl")), sum(1 for u in U if (u.get("ani") or {}).get(str(an))), sum(1 for u in U if u.get("scor") is not None)]
            print(s, "|", (d or {}).get("actualizat"), "|", " | ".join(map(str, a)), "|", (c or {}).get("data"), flush=True)
            if s != "consilii-judetene":
                for k, v in zip(("localități", "cu site", "cu hotărâri", "an", "cu notă"), a):
                    tot[k] += v
                T += M
                pierdute += [s + "/" + u["slug"] + " " + (u.get("site") or "") for u in U if u.get("pierdut")]
                tot["fără hotărâri numărate din an, dar cu documente care au mai multe la un loc"] += sum(1 for u in U if u.get("grupe") and not (u.get("ani") or {}).get(str(an)))
                for x in (c or {}).get("uat") or []:
                    if "scor" not in x:
                        E[re.sub(r"\d+", "#", str(x.get("eroare")))[:70]] += 1
    print("total:", dict(tot))
    print("adrese pierdute de primării (domeniu expirat sau ocupat), de căutat altele:", pierdute or "niciuna")
    print("fără hotărâri, de ce:", T.most_common())
    print("citite fără hotărâri, după numărul paginilor deschise:", sorted(collections.Counter("0-2" if p[0] < 3 else "3-9" if p[0] < 10 else "10-29" if p[0] < 30 else "30+" for p in PAG).items()))
    for p in random.Random(7).sample(PAG, min(30, len(PAG))):
        print("  exemplu |", *p)
    print("fără notă, de ce:", E.most_common(15))


if __name__ == "__main__":
    main()
