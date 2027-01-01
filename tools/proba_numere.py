"""Hotărârile cărora numărul li s-a luat din titlu (numar_din_titlu): câteva rânduri din fiecare localitate, cu adresa documentului, ca să se vadă dacă regula a avut dreptate.
   python tools/proba_numere.py cluj/catcau/2026 valcea/barbatesti/2020        jurnalul e public: titlurile care numesc o persoană nu se scriu"""
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.national import numeste_persoana  # noqa: E402

with Intern() as I:
    for a in sys.argv[1:]:
        j, s, an = a.split("/")
        H = [h for h in (I.json(f"accessinfo/judete/date/{j}/loc/{s}.json", None) or {}).get("hcl") or [] if str(h[1]) == an]
        N = sorted(h[0] for h in H)
        print(f"\n== {a}: {len(H)} hotărâri, numerele {N[:1]}-{N[-1:]}; lipsesc până la ultimul: {(N or [0])[-1] - len(set(N))}")
        alt = [(h, m) for h in H for m in [re.search(r"#hcl-(\d+)-\d+$", h[4] or "")] if m]
        print("   rândul din registru și numărul din titlu:", " ".join(f"{m[1]}>{h[0]}" for h, m in alt[:25]))
        for h in random.sample(H, min(4, len(H))):
            print("  ", h[0], h[2], "|", "(numește o persoană)" if numeste_persoana(h[3]) else h[3][:130], "|", (h[4] or "")[-110:])
