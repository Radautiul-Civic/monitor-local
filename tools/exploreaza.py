"""De ce găsim puține hotărâri pe un site: ce pagini a citit colectorul și ce legături are fiecare. Doar citește.

  python tools/exploreaza.py <lista: consilii-judetene|județ> <slug> [slug ...]
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector import national as n   # noqa: E402

for u in n.lista(sys.argv[1])["uat"]:
    if u["slug"] not in sys.argv[2:]:
        continue
    c = n.Colectare(u)
    vechi = c.ses.html
    P = []

    def html(url, vechi=vechi, P=P):
        r = vechi(url)
        P.append((url, len(r), n.citeste(r, url)))
        return r
    c.ses.html = html
    r = c.ruleaza()
    print("=====", u["nume"], r["stare"], r["pagini_citite"], "pagini, WP", r["wp_documente"], r["hcl_pe_ani"], f"{int(n.time.time() - c.t0)} s; în coadă: {len(c.coada)}")
    for url, k, L in P[:26]:
        d = [x for x in L if n.DOC.search(x[0])]
        print("--", url[:130], k, "car.,", len(L), "legături,", len(d), "documente", dict(Counter(n.R_AN.findall(" ".join(x[1] for x in L))).most_common(4)))
        for x in (d[:3] or [y for y in L if n.re.search("hotar|hcj|consil|sedin|monitor|deliber", n.norm(y[1] + " " + y[0]))][:7]):
            print("      ", x[1][:80], ">", x[0][-110:])
