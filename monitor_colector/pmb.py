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

import requests
from urllib.parse import urljoin

from .parse import norm
from .national import AN, AZI, VERSIUNE, citeste, data_din, data_text, fara_rest, nume_fisier

API = "https://apiv2.pmb.ro/api/menu-page/"
BAZA = "https://www.pmb.ro/"
R_FIS = re.compile(r"HCGMB[_\- ]*0*(\d{1,4})(?!\d)", re.I)
R_TIT = re.compile(r"^\W*HOT\S*\s+(?:nr\.?\s*)?(\d{1,4})\b", re.I)
R_REG = re.compile(r"^\s*(?:\d{1,4}[.\s]+)?(\d{1,4})\s*[/|\s]\s*(\d{1,2}[./]\d{1,2}[./]20\d\d)\b")


def pagina(ses, slug):
    r = None
    for i in range(4):   # serverul mai rupe câte o conexiune: cu răbdare, din nou
        try:
            r = ses.s.get(API + slug, timeout=60)
            break
        except requests.RequestException as e:
            print(f"::notice::{slug}: {type(e).__name__}, încercarea {i + 1}")
            time.sleep(20 * (i + 1))
    if r is None or r.status_code != 200:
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


def documente(ses):
    """Tot ce folosește monitorul complet al Capitalei, în forma din alte_orase.py."""
    out, urls = [], set()

    def pune(sursa, url, titlu, pagina_, data=None, **k):
        if url and url not in urls:
            urls.add(url)
            out.append(dict({"sursa": sursa, "url": url, "titlu": titlu[:400], "pagina": BAZA + "consiliu/menu-page/" + pagina_, "data": data}, **k))
    r = colecteaza({"slug": "bucuresti", "nume": "", "tip": "", "judet": "București", "site": BAZA}, ses)
    for nr, an, zi, t, u in r["hcl"]:
        pune("hcl", u, t, "mof-3-1" if an == AN else f"mof-3-1-{an}", zi, nr=nr, an=an)
    for zi, t, u in r["pv"]:
        pune("pv", u, f"Proces-verbal al ședinței Consiliului General din {zi[8:]}.{zi[5:7]}.{zi[:4]}" if zi else t, "mof-6-6", zi)
    for u, t, _s, _r in citeste(pagina(ses, "mof-6-4"), BAZA):   # ordinea de zi: din ea se face calendarul ședințelor
        zi = data_text(norm(t)) or data_din(nume_fisier(u))
        if zi and u.lower().endswith(".pdf"):
            pune("dispozitii", u, "Convocare: " + fara_rest(t), "mof-6-4", zi)
    for u, t, _s, _r in citeste(pagina(ses, "ordinea-de-zi"), BAZA):   # ședința următoare: ora e doar aici
        m = re.search(r"convocatorul.*?(20\d\d)-(\d\d)-(\d\d)\s+ora\s+(\d{1,2}):(\d\d)", norm(t))
        if m:
            a, l, z, h, mi = m.groups()
            tip = "extraordinare" if "extraordinar" in norm(t) else "ordinare"
            pune("dispozitii", u, f"Convocare: Consiliul General, ședința {tip} din {z}.{l}.{a} ora {h}:{mi}", "ordinea-de-zi", f"{a}-{l}-{z}")
        m = re.search(r"/ordinea_de_zi/(\d+)$", u)
        if m:
            sedinte_portal(ses, int(m.group(1)), pune)
    for u, t, _s, _r in citeste(pagina(ses, "mof-4-1"), BAZA):
        if u.lower().endswith(".pdf"):
            pune("dispozitii", u, fara_rest(t), "mof-4-1", data_text(norm(t)[:40]))
    for k in range(1, 9):   # proiectele supuse dezbaterii publice (www3.pmb.ro), cele mai noi 200
        try:
            h = ses.html(f"{DEZB}?page={k}")
        except Exception as e:   # noqa: BLE001
            print(f"::notice::dezbaterile publice, pagina {k}: {type(e).__name__}")
            break
        for u, t, _s, rand in citeste(h, DEZB):
            m = re.search(r"/proiecte/(\d+)$", u)
            if m:
                z = re.search(r"\b(20\d\d-\d\d-\d\d)\b", rand or "")
                pune("proiecte", u, fara_rest(t), "proiecte-in-consultare", z.group(1) if z else None)
                out[-1]["pagina"] = u
    for u, t, s_, rand in citeste(pagina(ses, "anunturi-de-angajare"), BAZA):
        if re.search(r"\.(pdf|docx?)$", u, re.I) and "formular" not in norm(t + u) and "adeverin" not in norm(t):
            pune("angajari", u, fara_rest(rand if len(t) < 25 and len(rand) < 300 else t), "anunturi-de-angajare", data_text(norm(rand)) or data_text(norm(nume_fisier(u))))
    for u, t, s_, rand in citeste(pagina(ses, "declaratiile-de-avere-si-interese-ale-membrilor-cgmb-2024-2028"), BAZA):
        m = re.search(r"/(avere|interese)/", u)
        if m and rand:
            pune("decl_avere_cl" if m.group(1) == "avere" else "decl_interese_cl", u, f"Declarație de {m.group(1)} - {fara_rest(rand)}", "declaratiile-de-avere-si-interese-ale-membrilor-cgmb-2024-2028")
    return out


DEZB = "https://www3.pmb.ro/institutii/cgmb/dezb_publica/proiecte"
PORTAL = "https://www3.pmb.ro/wwwt/institutii/CGMB/sedinte/ordinea_de_zi/"


def zilele_portal(html):
    """{id: (data, ora)} din lista ședințelor: „Ședința C.G.M.B. ... : Joi, 20 August 2026, ora 10:00”."""
    Z = {}
    for u, t, _s, _r in citeste(html, PORTAL):
        m = re.search(r"/ordinea_de_zi/(\d+)$", u)
        zi = data_text(norm(t)) if m else None
        if zi:
            h = re.search(r"ora\s+(\d{1,2})[:.](\d\d)", norm(t))
            Z[int(m.group(1))] = (zi, f"{int(h.group(1)):02d}:{h.group(2)}" if h else None)
    return Z


def sedinte_portal(ses, ultima, pune, cate=30):
    """Portalul ședințelor: proiectele și amendamentele de pe ordinea de zi, la ultimele ședințe."""
    Z = {}
    for p in range(1, 9):
        try:
            Z.update(zilele_portal(ses.html(PORTAL.replace("/ordinea_de_zi/", "") + f"?page={p}")))
        except Exception as e:   # noqa: BLE001
            print(f"::notice::lista ședințelor, pagina {p}: {type(e).__name__}")
            break
        if Z and min(Z) <= ultima - cate:
            break
    for k in range(ultima, max(0, ultima - cate), -1):
        try:
            h = ses.html(PORTAL + str(k))
        except Exception:   # noqa: BLE001 - numere sărite în numerotarea portalului
            continue
        zi, ora = Z.get(k, (None, None))
        if not zi and k == ultima:   # doar pagina ultimei ședințe își scrie sigur data proprie
            m = re.search(r"(20\d\d)-(\d\d)-(\d\d)", norm(re.sub(r"<[^>]+>", " ", h)))
            zi = "-".join(m.groups()) if m else None
        if zi and ora:
            pune("dispozitii", PORTAL + str(k), f"Convocare: Consiliul General, ședința din {zi[8:]}.{zi[5:7]}.{zi[:4]} ora {ora}", "ordinea-de-zi", zi)
        for u, t, _s, _r in citeste(h, PORTAL + str(k)):
            if f"/sedinte/{k}/oz/" in u:
                pune("proiecte", u, fara_rest(t) + (f" - ședința din {zi[8:]}.{zi[5:7]}.{zi[:4]}" if zi else ""), "ordinea-de-zi", zi)


def inregistrari(ses):
    """Înregistrările video ale ședințelor Consiliului General (fișiere mp4 pe video-stream.pmb.ro)."""
    r = ses.s.get("https://api.pmb.ro/api/get-video-archive", timeout=90).json()
    out = []
    for x in r:
        t = " ".join((x.get("title") or "").split())
        m = re.match(r"(20\d\d-\d\d-\d\d)_(\d\d)[.:](\d\d)\s+(.*)", t)
        if m and x.get("iframe_url"):
            out.append({"data": m.group(1), "ora": f"{m.group(2)}:{m.group(3)}", "titlu": m.group(4), "url": x["iframe_url"], "consiliu": "comisi" not in norm(m.group(4))})
    return out


if __name__ == "__main__":
    r = colecteaza({"slug": "bucuresti", "nume": "Primăria Municipiului București", "tip": "primăria capitalei", "judet": "București", "site": BAZA}, arata=True)
    print(r["stare"], r["hcl_pe_ani"], len(r["pv"]), "procese-verbale", r["pv"][:2])
    for x in r["hcl"][:3] + r["hcl"][-3:]:
        print(x)
