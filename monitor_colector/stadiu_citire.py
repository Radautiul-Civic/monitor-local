"""Tabloul de bord „Stadiul citirii” (monitor.accessinfo.ro/intern/stadiu/, cu parolă; cerut de Luca la 1.01.2027): la fiecare localitate, ce am citit și,
unde nu avem nimic, de ce. Se scrie după fiecare colectare (judete.yml, judete-reluare.yml):  python -m monitor_colector.stadiu_citire"""
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from .national import AN_VAZUT, JUDETE

# codul motivului -> (titlul, explicația, ce urmează)
MOTIVE = {
    "gol": ("Site citit, dar fără hotărâri găsite", "Site-ul s-a deschis, dar nu am găsit lista hotărârilor: ori e pusă într-o formă pe care nu o citim încă, ori chiar lipsește.", "Ce urmează: lucrăm noi la citire"),
    "platforma": ("Pe o platformă care interzice citirea automată", "Hotărârile sunt pe emol.ro, citymanager.online sau o aplicație la fel. Nu ocolim interdicția; pagina localității duce la platformă.", "Ce urmează: acordul platformelor, cerut doar dacă hotărăște Luca"),
    "cheie": ("Pe o platformă care cere dovada că ești om", "softpublic.ro, folosit de multe comune din Vrancea, verifică dacă vizitatorul e om. Nu ocolim verificarea.", "Ce urmează: acordul platformei sau al primăriilor"),
    "fara_numar": ("Publicate fără număr și dată", "Pe mol.edigitalizare.ro documentele apar doar cu titlul, fără numărul și data hotărârii. Pagina localității duce la registru.", "Ține de primărie"),
    "fara_site": ("Fără site oficial găsit", "Nu știm adresa site-ului primăriei. Dacă o afli, localitatea poate fi citită.", "Ce urmează: adresa, de la cineva care o știe"),
    "tacut": ("Site-ul refuză sau nu răspunde", "Serverul primăriei respinge cererile noastre sau nu răspunde la timp. Se reîncearcă în fiecare săptămână.", "Ce urmează: reîncercăm singuri"),
    "js": ("Site-ul merge doar cu JavaScript", "Prima pagină vine goală și se umple abia în browser. Colectorul nostru nu o poate citi încă.", "Ce urmează: lucrăm noi la citire"),
    "robot": ("Protecție anti-robot sau robots.txt", "Site-ul cere dovada că ești om ori interzice roboții. Nu ocolim.", "Ține de primărie"),
    "necitit": ("Încă necitit", "Adresa e nouă în listă; intră la următoarea citire.", "Ce urmează: citirea săptămânală"),
    "altele": ("Alt motiv", "Motivul e scris în dreptul localității.", "Ce urmează: verificăm noi"),
}
# totalurile știute dinainte de tablou (docs/PLAN.md): cu hotărâri, cu hotărâri din anul văzut
ISTORIC = {"2026-12-31": [2421, 1720], "2027-01-01": [2428, 1730]}


def motiv(stare):
    """(codul motivului, platforma) din starea scrisă de colector în fișa localității."""
    s = stare or ""
    m = re.search(r"publicate pe (\S+?), (care nu permite|care își arată|care cere dovada|unde lista)", s)
    if m:
        return {"care nu permite": "platforma", "unde lista": "fara_numar"}.get(m.group(2), "fara_numar" if "edigitalizare" in m.group(1) else "cheie"), m.group(1)
    for k, c in (("fără site", "fara_site"), ("anti-robot", "robot"), ("robots", "robot"), ("nu a răspuns", "tacut"), ("JavaScript", "js"), ("necitit", "necitit")):
        if k in s:
            return c, ""
    return ("gol", "") if s == "ok" else ("necitit", "") if not s else ("altele", s[:90])


def randul(u, fisa=None):
    """O localitate: [slug, nume, tip, site, hotărâri, din anul văzut, ultima, citit la, motiv, detaliu, pagini deschise]. Motivul, doar unde nu avem nimic."""
    n, an = u.get("hcl") or 0, (u.get("ani") or {}).get(str(AN_VAZUT)) or 0
    c, d = ("", "") if n else motiv((fisa or {}).get("stare") or ("" if u.get("site") else "fără site"))
    return [u["slug"], u["nume"], u.get("tip") or "", u.get("site") or "", n, an, u.get("ultima") or "", u.get("actualizat") or "", c, d, (fisa or {}).get("pagini_citite") or 0]


def totaluri(judete):
    L = [x for j in judete.values() for x in j["uat"]]
    return {"localitati": len(L), "la_zi": sum(1 for x in L if x[5]), "in_urma": sum(1 for x in L if x[4] and not x[5]), "nimic": sum(1 for x in L if not x[4]),
            "motive": dict(Counter(x[8] for x in L if x[8]).most_common())}


def aduna(I_, L):
    def judet(j):
        with I_() as I:
            d = I.json(f"accessinfo/judete/date/{j['slug']}/judet.json", None) or {}
            U = [randul(u, None if u.get("hcl") else I.json(f"accessinfo/judete/date/{j['slug']}/loc/{u['slug']}.json", None)) for u in d.get("uat") or []]
            return j["slug"], {"nume": j["nume"], "citit": d.get("actualizat") or "", "uat": U}
    with ThreadPoolExecutor(3) as ex:
        return dict(ex.map(judet, L))


def istoric(vechi, t, azi):
    """Totalul fiecărei zile, ultimele 120 de zile."""
    h = dict(ISTORIC, **(vechi or {}))
    h[azi] = [t["la_zi"] + t["in_urma"], t["la_zi"]]
    return dict(sorted(h.items())[-120:])


def main():
    from .intern_ftp import Intern
    from .uat_intern import INTERN_AI, intern_ai_protejat
    with open(os.path.join(JUDETE, "index.json"), encoding="utf-8") as f:
        L = json.load(f)["judete"]
    D = aduna(Intern, L)
    CJ = D.pop("consilii-judetene", None)
    if sum(len(j["uat"]) for j in D.values()) < 3000:   # hostingul nu a răspuns la unele județe: rămâne tabloul de dinainte
        print("::warning::stadiu: lipsesc județe, nu scriu nimic")
        return 1
    t, azi = totaluri(D), date.today().isoformat()
    print("stadiu:", t)
    if not intern_ai_protejat():
        print("::warning::zona internă nu cere parola: nu scriu nimic")
        return 1
    with Intern() as I:
        v = I.json(f"{INTERN_AI}/stadiu/stadiu.json", None) or {}
        I.scrie(f"{INTERN_AI}/stadiu/stadiu.json", {"actualizat": azi, "an": AN_VAZUT, "total": t, "istoric": istoric(v.get("istoric"), t, azi), "motive": MOTIVE, "judete": D, "consilii": CJ})
    return 0


if __name__ == "__main__":
    sys.exit(main())
