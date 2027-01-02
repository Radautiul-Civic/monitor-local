"""Comparatorul de taxe: din cifrele hotărârilor (surse/taxe/cifre.json și ce s-a citit de atunci) face fișierele paginii /taxe/.

    python -m monitor_colector.taxe_comparator scrie     # pe hosting: judete/taxe-comparator.json și date/<județ>/taxe-cifre.json
    python -m monitor_colector.taxe_comparator local D   # în dosarul D, pentru probă

Regula: o sumă apare doar dacă toate numerele din ea sunt citite din hotărâre sau vin din lege. „Nu am putut citi” nu devine niciodată o valoare."""
import json
import os
import sys
from datetime import date

from .national import JUDETE, al_altei_localitati
from .taxe_an import documente_citite
from .taxe_cifre import sume

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIFRE = os.path.join(RAD, "surse", "taxe", "cifre.json")
NOI = "accessinfo/judete/taxe-citite.json"   # hotărârile citite de rularea zilnică, după ce s-a făcut cifre.json
# rangul I: Legea nr. 351/2001, anexa 1; celelalte municipii au rangul II, orașele III, satele reședință de comună IV
RANG1 = {"bacau/bacau", "brasov/brasov", "braila/braila", "galati/galati", "cluj/cluj-napoca", "constanta/constanta", "dolj/craiova", "iasi/iasi", "bihor/oradea", "prahova/ploiesti", "timis/timisoara"}


# valoarea pe metru pătrat din lege, indexată (casă cu toate instalațiile, rang fără coeficient)
LEGE_V = {2022: 1129, 2023: 1187, 2024: 1351, 2025: 1492}


def alt_an(x, an):
    """Până în 2025, hotărârea votată primăvara era pentru anul următor. Dacă are valoarea legii de anul viitor, nu e a anului `an`."""
    v, z, t = x.get("v"), x.get("z"), LEGE_V.get(int(an) + 1)
    return bool(v and t and abs(v - t) <= 2 and (not z or z >= f"{an}-01-01"))


def rang(j, u):
    return 0 if j == "bucuresti" else 1 if f"{j}/{u['slug']}" in RANG1 else {"municipiu": 2, "oraș": 3}.get(u.get("tip"), 4)


def localitati():
    with open(os.path.join(JUDETE, "index.json"), encoding="utf-8") as f:
        J = json.load(f)["judete"]
    for x in J:
        if x.get("consilii"):
            continue
        with open(os.path.join(JUDETE, x["slug"] + ".json"), encoding="utf-8") as f:
            for u in json.load(f)["uat"]:
                yield x["slug"], u


def aduna(C, rele=None):
    """(rândurile naționale, {județ: {localitate: {an: cifre}}}). rele: documentele care nu sunt hotărârea taxelor (taxe_an.documente_citite)."""
    tara, judete = [], {}
    for j, u in localitati():
        A = C.get(f"{j}/{u['slug']}")
        if not A:
            continue
        A = {an: dict(x) for an, x in A.items() if not alt_an(x, an) and x.get("u") not in (rele or {}) and not al_altei_localitati(x.get("u"), u["slug"], u.get("judet"))}
        for an in ("2026", "2027"):   # cota nu putea scădea (Codul fiscal, art. 457 alin. (1^1)): dacă pare că a scăzut, una dintre ele e citită greșit
            p = next((A[b] for b in sorted(A, reverse=True) if b < an and A[b].get("c")), {})
            if p.get("c") and (A.get(an) or {}).get("c") and A[an]["c"] < p["c"]:
                p.pop("c"), A[an].pop("c")
        r, trecut, ani = rang(j, u), None, {}
        for an in sorted(A, key=int):
            x = A[an]
            y = {k: x[k] for k in ("c", "s", "b", "g", "ad", "u", "nr", "z", "n") if x.get(k) is not None}
            y.update(sume(x, int(an), r, trecut))
            if x.get("m"):
                y["m"] = x["m"]
            if x.get("v"):
                y["v"] = x["v"]
            if an == "2027" and x.get("s") == "da" and not (x.get("z") or "") >= "2026-12-11":   # votată când indexarea era obligatorie: nu e o alegere și poate nu se mai aplică (OUG 52/2026, art. II)
                y["s"] = "vechi"
            if x.get("ref"):
                y["ref"] = x["ref"]
            if set(y) - {"u", "nr", "z", "ref", "ad"}:
                ani[an] = y
            trecut = x if int(an) + 1 in map(int, A) else None
        if not ani:
            continue
        judete.setdefault(j, {})[u["slug"]] = ani
        scurt = {an: [ani[an].get(k) for k in ("casa", "mica", "diesel", "c", "s", "g")] for an in ("2026", "2027") if an in ani and ani[an].get("s") != "vechi"}
        if scurt:
            tara.append([j, u["slug"], u["nume"], {"municipiu": "m", "oraș": "o"}.get(u.get("tip"), "c"), u.get("alegatori") or 0, scurt])
    return tara, judete


def citeste(I=None):
    with open(CIFRE, encoding="utf-8") as f:
        C = json.load(f)
    for k, A in ((I.json(NOI, None) or {}) if I else {}).items():
        if "/" in k:   # „_incercate”: documentele deschise de curând
            C.setdefault(k, {}).update(A)
    with open(os.path.join(os.path.dirname(CIFRE), "verificate.json"), encoding="utf-8") as f:
        for k, A in json.load(f).items():
            if "/" in k:
                C.setdefault(k, {}).update(A)
    return C


def main():
    azi = date.today().isoformat()
    if sys.argv[1] == "local":
        T, J = aduna(citeste(), documente_citite())
        d = sys.argv[2]
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "taxe-comparator.json"), "w", encoding="utf-8") as f:
            json.dump({"la": azi, "L": T}, f, ensure_ascii=False, separators=(",", ":"))
        for j, L in J.items():
            os.makedirs(os.path.join(d, "date", j), exist_ok=True)
            with open(os.path.join(d, "date", j, "taxe-cifre.json"), "w", encoding="utf-8") as f:
                json.dump({"la": azi, "loc": L}, f, ensure_ascii=False, separators=(",", ":"))
    else:
        from .intern_ftp import Intern
        with Intern() as I:
            T, J = aduna(citeste(I), documente_citite(I.json(NOI, None)))
            I.scrie("accessinfo/judete/taxe-comparator.json", {"la": azi, "L": T})
            for j, L in J.items():
                I.scrie(f"accessinfo/judete/date/{j}/taxe-cifre.json", {"la": azi, "loc": L})
    print(len(T), "localități în comparator;", sum(1 for x in T if (x[5].get("2027") or [None])[0]), "cu casa pe 2027,", sum(1 for x in T if (x[5].get("2026") or [None])[0]), "pe 2026;",
          sum(1 for x in T if (x[5].get("2027") or [None] * 2)[1]), "cu mașina pe 2027;", sum(1 for x in T if (x[5].get("2027") or [None] * 5)[4] == "da"), "au adăugat 7,3%,", sum(1 for x in T if (x[5].get("2027") or [None] * 5)[4] == "nu"), "nu")


if __name__ == "__main__":
    main()
