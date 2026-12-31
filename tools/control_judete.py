"""Controlul unui județ înainte să poată fi găsit pe Google, pe datele publicate (accessinfo/judete/date/<județ>/).
   python tools/control_judete.py bacau buzau                titlurile afișate ale celor mai noi 30 de hotărâri ale fiecărei localități: resturi de meniu, resturi de număr, goale
   python tools/control_judete.py bacau --documente 10       și 10 documente originale, din 10 localități la întâmplare: numărul și data din document, față de ce arătăm
Jurnalul e public: titlurile care numesc o persoană nu se scriu, doar se numără. Un site care refuză cititorii automați e lăsat în pace și înlocuit cu alt exemplu."""
import argparse
import collections
import json
import os
import random
import re
import subprocess
import sys
from datetime import date

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
from monitor_colector.intern_ftp import Intern  # noqa: E402
from monitor_colector.national import R_SOCIAL, numar_din_titlu, numeste_persoana  # noqa: E402
from monitor_colector.parse import norm  # noqa: E402

SEMNE = [("meniul site-ului", re.compile(r"\bacas[aă]\b|\bfacebook\b|\bcontact\b.*\bcontact\b|\bmeniu\b|cookie", re.I)),
         ("numărul în titlu", re.compile(r"^\W*(h\s?o\s?t|hcl|nr\.?\s*\d)|^(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s+20\d\d", re.I)),
         ("începe cu „a ședinței”", re.compile(r"^a (ședinței|sedintei|consiliului)", re.I)),
         ("litera de la început pierdută", re.compile(r"^(Nfiin|Nsu[sș]|Ntoc|Ntre|Nchi|Nche|Ncad|Ncet|Edin[tț]|Coal|Colar)")),
         ("text stricat", re.compile(r"\ufffd|Ã|Ä|&\w+;|<\w+|\bundefined\b|\bnull\b")),
         ("cuvinte lipite sau adresă", re.compile(r"\w{36,}|https?://|\.(pdf|docx?)\b", re.I))]


def curata(L):
    js = "global.window={};require(%s);const L=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(L.map(x=>window.Titlu.curat(x[0],x[1],x[2]))))" % json.dumps(os.path.join(RAD, "site", "assets", "titlu.js"))
    return json.loads(subprocess.run(["node", "-e", js], input=json.dumps(L), capture_output=True, text=True, check=True).stdout)


def dublat(t):
    """Aceeași bucată de cel puțin patru cuvinte, de două ori: de obicei calea din meniu."""
    c = norm(t).split()
    v = collections.Counter(" ".join(c[i:i + 4]) for i in range(len(c) - 3))
    return any(n > 1 for n in v.values())


def titluri(j, R, azi):
    """R = {localitate: fișa ei}. Ce se vede greșit în titlurile celor mai noi 30 de hotărâri."""
    for s, r in R.items():
        numar_din_titlu(r.get("hcl") or [], lambda x, s=s: print("   de îndreptat |", j, s, "|", x))
    L = [(s, h) for s, r in R.items() for h in (r.get("hcl") or [])[:30]]
    C = curata([[h[3], h[0], h[1]] for _, h in L])
    N, ex = collections.Counter(), collections.defaultdict(list)
    for (s, h), t in zip(L, C):
        N["afișate"] += 1
        if h[2] and h[2] > azi:
            N["dată din viitor"] += 1
            ex["dată din viitor"].append((s, h[0], h[1], h[2]))
        if not t:
            N["fără subiect"] += 1
            continue
        if numeste_persoana(t):
            N["numesc o persoană"] += 1
            N["numesc o persoană, act social"] += bool(R_SOCIAL.search(norm(t)))
            continue
        for k, r in SEMNE:
            if r.search(t):
                N[k] += 1
                ex[k].append((s, h[0], h[1], t[:150]))
        if dublat(t):
            N["text repetat"] += 1
            ex["text repetat"].append((s, h[0], h[1], t[:220]))
    print(f"\n== {j}: {len(R)} localități cu hotărâri;", "; ".join(f"{k}: {v}" for k, v in N.most_common()), flush=True)
    for k, x in ex.items():
        random.shuffle(x)
        for y in x[:12]:
            print(f"   [{k}]", *y, sep=" | ")


def documente(j, R, cate):
    from monitor_colector.subiecte import Cititor, Refuz
    S, bune, rele, nesig, refuz = [s for s, r in R.items() if any(h[2] and h[4] for h in (r.get("hcl") or [])[:15])], 0, 0, 0, 0
    random.shuffle(S)
    for s in S:
        if bune + rele >= cate or refuz >= 25:   # o mașină refuzată peste tot nu insistă
            break
        h = random.choice([h for h in R[s]["hcl"][:15] if h[2] and h[4]])
        try:
            e = Cititor().hotararea([h[0], h[1], None, h[3], h[4]], R[s].get("nume") or "")
        except Refuz as x:
            refuz += 1
            print("   refuzat, sărit |", s, "|", x)
            continue
        except Exception as x:   # noqa: BLE001 - un document care nu se deschide nu spune nimic despre datele noastre
            print("   nu se deschide |", s, "|", type(x).__name__)
            continue
        if e["s"] in ("fara", "stricat") and not e.get("z"):
            nesig += 1
            print("   nu se poate citi antetul |", s, h[0], h[1])
            continue
        rau = e["s"] == "alt" or bool(e.get("z")) and e["z"] != h[2]
        bune, rele = bune + (not rau), rele + rau
        print("   RĂU |" if rau else "   bine |", s, f"| {h[0]}/{h[1]} din {h[2]} | în document: {e['s']}, data {e.get('z')} |", h[4] if rau else "", flush=True)
    print(f"== {j}, documente: {bune} bune, {rele} de văzut, {nesig} cu antetul de necitit", flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("judete", nargs="+")
    a.add_argument("--documente", type=int, default=0)
    a = a.parse_args()
    for j in a.judete:
        with Intern() as I:
            d = I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}
            U = [u for u in d.get("uat") or [] if u.get("hcl")]
            R = {u["slug"]: I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) or {} for u in U}
        titluri(j, R, date.today().isoformat())
        if a.documente:
            documente(j, R, a.documente)


if __name__ == "__main__":
    main()
