"""Localitățile care arată aceleași hotărâri: același număr, aceeași zi și același titlu (sau aceeași adresă, fără gazdă). De obicei, una dintre ele are hotărârile celeilalte.
   python tools/proba_dubluri.py [3]      cel puțin atâtea în comun. Se citesc datele publicate pentru căutare; titlurile nu se scriu în jurnal."""
import os
import re
import sys
from urllib.parse import unquote, urlparse

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)


def perechi(R, cel_putin=3):
    """R: [(localitatea, nr, an, zi, titlu, adresa)] -> [(câte în comun, localitatea a, localitatea b, un exemplu)]"""
    from monitor_colector.parse import norm
    A, P = {}, {}
    for loc, nr, an, zi, t, u in R:
        t = re.sub(r"[^a-z]+", "", norm(t or ""))
        p = urlparse(u or "")
        chei = [("t", nr, zi, t[:120])] if zi and len(t) > 30 else []
        if len(p.path) > 25 and not p.fragment:
            chei.append(("u", unquote(p.path + "?" + p.query).lower()))
        for k in chei:
            A.setdefault(k, {})[loc] = (nr, an)
    for L in A.values():
        K = sorted(L)
        for i, a in enumerate(K if len(K) < 6 else []):   # un titlu comun la multe localități nu spune nimic
            for b in K[i + 1:]:
                P.setdefault((a, b), set()).add(L[a])
    return sorted(((len(x), a, b, max(x)) for (a, b), x in P.items() if len(x) >= cel_putin), reverse=True)


def main():
    from monitor_colector.intern_ftp import Intern
    from monitor_colector.taxe_sume import _judetele
    R = []
    with Intern() as I:
        for j in _judetele():
            d = I.json(f"accessinfo/judete/date/{j}/cautare.json", None) or {"r": []}
            R += [(f"{j}/{x[1]}", x[2], x[3], x[0], x[4], x[5]) for x in d["r"]]
    print(len(R), "hotărâri din", len({x[0] for x in R}), "localități")
    for n, a, b, (nr, an) in perechi(R, int((sys.argv[1:] or ["3"])[0])):
        print(n, a, b, f"de exemplu {nr}/{an}")


if __name__ == "__main__":
    main()
