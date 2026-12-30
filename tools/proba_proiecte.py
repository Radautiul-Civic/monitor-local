"""„Ce poți influența acum”: proiectele recente din datele publicate ale tuturor localităților, pentru proba regulilor (monitor_colector/propuneri.py).
   python tools/proba_proiecte.py   scrie în jurnal câte un rând JSON pentru fiecare localitate cu proiecte din ultimele 90 de zile ori cu ședință anunțată
Doar date publice, deja aflate pe site, fără proiectele care numesc o persoană; nu deschide niciun site."""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.national import CONSILII, numeste_persoana  # noqa: E402

AZI = date.today().isoformat()
DE_LA = (date.today() - timedelta(days=90)).isoformat()
LUNI = [(date.today().replace(day=1) - timedelta(days=30 * i)).strftime("%Y/%m") for i in range(3)]


def judetul(j):
    out = {}
    with Intern() as I:
        J = I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {"uat": []}
        for u in J["uat"]:
            if not (u.get("proiecte") or u.get("inrolat")):
                continue
            r = I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) or {}
            P = [p for p in r.get("proiecte") or [] if not numeste_persoana(p[1] or "")]
            x = {"act": r.get("actualizat"), "u": max((h[2] for h in r.get("hcl") or [] if h[2]), default=None), "n": len(P), "fara": sum(1 for p in P if not p[0]),
                 "sed": [s for s in r.get("sedinte") or [] if s[0] >= AZI], "p": [[p[0], (p[1] or "")[:300], p[2]] for p in P if p[0] and p[0] >= DE_LA or not p[0] and any(m in p[2] for m in LUNI)][:25]}
            if u.get("inrolat"):
                d = I.json(("date" if u["inrolat"] == "radauti" else f"accessinfo/uat/{u['inrolat']}/date") + "/sedinte.json", None) or {}
                x["cons"] = [{k: c.get(k) for k in ("titlu", "postat", "pagina", "pdf", "termen", "termen_din", "email", "deschis", "adoptat") if c.get(k)} for c in d.get("consultare") or [] if not numeste_persoana(c.get("titlu") or "")][:25]
                x["urm"] = [{k: c.get(k) for k in ("data", "ora", "titlu", "pagina") if c.get(k)} for c in d.get("urmatoare") or []]
            if x["p"] or x["sed"] or x.get("cons") or x.get("urm"):
                out[f"{j}/{u['slug']}"] = x
    print(j, len(out), flush=True)
    return out


def main():
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"] if j["slug"] != CONSILII]
    with ThreadPoolExecutor(3) as ex:
        for T in ex.map(judetul, L):
            for k, x in T.items():
                print("@@" + re.sub(r"[\x00-\x1f]", " ", json.dumps([k, x], ensure_ascii=False, separators=(",", ":"))))


if __name__ == "__main__":
    main()
