"""Hotărârile Consiliului General al Municipiului București, din Monitorul Oficial al Municipiului.

Site-ul pmb.ro se vede doar cu JavaScript, dar paginile lui își iau textul dintr-o adresă publică:
apiv2.pmb.ro/api/menu-page/<pagina>. Folosim:
  mof-3-1 (anul curent), mof-3-1-2025, ... mof-3-1-2020   hotărârile, cu titlu și PDF
  mof-3-3                                                 registrele (PDF): de aici vine data fiecărei hotărâri
  mof-6-6                                                 procesele-verbale ale ședințelor

  python -m monitor_colector.pmb      probă: ce se găsește, fără să se salveze nimic
"""
import html as H
import io
import re
import time
from urllib.parse import urljoin

from .national import AN, AZI, VERSIUNE, citeste, data_din, fara_rest, nume_fisier

API = "https://apiv2.pmb.ro/api/menu-page/"
BAZA = "https://www.pmb.ro/"
R_FIS = re.compile(r"HCGMB[_\- ]*0*(\d{1,4})(?!\d)", re.I)
R_TIT = re.compile(r"^\W*HOT\S*\s+(?:nr\.?\s*)?(\d{1,4})\b", re.I)
R_REG = re.compile(r"^\s*(?:\d{1,4}[.\s]+)?(\d{1,4})\s*[/|\s]\s*(\d{1,2}[./]\d{1,2}[./]20\d\d)\b")


def pagina(ses, slug):
    r = ses.s.get(API + slug, timeout=60)
    if r.status_code != 200:
        return ""
    try:
        return r.json().get("body") or ""
    except ValueError:
        return ""


def hotarari(body, an):
    """{nr: [nr, an, None, titlu, url]} dintr-o pagină mof-3-1. Numărul trebuie să fie același în titlu și în numele fișierului."""
    out = {}
    for u, t, _s, _r in citeste(body, BAZA):
        fis = nume_fisier(u)
        t = " ".join(H.unescape(t or "").split())
        a, b = R_TIT.match(t), R_FIS.search(fis)
        if not a or f"/{an}/" not in u:
            continue
        nr = int(a.group(1))
        if b and int(b.group(1)) != nr or nr < 1 or nr in out:
            continue
        out[nr] = [nr, an, None, fara_rest(t)[:260], u]
    return out


def randuri_registru(text):
    """{nr: data ISO} din textul unui registru: rânduri care încep cu „nr. data”."""
    D, dublu = {}, set()
    for rand in (text or "").splitlines():
        m = R_REG.match(rand)
        if not m:
            continue
        zi = data_din(m.group(2).replace("/", "."))
        nr = int(m.group(1))
        if zi and nr in D and D[nr] != zi:
            dublu.add(nr)
        if zi:
            D.setdefault(nr, zi)
    return {n: z for n, z in D.items() if n not in dublu}


def in_ordine(D):
    """Hotărârile se numerotează în ordinea adoptării: păstrăm cel mai lung șir de date care nu scade, restul sunt citiri greșite."""
    N = sorted(D)
    best, prec = {}, {}
    for i, n in enumerate(N):
        best[n], prec[n] = 1, None
        for m in N[:i]:
            if D[m] <= D[n] and best[m] + 1 > best[n]:
                best[n], prec[n] = best[m] + 1, m
    n = max(N, key=lambda x: best[x]) if N else None
    out = {}
    while n is not None:
        out[n] = D[n]
        n = prec[n]
    return out


def registru(ses, url, max_pagini=400):
    import pdfplumber
    r = ses.s.get(url, timeout=120)
    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
        return "", {}
    with pdfplumber.open(io.BytesIO(r.content)) as p:
        T = "\n".join((x.extract_text() or "") for x in p.pages[:max_pagini])
    return T, in_ordine(randuri_registru(T))


def colecteaza(u, ses=None, arata=False):
    from .national import Sesiune
    ses = ses or Sesiune(delay=0.3)
    REG = {}
    for v, _t, _s, _r in citeste(pagina(ses, "mof-3-3"), BAZA):
        m = re.search(r"ianuarie_(20\d\d)", v)
        if m and v.lower().endswith(".pdf"):
            REG[int(m.group(1))] = v
    hcl, pag = [], 1
    for an in range(AN, 2019, -1):
        time.sleep(0.5)
        L = hotarari(pagina(ses, "mof-3-1" if an == AN else f"mof-3-1-{an}"), an)
        if not L and an == AN:   # la început de an pagina curentă poate avea încă anul trecut
            continue
        pag += 1
        D, T = {}, ""
        if L and an in REG:
            try:
                T, D = registru(ses, REG[an])
                pag += 1
            except Exception as e:   # noqa: BLE001 - fără registru rămân hotărârile fără dată
                print(f"::notice::registrul {an}: {type(e).__name__}: {e}")
        for nr, x in L.items():
            if D.get(nr, "")[:4] == str(an) and D[nr] <= AZI:
                x[2] = D[nr]
        hcl += [L[n] for n in sorted(L, reverse=True)]
        if arata:
            nr = sorted(L)
            print(an, len(L), "hotărâri, nr.", nr[:1], "-", nr[-1:], "| cu dată:", sum(1 for x in L.values() if x[2]), "| registru:", len(T), "caractere,", len(D), "rânduri", REG.get(an, "-"))
            print("   ", "\n    ".join(T.splitlines()[:14]))
    pv = []
    for v, t, _s, _r in citeste(pagina(ses, "mof-6-6"), BAZA):
        if v.lower().endswith(".pdf") and re.search(r"proces\W*verbal", t or "", re.I):
            pv.append([data_din(t) or data_din(nume_fisier(v)), " ".join(t.split())[:260], v])
    pv = sorted(pv, key=lambda x: x[0] or "", reverse=True)[:300]
    pe = {}
    for x in hcl:
        pe[str(x[1])] = pe.get(str(x[1]), 0) + 1
    return {"v": VERSIUNE, "slug": u["slug"], "nume": u["nume"], "tip": u["tip"], "judet": u["judet"], "site": u["site"], "actualizat": AZI,
            "stare": "ok" if hcl else "Monitorul Oficial al Municipiului nu a răspuns", "pagini_citite": pag, "wp_documente": 0,
            "hcl_pe_ani": dict(sorted(pe.items())), "hcl": hcl, "pv": pv, "proiecte": [],
            "sursa": urljoin(BAZA, "consiliu/menu-page/mof-3-1")}


if __name__ == "__main__":
    r = colecteaza({"slug": "bucuresti", "nume": "Primăria Municipiului București", "tip": "primăria capitalei", "judet": "București", "site": BAZA}, arata=True)
    print(r["stare"], r["hcl_pe_ani"], len(r["pv"]), "procese-verbale", r["pv"][:2])
    for x in r["hcl"][:3] + r["hcl"][-3:]:
        print(x)
