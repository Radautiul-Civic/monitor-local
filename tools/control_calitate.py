"""Controlul datelor strânse pe județe: ce arată suspect și un eșantion de citit cu ochiul. Doar citește (prin https).

  python tools/control_calitate.py [județ ...]      implicit: consilii-judetene și toate județele cu date
"""
import random
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import requests

B = "https://monitor.accessinfo.ro/judete/"
S = requests.Session()
S.headers["User-Agent"] = "MonitorLocal/1.0 (+https://monitor.accessinfo.ro)"
AZI, AN = date.today().isoformat(), date.today().year


def ia(c):
    for i in range(3):
        try:
            r = S.get(B + c, timeout=40)
            return r.json() if r.status_code == 200 else None
        except (requests.RequestException, ValueError):
            time.sleep(5 * (i + 1))
    return None


def probleme(r):
    H, P = r.get("hcl") or [], []
    if not H:
        return P
    n = len(H)
    f = sum(1 for x in H if x[2] and x[2] > AZI)
    alt = sum(1 for x in H if x[2] and x[1] and int(x[2][:4]) != x[1])
    fara = sum(1 for x in H if not x[2])
    scurt = sum(1 for x in H if len(re.sub(r"[\W\d]+", "", x[3] or "")) < 12)
    mari = sum(1 for x in H if x[0] > 900)
    t, c = Counter(re.sub(r"\d+", "#", x[3] or "").strip().lower() for x in H).most_common(1)[0]
    if f: P.append(f"{f} cu dată viitoare")
    if alt > max(2, n * .03): P.append(f"{alt} cu anul diferit de dată")
    if fara > n * .7: P.append(f"{fara}/{n} fără dată")
    if scurt > n * .5: P.append(f"{scurt}/{n} fără titlu propriu-zis")
    if mari > 5: P.append(f"{mari} cu numărul peste 900")
    if c > max(15, n * .3) and len(t) > 25: P.append(f"{c} cu același titlu: {t[:70]}")
    return P


def main():
    idx = ia("index.json")
    if not idx:
        print("hostingul nu răspunde acestui server")
        return
    J = sys.argv[1:] or ["consilii-judetene"] + [k for k, v in idx["judete"].items() if v.get("actualizat") and k != "consilii-judetene"]
    random.seed(22)
    for j in J:
        d = ia(j + "/date/judet.json")
        if not d:
            print("==", j, "lipsește")
            continue
        U = d["uat"]
        cu = [u for u in U if u.get("hcl") and not u.get("inrolat")]
        with ThreadPoolExecutor(3) as ex:
            R = dict(zip([u["slug"] for u in cu], ex.map(lambda u: ia(f"{j}/date/loc/{u['slug']}.json"), cu)))
        print(f"== {j}: {len(U)} localități, {sum(1 for u in U if u.get('site'))} cu site, {len(cu)} cu hotărâri, {sum(1 for u in U if u.get('refuz'))} refuză; scor sub 30:",
              ", ".join(f"{u['nume']} {u['scor']}" for u in U if u.get("scor") is not None and u["scor"] < 30)[:300] or "-")
        for u in cu:
            r = R.get(u["slug"])
            p = probleme(r) if r else ["fișierul lipsește"]
            if p:
                print(f"   ! {u['nume']} ({u['hcl']}): " + "; ".join(p))
        if j == "consilii-judetene":
            for u in U:
                h = ((R.get(u["slug"]) or {}).get("hcl") or [])
                print(f"   {u['nume']}: {len(h)} | scor {u.get('scor')} | {'refuză' if u.get('refuz') else ''}", (R.get(u["slug"]) or {}).get("hcl_pe_ani") or "", "|", h[0][2:4] if h else "")
        for u in random.sample(cu, min(5 if j != "consilii-judetene" else 0, len(cu))):
            h = (R.get(u["slug"]) or {}).get("hcl") or []
            if h:
                x = random.choice(h)
                print("   ·", u["nume"], x[0], x[1], x[2], (x[3] or "")[:110])


if __name__ == "__main__":
    main()
