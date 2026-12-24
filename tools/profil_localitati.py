"""Câte localități are fiecare profil din strategia pe localitate (docs/LOCALITATI.md), din datele publicate.
   la-vedere: cel puțin 8 hotărâri cu subiect și dată în ultimele 12 luni; pe-jumatate: 1-7; doar-numere: hotărâri din ultimii doi ani, dar fără subiect sau dată; nevazuta: nimic găsit."""
import collections
import json
import os
import sys
from datetime import date

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.uat_intern import _slug as fara  # noqa: E402


def profil(u, n, an):
    if n >= 8:
        return "la-vedere"
    if n:
        return "pe-jumatate"
    return "doar-numere" if any(int(a) >= an - 1 and k for a, k in (u.get("ani") or {}).items()) else "nevazuta"


def main():
    azi = date.today()
    de_la = azi.replace(year=azi.year - 1, day=min(azi.day, 28)).isoformat()
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        J = [j["slug"] for j in json.load(f)["judete"] if j["slug"] != "consilii-judetene"]
    T, P, V, C = collections.Counter(), collections.defaultdict(collections.Counter), collections.Counter(), collections.Counter()
    with Intern() as I:
        M = {(fara(u["judet"]), fara(u["nume"])) for u in (I.json("accessinfo/uat/index.json", None) or {}).get("uat") or []}
        for j in J:
            d, c = I.json(f"accessinfo/judete/date/{j}/judet.json", None), I.json(f"accessinfo/judete/date/{j}/cautare.json", None) or {"r": []}
            if not d:
                continue
            n = collections.Counter(x[1] for x in c["r"] if x[0] >= de_la)
            for u in d["uat"]:
                p = "la-vedere" if u.get("inrolat") or (j, fara(u["nume"])) in M else profil(u, n[u["slug"]], azi.year)
                T[p] += 1
                P[u.get("tip")][p] += 1
                V[p] += u.get("alegatori") or 0
                C[j] += p == "la-vedere"
    print("localități:", sum(T.values()), dict(T))
    print("alegători:", {k: f"{100 * v / sum(V.values()):.0f}%" for k, v in V.items()})
    for t, c in P.items():
        print("  ", t, dict(c))
    print("la vedere, pe județe:", C.most_common())


if __name__ == "__main__":
    main()
