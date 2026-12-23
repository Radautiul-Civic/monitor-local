"""Numele instituției pentru fiecare CUI dat, din transparenta.eu (Ministerul Finanțelor). Doar citește.

  python tools/verifica_cui.py 4244148 ...      # ce instituție are CUI-ul
  python tools/verifica_cui.py municipii        # caută CUI-ul fiecărui municipiu, după nume, apoi îl verifică după județ
"""
import glob
import json
import os
import sys
import time

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
import requests   # noqa: E402

from monitor_colector import buget, config   # noqa: E402
from monitor_colector.parse import norm   # noqa: E402

Q = "query C($q: String!) { searchEntities(q: $q, isUat: true, limit: 20) { hits { title cuis docType } } }"


def cere(q, v):
    for i in range(3):
        try:
            return requests.post(buget.URL, json={"query": q, "variables": v}, headers={"User-Agent": config.USER_AGENT}, timeout=60).json().get("data") or {}
        except (requests.RequestException, ValueError):
            time.sleep(10 * (i + 1))
    return {}


def entitate(c):
    e = cere(buget.Q_ENTITATE, {"cui": c}).get("entity") or {}
    t = e.get("territory") or {}
    return (e.get("organization") or {}).get("name"), t.get("name"), t.get("countyName"), t.get("population"), (e.get("budget") or {}).get("latestYear")


def simplu(x):
    return norm(x or "").replace("-", " ").strip()


if sys.argv[1:2] == ["municipii"]:
    for f in sorted(glob.glob(os.path.join(RAD, "surse", "judete", "*.json"))):
        D = json.load(open(f, encoding="utf-8"))
        for u in D.get("uat") or []:
            if u.get("tip") != "municipiu":
                continue
            bune, vazute = [], []
            for h in cere(Q, {"q": "municipiul " + u["nume"]}).get("searchEntities", {}).get("hits") or []:
                for c in (h.get("cuis") or [])[:2]:
                    if simplu(u["nume"]).split()[0] not in simplu(h.get("title")):
                        continue
                    time.sleep(0.3)
                    e = entitate(c)
                    vazute.append((c,) + e)
                    if simplu(u["nume"]) in simplu(e[1] or e[0]) and simplu(u["judet"]) in simplu(e[2]) and "municipiul" in simplu(e[0]):
                        bune.append((c,) + e)
            print("CUI", u["slug"], "|", u["judet"], "|", bune[0] if len(bune) == 1 else f"nesigur: {bune or vazute[:4]}", flush=True)
            time.sleep(0.4)
else:
    for c in sys.argv[1:]:
        print(c, "|", " | ".join(str(x) for x in entitate(c)))
        time.sleep(1)
