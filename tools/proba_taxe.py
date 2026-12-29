"""„Taxele pe anul următor”: rândurile despre taxe din datele publicate ale tuturor localităților, pentru proba regulilor (monitor_colector/taxe_an.py).
   python tools/proba_taxe.py   scrie în jurnal câte un rând JSON pentru fiecare localitate, cu hotărârile și proiectele despre taxe din ultimii doi ani
Doar date publice, deja aflate pe site, fără actele care numesc o persoană; nu deschide niciun site."""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.national import numeste_persoana  # noqa: E402
from monitor_colector.parse import norm  # noqa: E402

R = re.compile(r"\btax|impozit")


def judetul(j):
    out, an = {}, date.today().year
    with Intern() as I:
        J = I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {"uat": []}
        for u in J["uat"]:
            x = {"nume": u["nume"], "tip": u.get("tip"), "alegatori": u.get("alegatori"), "ani": u.get("ani") or {}, "ultima": u.get("ultima"), "inrolat": u.get("inrolat")}
            r = I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) if u.get("hcl") or u.get("proiecte") or u.get("pv") or u.get("inrolat") else None
            if r:
                x.update(stare=r.get("stare"), registru=r.get("registru"), site=r.get("site"), actualizat=r.get("actualizat"), hcl=[h for h in r.get("hcl") or [] if h[1] >= an - 1 and R.search(norm(h[3] + " " + (h[4] or "")))],
                         proiecte=[p for p in r.get("proiecte") or [] if R.search(norm((p[1] or "") + " " + (p[2] or "")))])
            if u.get("inrolat"):
                b = "date" if u["inrolat"] == "radauti" else f"accessinfo/uat/{u['inrolat']}/date"
                L = I.json(f"{b}/liste.json", None) or {}
                x["liste"] = {"chei": {k: len(v) for k, v in L.items() if isinstance(v, list)}, "hcl": [h for h in L.get("hcl") or [] if (h.get("an") or 0) >= an - 1 and R.search(norm(h.get("titlu") or ""))],
                              "proiecte": [p for p in L.get("proiecte") or [] if R.search(norm(p.get("titlu") or ""))]}
            out[f"{j}/{u['slug']}"] = x
    print(j, len(out), flush=True)
    return out


def fara_nume(x):
    """Rândul unei localități fără actele care numesc o persoană (jurnalul e public)."""
    x = dict(x, hcl=[h for h in x.get("hcl") or [] if not numeste_persoana(h[3])], proiecte=[p for p in x.get("proiecte") or [] if not numeste_persoana(p[1] or "")])
    if x.get("liste"):
        x["liste"] = dict(x["liste"], **{c: [{k: h.get(k) for k in ("nr", "an", "data", "postat", "titlu", "pagina", "pdf") if h.get(k)} for h in x["liste"][c] if not numeste_persoana(h.get("titlu") or "")] for c in ("hcl", "proiecte")})
    return x


def main():
    with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"] if not j.get("consilii")]
    with ThreadPoolExecutor(3) as ex:
        for T in ex.map(judetul, L):
            for k, x in T.items():
                print("@@" + json.dumps([k, fara_nume(x)], ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
