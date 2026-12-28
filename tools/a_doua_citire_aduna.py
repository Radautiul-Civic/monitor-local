"""Adună rezultatele din a_doua_citire.js într-un singur fișier, fără titluri sau adrese care numesc persoane (ramura e publică)."""
import json
import os
import re
import sys
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.ascunde import ascunde  # noqa: E402
from monitor_colector.national import numeste_persoana  # noqa: E402

R_AN = re.compile(r"(?<!\d)(20[12]\d)(?!\d)")
o = {}
for f in sorted(os.listdir(sys.argv[1])):
    with open(os.path.join(sys.argv[1], f), encoding="utf-8") as h:
        d = json.load(h)
    T = {}
    for k, L in (d.get("teme") or {}).items():
        ani, R = {}, []
        for t, u, pe, direct in L:
            for a in set(R_AN.findall(t + " " + unquote(u))):
                ani[a] = ani.get(a, 0) + 1
            cale = unquote(u.split("//", 1)[-1])
            if numeste_persoana(t) or numeste_persoana(re.sub(r"[-_/.%+]+", " ", cale)):
                t, u = "[nume ascuns] " + " ".join(sorted(set(R_AN.findall(t + cale)))), ""
            R.append([ascunde(t), u, pe if not numeste_persoana(pe or "") else "", direct])
        R.sort(key=lambda r: (-r[3], -max([int(a) for a in R_AN.findall(r[0] + unquote(r[1]))] or [0])))
        T[k] = {"n": len(L), "directe": sum(r[3] for r in R), "ani": ani, "l": R[: 15 if k in ("hcl", "dispozitii", "registre", "proiecte") else 700 if k == "larg" else 45]}
    d["teme"] = T
    d["emailuri"] = [e for e, n in d.get("emailuri") or [] if re.search(r"primar|comuna|contact|registrat|secretar|office|oras|relatii|informatii|petitii", e) or e.split("@")[-1] in (d.get("site") or "")]
    o[d["slug"]] = d
with open(sys.argv[2], "w", encoding="utf-8") as h:
    json.dump(o, h, ensure_ascii=False)
print(len(o), "localități")
