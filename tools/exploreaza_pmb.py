"""Ce oferă pmb.ro prin adresa ei publică (apiv2.pmb.ro): meniul întreg și capul paginilor utile monitorului. Doar citește."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.national import Sesiune, citeste   # noqa: E402

S = Sesiune(delay=0.4)
A = "https://apiv2.pmb.ro/api/"


def ia(c, baza=A):
    r = S.s.get(c if c.startswith("http") else baza + c, timeout=60)
    try:
        return r.json()
    except ValueError:
        return f"{r.status_code} {r.text[:120]}"


def meniu(x, n=0):
    if isinstance(x, list):
        for y in x:
            meniu(y, n)
    elif isinstance(x, dict):
        t, u = x.get("title") or x.get("name"), x.get("url") or x.get("link") or x.get("slug")
        if t:
            print("M", "  " * n + str(t)[:70], ">", str(u)[:110])
        for v in x.values():
            if isinstance(v, (list, dict)):
                meniu(v, n + 1)


if len(sys.argv) < 2:
    meniu(ia("get-menu"))
for p in sys.argv[1:] or ["ordinea-de-zi", "mof-3-1", "mof-3-2", "mof-4-1", "mof-6-4", "mof-6-6", "mof-6-7", "mof-6-8", "mof-5-1", "proiecte-in-consultare", "sedinte-de-dezbatere-publica",
                          "programul-sedintelor-comisiilor-de-specialitate", "lista-consilieri-generali", "comisiile-de-specialitate-ale-consiliului-general-al-municipiului-bucuresti", "declaratii-de-avere"]:
    d = ia(p if p.startswith("http") else "menu-page/" + p)
    b = d.get("body") if isinstance(d, dict) else None
    if not b:
        print("=====", p, "->", json.dumps(d, ensure_ascii=False)[:700])
        continue
    L = citeste(b, "https://www.pmb.ro/")
    print("=====", p, "|", d.get("title"), "|", len(b), "car.,", len(L), "legături")
    for x in L[:7] + L[len(L) // 2:len(L) // 2 + 3]:
        print("   ", repr(x[1][:130]), "| t:", x[2][:50], "| r:", x[3][:90], ">", x[0][-110:])
    if len(L) < 5:
        print("    TEXT", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", b))[:600])
