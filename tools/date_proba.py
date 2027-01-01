"""Datele publicate ale câtorva localități, adunate într-un dosar, ca paginile să poată fi lucrate și probate fără hosting.
   python tools/date_proba.py DOSAR suceava/salcea cluj/turda ...      doar ce se vede și pe site (accessinfo/judete, accessinfo/finantari, accessinfo/uat/index.json)"""
import os
import sys

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAD)
JUDET = ("judet", "noutati", "consilii", "bani", "taxe", "propuneri", "vreme", "vecini", "stiri/judet")
TARA = ("judete/azi", "judete/localitati", "judete/teme", "judete/taxe", "judete/propuneri", "judete/date/index", "judete/judete", "judete/consilii", "uat/index", "clasament/index")


def fisiere(L):
    """Căile citite pentru localitățile cerute, fără repetări."""
    out = [f"accessinfo/{x}.json" for x in TARA]
    for x in L:
        j, _, s = x.partition("/")
        b = f"accessinfo/judete/date/{j}"
        out += [f"{b}/{n}.json" for n in JUDET] + [f"accessinfo/clasament/{j}.json", f"accessinfo/judete/date/consilii-judetene/loc/{j}.json", "accessinfo/judete/date/consilii-judetene/judet.json"]
        if s:
            out += [f"{b}/loc/{s}.json", f"{b}/stiri/{s}.json", f"{b}/bani/{s}.json"]
    return list(dict.fromkeys(out))


def main(dosar, L):
    from monitor_colector.intern_ftp import Intern
    with Intern() as I:
        for p in fisiere(L):
            b = I.citeste(p)
            print("da " if b else "nu ", p, len(b or b""))
            if b:
                os.makedirs(os.path.dirname(os.path.join(dosar, p)), exist_ok=True)
                with open(os.path.join(dosar, p), "wb") as f:
                    f.write(b)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
