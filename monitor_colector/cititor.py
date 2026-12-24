"""Cititorul general al site-urilor de primării, condus de configurația din surse/uat/sectiuni.json.

Un oraș nou nu mai are nevoie de cod: i se scriu secțiunile (hotărâri, proiecte, procese-verbale, convocări, certificate
de urbanism, autorizații, concursuri, contracte...), fiecare cu pagina de pornire și ce legături se urmează. Întoarce
documentele în forma din alte_orase.py, ca restul fluxului să fie cel de la Rădăuți.

O secțiune: {"sursa": "hcl", "start": ["https://..."], "urmeaza": ["regex", ...], "max": 200}
  sau, pentru site-urile WordPress: {"sursa": "hcl", "wp": ["slug-categorie", ...], "max": 2000}
  „titlu”: prefix pus titlurilor (de exemplu „Convocare: ”); „doar”: regex pe care îl respectă titlul sau adresa documentului;
  „fara”: regex al documentelor care se sar; „altele”: sursa în care merg documentele care nu respectă „doar”
  „inlocuieste”: [regex, text] aplicat titlurilor înainte de citirea numărului („HCLS 3 nr. 506”: 3 e sectorul)
  „nr_fisier”: regex cu numărul (și, opțional, anul) hotărârii în numele fișierului; „de_la”: documentele mai vechi se sar
  „urmeaza_text”: regex pe textul legăturii (când adresele nu spun nimic: „/node/9489”)
  „pagina_act”: regex al legăturilor care sunt ele însele actul (pagina lui, fără PDF): se iau din listă, fără să fie deschise
  „nr_url”: regex cu numărul și anul hotărârii în adresă („Number=337&Year=2026”)
  „wp_tip”: în loc de categorii, un tip propriu de conținut WordPress („hotarari”)
  „national”: hotărârile, procesele-verbale și proiectele găsite de cititorul național (national.py), cu mai mult timp;
  valoarea e lista paginilor de la care pornește
  „pagina_e_document”: articolul însuși e documentul (nu are PDF atașat)
  „detaliu”: regex al paginilor cu un singur act; cele citite deja (în baza orașului) nu se mai deschid, așa că rularea
  de fiecare zi citește doar ce e nou, iar listele lungi se termină în câteva zile
La nivelul orașului: „pauza” (secunde între cereri) și „rabdare” (cât așteptăm un răspuns), valabile și la descărcare.
"""
import calendar
import html as H
import json
import logging
import os
import re
import time
import urllib.robotparser
from collections import deque
from datetime import date
from urllib.parse import urlparse

import requests

from . import config
from .national import AN, DOC, LUNI_T, R_GENERIC, citeste, data_text, fara_rest, hotarare, nume_fisier
from .parse import norm

log = logging.getLogger("cititor")
SURSA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "uat", "sectiuni.json")
AZI = date.today().isoformat()
PRESC = ("ian", "feb", "mar", "apr", "mai", "iun", "iul", "aug", "sep", "oct", "noi", "dec")
R_LUNA_AN = re.compile(r"\b(" + "|".join(LUNI_T) + r"|ian|feb|mar|apr|iun|iul|aug|sept?|oct|noi|nov|dec)\.?[\s.-]+(20\d\d)\b")
# „... 217 22 Decembrie 2026”: numărul și data actului, în capătul rândului (ps4.ro)
R_COADA = re.compile(r"\s(?:(?<!sector )(?<!sectorului )(\d{1,4})\s+)?(\d{1,2}\s+(?:" + "|".join(LUNI_T) + r")\s+20\d\d|\d{1,2}\.\d{1,2}\.20\d\d)\s*$", re.I)
R_AN_INTAI = re.compile(r"(?<![\d.])(20[0-2]\d)[.\-/_ ](0?[1-9]|1[0-2])[.\-/_ ](0?[1-9]|[12]\d|3[01])(?![\d.])")
R_SPATII = re.compile(r"(?<!\d)(0[1-9]|[12]\d|3[01])[ _](0[1-9]|1[0-2])[ _](20[0-2]\d)(?!\d)")
# rândul care începe cu numărul și data actului: „319 31-Aug-17 ORDINARA …”, „581 22/12/2022 HOTĂRÂRE …”, „137 individual 15.06.2026 …”
R_CAP = re.compile(r"^\W*(\d{1,4})\s+(?:individual\w*\s+|normativ\w*\s+)?(\d{1,2})\s?[./\- ]\s?(\d{1,2}|ian|feb|mar|apr|mai|may|iun|jun|iul|jul|aug|sep|sept|oct|noi|nov|dec|jan)\w*[./\- ](20\d\d|\d\d)(?!\d)", re.I)
R_COMPACT = re.compile(r"(?<!\d)(20[0-2]\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)")
R_OBIECT = re.compile(r"\b(privi|pentru|aprob|modific|referito|cu privire|complet|actualiz|abrog|revoc)")
R_NUMARATOARE = re.compile(r"\(\s*\d+\s+documente\s*\)", re.I)
R_DESCARCA = re.compile(r"\s*(descarc\w*|deschide|vizualizeaz[ăa]|view|detalii|open document.*|download)\s*$", re.I)
R_INTERVAL = re.compile(r"(\d\d?)[._/-](\d\d?)[._/-](20\d\d)\s*(?:-|\u2013|pana la|la|si)\s*(\d\d?)[._/-](\d\d?)[._/-](20\d\d)")
R_LUNA_NR = re.compile(r"(?<![\d.])(0?[1-9]|1[0-2])[._/-](20\d\d)(?![\d.])")


LUNI_RO = ("ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie")


def configuratii():
    try:
        with open(SURSA, encoding="utf-8") as f:
            return {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    except OSError:
        return {}


def perioada(t):
    """Luna unui registru („CU 11.2026”, „Listă certificate - NOIEMBRIE 2026”): (prima zi, ultima zi) sau None."""
    n = norm(t).replace("_", " ")
    m = R_INTERVAL.search(n)
    if m:   # „emise în perioada 01.11.2026 - 30.11.2026”
        try:
            a, b = date(int(m.group(3)), int(m.group(2)), int(m.group(1))), date(int(m.group(6)), int(m.group(5)), int(m.group(4)))
            if a <= b and (b - a).days < 370:
                return a, b
        except ValueError:
            pass
    m = R_LUNA_AN.search(n)
    if m:
        l, a = PRESC.index({"nov": "noi"}.get(m.group(1)[:3], m.group(1)[:3])) + 1, int(m.group(2))
    else:
        m = R_LUNA_NR.search(n)
        if not m:
            return None
        l, a = int(m.group(1)), int(m.group(2))
    return date(a, l, 1), date(a, l, calendar.monthrange(a, l)[1])


def zi_din(*texte):
    for t in texte:
        z = data_text(norm(t or "")) or data_text(norm(t or "").replace("_", " "))
        if not z:   # „Hotărârea nr. 340 (2026.11.26)”
            m = R_AN_INTAI.search(t or "")
            try:
                z = date(*map(int, m.groups())).isoformat() if m else None
            except ValueError:
                z = None
        if not z:
            m = R_SPATII.search(t or "")   # „convocare sedinta extraordinara 23 03 2023”
            z = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None
        if not z:
            m = R_COMPACT.search(t or "")
            z = "-".join(m.groups()) if m else None
        if z and "1995" < z[:4] and z <= f"{AN + 1}-12-31":
            return z
    return None


def cap_rand(*texte):
    """(nr, data) din începutul rândului, când registrul are pe primele coloane numărul și data hotărârii."""
    for t in texte:
        m = R_CAP.match(t or "")
        if m:
            l = m.group(3).lower()[:3]
            l = int(l) if l.isdigit() else {"ian": 1, "jan": 1, "feb": 2, "mar": 3, "apr": 4, "mai": 5, "may": 5, "iun": 6, "jun": 6, "iul": 7, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "noi": 11, "nov": 11, "dec": 12}[l]
            a = int(m.group(4)) + (2000 if len(m.group(4)) == 2 else 0)
            try:
                z = date(a, l, int(m.group(2))).isoformat()
            except ValueError:
                continue
            if 0 < int(m.group(1)) < 2000 and 1995 < a and z <= AZI:
                return int(m.group(1)), z, t[m.end():]
    return None


def zi_act(t):
    """Data hotărârii dintr-un titlu, nu a celei pe care o modifică: doar ce e scris înaintea obiectului („privind”, „modificarea…”)."""
    m = R_OBIECT.search(norm(t or ""))
    return zi_din(t[:m.start()] if m else t)


def titlu_bun(text, rand, context, fis):
    """Titlul documentului: textul legăturii, iar dacă e „Descarcă”, rândul sau articolul din care vine."""
    t = fara_rest(text)
    if t and not R_GENERIC.match(norm(t).strip()) and len(re.sub(r"[\W\d]+", "", t)) > 3:
        return t[:400]
    if R_NUMARATOARE.search(context or ""):
        context = ""
    r = R_COADA.sub("", R_DESCARCA.sub("", fara_rest(rand)))
    if R_NUMARATOARE.search(r) or "read more" in r.lower() or len(re.findall(r"\d{1,2}\.\d{1,2}\.20\d\d", r)) > 3 or len(re.sub(r"[\W\d]+", "", r)) < 4:
        r = ""   # rândul cuprinde mai multe documente: nu spune nimic despre acesta
    if context and (not r or len(r) > 300):
        return fara_rest(context)[:400]
    return (r or fara_rest(context or "") or re.sub(r"[_\s]+", " ", fis))[:400]


def element(sect, url, text, rand, titlu_pag, context, pagina, data_pag=None):
    sursa, fis = sect["sursa"], nume_fisier(url)
    if sect.get("doar_context"):   # legătura spune doar „DOCUMENT: hcl-328.docx”; titlul e al paginii
        text = text if re.search(r"\banex", norm(text)) else ""
        rand = ""
    if sect.get("din_sectiune"):   # numărul și data sunt în titlul de deasupra documentului
        text = context = titlu_pag or context
        rand = ""
    t = titlu_bun(text, rand, context, fis)
    if sursa in ("hcl", "proiecte") and not R_OBIECT.search(norm(t)) and R_OBIECT.search(norm(context or "")) and not R_NUMARATOARE.search(context):
        t = " ".join(context.split())[:420]   # „HCL nr. 150-17.12.2026”: obiectul e doar în titlul paginii
    if sursa == "proiecte" and re.fullmatch(r"\W*(punct\w*|pct\.?|proiect\w*|anexa)?\W*\d{0,3}\W*(suplimentar\w*)?\W*", norm(t)) and (zi_din(context) or zi_din(titlu_pag)):   # „Punctul 14”: al cărei ședințe?
        z = zi_din(context) or zi_din(titlu_pag)
        t = f"{t} din {z[8:]}.{z[5:7]}.{z[:4]}"
    tf = norm(t + " " + fis).replace("_", " ")
    if sect.get("fara") and re.search(sect["fara"], tf):
        return None
    if sect.get("doar") and not re.search(sect["doar"], tf):
        if not sect.get("altele"):
            return None
        sursa = sect["altele"]
    if sursa != "hcl" and rand and R_COADA.search(R_DESCARCA.sub("", fara_rest(rand))) and norm(rand).startswith(norm(t)[:60]) and len(rand) < 400:
        t = R_DESCARCA.sub("", fara_rest(rand))   # la procese-verbale și dispoziții data face parte din titlu
    coada = R_COADA.search(R_DESCARCA.sub("", " " + fara_rest(rand)))
    if coada and len(set(re.findall(r"\d{1,2}[./-]\d{1,2}[./-]20\d\d", rand))) > 2:   # rândul cuprinde mai multe documente
        coada = None
    zi_coada = zi_din(coada.group(2)) if coada else None
    m = re.match(r".{3,160}?\.(?:pdf|docx?)\s+(?=\S)(.+)$", t, re.I)   # „1. Proiect de h. majoare_1.pdf HCL nr. 267/22.12.2026”: numele fișierului, apoi titlul
    if m and len(re.sub(r"[\W\d_]+", "", m.group(1))) >= 3 and not re.fullmatch(r"\W*(pdf|docx?|desc\w*)\W*", m.group(1), re.I):
        t = m.group(1)
    cu_data = t
    if sursa in ("pv", "dispozitii"):   # „07/12/2026 DISPOZIŢIE privind convocarea …”: data e și în coloana ei
        t = re.sub(r"^\W*\d{1,2}[./]\d{1,2}[./]20\d\d\s+(?=\D{12})", "", t)
    if sect.get("inlocuieste"):
        t = re.sub(sect["inlocuieste"][0], sect["inlocuieste"][1], t, flags=re.I)
        fis = re.sub(sect["inlocuieste"][0], sect["inlocuieste"][1], fis, flags=re.I)
    if sect.get("titlu") and sursa == sect["sursa"] and not norm(t).startswith(norm(sect["titlu"])[:6]):
        t = sect["titlu"] + t
    t = " ".join(re.sub(r"\b\d+\s+downloads?\b|\bEMPTY\b|\bPDF document\b", " ", t, flags=re.I).split())
    d = {"sursa": sursa, "url": url, "titlu": t, "pagina": pagina, "data": zi_coada or zi_din(t, *((cu_data,) if cu_data != t else ()), fis, context) or (data_pag if sursa != "hcl" else None)}
    if sursa in ("pv", "dispozitii", "proiecte") and not d["data"]:
        d["data"] = zi_din(titlu_pag) or zi_din(*reversed([x for x in urlparse(url).path.split("/") if x][-3:]))   # „…/sedinta-extraordinara-din-28-12-2026/proiect-nr-1/”
    if sursa == "proiecte" and re.fullmatch(r"\W*(proiect\w*( de hot\w*| hcl)?|p\.?h\.?c\.?l\.?)( nr\W*)?\W*\d{1,4}(\W*pdf)?\W*", norm(t)):   # „Proiect de hotărâre nr. 424”: din ce an?
        m = re.search(r"/(20[0-2]\d)/", url)
        d["titlu"] += f" din {m.group(1)}" if m else ""
    if sursa == "hcl":
        c = cap_rand(fara_rest(rand), t)
        if c:
            m = re.match(r"\W*(?:hcl|hot[aă]r[aâ]rea)\s*(?:nr\W*)?(\d{1,4})\b(?!\s*/)", c[2], re.I)
            if m and int(m.group(1)) != c[0]:   # „3 26.11.2026 HCL 312 PENTRU …”: primul număr e al rândului din tabel (Lugoj)
                c = (int(m.group(1)), c[1], c[2][m.end():])
            rest = re.sub(r"\b((?:[A-ZĂÂÎȘȚ]\s){4,}[A-ZĂÂÎȘȚ])\b", lambda m: m.group(1).replace(" ", ""), c[2])   # „H O T Ă R Â R E”
            rest = re.sub(r"^\W*((extra)?ordinar\w*|de îndată|convocat\w* de îndată)?\W*(hot[aă]r[aâ]re\w*)?\W*", "", R_DESCARCA.sub("", rest), flags=re.I).strip()
            d.update(nr=c[0], an=int(c[1][:4]), data=c[1], titlu=(f"Hotărârea nr. {c[0]} din {c[1][8:]}.{c[1][5:7]}.{c[1][:4]}" + (f": {rest}" if len(re.sub(r"\bhcl\b|\bnr\b|[\W\d_]+", "", rest, flags=re.I)) > 5 else ""))[:420])
            if e_anexa(text, fis):
                d["sursa"] = "hcl_anexe"
            return d
        mu = re.search(sect["nr_url"], url) if sect.get("nr_url") else None
        if mu:
            nr, a = int(mu.group(1)), int(mu.group(2))
            t = re.sub(r"\b((?:[A-ZĂÂÎȘȚ]\s){4,}[A-ZĂÂÎȘȚ])\b", lambda m: m.group(1).replace(" ", ""), t)   # „H O T Ă R Â R E”
            t = re.sub(r"^\W*(hot[aă]r[aâ]re\w*|hcl)\W*(nr\W*)?(\d+\s*/?\s*(20\d\d)?\W*)?", "", t, flags=re.I)
            d.update(nr=nr, an=a, titlu=f"Hotărârea nr. {nr} din {a}" + (f": {t}" if len(re.sub(r"[\W\d]+", "", t)) > 5 else ""), data=z if (z := zi_coada or zi_act(rand) or zi_act(d["titlu"])) and z[:4] == str(a) else None)
            return d
        if sect.get("nr_fisier") and not zi_coada and sect.get("an_din_url"):   # data din titlu e a altei hotărâri, citată în subiect
            d["data"] = None
        if sect.get("data_fisier"):   # „h_456_181226.pdf”
            m = re.search(sect["data_fisier"], fis)
            try:
                d["data"] = date(2000 + int(m.group(3)) % 100, int(m.group(2)), int(m.group(1))).isoformat() if m else None
            except ValueError:
                d["data"] = None
        elif sect.get("nr_fisier") and not zi_coada and d["data"]:   # data din subiect e a hotărârii modificate
            d["data"] = zi_act(t) or zi_din(fis)
        an = next((int(m.group(1)) for x in (context, titlu_pag, pagina) for m in [re.search(r"(?<!\d)(20[0-2]\d)(?!\d)", x or "")] if m), None)
        m = re.search(sect["nr_fisier"], fis, re.I) if sect.get("nr_fisier") else None
        if m or coada and coada.group(1):
            nr = int(m.group(1)) if m else int(coada.group(1))
            a = int(m.group(2)) if m and m.lastindex and m.lastindex > 1 else int(d["data"][:4]) if zi_coada or d["data"] else an
            if not zi_coada and sect.get("an_din_url"):   # fără dată în tabel: anul încărcării (ianuarie poate fi al anului trecut)
                x = re.search(r"/uploads/(20\d\d)/(\d\d)/", url)
                a = int(x.group(1)) - (x.group(2) == "01" and nr > 60) if x and int(x.group(1)) > 2022 else None
            if a and 0 < nr < 2000:
                if not norm(t).startswith("hot") or norm(t).startswith("hotarari ") or len(t) < 12 or norm(t) == norm(fis):
                    d["titlu"] = f"Hotărârea nr. {nr} din {a}" + (f": {t}" if len(re.sub(r"[\W\d]+", "", t)) > 12 and not norm(t).startswith("hotarari ") else "")
                d.update(nr=nr, an=a, data=d["data"] if d["data"] and int(d["data"][:4]) == a else None)
                return d
        m = re.match(r"\W*hotararea\s+nr\W*(\d{1,4})\s*/\s*(20\d\d)\b", norm(t))
        h = (int(m.group(1)), int(m.group(2)), None) if m and "guvern" not in norm(t) and int(m.group(1)) else hotarare((t, context or "", rand if len(rand or "") < 260 else "", fis), an or (int(data_pag[:4]) if data_pag else None))
        if not h:
            d["sursa"] = "hcl_anexe"
            return d
        d.update(nr=h[0], an=h[1], data=h[2] or (d["data"] if d["data"] and int(d["data"][:4]) == h[1] else None))
        if e_anexa(text, fis):
            d["sursa"] = "hcl_anexe"
    elif sursa in ("cu", "ac"):
        p = perioada(t) or perioada(fis)
        if p:
            if len(re.sub(r"[\W\d]+", "", t)) < 12 or norm(t).strip(" .") in ("documentul", "document", "aici"):
                d["titlu"] = f"{'Certificate de urbanism' if sursa == 'cu' else 'Autorizații de construire'}, {LUNI_RO[p[1].month - 1]} {p[1].year}"
            d["perioada"], d["data"] = p, p[1].isoformat() if p[1].isoformat() <= AZI else p[0].isoformat()
    elif sursa == "dispozitii" and sect.get("titlu") and d["data"] and not zi_din(d["titlu"]):
        d["titlu"] += f" - ședința din data de {d['data'][8:]}.{d['data'][5:7]}.{d['data'][:4]}"   # calendarul ia data din titlu
    elif sursa in ("angajari", "contracte", "pv") and (d["data"] or "") > AZI:
        d["data"] = data_pag if (data_pag or "9") <= AZI else None
    if sursa == "pv" and d["data"] and len(re.sub(r"[\W\d_]+", "", t)) < 14:   # „20261012 PV sedinta”, „20.02.2020”
        d["titlu"] = f"{'Minuta ședinței' if 'minut' in norm(t + fis) else 'Proces-verbal al ședinței'} din {d['data'][8:]}.{d['data'][5:7]}.{d['data'][:4]}"
    if sect.get("de_la") and (d["data"] or "9") < sect["de_la"]:
        return None
    return d


def e_anexa(text, fis):
    """Documentul e anexa, nu hotărârea; „Hot nr 311 modif anexa 1B.pdf” și „modificarea Anexei nr. 2” sunt hotărâri."""
    f = norm(fis).replace("_", " ").replace("-", " ")
    return bool(re.match(r"\W*(document\W+)?anex", norm(text)) or re.search(r"\banex", f) and not re.search(r"\b(modif\w*|compl\w*|cu|si)\W+anex", f))


def permis(ses, url):
    """robots.txt al gazdei, citit o dată pe rulare."""
    if not hasattr(ses, "s"):
        return True
    g = urlparse(url)
    R = ses.__dict__.setdefault("robots", {})
    if g.netloc not in R:
        R[g.netloc] = urllib.robotparser.RobotFileParser()
        try:
            r = ses.s.get(f"{g.scheme}://{g.netloc}/robots.txt", timeout=20)
            R[g.netloc].parse(r.text.splitlines() if r.status_code == 200 and "<html" not in r.text[:500].lower() else [])
        except requests.RequestException:
            R[g.netloc].parse([])
    return R[g.netloc].can_fetch(config.USER_AGENT, url)


def din_national(sect, slug, site):
    """Hotărârile, procesele-verbale și proiectele, cu regulile cititorului național, dar cu mai multe pagini și mai mult timp."""
    from . import national as N
    vechi = N.MAX_PAGINI, N.MAX_SECUNDE
    N.MAX_PAGINI, N.MAX_SECUNDE = sect.get("max", 260), sect.get("secunde", 900)
    try:
        r = N.Colectare({"slug": slug, "nume": slug, "tip": "municipiu", "judet": "", "site": site, "pagini": sect["national"]}).ruleaza()
    finally:
        N.MAX_PAGINI, N.MAX_SECUNDE = vechi
    log.info("cititorul național: %s, %d pagini, %s", r["stare"], r["pagini_citite"], r["hcl_pe_ani"])
    pag = (sect["national"] or [site])[0]
    for i, (nr, an, z, t, u) in enumerate(r["hcl"]):   # „363 22/12/2026 privind …”
        c = cap_rand(t)
        if c and c[0] == nr and len(c[2]) > 5:
            r["hcl"][i] = [nr, an, z or c[1], f"Hotărârea nr. {nr} din {c[1][8:]}.{c[1][5:7]}.{c[1][:4]}: " + R_DESCARCA.sub("", c[2]).strip(), u]
    out = [{"sursa": "hcl", "url": u, "titlu": t, "pagina": pag, "data": z, "nr": nr, "an": an} for nr, an, z, t, u in r["hcl"]]
    for k in ("pv", "proiecte"):
        if k in (sect.get("doar_surse") or (k,)):
            out += [{"sursa": k, "url": u, "titlu": t, "pagina": pag, "data": z} for z, t, u in r[k]]
    return out


def pagini(ses, sect, comune, stiute=()):
    """Parcurge paginile unei secțiuni HTML. stiute: paginile actelor strânse deja (vezi „detaliu”)."""
    detaliu = re.compile(sect["detaliu"]) if sect.get("detaliu") and stiute else None
    U = [re.compile(x) for x in sect.get("urmeaza") or []]
    act = re.compile(sect["pagina_act"]) if sect.get("pagina_act") else None
    UT = re.compile(sect["urmeaza_text"]) if sect.get("urmeaza_text") else None
    nu = re.compile(sect["nu"]) if sect.get("nu") else None
    coada, vazute, out, docs, n = deque((u, "") for u in sect["start"]), set(sect["start"]), [], set(), 0
    gazde = {".".join(urlparse(u).netloc.split(".")[-2:]) for u in sect["start"]}
    while coada and n < sect.get("max", 60):
        url, ctx = coada.popleft()
        if not permis(ses, url):
            log.info("robots.txt nu permite: %s", url)
            continue
        n += 1
        try:
            L = citeste(ses.html(url), url)
        except (requests.RequestException, ValueError) as e:
            log.info("%s: %s", url, str(e)[:160])
            continue
        gasit = False
        for u, t, s, r in L:
            e_act = act and act.search(u)
            if e_act and sect.get("fara_query"):
                u = u.split("?")[0]
            if e_act or DOC.search(u):
                if u in comune or u in docs or e_act and len(t) < 8:
                    continue
                d = element(sect, u, t, r, s, "" if e_act else ctx, url)
                if d:
                    docs.add(u)
                    out.append(d)
                    gasit = True
            elif u not in vazute and u not in comune and ".".join(urlparse(u).netloc.split(".")[-2:]) in gazde and (any(x.search(u) for x in U) or UT and UT.search(norm(t))) and not (nu and nu.search(u)):
                vazute.add(u)
                if detaliu and u in stiute and detaliu.search(u):
                    continue
                coada.append((u, t if not re.fullmatch(r"\W*\d{0,4}\W*|(următoarea|ultima|prima|next|last).*", t, re.I) else ""))
        if sect.get("pagina_e_document") and not gasit and ctx:
            d = element(sect, url, ctx, "", "", ctx, url)
            if d:
                out.append(d)
    log.info("%s: %d pagini, %d documente", sect["sursa"], n, len(out))
    return out


def numere(ses, sect, stiute=()):
    """Paginile numerotate („/hcl/2026/601”), când lista site-ului nu se poate răsfoi automat: pe ani, de la numărul 1 până la cinci
    lipsuri la rând. Paginile știute nu se redeschid."""
    out, n = [], 0
    if not permis(ses, sect["numere"].format(an=AN, nr=1)):
        log.info("robots.txt nu permite: %s", sect["numere"])
        return out
    for an in range(AN, sect.get("de_la_an", AN - 2) - 1, -1):
        nr = lipsa = 0
        while lipsa < 5 and nr < 1500 and n < sect.get("max", 2500):
            nr += 1
            url = sect["numere"].format(an=an, nr=nr)
            if url in stiute:
                lipsa = 0
                continue
            n += 1
            try:
                t = ses.html(url)
            except (requests.RequestException, ValueError):
                lipsa += 1
                continue
            m = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S | re.I) or re.search(r"<title>(.*?)</title>", t, re.S | re.I)
            t = fara_rest(re.sub(r"<[^>]+>", " ", H.unescape(m.group(1)))) if m else ""
            if not re.search(rf"\b{nr}\b", t):   # pagina de eroare sau altă pagină
                lipsa += 1
                continue
            lipsa = 0
            d = element(sect, url, t, "", "", "", url)
            if d:
                out.append(d)
    log.info("%s (numerotate): %d pagini, %d documente", sect["sursa"], n, len(out))
    return out


def wordpress(ses, sect, baza):
    """Articolele din categoriile WordPress ale secțiunii, prin wp-json."""
    out = []
    if not permis(ses, f"{baza}/wp-json/wp/v2/posts"):
        log.info("robots.txt nu permite wp-json: %s", baza)
        return out
    for slug in sect.get("wp") or sect["wp_tip"]:
        try:
            c = [{"id": None}] if sect.get("wp_tip") else ses.s.get(f"{baza}/wp-json/wp/v2/categories", params={"slug": slug, "_fields": "id"}, timeout=60).json()
            if not c:
                log.info("categoria %s nu există", slug)
                continue
            for p in range(1, 1 + (sect.get("max", 1000) + 99) // 100):
                time.sleep(ses.delay)
                r = ses.s.get(f"{baza}/wp-json/wp/v2/{slug if sect.get('wp_tip') else 'posts'}", params={**({} if sect.get("wp_tip") else {"categories": c[0]["id"]}), "per_page": 100, "page": p, "_fields": "link,title,date,content"}, timeout=90)
                if r.status_code != 200:
                    break
                P = r.json()
                for x in P:
                    ctx = fara_rest(re.sub(r"<[^>]+>", " ", H.unescape(x["title"]["rendered"])))
                    L = [y for y in citeste((x.get("content") or {}).get("rendered") or "", x["link"]) if DOC.search(y[0])]
                    v = set()
                    for u, t, s, rand in L:
                        if u in v:
                            continue
                        v.add(u)
                        d = element(sect, u, t if len(L) > 1 else "", rand if len(L) > 1 else "", s, ctx, x["link"], (x.get("date") or "")[:10] or None)
                        if d:
                            out.append(d)
                    if not L and sect.get("pagina_e_document"):
                        d = element(sect, x["link"], ctx, "", "", ctx, x["link"], (x.get("date") or "")[:10] or None)
                        if d:
                            out.append(d)
                if len(P) < 100:
                    break
        except (requests.RequestException, ValueError, KeyError) as e:
            log.info("%s: %s", slug, str(e)[:160])
    log.info("%s (WordPress): %d documente", sect["sursa"], len(out))
    return out


def citeste_oras(ses, slug, stiute=()):
    C = configuratii()[slug]
    comune = set()   # documentele și paginile din meniu, prezente pe toate paginile: nu țin de nicio secțiune
    try:
        comune = {x[0] for x in citeste(ses.html(C["baza"]), C["baza"])} - {u for s in C["sectiuni"] for u in s.get("start") or []}
    except (requests.RequestException, ValueError) as e:
        log.info("%s: %s", C["baza"], str(e)[:160])
    if not C.get("exclude_meniul", True):
        comune = {x for x in comune if DOC.search(x)}
    out, urls, acte = [], set(), set()
    for s in C["sectiuni"]:
        for d in (din_national(s, slug, C["baza"]) if "national" in s else numere(ses, s, stiute) if s.get("numere") else wordpress(ses, s, C["baza"].rstrip("/")) if s.get("wp") or s.get("wp_tip") else pagini(ses, s, comune, stiute)):
            if "national" in s and (d.get("an"), d.get("nr")) in acte:   # secțiunile scrise de mână au întâietate
                continue
            if d["url"] not in urls:
                urls.add(d["url"])
                if d["sursa"] == "hcl" and d.get("nr"):
                    acte.add((d["an"], d["nr"]))
                out.append(d)
    return out


def proba(slug):
    """Ce ar strânge configurația, fără să salveze nimic."""
    from collections import Counter

    from .alte_orase import ORASE, Sesiune
    ses = Sesiune(delay=configuratii().get(slug, {}).get("pauza", 0.5))
    L = ORASE[slug](ses) if slug in ORASE else citeste_oras(ses, slug)
    print("=====", slug, len(L), dict(Counter(d["sursa"] for d in L)))
    for s in dict.fromkeys(d["sursa"] for d in L):
        G = [d for d in L if d["sursa"] == s]
        print(f"-- {s}: {len(G)}; cu dată {sum(1 for d in G if d.get('data'))}; pe ani {dict(sorted(Counter((d.get('data') or '-')[:4] if s != 'hcl' else str(d['an']) for d in G).items()))}")
        for d in G[:3] + G[len(G) // 2:len(G) // 2 + 2] + G[-1:]:
            print("     ", d.get("nr", ""), d.get("data"), "|", d["titlu"][:140], ">", d["url"][-90:])


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    for x in sys.argv[1:]:
        proba(x)
