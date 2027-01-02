"""Nota de transparență, din nou, doar pentru localitățile unde verificatorul nu văzuse destul: fără notă, cu nota sub un prag sau cu puține pagini citite.
   python tools/reia_note.py alege 1/8 reia valcea cluj          listele părții 1 din 8: reia/valcea.json ... (se citesc cu tools/verifica_site.js --lista)
   python tools/reia_note.py urca rapoarte                       rapoartele din rapoarte/<județ>/<localitate>.json intră în clasament (pe hosting)
Se pornește după ce verificatorul a învățat o formă nouă de site (fluxul „Transparența - notele recitite”); restul țării se înnoiește la rândul săptămânal."""
import json
import os
import re
import sys

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAD, os.path.join(RAD, "tools")]
PRAG, PAGINI = 50, 25


def lista(j):
    with open(os.path.join(RAD, "surse", "judete", j + ".json"), encoding="utf-8") as f:
        return json.load(f)


def de_recitit(C, L, prag=PRAG, pagini=PAGINI):
    """Localitățile cu site ale căror note nu sunt sigure. Cele pe care robots.txt ne oprește să le citim rămân în pace."""
    D = {x["slug"]: x for x in (C or {}).get("uat") or []}
    out = []
    for u in L:
        x = D.get(u["slug"]) or {}
        if u.get("site") and "robots.txt" not in (x.get("eroare") or "") and ("scor" not in x or x["scor"] < prag or (x.get("pagini") or 0) < pagini):
            out.append(u)
    return out


def alege(parte, dosar, judete):
    from monitor_colector.intern_ftp import Intern
    k, n = map(int, parte.split("/"))
    os.makedirs(dosar, exist_ok=True)
    i = 0
    with Intern() as I:
        for j in judete:
            L = lista(j)
            U = de_recitit(I.json(f"accessinfo/clasament/{j}.json", None), L["uat"])
            ale_mele = [u for q, u in enumerate(U) if (i + q) % n == k - 1]
            i += len(U)
            print(j, len(U), "de recitit; la partea", parte, len(ale_mele), flush=True)
            if ale_mele:
                with open(os.path.join(dosar, j + ".json"), "w", encoding="utf-8") as f:
                    json.dump(dict(L, uat=ale_mele), f, ensure_ascii=False)


def urca(dosar):
    from control_note import scrie_note
    from monitor_colector import clasament as K
    from monitor_colector.intern_ftp import Intern
    for j in sorted(os.listdir(dosar)):
        R, erori = {}, {}
        for f in os.listdir(os.path.join(dosar, j)):
            m = re.fullmatch(r"([a-z0-9-]+?)(\.eroare)?\.json", f)
            if not m or f.endswith("-linkuri.json"):
                continue
            with open(os.path.join(dosar, j, f), encoding="utf-8") as g:
                x = json.load(g)
            if m.group(2):
                erori[m.group(1)] = x.get("eroare")
            elif x.get("indicatori") and K.n_gasit(x):
                x.pop("itemi", None)
                R[m.group(1)] = x
        with Intern() as I:
            C = I.json(f"accessinfo/clasament/{j}.json", None)
            if not C:
                print("==", j, "fără clasament")
                continue
            vechi = {x["slug"]: x["scor"] for x in C["uat"] if "scor" in x}
            pastrate = []
            for s in [s for s in R if vechi.get(s, 0) - R[s]["scor"] > K.CADERE]:
                if K.citit_pe_jumatate(R[s], I.json(f"accessinfo/clasament/{j}/{s}.json", None)):
                    pastrate.append(s)
                    R.pop(s)
            scrie_note(I, j, C, R, {u["slug"]: u for u in lista(j)["uat"]}, erori=erori)
        noi = {x["slug"]: x["scor"] for x in C["uat"] if "scor" in x}
        print(f"== {j}: {len(R)} recitite, {len(erori)} nu s-au putut citi | cu notă {len(vechi)} > {len(noi)} | citite pe jumătate, păstrate: {', '.join(pastrate) or 'niciuna'}")
        print("   note noi:", ", ".join(f"{s} {noi[s]}" for s in sorted(noi) if s not in vechi) or "niciuna")
        print("   schimbate:", ", ".join(f"{s} {vechi[s]}>{noi[s]}" for s in sorted(noi) if s in vechi and vechi[s] != noi[s]) or "niciuna", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "alege":
        alege(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        urca(sys.argv[2])
