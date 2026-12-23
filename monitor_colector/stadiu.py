"""Stadiul monitorului: ce acoperim, ce e parțial, ce lipsește și ce urmează.

Stările: complet / partial / lipsa / planificat. Cifrele se calculează din
indicatori; elementele planificate sunt listate aici și se actualizează odată
cu modulele noi.
"""

import json
import os

from . import config


def _oras():
    """Numele localității din textele interne (la alte orașe: din surse/uat/uat.json)."""
    if not config.ALT_UAT:
        return "Rădăuți"
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "uat", "uat.json"), encoding="utf-8") as f:
            return next(u["nume"] for u in json.load(f)["uat"] if u["slug"] == os.environ.get("ORAS"))
    except (OSError, ValueError, StopIteration):
        return "oraș"


ORASUL = _oras()
LUNI = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august",
        "septembrie", "octombrie", "noiembrie", "decembrie"]


def _zi(iso):
    try:
        y, m, d = str(iso)[:10].split("-")
        return f"{int(d)} {LUNI[int(m) - 1]} {y}"
    except (ValueError, IndexError):
        return iso or "-"


def _ani(pe_ani, conditie):
    return sorted(int(y) for y, v in pe_ani.items() if conditie(v))


def _interval(ani):
    """[2016, 2017, 2018, 2020] -> „2016-2018, 2020”."""
    if not ani:
        return ""
    parts, start, prev = [], ani[0], ani[0]
    for a in ani[1:] + [None]:
        if a is not None and a == prev + 1:
            prev = a
            continue
        parts.append(str(start) if start == prev else f"{start}-{prev}")
        if a is not None:
            start = prev = a
    return ", ".join(parts)


def compute(ind):
    pe_ani = ind.get("hcl_pe_ani", {})
    total_hcl = sum(v["gasite"] for v in pe_ani.values())
    ani = sorted(int(y) for y in pe_ani)
    lipsa_ani = [a for a in range(ani[0], ani[-1] + 1) if a not in ani] if ani else []
    complete = _ani(pe_ani, lambda v: (v["acoperire_pct"] or 0) >= 90)
    partiale = _ani(pe_ani, lambda v: (v["acoperire_pct"] or 0) < 90)
    S = []

    def add(sectiune, element, stare, detaliu):
        S.append({"sectiune": sectiune, "element": element, "stare": stare, "detaliu": detaliu})

    # ---- Consiliul Local ----
    if pe_ani:
        add("Consiliul Local", "Hotărâri de Consiliu Local", "complet" if not (partiale or lipsa_ani) else "partial",
            f"{total_hcl:,} hotărâri din {ani[0]}-{ani[-1]}".replace(",", ".")
            + (f"; complete: {_interval(complete)}" if complete else ""))
    for a in lipsa_ani:
        add("Consiliul Local", f"Hotărâri {a}", "lipsa",
            "Anul nu are pagină în arhiva online a primăriei. Căutăm altă sursă publică.")
    if partiale:
        det = "; ".join(f"{a}: {pe_ani[str(a)]['gasite']} din {pe_ani[str(a)]['ultimul_nr']}" for a in partiale)
        add("Consiliul Local", f"Hotărâri {_interval(partiale)}", "partial",
            f"În lista publicată apar mai puține hotărâri decât ultimul număr ({det}). "
            "Verificăm în alte surse înainte de orice concluzie.")
    pv = ind.get("pv_intarziere_publicare")
    tipuri = ind.get("sedinte_pe_tip", {})
    if tipuri:
        ani_pv = sorted(int(y) for y in tipuri)
        n_sed = sum(sum(v.values()) for v in tipuri.values())
        continuu = ani_pv == list(range(ani_pv[0], ani_pv[-1] + 1))
        add("Consiliul Local", "Procese-verbale de ședință", "complet" if continuu and ani_pv[0] <= 2016 else "partial",
            f"{n_sed} ședințe, {_interval(ani_pv)}, de pe site și din arhiva online.")
    pr = ind.get("proiecte_pe_ani", {})
    add("Consiliul Local", "Proiecte de hotărâre", "complet" if pr else "planificat",
        f"{sum(pr.values())} proiecte publicate pe site" if pr else "Colectare pornită; apar după următoarea rulare.")
    vt = ind.get("voturi") or {}
    add("Consiliul Local", "Voturile consilierilor", "partial" if vt.get("voturi") else "planificat",
        (f"Extrase automat din {vt['cu_voturi']} procese-verbale ({vt['voturi']} voturi); se verifică pe documente "
         "înainte de publicare." if vt.get("voturi") else "Cine a votat cum, extras din procesele-verbale."))

    # ---- Urbanism ----
    reg = ind.get("registre_urbanism", {})
    for k, nume in (("cu", "Certificate de urbanism"), ("ac", "Autorizații de construire")):
        r = reg.get(k) or {}
        if r.get("ultima_perioada_pana_la"):
            z = r.get("zile_neacoperite") or 0
            u = (ind.get("urbanism") or {}).get(k) or {}
            add("Urbanism", nume, "complet" if z <= 90 else "partial",
                (f"{u['total']} acte extrase din registre. " if u.get("total") else "")
                + f"Registre publicate până la {_zi(r['ultima_perioada_pana_la'])}; {z} zile fără registru publicat.")
        else:
            add("Urbanism", nume, "lipsa", "Niciun registru găsit.")
    add("Urbanism", "Planuri urbanistice (PUG, PUZ)", "planificat",
        "Documentația PUG e într-un folder Google Drive care nu poate fi listat automat.")

    # ---- Achiziții publice ----
    c = ind.get("contracte_site") or {}
    add("Achiziții publice", "Contracte publicate pe site", "complet" if (c.get("zile_de_la_ultima") or 999) <= 90 else "partial",
        f"Ultimul contract postat: {_zi(c.get('ultima_postare'))}"
        + (f" ({c['zile_de_la_ultima']} zile)." if c.get("zile_de_la_ultima") is not None else "."))
    sc = ind.get("sicap") or {}
    if sc.get("achizitii_directe"):
        add("Achiziții publice", "Achiziții din SICAP", "complet",
            f"{sc['institutii']} instituții din {ORASUL}, {sc['achizitii_directe']:,} achiziții directe și "
            f"{sc['atribuiri']:,} contracte atribuite prin licitație, din 2018; ultima achiziție: {_zi(sc['ultima'])}."
            .replace(",", "."))
        add("Achiziții publice", "Câștigătorii licitațiilor", "planificat",
            "Furnizorul câștigător al fiecărui contract atribuit prin licitație (din anunțurile de atribuire).")
    else:
        add("Achiziții publice", "Achiziții din SICAP", "planificat",
            f"Proceduri, anunțuri și contracte din sistemul național de achiziții, pentru toate instituțiile din {ORASUL}.")

    # ---- Alte surse ----
    lt = ind.get("litigii") or {}
    if lt.get("total"):
        add("Litigii", "Dosare în instanță", "complet",
            f"{lt['total']} dosare în care e parte o autoritate din {ORASUL} (din {lt['primul_an']}), {lt['in_curs']} în curs; "
            f"{len(lt.get('autoritati') or {}) or 1} autorități; sursa: portal.just.ro, verificat zilnic.")
    else:
        add("Litigii", "Dosare în instanță", "planificat", f"Dosarele în care sunt parte autoritățile din {ORASUL} (portal.just.ro).")

    cc = ind.get("concursuri") or {}
    if cc.get("total"):
        add("Concursuri și angajări", "Concursuri și examene", "complet",
            f"{cc['total']} concursuri și examene din {cc['primul_an']} ({cc['angajare']} pentru posturi noi), din anunțurile "
            "primăriei și ale instituțiilor subordonate; rezultatele sunt citite automat din documente.")
    else:
        add("Concursuri și angajări", "Concursuri și examene", "planificat",
            "Anunțurile de concurs și rezultatele lor, de pe site-ul primăriei și din arhivă.")
    add("Concursuri și angajări", "Organigrama și statul de funcții", "partial",
        "Hotărârile care aprobă sau modifică organigrama, cu numărul de posturi citit din text (de verificat).")
    add("Primărie", "Buget și bilanțuri", "complet",
        "Execuția bugetară pe ani (Transparență bugetară), bugetele aprobate, datoria publică; bilanțurile ca documente.")
    add("Alte surse", "Dispoziții ale primarului", "planificat", "Registrul dispozițiilor publicat pe site.")
    return S
