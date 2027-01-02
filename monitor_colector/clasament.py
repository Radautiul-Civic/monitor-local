"""Clasamentul de transparență al unui județ, din rapoartele verificatorului (fluxul „Verificator - clasamentul județului”).

    python -m monitor_colector.clasament <dosar cu rapoarte> surse/uat/judet-suceava.json [--urca]

Face clasament-<județ>.json: pe fiecare UAT scorul, nota, câte obligații am găsit / vechi / lipsă, ce spune verificarea
completitudinii (hotărâri lipsă, ședințe fără ordine de zi, publicare târzie), încrederea și eroarea, dacă a fost.
Cu --urca, îl pune pe hosting în intern/clasament/ și, dacă adresa cere parola, în accessinfo/clasament/, împreună cu
raportul complet al fiecărui UAT (<județ>/<slug>.json, pentru verifica/?judet=<județ>&uat=<slug>) și cu istoricul
scorurilor (un rând pe rulare). Rezumatul Markdown merge în pagina rulării.
"""
import json
import os
import re
import sys
import unicodedata


from .verificator_noapte import istoric_nou


def slug_judet(nume):
    s = unicodedata.normalize("NFD", nume).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def rand(u, r):
    n = (r or {}).get("numar") or {}
    c = (r or {}).get("completitudine") or {}
    ani = (c.get("hcl") or {}).get("ani") or {}
    semnale = []
    for an, z in sorted(ani.items(), reverse=True):
        if z.get("lipsa"):
            semnale.append(f"{len(z['lipsa'])} hotărâri lipsă în {an}")
        if len(z.get("luni_lipsa") or []) >= 2:
            semnale.append(f"{len(z['luni_lipsa'])} luni fără hotărâri în {an}")
    if (c.get("hcl") or {}).get("ani_lipsa"):
        semnale.append("ani lipsă din arhivă")
    if (c.get("hcl") or {}).get("intarzieri"):
        semnale.append("hotărâri publicate târziu")
    if len((c.get("ordine") or {}).get("luni_fara") or []) >= 2:
        semnale.append("ședințe fără ordine de zi")
    x = {"slug": u["slug"], "nume": u["nume"], "tip": u["tip"], "site": u.get("site"), "inrolat": u.get("inrolat")}
    if r and r.get("scor") is not None:
        x.update({"scor": r["scor"], "nota": r["nota"], "gasit": n.get("gasit", 0), "vechi": n.get("vechi", 0), "partial": n.get("partial", 0),
                  "negasit": n.get("negasit", 0), "pagini": r.get("pagini"), "incredere": r.get("incredere"), "data": r.get("data"), "semnale": semnale})
        if r.get("din_rularea_anterioara"):
            x["anterior"] = True
    return x


# Sub acest scor, de regulă am citit altceva decât site-ul primăriei (portal de turism, pagină care merge doar cu JavaScript).
# O notă publică pe nedrept e mai rea decât lipsa ei: nu o afișăm până nu e verificată de om.
SCOR_NESIGUR = 25
NESIGUR = "Am găsit prea puțin ca să dăm o notă: site-ul poate fi făcut altfel decât știm să citim. Îl verificăm de mână."


def n_gasit(r):
    n = r.get("numar") or {}
    return n.get("gasit", 0) + n.get("partial", 0) + n.get("vechi", 0)


def construieste(dosar, lista):
    with open(lista, encoding="utf-8") as f:
        L = json.load(f)
    rapoarte, randuri = {}, []
    for u in L["uat"]:
        cale = os.path.join(dosar, f"{u['slug']}.json")
        r = None
        if os.path.isfile(cale):
            with open(cale, encoding="utf-8") as f:
                r = json.load(f)
            r.pop("itemi", None)
            rapoarte[u["slug"]] = r
        if r is not None and n_gasit(r) == 0:
            # pagina de start fără conținut citibil (aplicație doar JavaScript, pagină goală): nu o punem pe locul 0
            x = rand(u, None)
            x["eroare"] = ("Site-ul nu a putut fi citit automat: pagina de start nu are conținut sau linkuri fără JavaScript. "
                           "Verificarea trebuie făcută de mână.")
            randuri.append(x)
            continue
        if r is not None and r.get("scor") is not None and r["scor"] < SCOR_NESIGUR and not u.get("inrolat"):
            x = rand(u, None)
            x["eroare"] = NESIGUR
            randuri.append(x)
            rapoarte.pop(u["slug"], None)
            continue
        x = rand(u, r)
        if r is None:
            e = os.path.join(dosar, f"{u['slug']}.eroare.json")
            x["eroare"] = json.load(open(e, encoding="utf-8")).get("eroare") if os.path.isfile(e) else "nescanat"
        randuri.append(x)
    cu = sorted([x for x in randuri if "scor" in x], key=lambda x: (-x["scor"], x["nume"]))
    for i, x in enumerate(cu, 1):
        x["loc"] = i
    fara = sorted([x for x in randuri if "scor" not in x], key=lambda x: x["nume"])
    data = max((x.get("data") or "" for x in cu), default="")
    C = {"judet": L["judet"], "data": data, "versiune": next((r.get("versiune") for r in rapoarte.values()), None),
         "numar": len(randuri), "scanate": len(cu), "uat": cu + fara}
    return C, rapoarte


def markdown(C):
    L = [f"## Clasamentul de transparență, județul {C['judet']} ({C['data']})", "",
         f"{C['scanate']} din {C['numar']} UAT-uri scanate.", "",
         "| Loc | UAT | Tip | Scor | Nota | Lipsă | Semnale |", "|---|---|---|---|---|---|---|"]
    for x in C["uat"]:
        if "scor" in x:
            nume = x["nume"] + (f" (verificat la {x['data']})" if x.get("anterior") else "")
            L.append(f"| {x['loc']} | {nume} | {x['tip']} | {x['scor']} | {x['nota']} | {x['negasit']} | {', '.join(x['semnale'])} |")
        else:
            L.append(f"| - | {x['nume']} | {x['tip']} | - | - | - | {x.get('eroare', '')} |")
    return "\n".join(L) + "\n"


def gazda(u):
    return re.sub(r"^https?://(www\.)?", "", u or "").split("/")[0].lower()


CADERE = 15


def citit_pe_jumatate(nou, vechi):
    """Nota scade mult, iar site-ul s-a citit mai puțin decât data trecută: de regulă a început să refuze la mijloc, nu a scos documentele.
    La Primăria Buzău, 1.01.2027, nota ar fi căzut de la 83 la 59 pentru că s-au deschis 68 de pagini în loc de 80."""
    return bool(vechi and nou.get("scor") is not None and vechi.get("scor") is not None and vechi["scor"] - nou["scor"] > CADERE
                and ((nou.get("pagini") or 0) < (vechi.get("pagini") or 0) or (nou.get("adanc") or {}).get("oprita")))


def din_anterior(dosar, lista, zile=35):
    """Site-urile care n-au răspuns acum (403, întrerupere) păstrează raportul din rularea anterioară, dacă are cel mult
    `zile` zile; rândul arată data acelui raport. Unele găzduiri refuză din când în când adresele GitHub."""
    import datetime
    from .intern_ftp import Intern
    with open(lista, encoding="utf-8") as f:
        L = json.load(f)
    j, azi, puse, scazute = slug_judet(L["judet"]), datetime.date.today(), [], []
    with Intern() as I:
        ist = I.json(f"intern/clasament/{j}-istoric.json", {}) or {}
        for u in L["uat"]:
            e = os.path.join(dosar, f"{u['slug']}.eroare.json")
            acum = os.path.join(dosar, f"{u['slug']}.json")
            if os.path.isfile(acum):
                with open(acum, encoding="utf-8") as f:
                    nou = json.load(f)
                if n_gasit(nou):   # a răspuns; altfel (nimic găsit: pagină anti-robot) încercăm raportul dinainte
                    h = [x for x in ist.get(u["slug"]) or [] if x.get("scor") is not None]
                    if not h or h[-1]["scor"] - (nou.get("scor") or 0) <= CADERE:
                        continue
                    v = I.json(f"intern/clasament/{j}/{u['slug']}.json", None)
                    if not citit_pe_jumatate(nou, v):
                        continue
                    scazute.append(f"{u['nume']} ({v['scor']} > {nou['scor']})")
            # fără raport și fără eroare: s-a terminat timpul înainte să-i vină rândul; rămâne tot raportul dinainte
            if os.path.isfile(e):
                with open(e, encoding="utf-8") as f:
                    if "robots.txt" in (json.load(f).get("eroare") or ""):   # site-ul nu vrea să fie citit automat: nici raportul vechi nu mai rămâne
                        continue
            if not u.get("site"):
                continue
            r = I.json(f"intern/clasament/{j}/{u['slug']}.json", None)
            try:
                vechime = (azi - datetime.date.fromisoformat(r["data"])).days
            except Exception:
                continue
            if vechime > zile or not n_gasit(r):
                continue
            if r.get("site") and gazda(r["site"]) != gazda(u["site"]):   # între timp am aflat că site-ul oficial e altul
                continue
            r["din_rularea_anterioara"] = True
            r["eroare_acum"] = json.load(open(e, encoding="utf-8")).get("eroare") if os.path.isfile(e) else "site-ul nu a putut fi citit până la capăt"
            with open(os.path.join(dosar, f"{u['slug']}.json"), "w", encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False)
            puse.append(u["nume"])
    if scazute:
        print(f"Citite pe jumătate, cu nota în cădere: {', '.join(scazute)}\n")
    if puse:
        print(f"Din rularea anterioară (site-ul n-a răspuns acum): {', '.join(puse)}\n")


def urca(C, rapoarte):
    from .intern_ftp import Intern
    j = slug_judet(C["judet"])
    baze = ["intern/clasament", "accessinfo/clasament"]   # monitor.accessinfo.ro e public din 18.12.2026
    with Intern() as I:
        for b in baze:
            I.scrie(f"{b}/{j}.json", C)
            ist = I.json(f"{b}/{j}-istoric.json", {}) or {}
            for x in C["uat"]:
                if "scor" in x:
                    ist[x["slug"]] = istoric_nou(ist.get(x["slug"]), {"data": x["data"], "scor": x["scor"], "nota": x["nota"],
                                                                     "numar": {k: x[k] for k in ("gasit", "vechi", "partial", "negasit")}})
            I.scrie(f"{b}/{j}-istoric.json", ist)
            for slug, r in rapoarte.items():
                I.scrie(f"{b}/{j}/{slug}.json", r)
    print("Urcat în: " + ", ".join(baze) + "\n")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("folosire: python -m monitor_colector.clasament <dosar> <lista județului> [--urca]")
    if "--urca" in sys.argv:
        try:
            din_anterior(sys.argv[1], sys.argv[2])
        except Exception as e:   # fără rezultatele vechi clasamentul se face oricum, doar cu ce a răspuns acum
            print(f"(rezultatele anterioare nu au putut fi citite: {e})\n")
    C, R = construieste(sys.argv[1], sys.argv[2])
    with open(os.path.join(sys.argv[1], "clasament.json"), "w", encoding="utf-8") as f:
        json.dump(C, f, ensure_ascii=False)
    print(markdown(C))
    if "--urca" in sys.argv:
        urca(C, R)
