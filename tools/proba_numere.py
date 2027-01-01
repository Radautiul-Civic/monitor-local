"""Hotărârile cărora numărul li s-a luat din titlu (numar_din_titlu): câteva rânduri din fiecare localitate, cu adresa documentului, ca să se vadă dacă regula a avut dreptate.
   python tools/proba_numere.py cluj/catcau/2026 valcea/barbatesti/2020        jurnalul e public: titlurile care numesc o persoană nu se scriu
   python tools/proba_numere.py mutate olt valcea        ce ar schimba acum regula anului (indreapta) în județele numite, fără să scrie nimic"""
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.national import indreapta, numeste_persoana  # noqa: E402



def mutate(I, judete):
    for j in judete:
        U, tot = (I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}).get("uat") or [], 0
        for u in U:
            r = (I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) or {}) if u.get("hcl") else {}
            if not r.get("hcl"):
                continue
            n = indreapta(r)
            A, B = {(h[1], h[0]): h for h in r["hcl"]}, {(h[1], h[0]) for h in n["hcl"]}
            ies, L = [k for k in A if k not in B], []
            for a, nr in ies:
                h = A[a, nr]
                L.append(f"{nr}/{a} -> {nr}/{a - 1 if (a - 1, nr) in B else '-'} | {h[2]} | {'(numește o persoană)' if numeste_persoana(h[3]) else h[3][:120] + ' | ' + (h[4] or '')[-70:]}")
            tot += len(ies)
            if L:
                print(f"\n== {j}/{u['slug']}: {len(L)} din {len(A)}", *L[:6], *(["..."] + L[-2:] if len(L) > 8 else L[6:]), sep="\n   ")
        print("##", j, tot, flush=True)


with Intern() as I:
    if sys.argv[1:2] == ["mutate"]:
        mutate(I, sys.argv[2:])
        sys.exit()
    for a in sys.argv[1:]:
        j, s, an = a.split("/")
        H = [h for h in (I.json(f"accessinfo/judete/date/{j}/loc/{s}.json", None) or {}).get("hcl") or [] if str(h[1]) == an]
        N = sorted(h[0] for h in H)
        print(f"\n== {a}: {len(H)} hotărâri, numerele {N[:1]}-{N[-1:]}; lipsesc până la ultimul: {(N or [0])[-1] - len(set(N))}")
        alt = [(h, m) for h in H for m in [re.search(r"#hcl-(\d+)-\d+$", h[4] or "")] if m]
        print("   rândul din registru și numărul din titlu:", " ".join(f"{m[1]}>{h[0]}" for h, m in alt[:25]))
        for h in sorted(H, key=lambda h: -h[0])[:8] + random.sample(H, min(4, len(H))):   # numerele cele mai mari, apoi câteva la întâmplare
            print("  ", h[0], h[2], "|", "(numește o persoană)" if numeste_persoana(h[3]) else h[3][:130] + " | " + (h[4] or "")[-110:])
