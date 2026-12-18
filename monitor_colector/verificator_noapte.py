"""Verificatorul de transparență, noaptea: scorul UAT-urilor înrolate și corecțiile trimise de cetățeni.

    python -m monitor_colector.verificator_noapte urca <dosar>     # rapoartele din tools/verifica_site.js --toate
    python -m monitor_colector.verificator_noapte corectii         # rezumatul corecțiilor (Markdown, în jurnal)

`urca` scrie, pentru fiecare UAT, în intern/uat/<slug>/date/ (și în accessinfo/uat/<slug>/date/ dacă adresa cere
parola): transparenta.json (ultimul raport, cu dovezile) și transparenta-istoric.json (un rând pe zi: scor, notă,
câte găsite / vechi / lipsă). Pagina monitor.accessinfo.ro arată istoricul, iar verifica/?uat=<slug> raportul.

`corectii` citește verificator-date/corectii/*.jsonl (scrise de corectii.php) și arată, pe fiecare obligație, de
câte ori și pe ce site-uri a greșit scanarea: de acolo se reglează regulile din obligatii.json.
"""
import json
import os
import sys
from collections import defaultdict

from .uat_intern import RADACINA

ISTORIC_MAX = 400


def rezumat(r):
    n = r.get("numar") or {}
    return {"data": r.get("data"), "scor": r.get("scor"), "nota": r.get("nota"), "versiune": r.get("versiune"),
            "pagini": r.get("pagini"), "incredere": r.get("incredere"),
            "gasit": n.get("gasit", 0), "vechi": n.get("vechi", 0), "partial": n.get("partial", 0), "negasit": n.get("negasit", 0)}


def istoric_nou(vechi, r):
    """Istoricul cu raportul de azi (o singură intrare pe zi, ultima câștigă), cel mult ISTORIC_MAX zile."""
    vechi = [x for x in (vechi or []) if isinstance(x, dict) and x.get("data") != r.get("data")]
    return sorted(vechi + [rezumat(r)], key=lambda x: x.get("data") or "")[-ISTORIC_MAX:]


def urca(dosar):
    from .intern_ftp import Intern
    with open(os.path.join(RADACINA, "surse", "uat", "uat.json"), encoding="utf-8") as f:
        uat = json.load(f)["uat"]
    baze = ["intern/uat", "accessinfo/uat"]   # monitor.accessinfo.ro e public din 18.12.2026
    linii = ["| UAT | Scor | Nota | Găsit | Vechi | Nu am găsit |", "|---|---|---|---|---|---|"]
    with Intern() as I:
        for u in uat:
            cale = os.path.join(dosar, f"{u['slug']}.json")
            if not os.path.isfile(cale):
                linii.append(f"| {u['nume']} | - | - | - | - | scanarea a eșuat |")
                continue
            with open(cale, encoding="utf-8") as f:
                r = json.load(f)
            r.pop("itemi", None)
            for b in baze:
                p = f"{b}/{u['slug']}/date"
                I.scrie(f"{p}/transparenta.json", r)
                I.scrie(f"{p}/transparenta-istoric.json", istoric_nou(I.json(f"{p}/transparenta-istoric.json", []), r))
            s = rezumat(r)
            linii.append(f"| {u['nume']} | {s['scor']} | {s['nota']} | {s['gasit']} | {s['vechi']} | {s['negasit']} |")
    print("## Scorul de transparență, noaptea\n\nUrcat în: " + ", ".join(baze) + "\n\n" + "\n".join(linii) + "\n")


def agrega(randuri):
    """Pe obligație: câte corecții, în ce sens (automat -> corectat), pe ce site-uri, cu linkurile date de cetățeni."""
    pe = defaultdict(lambda: {"total": 0, "sens": defaultdict(int), "site": set(), "unde": []})
    for r in randuri:
        for i, c in (r.get("corectii") or {}).items():
            a = pe[i]
            a["total"] += 1
            a["sens"][f"{c.get('automat')} -> {c.get('corectat')}"] += 1
            a["site"].add(r.get("site") or "?")
            if c.get("unde") and len(a["unde"]) < 3:
                a["unde"].append(c["unde"])
    return dict(sorted(pe.items(), key=lambda kv: -kv[1]["total"]))


def corectii():
    from .intern_ftp import Intern
    randuri = []
    with Intern() as I:
        for f in sorted(I.lista("verificator-date/corectii") or []):
            if not f.endswith(".jsonl"):
                continue
            b = I.citeste(f"verificator-date/corectii/{f}") or b""
            for linie in b.decode("utf-8", "replace").splitlines():
                try:
                    randuri.append(json.loads(linie))
                except ValueError:
                    pass
    if not randuri:
        print("## Corecțiile cetățenilor\n\nNicio corecție primită încă.\n")
        return
    L = [f"## Corecțiile cetățenilor\n\n{len(randuri)} trimiteri, de pe {len({r.get('site') for r in randuri})} site-uri.\n",
         "| Obligația | Corecții | Sens | Site-uri | Exemple |", "|---|---|---|---|---|"]
    for i, a in agrega(randuri).items():
        sens = ", ".join(f"{k}: {v}" for k, v in sorted(a["sens"].items(), key=lambda kv: -kv[1]))
        L.append(f"| {i} | {a['total']} | {sens} | {', '.join(sorted(a['site']))[:200]} | {' '.join(a['unde'])[:300]} |")
    print("\n".join(L) + "\n")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "urca":
        urca(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "corectii":
        corectii()
    else:
        sys.exit("folosire: python -m monitor_colector.verificator_noapte urca <dosar> | corectii")
