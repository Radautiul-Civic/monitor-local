"""Colectarea de pe site-urile primăriilor care nu folosesc același șablon WordPress ca Rădăuțiul și Fălticeniul.

Fiecare oraș are o funcție care citește paginile lui și întoarce documentele găsite: hotărâri (cu număr, an și, când
se poate, data adoptării), procese-verbale, proiecte, convocări. Documentele intră în aceeași bază de date ca la
Rădăuți (o „postare” pe document, legată de pagina din care vine), ca descărcarea și extragerea textului să meargă
la fel.

  python -m monitor_colector.alte_orase vatradornei | campulung | suceava
"""
import argparse
import json
import logging
import os
import re
import sys
import time
from html.parser import HTMLParser
from datetime import date
from urllib.parse import urljoin, unquote

import requests

from . import config
from .collect import _pseudo_post, _sid
from .parse import norm

log = logging.getLogger("alte_orase")
DOC = re.compile(r"\.(pdf|docx?|odt)(?:$|\?)", re.I)
LUNI = {"ianuarie": 1, "februarie": 2, "martie": 3, "aprilie": 4, "mai": 5, "iunie": 6, "iulie": 7, "august": 8,
        "septembrie": 9, "octombrie": 10, "noiembrie": 11, "decembrie": 12}


class Linkuri(HTMLParser):
    """Linkurile unei pagini, fiecare cu textul lui și cu ultimul titlu de secțiune (h1-h6, summary, buton de tab) dinainte."""
    TITLURI = {"h1", "h2", "h3", "h4", "h5", "h6", "summary", "button"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.linkuri, self.titlu, self._t, self._a = [], "", None, None

    def handle_starttag(self, tag, attrs):
        if tag in self.TITLURI:
            self._t = []
        if tag == "a":
            self._a = [dict(attrs).get("href") or "", []]

    def handle_data(self, data):
        if self._t is not None:
            self._t.append(data)
        if self._a is not None:
            self._a[1].append(data)

    def handle_endtag(self, tag):
        if tag in self.TITLURI and self._t is not None:
            t = " ".join("".join(self._t).split())
            if t:
                self.titlu = t
            self._t = None
        if tag == "a" and self._a is not None:
            self.linkuri.append((self._a[0], " ".join("".join(self._a[1]).split()), self.titlu))
            self._a = None


def linkuri(html, baza):
    p = Linkuri()
    p.feed(html or "")
    return [(urljoin(baza, h), t, s) for h, t, s in p.linkuri if h and not h.startswith(("mailto:", "tel:", "javascript:"))]


def data_din(text):
    """Prima dată dintr-un text: 25.02.2026, 25-02-2026, „25 februarie 2026”. „31.30.2026” (greșit chiar pe site) nu e o dată."""
    z = _data_din(text)
    try:
        return date.fromisoformat(z).isoformat() if z else None
    except ValueError:
        return None


def _data_din(text):
    t = norm(unquote(text or ""))
    m = re.search(r"(\d{1,2})[.\-/_](\d{1,2})[.\-/_](20\d\d)", t)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    m = re.search(r"(\d{1,2})[\s\-_]+(" + "|".join(LUNI) + r")[\s\-_]+(20\d\d)", t)
    if m:
        return f"{m.group(3)}-{LUNI[m.group(2)]:02d}-{int(m.group(1)):02d}"
    return None


def randuri_robots(t):
    """Rândurile din robots.txt. Unele fișiere încep cu un semn invizibil (BOM), din cauza căruia „User-agent: *” nu era recunoscut, iar interdicția se pierdea."""
    return re.sub(r"^(?:\ufeff|ï»¿|\s)+", "", t or "").splitlines() if "<html" not in (t or "")[:500].lower() else []


class Sesiune:
    def __init__(self, delay=config.REQUEST_DELAY):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = config.USER_AGENT
        self.delay = delay

    def lant_complet(self, url):
        """Unele site-uri (primariasv.ro) trimit doar certificatul lor, fără certificatul intermediar al emitentului.
        Browserele îl descarcă singure, din adresa „CA Issuers” din certificat; Python nu. Facem la fel ca browserele:
        luăm intermediarul de acolo și îl adăugăm la lista de autorități de încredere (verificarea TLS rămâne pornită;
        intermediarul trebuie să fie semnat de o autoritate din lista standard, altfel conexiunea tot e refuzată).
        Aprobat de Luca Ciubotaru, 15.12.2026."""
        import ssl
        import tempfile
        from urllib.parse import urlparse

        import certifi
        from cryptography import x509
        from cryptography.hazmat.primitives.serialization import Encoding
        from cryptography.x509.oid import AuthorityInformationAccessOID, ExtensionOID
        host = urlparse(url).hostname
        leaf = x509.load_pem_x509_certificate(ssl.get_server_certificate((host, 443)).encode())
        aia = leaf.extensions.get_extension_for_oid(ExtensionOID.AUTHORITY_INFORMATION_ACCESS).value
        pem = b""
        for d in aia:
            if d.access_method == AuthorityInformationAccessOID.CA_ISSUERS:
                der = requests.get(d.access_location.value, timeout=30).content
                try:
                    c = x509.load_der_x509_certificate(der)
                except ValueError:
                    c = x509.load_pem_x509_certificate(der)
                pem += c.public_bytes(Encoding.PEM)
        if not pem:
            raise RuntimeError(f"{host}: certificatul nu indică emitentul (CA Issuers)")
        f = tempfile.NamedTemporaryFile("wb", suffix=".pem", delete=False)
        f.write(open(certifi.where(), "rb").read() + b"\n" + pem)
        f.close()
        self.s.verify = f.name
        os.environ["REQUESTS_CA_BUNDLE"] = f.name   # și pentru descărcarea documentelor, în același proces
        log.info("%s: lanțul de certificate completat cu intermediarul din AIA", host)

    def html(self, url):
        time.sleep(self.delay)
        try:
            r = self.s.get(url, timeout=config.TIMEOUT)
        except requests.exceptions.SSLError:
            if self.s.verify is not True:
                raise
            self.lant_complet(url)
            r = self.s.get(url, timeout=config.TIMEOUT)
        r.raise_for_status()
        r.encoding = r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else "utf-8"
        return r.text


# ---------------------------------------------------------------- Vatra Dornei (WordPress, pagini cu liste pe ani)

def vatradornei(ses, baza="https://primariavatradornei.ro"):
    """Pagina „Consiliu local”: hotărârile pe ani („HOTĂRÂREA NR. 28” sub titlul „2026”), procesele-verbale, ședințele."""
    pag = baza + "/consiliu-local/"
    out = []
    for url, text, sec in linkuri(ses.html(pag), pag):
        if not DOC.search(url):
            continue
        tn, sn, fn = norm(text), norm(sec), norm(unquote(url.rsplit("/", 1)[-1]))
        an = re.search(r"\b(20\d\d)\b", sec) or re.search(r"/uploads/(20\d\d)/", url)
        m = re.search(r"hotarare\w*\s*nr\.?\s*(\d{1,4})", tn) or re.search(r"\bhcl[\s_-]*0*(\d{1,4})\b", fn)
        if m and re.match(r"20\d\d$", sec.strip()):
            out.append({"sursa": "hcl", "url": url, "titlu": text, "pagina": pag, "nr": int(m.group(1)), "an": int(re.search(r"20\d\d", sec).group(0)),
                        "data": data_din(fn) or data_din(text)})
        elif "proces" in tn or "proces" in sn or re.search(r"\bpv\b", fn):
            out.append({"sursa": "pv", "url": url, "titlu": text or fn, "pagina": pag, "data": data_din(text) or data_din(fn)})
        elif "raport" in sn and "consilier" in sn:
            out.append({"sursa": "rapoarte", "url": url, "titlu": f"{text} ({sec})", "pagina": pag})
        elif "proiect" in tn or "proiect" in sn or "invitat" in tn or "sedint" in sn:
            out.append({"sursa": "proiecte", "url": url, "titlu": text or fn, "pagina": pag, "data": data_din(text) or data_din(fn)})
    return out


# ---------------------------------------------------------------- Câmpulung Moldovenesc (platformă proprie, ședințe pe ani)

def campulung(ses, baza="https://campulungmoldovenesc.ro", ani=None, pagini_max=400):
    """Arhiva ședințelor (?an=AAAA) și pagina fiecărei ședințe: ordinea de zi, procesul-verbal, minuta, hotărârile (hcl_145.doc)
    cu anexele. Data ședinței vine din adresa paginii („...-din-data-de-29-10-2026”)."""
    from datetime import date
    ani = ani or list(range(date.today().year, 2014, -1))
    out, vazute, n = [], set(), 0
    for an in ani:
        idx = f"{baza}/consiliul-local/sedinte?an={an}"
        try:
            L = linkuri(ses.html(idx), idx)
        except requests.RequestException as e:
            log.info("%s: %s", idx, e)
            continue
        for url, text, sec in L:
            if "/consiliul-local/sedinte/" not in url or url in vazute or "?an=" in url:
                continue
            vazute.add(url)
            zi = data_din(unquote(url))
            if not zi:
                continue
            n += 1
            if n > pagini_max:
                return out
            try:
                D = linkuri(ses.html(url), url)
            except requests.RequestException as e:
                log.info("%s: %s", url, e)
                continue
            for du, dt, ds in D:
                if not DOC.search(du):
                    continue
                tn, fn = norm(dt), norm(unquote(du.rsplit("/", 1)[-1]))
                titlu = f"{dt or fn} - ședința din {zi}"
                if "ordinea de zi" in tn or "/infodispprimar/" in du.lower():
                    out.append({"sursa": "dispozitii", "url": du, "titlu": "Convocare / ordinea de zi " + titlu, "pagina": url, "data": zi})
                elif "proces" in tn or "minuta" in tn or "/infosedinte/" in du.lower():
                    out.append({"sursa": "pv", "url": du, "titlu": titlu, "pagina": url, "data": zi})
                elif "/infohcl/" in du.lower():
                    m = re.search(r"\bhcl[\s_-]*(\d{1,4})", fn)
                    if m and "anexa" not in tn:
                        out.append({"sursa": "hcl", "url": du, "titlu": f"Hotărârea nr. {m.group(1)} din {zi}", "pagina": url, "nr": int(m.group(1)), "an": int(zi[:4]), "data": zi})
                    else:
                        out.append({"sursa": "hcl_anexe", "url": du, "titlu": titlu, "pagina": url, "data": zi})
                elif "/infophcl/" in du.lower():
                    out.append({"sursa": "proiecte", "url": du, "titlu": titlu, "pagina": url, "data": zi})
    # declarațiile de avere și de interese ale consilierilor din mandatul curent (pagina Consiliului Local)
    try:
        from .componenta import parse_campulung
        pag = f"{baza}/consiliul-local/"
        for c in parse_campulung(ses.html(pag), baza):
            for fel, src in (("avere", "decl_avere_cl"), ("interese", "decl_interese_cl")):
                for d in c.get(fel) or []:
                    out.append({"sursa": src, "url": d["url"], "titlu": f"Declarație de {fel} - {c['nume']}", "pagina": pag, "data": None})
    except requests.RequestException as e:
        log.info("declarațiile consilierilor: %s", e)
    return out


# ---------------------------------------------------------------- Suceava (Lotus Domino: o bază de date pe an, vederi HTML)

def _randuri_domino(html):
    """Rândurile unei vederi Domino („domino-viewentry”): (text simplu, [(href, text link)])."""
    import html as H
    out = []
    # din 2023: <tr class="domino-viewentry">; până în 2022: <tr valign="top"> (aceeași vedere, alt șablon)
    for bucata in re.split(r'<tr(?=[^>]*(?:class="domino-viewentry"|valign="top"))[^>]*>', html or "")[1:]:
        bucata = bucata.split("</tr>")[0]
        lk = [(H.unescape(h), " ".join(H.unescape(re.sub(r"<[^>]+>", " ", t)).split()))
              for h, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', bucata, flags=re.S)]
        text = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<p[^>]*class=\"meta.*", "", bucata, flags=re.S))).split())
        out.append((text, lk, bucata))
    return out


def suceava(ses, baza="https://www.primariasv.ro", ani=None, sedinte_ani=None):
    """Hotărârile pe ani (vederea HotarariPortal, din 2006) și ședințele (vwPortalSedinte, din 2023), cu documentele fiecărei
    ședințe: proiectele de hotărâre, convocarea, procesul-verbal (vwPortalSedinteDetalii)."""
    from datetime import date
    an_curent = date.today().year
    ani = ani or list(range(an_curent, 2005, -1))
    out = []
    pag_hcl = baza + "/dm_suceava/site.nsf/pagini/hotarari+ale+consiliului+local-0000167A"
    for an in ani:
        v = f"{baza}/dm_suceava/{an}/hotarari.nsf/HotarariPortal?OpenView&Count=-1"
        try:
            R = _randuri_domino(ses.html(v))
        except requests.RequestException as e:
            log.info("%s: %s", v, e)
            continue
        for text, lk, _ in R:
            docs = [(urljoin(v, h), t) for h, t in lk if "$file" in h.lower()]
            if not docs:
                continue
            m = re.match(r"Nr\.?\s*([\d.]+)\s+din\s+(\d{1,2}\.\d{1,2}\.\d{4})\s*(.*)", text)
            if not m:
                continue
            nr, zi, zi_ro, titlu = int(m.group(1).replace(".", "")), data_din(m.group(2)), m.group(2), m.group(3).strip()
            if nr > 5000 or "informarea secretarului" in norm(titlu):   # informările secretarului despre ședințe, nu hotărâri
                for u, t in docs:
                    out.append({"sursa": "pv", "url": u, "titlu": f"{titlu} (nr. {nr} din {zi_ro})", "pagina": pag_hcl, "data": zi})
                continue
            u0, _ = docs[0]
            out.append({"sursa": "hcl", "url": u0, "titlu": f"Hotărârea nr. {nr} din {zi_ro}: {titlu}", "pagina": pag_hcl, "nr": nr, "an": int(zi[:4]) if zi else an, "data": zi})
            for u, t in docs[1:]:
                out.append({"sursa": "hcl_anexe", "url": u, "titlu": f"Anexă la HCL nr. {nr}/{zi_ro}: {re.sub(r'^Descarc[ăa]\s*-\s*', '', t)}", "pagina": pag_hcl, "data": zi})
    pag_sed = baza + "/dm_suceava/site.nsf/pagini/sedinte+ale+consiliului+local-00001672"
    for an in (sedinte_ani or [a for a in ani if a >= 2023]):
        v = f"{baza}/dm_suceava/{an}/hotarari.nsf/vwPortalSedinte?OpenView&Count=-1"
        try:
            R = _randuri_domino(ses.html(v))
        except requests.RequestException as e:
            log.info("%s: %s", v, e)
            continue
        for text, _, bucata in R:
            cat = re.search(r"RestrictToCategory=([0-9A-F]{32})", bucata)
            zi = data_din(text)
            if not cat or not zi:
                continue
            tip = "extraordinară" if "extraordinar" in norm(text) else "ordinară"
            dv = f"{baza}/dm_suceava/{an}/hotarari.nsf/vwPortalSedinteDetalii?OpenView&RestrictToCategory={cat.group(1)}&Count=-1"
            try:
                h = ses.html(dv)
            except requests.RequestException as e:
                log.info("%s: %s", dv, e)
                continue
            categorie = ""
            for rand in re.split(r"<tr[^>]*>", h)[1:]:
                import html as H
                t = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", rand.split("</tr>")[0])).split())
                c = re.match(r"(0\d\.\s*[^\d]{3,40}?)(?:\s|$)", t)
                if c and not re.search(r"\$file", rand, re.I):
                    categorie = norm(c.group(1))
                    continue
                for h_, lt in re.findall(r'<a[^>]+href="([^"]*\$FILE[^"]*)"[^>]*>(.*?)</a>', rand, flags=re.S | re.I):
                    u = urljoin(dv, H.unescape(h_))
                    descr = re.sub(r"\s*Descarc[ăa]\s*-.*$", "", t).strip()[:300] or " ".join(re.sub(r"<[^>]+>", " ", lt).split())
                    titlu = f"{descr} - ședința {tip} din {zi[8:]}.{zi[5:7]}.{zi[:4]}"
                    if "proiect" in categorie:
                        out.append({"sursa": "proiecte", "url": u, "titlu": titlu, "pagina": pag_sed, "data": zi})
                    elif "proces" in categorie or "proces-verbal" in norm(descr) or "proces verbal" in norm(descr):
                        out.append({"sursa": "pv", "url": u, "titlu": titlu, "pagina": pag_sed, "data": zi})
                    else:   # 01.Ședința: convocarea, ordinea de zi, materialele generale
                        out.append({"sursa": "dispozitii", "url": u, "titlu": "Ședința: " + titlu, "pagina": pag_sed, "data": zi})
    return out


# ---------------------------------------------------------------- Comune din județul Suceava

LUNA_AN = re.compile(r"\b(" + "|".join(LUNI) + r")\s+(20\d\d)\b")


def _luna_an(text):
    """„HCL luna august 2021” -> 2021-08-01 (ședința e în luna aceea; ziua exactă vine din textul hotărârii)."""
    m = LUNA_AN.search(norm(text or ""))
    return f"{m.group(2)}-{LUNI[m.group(1)]:02d}-01" if m else None


PERSONALE = re.compile(r"casatori|public\.?\s*casat|oferta\s*\d|declarat\w*\s+de\s+(avere|interese)|anexa\s*1c|cerere\s+de\s+inscriere", re.I)


def bilca(ses, baza="https://primaria-bilca.ro"):
    """WordPress: lista fișierelor încărcate (wp-json/wp/v2/media), cu titluri ca „Bilca, HCL 88 din 14 decembrie 2026”,
    „Bilca, DP 357 din 08 decembrie 2026”. Publicațiile de căsătorie, ofertele de vânzare a terenurilor (Legea 17/2013)
    și alte documente cu date personale nu se iau."""
    out, pag = [], 1
    while True:
        time.sleep(ses.delay)
        r = ses.s.get(f"{baza}/wp-json/wp/v2/media", params={"per_page": 100, "page": pag, "_fields": "id,date,title,source_url,post,mime_type"},
                      timeout=config.TIMEOUT)
        if r.status_code == 400:   # dincolo de ultima pagină
            break
        r.raise_for_status()
        L = r.json()
        if not L:
            break
        for m in L:
            u = m.get("source_url") or ""
            if not DOC.search(u):
                continue
            import html as H
            t = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", (m.get("title") or {}).get("rendered") or "")).split())
            tn, fn = norm(t), norm(unquote(u.rsplit("/", 1)[-1]))
            if PERSONALE.search(tn) or PERSONALE.search(fn):
                continue
            zi = data_din(t) or data_din(fn)
            sursa = None
            h = re.search(r"\bhcl\b\.?\s*(?:nr\.?\s*)?(\d{1,3})\b", tn) or re.search(r"\bhcl[\s_-]*(?:nr[\s_-]*)?(\d{1,3})\b", fn)
            if h and "proiect" not in tn:
                an = int(zi[:4]) if zi else int(m["date"][:4])
                out.append({"sursa": "hcl", "url": u, "titlu": t, "pagina": baza + "/hotarari-de-consiliu-local/", "nr": int(h.group(1)), "an": an, "data": zi})
                continue
            if re.search(r"\b(dp|dispozit)", tn):
                sursa = "dispozitii"
            elif "proces" in tn or re.search(r"\bpv\b", tn):
                sursa = "pv"
            elif "proiect" in tn or "convoca" in tn or "ordinea de zi" in tn or "ordine de zi" in tn:
                sursa = "proiecte"
            elif re.search(r"\bbuget|executi[ae]\s+bug|bilant|cont\s+de\s+executie", tn):
                sursa = "buget"
            if sursa:
                out.append({"sursa": sursa, "url": u, "titlu": t, "pagina": f"{baza}/?p={m.get('post') or ''}", "data": zi or m["date"][:10]})
        pag += 1
        if pag > 200:
            break
    return out


def fratautiivechi(ses, baza="https://www.primariafratautiivechi.ro", ani=None):
    """Platforma Prometeus („Primăria Ta”): date JSON la /api/<colecție>/search?archiveYear=AAAA&page[number]=N:
    hotărârile (cu număr și dată), proiectele de hotărâre, convocările și procesele-verbale ale ședințelor."""
    from datetime import date
    ani = ani or list(range(date.today().year, 2018, -1))
    COL = {"adopted_decisions": ("hcl", "/hotarari-adoptate"), "draft_decisions": ("proiecte", "/proiecte-de-hotarari"),
           "convocation_agendas": ("proiecte", "/convocare-si-ordine-de-zi"), "verbal_sessions": ("pv", "/procese-verbale-sedinte")}
    out, vazute = [], set()
    for col, (sursa, pag) in COL.items():
        for an in ani:
            n = 1
            while True:
                time.sleep(ses.delay)
                try:
                    r = ses.s.get(f"{baza}/api/{col}/search", params={"title": "", "archiveYear": an, "page[number]": n}, timeout=config.TIMEOUT)
                except requests.RequestException as e:
                    log.info("%s %s: %s", col, an, e)
                    break
                if r.status_code != 200:
                    break
                j = r.json()
                L = next((v for v in j.values() if isinstance(v, list)), [])
                for x in L:
                    d = x.get("document") or {}
                    u = d.get("url") if isinstance(d, dict) else None
                    if not u or (col, x.get("id")) in vazute:
                        continue
                    vazute.add((col, x.get("id")))
                    u = urljoin(baza + "/", u.lstrip("/"))
                    zi = (x.get("add_date") or "")[:10] or None
                    t = " ".join((x.get("title") or "").split())
                    if sursa == "hcl" and x.get("adopted_number"):
                        nr = int(x["adopted_number"])
                        out.append({"sursa": "hcl", "url": u, "titlu": f"Hotărârea nr. {nr}/{zi[8:]}.{zi[5:7]}.{zi[:4]}: {t}" if zi else t,
                                    "pagina": baza + pag, "nr": nr, "an": int(zi[:4]) if zi else an, "data": zi})
                    else:
                        out.append({"sursa": "proiecte" if sursa == "hcl" else sursa, "url": u, "titlu": t, "pagina": baza + pag, "data": zi})
                last = int((j.get("pagination") or {}).get("last_page") or 0)
                if n >= last or not L:
                    break
                n += 1
    return out


def fratautiinoi(ses, baza="https://www.primaria-fratautii-noi.ro"):
    """Site cu postări pe secțiuni (/posts/<secțiune>?page=N): fiecare postare are un titlu („HCL Ședință ordinară octombrie”,
    „HCL luna august 2021”), data publicării și fișierele. Numărul hotărârii nu e în titlu: se citește din text, după descărcare
    (python -m monitor_colector.alte_orase fratautiinoi --numere)."""
    SECT = {"hotarari-autoritati-deliberative": "hcl", "proiecte-sedinte": "proiecte", "dispozitiile-autoritatii-executive": "dispozitii",
            "documente-informatii-financiare": "buget", "alte-documente": None}
    import html as H
    out = []
    for sec, sursa in SECT.items():
        n = 1
        while n < 300:
            pag = f"{baza}/posts/{sec}" + (f"?page={n}" if n > 1 else "")
            try:
                h = ses.html(pag)
            except requests.RequestException as e:
                log.info("%s: %s", pag, e)
                break
            posts = re.split(r'<div class="news-post">', h)[1:]
            if not posts:
                break
            for p in posts:
                tm = re.search(r'<h2 class="post-title">(.*?)</h2>', p, re.S)
                titlu = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", tm.group(1))).split()) if tm else ""
                pub = re.search(r'<time datetime="(\d{4}-\d\d-\d\d)"', p)
                zi = data_din(titlu) or _luna_an(titlu)
                for href, inner in re.findall(r'<a href="([^"]*/uploads/[^"]+)"[^>]*>(.*?)</a>', p, re.S):
                    u = urljoin(baza, H.unescape(href))
                    if not DOC.search(u):
                        continue
                    ft = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", inner)).replace("PDF:", "").split())
                    tn = norm(titlu + " " + ft)
                    if PERSONALE.search(tn):
                        continue
                    s_ = sursa
                    if s_ is None:
                        s_ = "pv" if "proces" in tn else "proiecte" if ("proiect" in tn or "convoca" in tn) else None
                    if s_ is None:
                        continue
                    if s_ == "hcl" and "proiect" in norm(ft):
                        s_ = "proiecte"
                    out.append({"sursa": s_, "url": u, "titlu": f"{ft} ({titlu})" if titlu else ft, "pagina": pag,
                                "data": zi or (pub.group(1) if pub else None), "an_titlu": int(zi[:4]) if zi else None})
            if f"page={n + 1}" not in h:
                break
            n += 1
    return out


def numere_din_text(store, oras):
    """Hotărârile fără număr în pagina sursă (Frătăuții Noi): numărul și data din textul documentului descărcat
    de la semnături („Frătăuții Noi, 31.07.2025 Nr. 63”) sau din antet („HOTĂRÂREA nr. 45 din 28.08.2025”). Anexele nu se numără."""
    from datetime import date as _date
    rx = re.compile(r"hotarare(?:a)?\s*(?:nr\.?|numarul)\s*[:.]?\s*(\d{1,3})\b(?:[^\n]{0,40}?\bdin\s*(?:data\s*(?:de)?\s*)?([0-3]?\d[.\-/ ][01]?\d[.\-/ ](?:20)?\d\d|[0-3]?\d\s+[a-z]+\s+20\d\d))?")
    rows = store.db.execute("SELECT p.wp_id, p.title, p.date, d.url, d.text_path FROM posts p JOIN documents d ON d.wp_id=p.wp_id "
                            "WHERE p.source='hcl' AND d.text_path IS NOT NULL").fetchall()
    store.db.execute("DELETE FROM hcl WHERE wp_id IN (SELECT wp_id FROM posts WHERE source='hcl')")   # numerele se recitesc de fiecare dată
    n = 0
    for wp_id, titlu, data, url, tp in rows:
        try:
            _tot = open(tp, encoding="utf-8", errors="replace").read()
            txt = norm(_tot[:4000])
        except OSError:
            continue
        if norm(titlu or "").startswith("anex"):
            continue
        # la semnături: „Frătăuții Noi, 31.07.2025 Nr. 63” (cel mai sigur loc); altfel „Hotărârea nr. 63 din ...” în primele rânduri
        coada = list(re.finditer(r"([0-3]?\d)\s*\.\s*([01]?\d)\s*\.\s*(20\d\d)\s*,?\s*nr\.?\s*(\d{1,3})\b", norm(_tot[-2000:])))
        if coada:
            c_ = coada[-1]
            nr, zi = int(c_.group(4)), f"{c_.group(3)}-{int(c_.group(2)):02d}-{int(c_.group(1)):02d}"
        else:
            m = rx.search(txt[:400])   # doar în antet: mai jos, „hotărârea nr. X” e de obicei alta, citată
            if not m:
                continue
            nr = int(m.group(1))
            zi = data_din(m.group(2)) if m.group(2) else None
            if not zi and m.group(2):
                mm = re.match(r"([0-3]?\d)[.\-/ ]([01]?\d)[.\-/ ](\d\d)$", m.group(2))
                zi = f"20{mm.group(3)}-{int(mm.group(2)):02d}-{int(mm.group(1)):02d}" if mm else None
        an = int(zi[:4]) if zi else (int(data[:4]) if data else None)
        if not an or nr < 1 or an > _date.today().year or nr > 400:   # o dată greșit tastată („2032”) sau un număr de înregistrare
            continue
        store.upsert_hcl({"year": an, "number": nr, "date": _date.fromisoformat(zi) if zi else None, "title": titlu, "origin": "site",
                          "wp_id": wp_id, "pdf_url": url, "issues": []})
        n += 1
    store.db.commit()
    return n


R_OBIECT = re.compile(r"\b(?:proiect\s+de\s+)?hot[aă]r[aâîã]re[a]?\b.{0,120}?\s((?:privind|pentru|referitoare?\s+la|cu\s+privire\s+la)\s.{15,420}?)"
                      r"(?=(?:\s*\n\s*\n|\s*\n\s*consiliul\s+(?:local|general)|\s+(?:av[aâ]nd\s+[iî]n\s+vedere|[iî]n\s+temeiul|v[aă]z[aâ]nd|lu[aâ]nd\s+[iî]n|[iî]n\s+conformitate)))", re.I | re.S)


def obiect_din_text(text):
    """„privind aprobarea ...” din antetul unei hotărâri sau al unui proiect; None dacă nu se vede limpede."""
    m = R_OBIECT.search(text[:3500])
    if not m:
        return None
    t = " ".join(m.group(1).split()).strip(" .,;:-")
    litere = sum(c.isalpha() for c in t)
    if len(t) < 20 or litere < 0.7 * len(t.replace(" ", "")):   # text stricat la OCR
        return None
    if sum(c.isupper() for c in t) > 0.6 * litere:   # antet scris cu majuscule
        t = t.lower()
    return t[0].lower() + t[1:]


def fara_fisier(t):
    """„1. Proiect de h. majoare_1.pdf HCL nr. 267/22.12.2026” -> „HCL nr. 267/22.12.2026”."""
    m = re.match(r".{3,160}?\.(?:pdf|docx?)\s+(?=\S)(.+)$", t or "", re.I)
    return m.group(1) if m and len(re.sub(r"[\W\d_]+", "", m.group(1))) >= 3 and not re.fullmatch(r"\W*(pdf|docx?|desc\w*)\W*", m.group(1), re.I) else t


def titluri_din_text(store):
    """Hotărârile și proiectele publicate doar cu număr („HCL nr. 506 din 16.12.2026”, „Punctul 4 din 12.11.2025”):
    obiectul se ia din textul documentului."""
    from .national import fara_persoane
    n = 0
    for r in store.db.execute("SELECT wp_id, title FROM posts WHERE source IN ('hcl','hcl_anexe','proiecte') AND (title LIKE '%.pdf %' OR title LIKE '%.doc%')").fetchall():
        t = fara_fisier(r["title"])   # titluri strânse înainte ca numele fișierului să fie scos la citire
        if t != r["title"]:
            store.db.execute("UPDATE posts SET title=? WHERE wp_id=?", (t, r["wp_id"]))
            store.db.execute("UPDATE hcl SET title=? WHERE wp_id=?", (t, r["wp_id"]))
    for r in store.db.execute("SELECT p.wp_id, p.title, p.source, d.text_path FROM posts p JOIN documents d ON d.wp_id = p.wp_id "
                              "WHERE p.source IN ('hcl','proiecte') AND d.text_path IS NOT NULL AND length(p.title) < 60").fetchall():
        if re.search(r"\b(privi|pentru|aprob|modific|referito|anex)", norm(r["title"] or "")):
            continue
        try:
            with open(r["text_path"], encoding="utf-8", errors="replace") as f:
                o = obiect_din_text(f.read(6000))
        except OSError:
            continue
        if o:
            t = fara_persoane(f"{r['title']} {o}" if r["source"] == "hcl" else f"Proiect de hotărâre {o} ({r['title'][0].lower() + r['title'][1:]})")
            store.db.execute("UPDATE posts SET title=? WHERE wp_id=?", (t, r["wp_id"]))
            store.db.execute("UPDATE hcl SET title=? WHERE wp_id=?", (t, r["wp_id"]))
            n += 1
    store.db.commit()
    return n


_ZI = r"(\d{1,2}\s?[./-]\s?\d{1,2}\s?[./-]\s?20\d\d|\d{1,2}\s+(?:ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)\s+20\d\d)"


def data_hotararii(text, nr, an):
    """Data unei hotărâri publicate fără dată, din textul ei: lângă numărul ei („NR. 246 din 17.12.2026”, „Onești, 17.12.2026 Nr. 246”) sau
    din „adoptată în ședința ... din 17 decembrie 2026”. Anul trebuie să fie al hotărârii; altfel, None."""
    from .national import AZI, data_text
    t = norm(text or "")
    cap, coada = t[:900], t[-2200:]
    cauta = [(rf"\bnr\.?\s*:?\s*0*{nr}\s*(?:/|-|,|din)?\s*(?:data\s*(?:de)?\s*:?)?\s*" + _ZI, (cap, coada)),
             (_ZI + rf"\s*,?\s*(?:nr\.?\s*:?\s*)0*{nr}\b", (coada, cap)),
             (r"\badoptat\w*\b.{0,160}?\b(?:din|de|la)\s+(?:data\s*(?:de)?\s*:?\s*)?" + _ZI, (coada, cap)),
             (r"\bsedint\w+\b.{0,60}?\b(?:din|de)\s+(?:data\s*(?:de)?\s*:?\s*)?" + _ZI, (cap[:500],))]
    for rx, locuri in cauta:
        for loc in locuri:
            for m in re.finditer(rx, loc):
                z = data_text(re.sub(r"\s*([./-])\s*", ".", m.group(1)))
                if z and z[:4] == str(an) and z <= AZI:
                    return z
    return None


def date_din_text(store):
    n = 0
    for r in store.db.execute("SELECT h.wp_id, h.number, h.year, d.text_path FROM hcl h JOIN documents d ON d.wp_id = h.wp_id "
                              "WHERE h.adoption_date IS NULL AND h.number IS NOT NULL AND d.text_path IS NOT NULL").fetchall():
        try:
            with open(r["text_path"], encoding="utf-8", errors="replace") as f:
                z = data_hotararii(f.read(), r["number"], r["year"])
        except OSError:
            continue
        if z:
            store.db.execute("UPDATE hcl SET adoption_date=? WHERE wp_id=? AND adoption_date IS NULL", (z, r["wp_id"]))
            store.db.execute("UPDATE posts SET date=? WHERE wp_id=? AND (date IS NULL OR date='')", (z, r["wp_id"]))
            n += 1
    store.db.commit()
    return n


ORASE = {"vatradornei": vatradornei, "campulung": campulung, "suceava": suceava,
         "bilca": bilca, "fratautiivechi": fratautiivechi, "fratautiinoi": fratautiinoi}


def bucuresti(ses):
    from .pmb import documente
    return documente(ses)


ORASE["bucuresti"] = bucuresti   # Primăria Capitalei; sectoarele și reședințele de județ: cititor.py + surse/uat/sectiuni.json


def colecteaza(store, oras):
    if oras in ORASE:
        docs = ORASE[oras](Sesiune())
    else:
        from .cititor import citeste_oras, configuratii
        stiute = {r[0] for r in store.db.execute("SELECT DISTINCT p.link FROM posts p JOIN documents d ON d.wp_id = p.wp_id")}
        docs = citeste_oras(Sesiune(delay=configuratii()[oras].get("pauza", 0.6)), oras, stiute)
    if not docs:   # site-ul nu a răspuns: rămân datele de data trecută, iar pașii următori merg mai departe
        print(f"::warning::{oras}: site-ul nu a răspuns sau nu a dat niciun document")
    stats = {}
    from .national import AZI
    # o hotărâre nu poate fi din viitor: „… în perioada 1 ianuarie - 31 decembrie 2026” e o dată din obiectul ei, nu data adoptării
    store.db.execute("UPDATE posts SET date=NULL WHERE source IN ('hcl','hcl_anexe') AND substr(date,1,10) > ?", (AZI,))
    for d in docs:
        if d["sursa"] in ("hcl", "hcl_anexe") and (d.get("data") or "") > AZI:
            d["data"] = None
        sid = _sid(d["url"])
        _pseudo_post(store, sid, d["sursa"], d["pagina"], d["titlu"])
        store.db.execute("UPDATE posts SET source=? WHERE wp_id=? AND source<>?", (d["sursa"], sid, d["sursa"]))   # secțiunea corectată în configurare
        if d.get("data"):
            store.db.execute("UPDATE posts SET date=COALESCE(date, ?) WHERE wp_id=?", (d["data"] + "T00:00:00", sid))
        store.add_document(d["url"], sid, "site", d["titlu"])
        if d["sursa"] == "hcl" and d.get("nr") and d.get("an"):
            from datetime import date as _date
            store.upsert_hcl({"year": d["an"], "number": d["nr"], "date": _date.fromisoformat(d["data"]) if d.get("data") else None, "title": d["titlu"], "origin": "site",
                              "wp_id": sid, "pdf_url": d["url"], "issues": []})
        if d["sursa"] == "pv" and d.get("data"):   # tabelul pv: din el se extrag voturile, prezența și consilierii
            from datetime import date as _date
            from .parse import parse_pv
            pv = parse_pv(d["titlu"] or "")
            if pv["kind"] == "pv_sedinta" and "minut" not in norm(d["titlu"] or ""):   # minuta e un rezumat; voturile se iau din PV
                pv["session_date"] = _date.fromisoformat(d["data"])
                store.upsert_pv(sid, pv, None, d["titlu"])
        if d["sursa"] in ("cu", "ac") and d.get("perioada"):
            store.upsert_registry(sid, d["sursa"], {"start": d["perioada"][0], "end": d["perioada"][1]}, None, d["titlu"])
        stats[d["sursa"]] = stats.get(d["sursa"], 0) + 1
    if stats.get("cu", 0) + stats.get("ac", 0) > 10:   # rămase din configurări mai vechi: documente din meniu luate drept registre
        vazute = {_sid(d["url"]) for d in docs}
        for (w,) in store.db.execute("SELECT wp_id FROM posts WHERE source IN ('cu','ac') AND date IS NULL AND wp_id NOT IN (SELECT wp_id FROM registries)").fetchall():
            if w not in vazute:
                store.db.execute("DELETE FROM documents WHERE wp_id=?", (w,))
                store.db.execute("DELETE FROM posts WHERE wp_id=?", (w,))
    store.db.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(prog="monitor_colector.alte_orase")
    ap.add_argument("oras", help="slug din ORASE sau din surse/uat/sectiuni.json")
    ap.add_argument("--numere", action="store_true", help="doar numerele hotărârilor din textul documentelor descărcate")
    ap.add_argument("--titluri", action="store_true", help="obiectul hotărârilor publicate doar cu număr, din textul lor")
    ap.add_argument("--certificat", metavar="URL", help="doar completează lanțul de certificate al site-ului și scrie "
                    "REQUESTS_CA_BUNDLE în GITHUB_ENV (pentru pașii următori: descărcarea documentelor)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if a.certificat:
        ses = Sesiune(delay=0)
        try:
            ses.s.get(a.certificat, timeout=config.TIMEOUT)
            print("certificatul site-ului e complet")
            return 0
        except requests.exceptions.SSLError:
            ses.lant_complet(a.certificat)
            ses.s.get(a.certificat, timeout=config.TIMEOUT)   # verifică acum, cu lanțul completat
        if os.environ.get("GITHUB_ENV"):
            with open(os.environ["GITHUB_ENV"], "a") as f:
                f.write(f"REQUESTS_CA_BUNDLE={ses.s.verify}\n")
        print("lanț completat:", ses.s.verify)
        return 0
    from .store import Store
    if a.numere:
        print("hotărâri numerotate din text:", numere_din_text(Store(config.DB_PATH), a.oras))
        return 0
    if a.titluri:
        print("titluri completate din text:", titluri_din_text(Store(config.DB_PATH)))
        print("date completate din text:", date_din_text(Store(config.DB_PATH)))
        return 0
    print(json.dumps(colecteaza(Store(config.DB_PATH), a.oras), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
