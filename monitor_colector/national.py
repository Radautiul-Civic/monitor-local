"""Colectarea ușoară, pentru toate localitățile țării: ce hotărâri publică fiecare primărie, fără descărcarea documentelor.

    python -m monitor_colector.national colecteaza <județ> --parte 1/8 --dosar parte   # după tools/verifica_site.js
    python -m monitor_colector.national urca <județ> <dosar>                            # pe hosting: accessinfo/judete/date/<județ>/

Pornește de la linkurile strânse de verificatorul de transparență (<slug>-linkuri.json), citește în plus paginile de
hotărâri (pe ani, cu paginare) și, la site-urile WordPress, lista fișierelor încărcate. Scoate de acolo hotărârile (număr, an, dată,
titlu, adresa documentului), procesele-verbale și proiectele. Pe hosting ajunge doar lista, cu trimitere la documentul primăriei.
Documentele cu date personale (publicații de căsătorie, declarații, oferte de teren) nu se iau. Respectă robots.txt.

Monitoarele complete (surse/uat/uat.json) au colectarea lor; aici li se pune doar rândul din lista județului.
"""
import argparse
import heapq
import html as H
import json
import os
import re
import sys
import time
import urllib.robotparser
from datetime import date, timedelta
from html.parser import HTMLParser
from urllib.parse import unquote, unquote_plus, urldefrag, urljoin, urlparse

import requests

from . import config, domeniu, forme, grupe, prin_browser, registre
from .alte_orase import DOC as DOC_, PERSONALE, Sesiune, data_din, randuri_robots
from .parse import norm

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JUDETE = os.path.join(RAD, "surse", "judete")
AZI = date.today().isoformat()
AN, LUNA = date.today().year, date.today().month
AN_VAZUT = (date.today() - timedelta(days=60)).year   # anul din care ar trebui să se vadă hotărâri: în ianuarie și februarie, cel încheiat
VERSIUNE = 5   # se mărește când se schimbă regulile de extragere: listele vechi nu se mai îmbină cu cele noi
MAX_PAGINI, MAX_SECUNDE = int(os.environ.get("NATIONAL_PAGINI", "70")), int(os.environ.get("NATIONAL_SECUNDE", "150"))
ALTELE = re.compile(r"\.(jpe?g|png|gif|webp|svg|css|js|zip|rar|7z|xlsx?|pptx?|mp[34]|ics|xml|json|p7[sm])(?:$|\?)", re.I)
# „HCL nr. 12 din 28.02.2025”, „Hotărârea 12/2025”, „hotarare-nr-12-din-28-02-2025”, „HCL_12_2025”
SEP = r"[\s._\-]*"
CONSILII = "consilii-judetene"   # „județul” cu cele 41 de consilii județene și Primăria Capitalei
R_NR = re.compile(r"(?<![a-z0-9])(?:h\.?\s?c\.?\s?l\.?|hot(?:ar[a-z]*)?)(?:[\s._\-]*(?:c\.?l\.?|(?:a[\s._\-]+)?consiliului[\s._\-]+local))?" + SEP + r"(?:nr|numarul|no)?" + SEP + r"(\d{1,3})(?!\d)")
# consiliile județene și Consiliul General: „HCJ nr. 12/2025”, „Hotărârea Consiliului Județean nr. 5”, „HCGMB 100/2024”
R_NR_CJ = re.compile(r"(?<![a-z0-9])(?:h\.?\s?c\.?\s?(?:j|l|g\.?\s?m\.?\s?b)\w{0,2}\.?|hot(?:ar[a-z]*)?)(?:[\s._\-]*(?:cj\w{0,2}|cgmb|(?:a |ale )?consiliului (?:judetean(?: [a-z\-]+){0,2}?|general(?: al municipiului bucuresti)?)))?" + SEP + r"(?:nr|numarul|no)?" + SEP + r"(\d{1,3})(?!\d)")
R_NR_AN = re.compile(r"^" + SEP + r"(?:/|din|-|_|\s)" + SEP + r"(20\d\d)(?!\d)")
R_AN = re.compile(r"(?<!\d)(20[0-2]\d)(?!\d)")
# „HCL 2026 NR.17”: anul stă între „HCL” și număr; „HCL 2026 NR.15-16” e un interval și rămâne deoparte
R_AN_NR = re.compile(r"((?<![a-z0-9])(?:h\.?\s?c\.?\s?l\.?|hotarar[a-z]*)[\s._\-]+)(20[0-2]\d)[\s._\-]+(?:nr|numarul)[\s._\-]*(\d{1,3})(?![\s._]*[\-\u2013,][\s._]*\d{1,3}(?!\d)|\d)")
# „hotarare-2026-0001.pdf”: anul, apoi numărul scris cu patru cifre
R_AN_NR0 = re.compile(r"((?<![a-z0-9])(?:h\.?\s?c\.?\s?l\.?|hotarar[a-z]*)[\s._\-]+)(20[0-2]\d)[\s._\-]+0(\d{3})(?!\d)")
R_GENERIC = re.compile(r"^((descarc\w*\s*){2,}|vezi document\w*( oficial)?|descarc\w*|vizuali\w*|vezi\w*|deschide|citeste\w*( mai mult)?|detalii|document\w*|pdf|aici|click\w*|download|fisier|atasament|afiseaza( salveaza)?|salveaza|mai mult|\W*)( (documentul?|fisierul?|pdf|aici))?$")


class Pagina(HTMLParser):
    """Linkurile paginii, cu textul lor, rândul (tr / li / p / articol) în care stau și ultimul titlu dinainte."""
    RAND = {"tr", "li", "p", "article", "dd"}
    TITLU = {"h1", "h2", "h3", "h4", "h5", "summary", "button"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.linkuri, self.titlu, self._t, self._a = [], "", None, None
        self._rand, self._ultimele = [], []
        self._sari = 0

    def _inchide(self):
        txt = " ".join("".join(self._rand).split())[:400]
        for x in self._ultimele:
            x[3] = txt
        self._rand, self._ultimele = [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._sari += 1
        if tag in self.RAND:
            self._inchide()
        if tag in self.TITLU:
            self._t = []
        if tag in ("br", "td", "div", "span"):
            self._rand.append(" ")
        if tag == "a":
            d = dict(attrs)
            self._a = [d.get("href") or "", [d.get("title") or ""] if d.get("title") else [], ]
            self._a.append(len(self._rand))

    def handle_data(self, data):
        if self._sari:
            return
        if self._t is not None:
            self._t.append(data)
        self._rand.append(data)
        if self._a is not None:
            self._a[1].append(data)

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._sari:
            self._sari -= 1
        if tag in self.TITLU and self._t is not None:
            t = " ".join("".join(self._t).split())
            if t:
                self.titlu = t[:200]
            self._t = None
        if tag == "a" and self._a is not None:
            x = [self._a[0], " ".join(" ".join(self._a[1]).split())[:300], self.titlu, ""]
            self.linkuri.append(x)
            self._ultimele.append(x)
            self._a = None
        if tag in self.RAND:
            self._inchide()


def citeste(h, baza):
    p = Pagina()
    try:
        p.feed(h or "")
        p._inchide()
    except (AssertionError, ValueError):
        pass
    out = []
    for href, t, s, r in p.linkuri:
        if not href or href.startswith(("mailto:", "tel:", "javascript:", "#", "data:")):
            continue
        try:
            out.append((re.sub(r";jsessionid=\w+", "", urldefrag(urljoin(baza, href.strip()))[0]), t, s, r))
        except ValueError:
            continue
    return out


R_SPATIU = re.compile(r"(/web/[\w-]+)(?:/|$)")
# Liferay (cjarges.ro): „.../H.C.J_nr_167_din_28.05.2026.pdf/7eb346f3-3d9c-4e2f-93a5-9d0e02f06703”
R_LIFERAY = re.compile(r"/([^/?]+\.(?:pdf|docx?|odt|rtf))/[0-9a-f]{8}-[0-9a-f-]{20,}", re.I)
# cjbotosani.ro: „H285_20261222.pdf” = hotărârea 285 din 22.12.2026
R_SCURT = re.compile(r"^H(?:C[JL])?_?0*(\d{1,3})_(20[0-2]\d)(0[1-9]|1[0-2])([0-2]\d|3[01])$", re.I)


# emitent.ro: „filep.php?g=1751&fis=HCL+13+din+31-03-2026.docx&an=2026”; site-urile cu fișierele la cbn-aplicatie-comune: „/download/ServeFile?blobKey=...”
R_PARAM = re.compile(r"[?&](?:fis|file|fisier|filename|document|doc)=([^&#]+\.(?:pdf|docx?|odt|rtf))(?=&|#|$)", re.I)
R_SERVEFILE = re.compile(r"/download/ServeFile\?blobKey=", re.I)
# site-urile Pancarpatica (Iași, Vaslui, Galați): „ari_afisare_document.php?document=77594” e chiar documentul
R_ARI = re.compile(r"/ari_afisare_document\.php\?document=\d+", re.I)
# fișierele ținute în contul primăriei de pe alt serviciu; se iau doar dacă textul legăturii spune limpede ce hotărâre e („HCL 73 din 27.04.2026”)
R_NOR = re.compile(r"https?://(?:drive\.google\.com/(?:file|open)|docs\.google\.com/document|[\w-]+\.sharepoint\.com/|1drv\.ms/|onedrive\.live\.com/|(?:www\.)?dropbox\.com/)", re.I)


class _Doc:
    """Adresa unui document: terminație de fișier, fișier numit într-un parametru ori adresă Liferay."""
    @staticmethod
    def search(u):
        return DOC_.search(u) or R_LIFERAY.search(u) or R_PARAM.search(u) or R_SERVEFILE.search(u) or R_ARI.search(u)


DOC = _Doc


def nume_fisier(u):
    m = R_PARAM.search(u)
    if m:
        return re.sub(r"\.(pdf|docx?|odt|rtf)$", "", unquote_plus(m.group(1)).rsplit("/", 1)[-1], flags=re.I)
    if R_SERVEFILE.search(u) or R_ARI.search(u):
        return ""   # doar o cheie: numele fișierului nu apare
    m = R_LIFERAY.search(urlparse(u).path)
    f = re.sub(r"\.(pdf|docx?|odt|rtf)$", "", unquote(m.group(1) if m else urlparse(u).path.rsplit("/", 1)[-1]), flags=re.I)
    m = R_SCURT.match(f)
    return f"Hotărârea nr. {m.group(1)} din {m.group(4)}.{m.group(3)}.{m.group(2)}" if m else f


def an_valid(a):
    return 2000 <= a <= AN


LUNI_T = ("ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august", "septembrie", "octombrie", "noiembrie", "decembrie")
R_LUNA = re.compile(r"(\d{1,2})[\s.\-_,]+(" + "|".join(LUNI_T) + r"|ian|feb|mar|apr|iun|iul|aug|sept?|oct|noi|nov|dec)\b[\s.\-_,]+(20\d\d)")


def data_postarii(t):
    """Data din titlul unui proiect sau proces-verbal, dar nu cea de la care se aplică: „taxa de salubrizare începând cu data de 1.01.2027” nu e un anunț din 1 ianuarie (Baia, 1.01.2027)."""
    n = norm(unquote(t or ""))
    return data_din(re.sub(r"(?:incep[ai]nd cu|p[aâ]n[aă] (?:la|in|pe))(?:[\s\-_]+(?:data|de|ziua))*[\s\-_]+\d{1,2}[.\-/_\s]+(?:\d{1,2}|[a-z]{3,10})[.\-/_\s]+20\d\d", " ", n))


def data_text(t):
    """Data dintr-un titlu: și „21.DECEMBRIE.2017”, „20 dec 2022”, „23092019”."""
    z = data_din(t)
    if not z:
        m = R_LUNA.search(t)
        if m:
            a = {"nov": "noi"}.get(m.group(2)[:3], m.group(2)[:3])
            z = f"{m.group(3)}-{[x[:3] for x in LUNI_T].index(a) + 1:02d}-{int(m.group(1)):02d}"
        else:
            m = re.search(r"(?<!\d)(\d\d)(\d\d)(20[0-2]\d)(?!\d)", t)
            z = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None
    try:
        return date.fromisoformat(z).isoformat() if z else None
    except ValueError:
        return None


NU_CL = re.compile(r"\bh\.?\s?g\.?\s*(nr|\d)|\bguvern|birou\w* electoral|circumscripti\w* electoral|\bb\.?e\.?c\.?c?\b|\bbe?sv\b|asociatului unic|adunarii generale|\baga\b|\bcnsu\b|\bcjsu\b|\bc\.?\s?l\.?\s?s\.?\s?u\b|comitetul\w* (?:national|judetean|municipal|local)\w* (?:pentru|privind) situat|\b525\W{1,3}1996\b|proces\w*[\s\-_]*verbal|\berata\b|consiliului judetean")


NU_CJ = re.compile(NU_CL.pattern.replace("|consiliului judetean", "|consiliului local"))


R_ELECT = re.compile(r"\badm\w*\W+candi|\badmitere\w* candid|candidatur\w* (?:domn|doamn|la functia)|birou\w* electoral|circumscripti\w* electoral|\bb\.?e\.?c\.?c?\b|\bbe?sv\b")
R_ALEGERI = re.compile(R_ELECT.pattern + r"|^\W*alegeri\w*\b")   # titlul paginii sau al secțiunii: hotărârile de acolo sunt ale birourilor electorale
R_SUBIECT = re.compile(r"^\W*(?:hot\w*|h\.?c\.?\w*)\W[^a-z]*(?:nr|numarul)?[^a-z]*\d[^a-z]*(?:din[^a-z]*\d[^a-z]*)?(?=privind|pentru|referito|cu privire|prin care|de )")


def strain(n, cj=False):
    """E act al altcuiva (Guvern, AGA, birou electoral)? La „Hotărârea nr. 12 din 3.02.2026 privind ...” subiectul nu contează:
    poate vorbi despre Guvern sau despre o adunare generală și tot a consiliului este."""
    n = re.sub(r"[_\-]+", " ", n)
    if R_ELECT.search(n) or re.search(r"masuri\w* pentru limitarea si prevenirea raspandirii", n):   # a doua: hotărârile comitetelor pentru situații de urgență, din 2020
        return True
    m = R_SUBIECT.match(n)
    return bool((NU_CJ if cj else NU_CL).search(n[:m.end()] if m else n))


R_DOSAR_LUNA = re.compile(r"/(20[0-2]\d)/(0[1-9]|1[0-2])/[^/]+$")


R_NR_INAINTE = re.compile(r"\W*0*(\d{1,3})[\s.]+(?:hcl|hotarare\w?)\s+(?!nr\b)[a-z]")
R_FIS_INAINTE = re.compile(r"0*(\d{1,3})\.?-+(?:hcl|hotarare)-+(?!nr\b)[a-z][^\s/]*\.(?:pdf|docx?|odt|rtf)$")   # numele fișierului, nu rândul unei liste: „4.-HCL-cotizatie.odt” (Herăști)


def cresc(L):
    """[(luna, nr)]: numerele cresc odată cu lunile, în cel puțin 95% din perechile din luni diferite?"""
    P = [(a, b) for i, a in enumerate(L) for b in L[i + 1:] if a[0] != b[0]]
    return bool(P) and sum((a[0] < b[0]) == (a[1] < b[1]) for a, b in P) >= 0.95 * len(P)


R_DOSAR = re.compile(r"/hotarari(?:[_ -]\w+)?/(?:hcl/)?(20\d\d)/(?:h\.?|hc[lj]\.?|hot\.?)?[ _-]*(\d{1,3})\.pdf$", re.I)


def din_dosar(url, text="", rand=""):
    """(nr, an, data) la site-urile care pun hotărârea în dosarul anului: „/Hotarari/2026/405.pdf”, cu textul „405/23.12.”, sau
    „/hotarari/hcl/2026/020.pdf”, în rândul „02-04-2026 20 privind ...”."""
    m = R_DOSAR.search(unquote(url))
    if not m or not an_valid(int(m.group(1))) or not int(m.group(2)):
        return None
    an, nr = int(m.group(1)), int(m.group(2))
    z = re.match(r"\s*%d\s*/\s*(\d{1,2})\.(\d{1,2})\.?\s*(?:%d)?\s*$" % (nr, an), text or "")
    try:
        zi = date(an, int(z.group(2)), int(z.group(1))).isoformat() if z else None
        z = None if z else re.match(r"\W*(\d{1,2})[./\-](\d{1,2})[./\-]%d\s+0*%d\s+[a-z]" % (an, nr), norm(rand or ""))
        zi = date(an, int(z.group(2)), int(z.group(1))).isoformat() if z else zi
    except ValueError:
        zi = None
    return nr, an, zi if not zi or zi <= AZI else None


# anul altui act citat în titlu („Legii nr. 416/2001”, „modificarea HCL nr. 12 din 2019”) nu e anul hotărârii
R_ALT_ACT = re.compile(r"\b(?:leg(?:ea|ii|e)|l\.|o\.? ?u\.? ?g\.?|o\.? ?g\.?|h\.? ?g\.?|ordonant\w*(?: de urgenta)?|ordin\w*|h\.? ?c\.? ?l\.?|hotarar\w*(?: consiliului local)?|hot\.?)[\s._\-]*(?:nr|numarul)?[\s._\-]*\d{1,5}\s*(?:/|\.|din|-)\s*(?:\d{1,2}[./\- ]\w{1,10}[./\- ])?20\d\d(?!\d)")


def hotarare(texte, an_pagina=None, cj=False):
    """(nr, an, data) din primul text care are număr de hotărâre; None dacă nu e o hotărâre a consiliului local."""
    fara_an = None   # numărul din primul text care nu spune și anul; următoarele îl pot completa doar dacă au același număr
    for t in texte:
        n = norm(t or "")
        if not n:
            continue
        n = R_AN_NR0.sub(r"\1nr. \3/\2 ", R_AN_NR.sub(r"\1nr. \3/\2 ", n))
        if strain(n, cj):   # hotărâri ale Guvernului, ale birourilor electorale, AGA, procese-verbale
            return None
        f = R_FIS_INAINTE.match(n.strip())
        if f and int(f.group(1)) and an_pagina and not R_AN.search(n):
            return int(f.group(1)), an_pagina, None
        m = (R_NR_CJ if cj else R_NR).search(n)
        if not m or int(m.group(1)) < 1:
            continue
        if re.match(r"[._](0?[1-9]|1[0-2])[._](19|20)\d\d", n[m.end():]) and int(m.group(1)) <= 31:   # „HCL.19.03.2018”: data, nu numărul
            continue
        inainte = n[max(0, m.start() - 45):m.start()].replace("_", " ")
        if re.search(r"proiect|modific\w*|complet\w*|abrog\w*|revoc\w*|anexa|conform|baza|guvern|judet\w*\s*$|\bregistru\w*\W*$|\b(ale?|la|prin|din|a|cu|si|sau|anunt)\W*$", inainte) or re.search(r"\bpr?[._\- ]*hcl", n[:m.end()]):
            continue
        nr, dupa = int(m.group(1)), n[m.end():]
        if re.match(r"\.\d{3}(?!\d)", dupa):   # „Hotărârea nr. 1.154 din 2022”: a Guvernului; consiliile locale nu trec de mie
            continue
        cu_nr = re.search(r"\bnr|numar", m.group(0))
        if not cu_nr and re.match(r"[.\s]*(" + "|".join(LUNI_T) + r")\w*[.\s]+(19|20)\d\d", dupa) and "_" not in t and "-" not in t[:m.end()]:   # „Hotărâri 1 august 2017”: data ședinței
            continue
        if re.search(r"hotarari", m.group(0)) and re.match(r"\s*[-\u2013,]\s*\d{1,3}\b(?!\s*[-./]\s*\d)", dupa):   # „hotărârile 369-400”: un interval, nu o hotărâre
            continue
        x = re.match(r"\s*[-\u2013]\s*(\d{1,3})\s+(?:din|sedint\w*)\b", dupa)   # „HCL 1-7 SEDINTA 15.01.2024”, „HCL nr. 5-9 din 12.03.2026”: mai multe hotărâri într-un document (grupe.py)
        if x and int(x.group(1)) > nr:
            continue
        if re.match(r"-(\d{1,3}) 20\d\d(?!\d)", dupa) and int(re.match(r"-(\d+)", dupa).group(1)) > nr:   # „HCL 1-10 2016”: un interval
            continue
        ma = R_NR_AN.match(dupa)
        # data doar lipită de număr („nr. 12 din 28.02.2025”, „28.02.2025 - HCL 12”); restul titlului citează alte acte,
        # iar în „hcl-12-noiembrie-2026” 12 e numărul, nu ziua
        zi = data_text(dupa[:30]) or data_text(n[max(0, m.start() - 24):m.start()])
        an = int(ma.group(1)) if ma else int(zi[:4]) if zi else None
        if an is None:
            a = [int(x) for x in R_AN.findall(R_ALT_ACT.sub(" ", n[:m.start()] + " " + dupa)) if an_valid(int(x))]
            an = a[0] if len(set(a)) == 1 else an_pagina
        if an and an_valid(an):
            if zi and (int(zi[:4]) != an or zi > AZI):
                zi = None
            if fara_an and nr != fara_an:
                return None
            return nr, an, zi
        if zi is None and an_pagina is None:
            if fara_an and nr != fara_an:
                return None
            fara_an = nr
    return None


# rândul unui tabel sau al unei liste care începe chiar cu hotărârea: „HCL 13/31-03-2026 privind ...”, „Balaciu HCL nr.5 din 29.01.2021 privind ...”
R_INCEPUT = re.compile(r"\W*(?:[a-z\-]+ ){0,2}(?:h\.? ?c\.? ?l\.?|hotararea) ?(?:nr\.? ?)?\d{1,3} ?(?:/|din ) ?\d")


R_DATA_NR = re.compile(r".{0,24}\bdata: ?\d{1,2} [a-z]+ (20\d\d)\.? nr\.? ?0*(\d{1,3})\.? hotarare\w* (?!nr|\d)")


# „+ 76 18/12/2026 [Caracter normativ ] privind ...” (site-urile din Bacău); „2025 47 24-12-2025 normativ Privind ...” (Frăsinet)
R_COL_CARACTER = re.compile(r"\W*0*(?P<n>\d{1,3})\s+(?P<z>\d{1,2}[./\-]\d{1,2}[./\-]20\d\d)\s+\[?caracter \w+\s*\]?\s*(?=[a-z])")
R_COL_AN = re.compile(r"\W*(?:afiseaza )?(?P<a>20\d\d) 0*(?P<n>\d{1,3}) (?P<z>\d{1,2}[./\-]\d{1,2}[./\-]20\d\d) (?:normativ|individual) (?=[a-z])")
R_NU_REGISTRU = re.compile(r"proiect|dispozi")


def rand_coloane(rand, ctx):
    """(nr, an, data, obiectul) dintr-un registru cu numărul, data și caracterul actului în coloane, pe o pagină a hotărârilor."""
    n = norm(rand)
    m = R_COL_CARACTER.match(n) or R_COL_AN.match(n)
    if not m or not int(m.group("n")) or "hotar" not in ctx or R_NU_REGISTRU.search(ctx) or len(n) != len(rand):
        return None
    zi = data_text(re.sub(r"[/\-]", ".", m.group("z")))
    if not zi or zi > AZI or not an_valid(int(zi[:4])) or m.groupdict().get("a", zi[:4]) != zi[:4]:
        return None
    return int(m.group("n")), int(zi[:4]), zi, rand[m.end():].strip()


# „2026 32 Hotarare privind ...”, cu fișierul „hotarari/32_2026_1783931261.pdf” (Havârna): numărul și anul spuse de două ori; ziua din rând e a publicării
R_NR_AN_FIS = re.compile(r"/hotarari/0*(\d{1,3})_(20\d\d)_\d+\.\w{3,4}$")
# „25_HCL_aprobare contract_2026.pdf”, din dosarul „/2026/” (Leliceni)
R_NR_HCL_AN = re.compile(r"0*(\d{1,3})[\s.]+(?:hcl|hotarare\w?)\s+(?!nr\b)[a-z].*\s(20\d\d)$")
# „H 01 Utilizare excedent”, sub titlul „Hotărâri 2026” (Eremitu)
R_H_NR = re.compile(r"h[\s.\-]*0*(\d{1,3})\s+[a-z]")


def nr_din_loc(u, t, fis, rand, s):
    """(nr, an) când numărul și anul stau în locuri diferite, dar fiecare e limpede."""
    m = R_NR_AN_FIS.search(unquote(u))
    if m and re.match(r"\W*%s 0*%s [a-z]" % (m.group(2), m.group(1)), norm(rand)):
        return int(m.group(1)), int(m.group(2))
    f = norm(re.sub(r"[_\-\s]+", " ", fis)).strip()
    m = R_NR_HCL_AN.match(f)
    if m and f"/{m.group(2)}/{fis}"[:60] in unquote(u) and not strain(f):
        return int(m.group(1)), int(m.group(2))
    a = re.fullmatch(r"\W*hotarari\w*(?: ale consiliului local)?(?: din)?(?: anul)? (20\d\d)\W*", norm(s or ""))
    m = R_H_NR.match(norm(t)) if a else None
    if m and re.match(r"h[\s.\-]*0*%s(?!\d)" % m.group(1), f):
        return int(m.group(1)), int(a.group(1))
    return None


def rand_registru(rand, t, fis, param=False, din_hotarari=False):
    """(nr, an, data) din rândul unui registru: „60 30.12.2025 privind stabilirea ...”, cu fișierul „HCL 60”; la site-urile cu ServeFile,
    „privind ... Nr: 9 (Adaugat la data 25.02.2014)”, unde știm doar anul."""
    n = norm(rand)
    m = re.match(r"\W*0*(\d{1,3})\s+(\d{1,2}[./\-]\d{1,2}[./\-]20\d\d)\s+[a-z]", n)
    if m and (re.search(r"(?<![a-z0-9])hcl\W*(?:nr)?\W*0*%s(?!\d)" % m.group(1), re.sub(r"_", " ", norm(t + " " + fis)))
              or din_hotarari and re.fullmatch(r"\W*hotararea?\W*", norm(t))):   # „33 18.08.2026 Se aprobă ... Hotărâre Anexa 1”, cu documentul în dosarul hotărârilor
        zi = data_text(m.group(2))
        if zi and zi <= AZI and an_valid(int(zi[:4])):
            return int(m.group(1)), int(zi[:4]), zi
    m = R_DATA_NR.match(n)   # „26 aug. 2026 Data: 26 august 2026. Nr. 34 Hotărâre privind ...”: ziua poate fi a publicării, deci rămâne doar anul
    if m and int(m.group(2)) and an_valid(int(m.group(1))):
        return int(m.group(2)), int(m.group(1)), None
    m = re.search(r"\bnr: ?0*(\d{1,3})\.? ?\(adaugat la data (\d\d)\.(\d\d)\.(20\d\d)\)", n) if param else None
    if m and int(m.group(1)) and re.search(r"hotar|\bhcl|privind|pentru|aprob|rectific|stabil|cu privire", n) and m.group(3) != "01" and an_valid(int(m.group(4))) and not re.search(r"proces\w* verbal|anexa|raport|proiect|minuta|dispozit|convoc|ordine de zi", n[:80]):
        return int(m.group(1)), int(m.group(4)), None
    return None


def an_din(*texte):
    for t in texte:
        a = {int(x) for x in R_AN.findall(norm(t or "")) if an_valid(int(x))}
        if len(a) == 1:
            return a.pop()
    return None


R_REST = re.compile(r"!DOCTYPE html>?|(Extensie|M[ăa]rime) fi[șşs]ier:?\s*(pdf|docx?|[\d.,]+\s*[kKmM]B)?|[\[(]?\b\d+([.,]\d+)?\s*[kKmM][bB]\b[\])]?|\b(Desc[ăa]rc(ă|a|are)|Vezi document(ul)? oficial|Deschide fi[șs]ierul|Vizualizare|Download)\b", re.I)
R_REST2 = re.compile(r"\s*(?:permanent ?link|permalink) to\b.*$|\b(?:move_to_inbox|insert_drive_file|picture_as_pdf|file_download|get_app|chevron_(?:right|left|down|up)|arrow_\w+|keyboard_arrow_\w+)(?=\b|[A-Z])|\(\s*pdf\s*,?.*$|(<?!DOCTYPE\s+)?(html\s+)?PUBLIC\s+[\"\u201d]?-//W3C//.*?(EN\W*(\"?http\S+)?|$)|\(?se deschide într-o (filă|fereastră) nouă\)?|opens internal link in current window|\bfile size\b|aveți o întrebare despre acest act\??"
                     r"|loading\W*taking too long.*$|\b\d*\s*desc[ăa]rc[ăa]ri\b|,ro,,20\d\d-.*$|toggle navigation|\bmai departe\s*$|<?!DOCTYPE\s*(html)?|(?:\s*\bNr: ?\d+\.?)?\s*\(Ad[ăa]ugat la data.*$", re.I)
R_SOCIAL = re.compile(r"ajutor|sprijin\w* financiar|\bburs[aeă]\b|\bbursei\b|handicap|dizabilit|insotitor|asistent\w* personal|indemnizati|caz\w* social|locuint\w* social|deces|inmormant|bolnav|tratament|anchet", re.I)
R_NUME = re.compile(r"\b(numit\w*,?|[Dd]-?[Ll]\.?|d-?n(?:ul|ei|ului|a|lui)?\.?|d-?lui\.?|d-?lor\.?|elev(?:ului|ei)|minor(?:ului|ei)|persoanei|domnul\w*|doamn\w*|familiei|fam\.)(?:\s+|(?<=[Ll]\.))[A-ZĂÂÎȘȚŞŢ][\w.\-]*(?:[\s\-]+[A-ZĂÂÎȘȚŞŢ][\w.\-]*){0,4}")


R_PDF = re.compile(r"^(?:Vizualizare )?PDF\s*[\u2013-]\s*(?=Hot[ăa]r)|\s*\(fil[ăa] nou[ăa]\)"   # „Vizualizare PDF – Hotărâre privind ... (filă nouă)”
                   r"|(?:\s+(?:Hotărâre|Anexa(?: \d+)?))*\s+\d\d\.\d\d\.20\d\d ora \d\d:\d\d$|^\d{1,3} 20\d\d (?=H\.?\s?C\.?\s?L)", re.I)   # „... Hotărâre Anexa 1 03.08.2026 ora 09:51”: când a fost urcată; „58 2026 H.C.L. 58/18.12.2026”


def fara_persoane(t):
    """În titlurile despre ajutoare, handicap sau situații sociale, numele persoanei nu se preia: rămâne în documentul primăriei."""
    return R_NUME.sub(lambda m: m.group(1) + " [nume omis]", t) if R_SOCIAL.search(norm(t)) else t


def fara_dublura(t):
    """„Hotărârea nr. 147/2026 Hotărârea nr. 147/2026”: textul linkului repetat în atributul title."""
    k = len(t) // 2
    return t[:k].strip() if len(t) > 9 and t[:k].strip() == t[len(t) - k:].strip() else t


def fara_rest(t):
    """Titlul fără resturile de interfață: butoane, mărimea fișierului."""
    t = t or ""
    if "&" in t:
        t = H.unescape(H.unescape(t))
    t = R_PDF.sub("", " ".join(R_REST.sub(" ", R_REST2.sub(" ", t)).split())).strip()
    return fara_persoane(fara_dublura(t.strip(" -|:•·,◉»")))


def titlu_bun(t, rand, fis):
    t, rand = fara_rest(t), fara_rest(rand)
    """Titlul cel mai lămuritor: textul linkului, altfel rândul din tabel, altfel numele fișierului."""
    t, rand = " ".join((t or "").split()), " ".join((rand or "").split())
    fis = " ".join(re.sub(r"[_\-+]+", " ", fis or "").split())
    t = re.sub(r"(?<=\w)\s*\.(?:pdf|docx?|odt)$", "", t, flags=re.I)
    if t and " " not in t:   # titluri rămase ca nume de fișier: „hcl-12-noiembrie-2026”
        t = " ".join(re.sub(r"[_\-+]+", " ", t).split())
    if len(t) >= 25 and not R_GENERIC.match(norm(t)):
        return t[:260]
    if 12 <= len(rand) <= 330 and len(rand) > len(t):
        rand = re.sub(r"(?:\s+(?:Hotărâre|Anexa(?: \d+)?))+$", "", rand)
        return re.sub(r"\s*\b(Descarc\w*|Vizualiz\w*|Download)\b\s*$", "", rand, flags=re.I)[:260]
    return (t if len(t) > 5 and not R_GENERIC.match(norm(t)) else fis or t)[:260]


R_PROIECT_GRESIT = re.compile(r"^pro(?:ei|ie)?ect\w*[\W_]+de[\W_]+hot", re.I)   # „Proeiect-de-hotarare-nr.128.pdf” (Hemeiuș); „proiect” scris bine îl vede link()
R_SECTIUNE = re.compile(r"\bevidenta[\s\-]+(?:proiectelor|hotararilor)|\btotal hotarari\b")   # numele unei secțiuni a site-ului, nu obiectul hotărârii
R_OBIECT_ADR = re.compile(r"(?:^|-)(privind|pentru|referitoare|cu-privire|aprob\w*|rectificare\w*|modificare\w*|stabilire\w*)-[a-z0-9-]{8,}")


def intregeste(rand, azi=None):
    """Rândul unei hotărâri [nr, an, data, titlu, url], completat din ce scrie deja în el: data ședinței din titlu („HCL 100 Ședință Ordinară
    din 22.09.2026”) și obiectul din adresa documentului, când titlul e doar numărul sau textul butonului („Click to view content”)."""
    nr, an, zi, t, u = rand
    t = re.sub(r"^(?:[0-9a-f]{20,}[\s_]+)+(?=\S)", "", R_PDF.sub("", t or "").strip())   # codul fișierului în fața numelui (Roma, Botoșani)
    n = norm(t)
    if R_SECTIUNE.search(n):
        t = f"Hotărârea nr. {nr}/{an}"
        n = norm(t)
    if not zi:   # rândul din registru: „1554 53 30.06.2026 Privind ...”, „15 28/01/2026 Hotărâre privind ...”
        m = re.match(rf"\W*(?:\d{{1,5}}\s+)?0*{nr}\s+(\d{{1,2}}[./]\d{{1,2}}[./]20\d\d)\b", n)
        d = data_din(m.group(1)) if m else None
        if d and d[:4] == str(an) and d <= (azi or AZI) and data_text(m.group(1)):
            zi = d
    if not zi:   # „Hotărârea nr. 30 din 28.04. 2026 privind ...” (Gârbău): un spațiu rătăcit în dată
        m = re.match(rf"\W*(?:hotarare\w*|hcl)\W*(?:nr\W*)?0*{nr} din (\d{{1,2}}\. ?\d{{1,2}}\. ?20\d\d)\b", n)
        d = data_din(m.group(1).replace(" ", "")) if m else None
        if d and d[:4] == str(an) and d <= (azi or AZI):
            zi = d
    if not zi:
        m = None if R_POSTAT.search(n) else re.search(r"\bsedint\w*\b[^\d]{0,60}(\d{1,2}[.\-/]\d{1,2}[.\-/]20\d\d|\d{1,2} [a-z]+ 20\d\d)", n)
        d = data_din(m.group(1)) if m else None
        if d and d[:4] == str(an) and d <= (azi or AZI):
            zi = d
    if "click to view" in n or len(re.sub(r"[\W\d]+|hotarare\w*|\bhcl\b|\bnr\b", "", n)) < 10:
        for p in reversed([x for x in unquote(urlparse(u or "").path).lower().split("/") if x]):
            p = re.sub(r"\.(pdf|docx?|html?|php)$", "", re.sub(r"[_\s+]+", "-", p))
            m = R_OBIECT_ADR.search(p)
            if m and not R_SECTIUNE.search(p) and not PRENUME & set(p.split("-")):   # adresele n-au majuscule: un prenume e destul ca să o lăsăm
                t = f"Hotărârea nr. {nr}/{an} " + p[m.start():].strip("-").replace("-", " ")[:200]
                break
    return [nr, an, zi, fara_persoane(t), u]


# platforma județului Olt (și alte câteva comune) pune localitatea în adresă; site-ul Cilieni trimite, din greșeală, și la paginile din Giuvărăști
R_CHIRIAS = re.compile(r"/portal-administratie-publica/([a-z\-]+)/")
_SLUGURI = {}
# documentele altei comune, rămase pe site din șablonul firmei care l-a făcut: la Slobozia Conachi, hotărârile din 2022-2024 sunt ale comunei Teliucu Inferior (Hunedoara)
NU_ALE_EI = {("galati", "slobozia-conachi"): re.compile(r"/dbmol/|/uploads/2025/01/")}


def al_altei_localitati(url, slug, judet):
    """Adresa e a altei localități din același județ, de pe aceeași platformă? Doar când numele din adresă e chiar al alteia: „gircov” rămâne la Gârcov."""
    if not slug:
        return False
    r = NU_ALE_EI.get((norm(judet or ""), slug))
    if r and r.search(url or ""):
        return True
    m = R_CHIRIAS.search(url or "")
    if not m or m.group(1) == slug:
        return False
    if not _SLUGURI:
        for x in os.listdir(JUDETE):
            if x.endswith(".json") and x != "index.json":
                with open(os.path.join(JUDETE, x), encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict) and d.get("uat"):
                    _SLUGURI[norm(d.get("judet") or "")] = {u["slug"] for u in d["uat"]}
    return m.group(1) in _SLUGURI.get(norm(judet or ""), ())


R_AN_OBIECT = re.compile(r"\b(?:tax[ae]\w*|impozit\w*)\b.*\b20\d\d|\b(?:anul|anului|pentru|pe|scolar)\W{1,3}20\d\d")
R_URCAT = re.compile(r"/(?:uploads|atasamente)/(20\d\d)/(\d\d)/")
R_POSTAT = re.compile(r"\b\d{1,2} (" + "|".join(LUNI_T) + r") (20\d\d)\W+vezi document\w*\W*$")   # lista care pune lângă titlu ziua urcării: „HCL 173 Aprobare taxe ... 15 ianuarie 2026 Vezi document” (Horezu)
R_STABILIRE = re.compile(r"\b(?:stabili|aprob|index|nivel)\w*\b.{0,70}\bimpozit\w*.*\b(?:pentru|pe|aferente?|anul)\W{1,3}(?:anul (?:fiscal )?)?20\d\d")
R_SCHIMBARE = re.compile(r"\bmodific|\bcomplet|\brectific|\brevoc|\babrog|\bindrept|\bexecut|\binlesnir|\bscuti")
R_GOV = re.compile(r"^(?:gov|guvern\w*)[_\-\s]", re.I)   # „gov_hotararea-nr-150-2024-....pdf”: o hotărâre a Guvernului pusă pe site-ul primăriei
R_CLSU = re.compile(r"\d\W*c\.?\s?l\.?\s?s\.?\s?u\b")   # „Hotărârea nr. 2 C.L.S.U.”: a comitetului pentru situații de urgență


def an_scris(nr, an, *texte):
    """Anul e lipit de numărul hotărârii („nr. 53 din 29 octombrie 2026”, „h36_2026”), deci e chiar anul adoptării."""
    rx = re.compile(r"(?<!\d)0*%d(?:\W|_|din|(?<!\d)\d{1,2}(?!\d)|%s)*%d(?!\d)" % (nr, "|".join(LUNI_T), an))
    return any(rx.search(norm(t or "")) for t in texte)


R_DINAINTE = re.compile(r"\btaxe\w*|\bimpozit|retel\w* (?:de )?(?:invatamant|scolar)|retel\w* unitatilor|\blemnoas|material\w* lemnos|\bsilvic|forestier")   # ce se hotărăște de obicei la sfârșitul anului, pentru anul următor

R_IN_AN = re.compile(r"\brectific|\bexecuti\w* (?:a )?buget|cont\w* de executi")   # se face doar în cursul anului: un dosar care are așa ceva e un dosar fix


R_NR_TITLU = re.compile(r"\W*(?:h\.?\s?c\.?\s?l\.?|hot[a-z]*)\s*(?:nr\.?|numarul)?\s*0*(\d{1,3})\s*(?:/|-|din)\s*(?:din\s*)?(?:(\d{1,2})[./\-](\d{1,2})[./\-])?(20\d\d)(?!\d)")


R_REGISTRU = re.compile(r"#hcl-\d+-\d{4}$|//[\w-]+\.mol-uat\.ro/")


def numar_din_titlu(H, spune=None):
    """Unele registre (mol-uat.ro, Câțcău) numără rândurile, nu hotărârile: rândul 48 e „HCL nr. 45/22.12.2026”, iar data e a urcării. Când într-un an cel puțin
    trei titluri încep cu alt număr decât rândul, anul acela ia numărul și data din titlu; rândurile fără număr în titlu ies, fiindcă numărul lor nu se știe.
    Doar la registre: pe site-urile obișnuite numărul vine deja din titlu sau din numele fișierului, iar un titlu poate înșira mai multe hotărâri (Bălș, Beclean; 1.01.2027)."""
    T, alt = [], {}
    for x in H:
        m = R_NR_TITLU.match(norm(x[3])) if R_REGISTRU.search(x[4] or "") else None
        m = m if m and int(m.group(4)) == x[1] else None
        T.append(m)
        if m:
            alt.setdefault(x[1], []).append(int(m.group(1)) != x[0])
    ani = {a for a, v in alt.items() if sum(v) >= 3 and sum(v) > len(v) / 2}
    if not ani:
        return H
    out = []
    for x, m in zip(H, T):
        if x[1] in ani and R_REGISTRU.search(x[4] or ""):
            if not m:
                continue
            zi = f"{m.group(4)}-{int(m.group(3)):02d}-{int(m.group(2)):02d}" if m.group(2) else None
            if zi and not data_text(f"{m.group(2)}.{m.group(3)}.{m.group(4)}"):
                zi = None
            x = [int(m.group(1)), x[1], zi, x[3], x[4]]
        out.append(x)
    if spune:
        spune(f"numerele din titlu, nu ale rândurilor, în {', '.join(map(str, sorted(ani)))}: {len(H)} -> {len(out)} hotărâri")
    return out


def de_anul_trecut(nr, an, S, P):
    """În ianuarie și februarie anul nou are puține hotărâri sau niciuna, deci numărul nu se poate compara cu ale lui (S): „HCL 69, taxe 2027”, fără dată, e din
    2026 (P = numerele de atunci), fiindcă nicio primărie nu ajunge atât de repede la un asemenea număr (1.01.2027: se mutaseră toate în 2027)."""
    if an != AN or LUNA > 2 or not P or len(S) >= 3:
        return False
    return nr > 30 * LUNA or nr > max(8, 0.6 * max(P)) and nr > 1.5 * max(S or [0]) + 5


def fara_ziua_urcarii(zi, t):
    """„HCL 199 alegere președinte de ședință ... 15 ianuarie 2026 Vezi document”: 15 ianuarie e ziua urcării, nu a ședinței."""
    m = R_POSTAT.search(norm(t)) if zi else None
    return None if m and zi == data_din(m.group(0).split("vezi")[0].strip()) else zi


def urcata_prea_devreme(nr, an, zi, t, fis, P):
    """Lista spune ziua în care a fost urcat documentul, iar numărul e prea mare pentru ea: „HCL 173 ... 15 ianuarie 2026 Vezi document” e din 2025. Pragul crește cu
    numărul de hotărâri de anul trecut (P), fiindcă un municipiu mare trece ușor de 30 pe lună."""
    m = None if zi or an_scris(nr, an, fis) else R_POSTAT.search(norm(t))
    l = LUNI_T.index(m.group(1)) + 1 if m and int(m.group(2)) == an else 0   # noqa: E741
    return 0 < l < 4 and nr > l * max(30, 0.25 * max(P or [0]))


def indreapta(r, spune=None):
    """Hotărârile din decembrie despre anul următor („HCL 244, stabilire taxe și impozite 2026”, urcată în 2025/12) primeau anul despre care vorbesc. Se mută
    în anul dinainte doar când se vede limpede: după luna în care a fost urcat documentul (dacă dosarul nu ține și hotărâri sigur din anul acela) sau, la taxe,
    rețeaua școlară și masa lemnoasă, după număr, mult peste toate celelalte din an. Se poate rula de oricâte ori: pornește mereu de la anul citit din titlu."""
    H0 = r.get("hcl") or []
    H_, sigur, dosare, vagi = [], {}, set(), []
    for x in numar_din_titlu([x for x in H0 if not al_altei_localitati(x[4], r.get("slug"), r.get("judet"))], spune):
        nr, an, zi, t, u = x
        zi = fara_ziua_urcarii(zi, t)
        fis = nume_fisier(u or "")
        if zi and zi > AZI:   # o hotărâre nu poate fi din viitor: „HCL nr.3-15.01.2027-test.pdf”, urcată în decembrie (Huedin)
            continue
        if R_CLSU.search(norm(t)) or R_CLSU.search(norm(fis)) or R_GOV.search(fis) or R_PROIECT_GRESIT.search(nume_fisier(u or "")):
            continue
        n = re.sub(r"[_\-+]+", " ", norm(t + " " + fis))
        if not zi and not an_scris(nr, an, t, fis):
            a = {int(y) for y in R_AN.findall(norm(t))} or {int(y) for y in R_AN.findall(norm(fis))}
            if a == {an + 1} and an_valid(an + 1) and R_AN_OBIECT.search(n):   # mutată la o rulare de dinainte
                an += 1
        x = [nr, an, zi, t, u]
        m = R_URCAT.search(u or "")
        if zi or an_scris(nr, an, t, fis) or R_IN_AN.search(n):
            dosare.add((an, m.group(0)) if m else None)
        vag = not zi and not an_scris(nr, an, t, fis) and R_AN_OBIECT.search(n) and str(an) in n
        if not (vag and R_DINAINTE.search(n)):
            sigur.setdefault(an, []).append(nr)
        vagi.append((m, n) if vag else None)
        H_.append(x)
    are, out = {(x[1], x[0]) for x in H_}, []
    for x, v in zip(H_, vagi):
        nr, an = x[:2]
        if urcata_prea_devreme(nr, an, x[2], x[3], nume_fisier(x[4] or ""), sigur.get(an - 1)):
            if (an - 1, nr) in are:
                continue
            are.add((an - 1, nr))
            if spune:
                spune(f"nr. {nr}: {an} -> {an - 1} (urcată la începutul lui {an}) {'(numește o persoană)' if numeste_persoana(x[3]) else x[3][:110]}")
            x = [nr, an - 1] + x[2:]
        elif v:
            m, S = v[0], sigur.get(an) or []
            urcat = m and int(m.group(1)) == an - 1 and int(m.group(2)) >= 10 and (an, m.group(0)) not in dosare
            if urcat or R_DINAINTE.search(v[1]) and len(S) >= 3 and nr > 1.5 * max(S) + 5 or nr > 30 and R_STABILIRE.search(v[1]) and not R_SCHIMBARE.search(v[1]) and nr > 1.5 * max(S or [0]) + 5 or de_anul_trecut(nr, an, S, sigur.get(an - 1)):
                if (an - 1, nr) in are:
                    continue
                are.add((an - 1, nr))
                x = [nr, an - 1] + x[2:]
                if spune:
                    spune(f"nr. {nr}: {an} -> {an - 1} ({'urcată în ' + m.group(1) + '/' + m.group(2) if urcat else 'celelalte din an: cel mult ' + str(max(S or [0]))}) {'(numește o persoană)' if numeste_persoana(x[3]) else x[3][:110]}")
        out.append(x)
    out = list({(x[1], x[0]): x for x in out}.values())
    out.sort(key=lambda x: (-x[1], -x[0]))
    if out == H0:
        return r
    pe = {}
    for x in out:
        pe[str(x[1])] = pe.get(str(x[1]), 0) + 1
    return dict(r, hcl=out, hcl_pe_ani=dict(sorted(pe.items())))


DE_LA_SED = (date.today() - timedelta(days=45)).isoformat()
PANA_SED = (date.today() + timedelta(days=75)).isoformat()
R_CONV = re.compile(r"\bconvoc|\bordin\w+ de zi|\bsedint\w+ (ordinar|extraordinar|publica|de indata|a consiliului|consiliului|c\.?l)|consiliul\w* local\w* .*sedint")
R_NU_CONV = re.compile(r"proces\w*\W*verbal|\bpv\b|minut[ae]|hotarare\w* nr|\bhcl\b|proiect|comisi\w* (de|tehnic|pentru)|ctatu|asociati|actionar|parint|licitat|inregistrar|raport|parcar")


def convocare(t):
    """(zi, ora) dintr-un titlu care anunță o ședință a consiliului; None dacă nu e limpede."""
    n = " ".join(norm(re.sub(r"[_]+", " ", t or "")).split())
    if not n or not R_CONV.search(n) or R_NU_CONV.search(n):
        return None
    z = data_text(n)
    if not z or z > PANA_SED:
        return None
    m = re.search(r"\bora\w*\s*:?\s*(\d{1,2})(?:\s*[:.,]\s*(\d\d))?\b", n)
    return z, f"{int(m.group(1)):02d}:{m.group(2) or '00'}" if m and 6 <= int(m.group(1)) <= 21 else None


class PrinServer(Sesiune):
    """Site-urile care răspund doar cererilor din România (cjsuceava.ro, icc.ro): paginile publice se citesc prin serverul
    nostru de la Romarg, cu același cititor ca verificatorul public (verifica/scanare.php) și sub numele nostru.
    robots.txt se respectă la fel."""
    CITITOR = "https://monitor.accessinfo.ro/verifica/scanare.php"

    def html(self, url):
        time.sleep(max(self.delay, 1.0))
        r = self.s.get(self.CITITOR, params={"u": url}, timeout=60)
        if r.status_code == 429:
            time.sleep(300)
            r = self.s.get(self.CITITOR, params={"u": url}, timeout=60)
        for i in range(3):   # uneori răspunde altceva decât cititorul (hostingul, prea multe cereri): mai încercăm
            try:
                j = r.json()
                break
            except ValueError:
                if i == 2:
                    raise requests.ConnectionError("cititorul de pe serverul nostru nu a răspuns")
                time.sleep(45 * (i + 1))
                r = self.s.get(self.CITITOR, params={"u": url}, timeout=60)
        if not j.get("ok"):
            raise requests.ConnectionError(j.get("eroare") or f"stare {j.get('status')}")
        return j.get("corp") or ""


class Colectare:
    def __init__(self, u, linkuri=None, ses=None):
        self.u, self.site = u, u["site"]
        self.gazda = re.sub(r"^www\.", "", urlparse(self.site).hostname or "")
        m = R_SPATIU.match(urlparse(self.site).path)   # mai multe comune pe același site (judetularges.ro/web/leresti): doar paginile ei și documentele
        self.spatiu = m.group(1) if m else ""
        self.browser = not ses and bool(u.get("browser")) and prin_browser.exista()   # liste care apar abia pe ecran (prin_browser.py)
        self.ses = ses or (PrinServer(delay=1.0) if u.get("prin_server") else prin_browser.PrinBrowser() if self.browser else Sesiune(delay=0.3))
        self.hcl, self.pv, self.proiecte, self.ani_url = {}, {}, {}, {}
        self.recente = (str(AN), str(AN - 1))
        self.dosare = {}   # hotărâri fără an scris, dintr-un dosar pe an și lună („.../2026/12/HCL_260.pdf”): (an, nr) -> (luna, rândul)
        self.grupe = {}   # documente cu mai multe hotărâri la un loc ori fără număr (grupe.py): adresa -> [data, titlul, adresa, anul]
        self.registru_citit = None   # registrul de pe alt site din care chiar au venit hotărâri
        self.sedinte = {}   # convocările recente și viitoare, pentru calendar: zi -> {ora, titlu, url}
        self.coada, self.vazute, self.n, self.pagini, self.bune = [], set(), 0, 0, 0
        self.t0 = time.time()
        self.robots = None
        self.initiale = linkuri or []
        self.cj = str(u.get("siruta") or "").startswith("cj-")
        self.registre, self.inchise, self._robots_altii = {}, {}, {}   # monitorul oficial local ținut pe alt site (registre.py)
        for x in u.get("registre") or []:   # registrul știut din listă, când site-ul primăriei nu se lasă citit automat
            registre.cauta(x, self.registre, self.inchise)
        w = re.findall(r"[a-z]+", norm(u.get("nume") or ""))
        n = r"[\s._\-]+".join(w)
        if len(w) > 1 and len(w[-1]) > 3:   # și prescurtat: „hcl-gh-doja-nr-21-din-28-05-2026”
            n = f"(?:{n}|[a-z]{{1,3}}[\\s._\\-]+{w[-1]})"
        self.r_nume = re.compile(r"((?:\bh\.?\s?c\.?\s?l\.?|\blocal|\bhotarare\w?)(?:[\s._\-]+(?:al|a|comunei|comuna|orasului|municipiului|com))*)[\s._\-]+" + n + r"(?=[\s._\-]+(?:nr|\d))") if len(n) > 2 else None

    def fara_nume(self, t):
        """„Hotărârea Consiliului Local Priboieni nr. 62”, „HCL Orbeasca 13-30.04.2026”: numele localității stă între „HCL” și număr."""
        n = norm(t)
        return self.r_nume.sub(r"\1", n) if self.r_nume and self.r_nume.search(n) else t

    def permis_altul(self, url):
        """robots.txt al site-ului pe care e ținut registrul."""
        g = urlparse(url).netloc
        if g not in self._robots_altii:
            rb = self._robots_altii[g] = urllib.robotparser.RobotFileParser()
            try:
                r = self.ses.s.get(urljoin(url, "/robots.txt"), timeout=15)
                rb.parse(randuri_robots(r.text) if r.status_code == 200 else [])
            except requests.RequestException:
                rb.parse([])
        return self._robots_altii[g].can_fetch(config.USER_AGENT, url)

    def din_registre(self):
        """Hotărârile din registrele de pe alte site-uri, unde ne-a trimis site-ul primăriei; completează ce s-a găsit pe site."""
        n = 0
        eu = re.sub(r"[^a-z]", "", norm(self.u.get("nume") or ""))
        for adresa, fel in sorted(self.registre.items(), key=lambda x: eu[:6] not in x[0])[:3]:
            try:
                R = registre.CITITORI[fel](Sesiune(delay=0.5), adresa, self.permis_altul, AZI, lambda T, an=None: hotarare(T, an, self.cj), time.time() + 70, self.u["nume"])
            except Exception as e:   # noqa: BLE001 - registrul nu răspunde sau refuză: rămâne ce s-a găsit pe site
                print(f"  registrul {adresa}, la {self.u['nume']}: {type(e).__name__} {str(e)[:60]}", flush=True)
                if self.registre.get(adresa) and ("altei" in str(e) or getattr(getattr(e, "response", None), "status_code", 0) in (404, 410)):   # sau registrul nu mai există
                    self.registre.pop(adresa)
                continue
            if R and not self.registru_citit:
                self.registru_citit = adresa
            for nr, an, zi, t, u in R:
                if PERSONALE.search(norm(t)) or not an_valid(an):
                    continue
                v = self.hcl.get((an, nr))
                if not v or not v["data"] and zi or len(re.sub(r"[\W\d]+", "", v["titlu"])) < 25:
                    self.hcl[(an, nr)] = {"nr": nr, "an": an, "data": zi or (v or {}).get("data"), "titlu": titlu_bun(t, "", "") or f"Hotărârea nr. {nr}/{an}", "url": u, "doc": True, "k": u, "sigur": True}
                    n += 1
        return n

    def permis(self, url):
        if self.robots is None:
            self.robots = urllib.robotparser.RobotFileParser()
            if self.u.get("prin_server"):
                try:
                    t = self.ses.html(urljoin(self.site, "/robots.txt"))
                except (requests.RequestException, ValueError):
                    t = ""
                self.robots.parse(randuri_robots(t))
                return self.robots.can_fetch(config.USER_AGENT, url)
            try:
                r = self.ses.s.get(urljoin(self.site, "/robots.txt"), timeout=15)
                self.robots.parse(randuri_robots(r.text) if r.status_code == 200 else [])
            except requests.RequestException:
                self.robots.parse([])
        return self.robots.can_fetch(config.USER_AGENT, url)

    def al_nostru(self, u):
        p = urlparse(u)
        if not re.sub(r"^www\.", "", p.hostname or "").endswith(self.gazda):
            return False
        return not self.spatiu or bool(re.match(r"(?:/[a-z]{2})?" + re.escape(self.spatiu) + r"(?:/|$)|/documents/", p.path))

    def pune(self, u, prio):
        k = re.sub(r"^https?://(www\.)?", "", u).rstrip("/")
        if k in self.vazute or not self.al_nostru(u) or DOC.search(u) or ALTELE.search(u) or len(u) > 400:
            return
        if re.search(r"replytocom|add-to-cart|/feed|share=|wp-login|/print/|[?&]print=|logout|calendar|/\.\.\.(?:/|$)|/get-file\?id=", u):   # și „/.../”: legături greșite, care se învârt la nesfârșit
            return
        self.vazute.add(k)
        self.n += 1
        heapq.heappush(self.coada, (-prio, self.n, u))

    def link(self, u, t, s, rand, pag="", an_pag=None, din_lista=False):
        """Un link: document (sau pagina unui document) de păstrat, ori pagină de citit."""
        if al_altei_localitati(u, self.u.get("slug"), self.u.get("judet")):
            return 0
        fis, doc = nume_fisier(u), bool(DOC.search(u))
        if not doc and R_NOR.match(u):
            r_ = re.sub(r"(?<=20\d\d)\s+\d\d\.\d\d\.20\d\d$", "", rand)
            if len(rand) <= 330 and R_INCEPUT.match(norm(r_)):   # rândul spune care e; textul legăturii poate fi „click aici” sau actul modificat
                t, rand = r_, ""
            elif not R_INCEPUT.match(norm(t)):
                return 0
            fis, doc = "", True
        tot = norm(" ".join((t, rand, fis)))
        if PERSONALE.search(tot) or doc and (R_GOV.search(fis) or R_ALEGERI.search(norm(pag)) or R_ALEGERI.search(norm(s))):
            return 0
        e_doc = doc or (self.al_nostru(u) and not ALTELE.search(u))
        if rand.startswith("ÎnapoiAcasă") or re.match(r"\d{1,4}\s+\d\d\.\d\d\.20\d\d\s", rand) and hotarare((t,), None, self.cj):   # rândul e pagina întreagă ori începe cu numărul curent și ziua publicării
            rand = ""
        param = doc and bool(R_PARAM.search(u) or R_SERVEFILE.search(u))   # documentul nu se numește în adresă: rândul din tabel spune care e
        self.convocare(u, t, rand if len(rand) <= 330 else "", fis)
        rand_scurt = rand if len(rand) <= 330 else rand[:330] if param and R_INCEPUT.match(norm(rand)) or doc and R_DATA_NR.match(norm(rand)) else ""
        dd = din_dosar(u, t, rand) if doc and not re.search(r"proiect|anexa", tot) else None
        if dd and dd[1::-1] not in self.hcl:
            nr, an, zi = dd
            ti = re.sub(r"^\W*\d{1,2}[./\-]\d{1,2}[./\-]20\d\d\s+0*%d\s+(?=\w)" % nr, f"Hotărârea nr. {nr}/{an} ", re.sub(r"\s+primar$", "", titlu_bun(t, rand_scurt, fis)))
            self.hcl[(an, nr)] = {"nr": nr, "an": an, "data": zi, "titlu": ti if ti and len(re.sub(r"[\W\d]+", "", ti)) > 14 and "descarca" not in norm(ti) else f"Hotărârea nr. {nr}/{an}",
                                  "url": u, "doc": True, "k": re.sub(r"^https?://(www\.)?", "", u).rstrip("/"), "sigur": True}
            return 1
        if e_doc and not re.search(r"pro[ei]{1,3}ct\w*\s+(de\s+)?hot|\bphcl", tot):
            if param and re.search(r"\banexa", norm(fis)):
                return 0
            if self.r_nume and self.r_nume.search(norm(t + " " + rand_scurt)):   # „HCL Ulmeni nr. 106 din ...”: în titlu rămâne „HCL nr. 106 din ...”
                t, rand_scurt = (re.sub(r"^(\W*(?:H\.?\s?C\.?\s?L\.?))\s+[A-ZĂÂÎȘȚŞŢ][\w\-]*(?:\s+(?:de|[A-ZĂÂÎȘȚŞŢ])[\w\-]*){0,3}\s+(?=[Nn]r\b)", r"\1 ", x) for x in (t, rand_scurt))
            col = rand_coloane(rand[:330], norm(s + " " + pag)) if doc else None
            if col and not re.search(r"\banexa", norm(fis)):
                nr, an, zi, ob = col
                v, k = self.hcl.get((an, nr)), re.sub(r"^https?://(www\.)?", "", u).rstrip("/")
                if not v or not v["data"]:
                    self.hcl[(an, nr)] = {"nr": nr, "an": an, "data": zi, "titlu": f"Hotărârea nr. {nr}/{an} {fara_rest(ob)}"[:260].strip(), "url": u, "doc": True, "k": k, "sigur": True}
                return 1
            T = [self.fara_nume(x) for x in ((rand_scurt, fis, t) if param else (t, fis, rand_scurt))]
            if param:   # emitent.ro: după titlu vin data afișării și numele fișierelor
                rand_scurt = re.sub(r"\s\d\d-\d\d-20\d\d(?:\s.*)?$", "", rand_scurt, flags=re.S) if R_INCEPUT.match(norm(rand_scurt)) else rand_scurt if "adaugat la data" in norm(rand_scurt) else ""
                m = re.search(r"[?&]an=(20\d\d)\b", u)
                an_pag = int(m.group(1)) if m else an_pag
            h, din_rand = hotarare(T, an_din(s) or an_pag, self.cj), rand_registru(rand_scurt, t, fis, param, "/hotarari/" in u.lower()) if doc else None
            if din_rand and (not h or h[0] == din_rand[0] and not h[2]):
                h = din_rand
            loc_ = nr_din_loc(u, t, fis, rand_scurt, s) if doc and not h and not re.search(r"proiect|anexa|dispozi", norm(f"{t} {fis} {s}")) else None
            if loc_ and loc_[0] and an_valid(loc_[1]):
                h = (*loc_, None)
                t = f"Hotărârea nr. {h[0]}/{h[1]} " + re.sub(r"^\W*(?:(?:\d{1,3}[\s._\-]+)?(?:HCL|H(?=[\s._\-]*\d))[\s._\-]*0*(?:%d(?!\d))?[\s._\-]*|\W*Hot\w+\s+(?=privind|pentru|cu privire))" % h[0], "", re.sub(r"\.\w{3,4}$|\s*\([\d.,]+ [KM]b\)", "", t.replace("_", " "), flags=re.I), flags=re.I)
                T = [f"HCL {h[0]}/{h[1]}"]
            if h and not doc and len(t) <= 12:   # „31/01/2020 HCL nr.11”, cu documentul pe pagina hotărârii: ziua e a publicării, deci rămâne doar anul
                m = re.match(r"\W*(\d{1,2}[./\-](\d{1,2})[./\-](20\d\d))\W+h", norm(rand_scurt)) if din_lista and re.fullmatch(r"\W*h\.?c\.?l\.?\W*(?:nr\W*)?\d{1,3}\W*", norm(t)) else None
                h = (h[0], int(m.group(3)), None) if m and an_valid(int(m.group(3))) and (int(m.group(2)) > 1 or h[0] <= 15) else None
                T = [f"HCL {h[0]}/{h[1]}"] if h else T
                t = f"Hotărârea nr. {h[0]}/{h[1]}" if h else t
            if h and (doc or len(t) > 12):
                nr, an, zi = h
                k = re.sub(r"^https?://(www\.)?", "", u).rstrip("/")
                sigur = h is din_rand or hotarare(T, None, self.cj) is not None   # anul scris lângă număr, nu luat de la pagină
                if not sigur:
                    # același document sub mai mulți ani (o listă care stă pe toate paginile): anul paginii nu e al lui
                    if self.ani_url.setdefault(k, an) != an:
                        self.hcl = {c: x for c, x in self.hcl.items() if x["k"] != k or x["sigur"]}
                        self.ani_url[k] = 0
                        return 0
                v = self.hcl.get((an, nr))
                x = {"nr": nr, "an": an, "data": zi or (v or {}).get("data"), "titlu": titlu_bun(t, rand_scurt, fis) or f"Hotărârea nr. {nr}/{an}", "url": u, "doc": doc, "k": k, "sigur": sigur}
                if zi and h is din_rand:   # „33 18.08.2026 Se aprobă ...”: numărul și data au locul lor
                    x["titlu"] = re.sub(r"^\W*0*%d\s+\d{1,2}[./\-]\d{1,2}[./\-]20\d\d\s+(?=\w)" % nr, "", x["titlu"])
                if not v or (sigur and not v["sigur"]) or (doc and not v["doc"]) or (doc == v["doc"] and len(x["titlu"]) > len(v["titlu"]) + 10 and not norm(x["titlu"]).startswith("anex")):
                    self.hcl[(an, nr)] = x
                if not doc:
                    pass   # pagina hotărârii ajunge ca trimitere; nu o mai deschidem
                return 1
            if doc and not h:
                self.in_dosar(u, t, fis, T, rand_scurt)
                g = grupe.grupat((t, fis, rand_scurt), AZI, s + " " + pag) if u not in self.grupe and len(self.grupe) < 300 else None
                if g and not numeste_persoana(g[2]):
                    self.grupe[u] = [g[1], fara_rest(re.sub(r"\.(?:pdf|docx?|odt|rtf)\b", "", g[2], flags=re.I))[:200], u, g[0]]
        if doc:
            zi = data_postarii(t) or data_postarii(fis) or data_postarii(rand_scurt)
            if zi and zi > AZI:
                zi = None
            ctx = norm(s + " " + pag)
            if re.search(r"proces[\s\-_]*verbal|\bpv\b", tot) and re.search(r"sedint|consili|\bcl\b", tot + " " + ctx) and not re.search(r"afisare|licitat|receptie|predare", tot):
                self.pv.setdefault(u, {"data": zi, "titlu": titlu_bun(t, rand_scurt, fis), "url": u})
            elif re.search(r"pro[ei]{1,3}ct\w*\s+(de\s+)?hot|\bphcl", tot):
                self.proiecte.setdefault(u, {"data": zi, "titlu": titlu_bun(t, rand_scurt, fis), "url": u})
            return 0
        n = norm(t + " " + unquote(urlparse(u).path + " " + urlparse(u).query))
        p = 0
        if re.search(r"hotarar|\bhc[lj]\b|\bhcgmb\b", n):
            p = 60 - (15 if "proiect" in n else 0)
        elif re.search(r"proces\w*[\s\-_]*verbal", n):
            p = 40
        elif re.search(r"monitor\w*[\s\-_]*oficial|consili\w*[\s\-_]*(local|judetean|general)|autorit\w* deliberativ", n):
            p = 45
        elif re.search(r"sedint", n):
            p = 25
        if din_lista and (re.fullmatch(r"\W*(\d{1,3}|urmato\w*|next|»|>|inainte|older.*|mai vechi)\W*", norm(t) or "x") or re.search(r"[?&/](page|pagina|paged|pag|start|offset)[=/]\d+", u)):
            p = max(p, 55)
        if re.fullmatch(r"\W*(anul\s*)?20\d\d\W*", norm(t)) or R_AN.search(n):
            p = p + 5 if p else (50 if din_lista or re.search(r"hotar|hcl", norm(s + " " + pag)) else 0)
        if p and self.recente and any(a in n for a in self.recente):   # anul în curs și cel dinainte, înaintea arhivei: numărul de pagini e limitat
            p += 8
        if p:
            self.pune(u, p)
        return 0

    def in_dosar(self, u, t, fis, T, rand):
        """O hotărâre cu număr, dar fără an nicăieri, într-un dosar pe an și lună. Se hotărăște la sfârșit, când se văd toate (din_dosare)."""
        m = R_DOSAR_LUNA.search(unquote(u))
        if not m or not an_valid(int(m.group(1))) or R_AN.search(norm(" ".join((t, fis)))):
            return
        h = hotarare(T, int(m.group(1)), self.cj)
        if not h:   # „15 HCL ORGANIGRAMA”: numărul stă înainte
            x = R_NR_INAINTE.match(re.sub(r"[_\-]+", " ", norm(t or fis)))
            h = (int(x.group(1)), int(m.group(1))) if x and int(x.group(1)) and not strain(norm(t + " " + fis), self.cj) else None
        if h and h[1] == int(m.group(1)):
            self.dosare.setdefault(int(m.group(1)), {}).setdefault(h[0], (int(m.group(2)), u, titlu_bun(t, rand, fis)))

    def din_dosare(self):
        """Anul dosarului e și anul hotărârilor doar dacă numerele cresc odată cu lunile: o arhivă urcată târziu nu trece proba. Ianuarie nu
        intră, fiindcă atunci se urcă și cele din decembrie."""
        n = 0
        for an, D in self.dosare.items():
            L = [(luna, nr) for nr, (luna, _, _) in D.items() if luna > 1]
            if len(L) < 6 or len({x for x, _ in L}) < 3 or not cresc(L):
                continue
            for nr, (luna, u, t) in D.items():
                if luna > 1 and (an, nr) not in self.hcl:
                    self.hcl[(an, nr)] = {"nr": nr, "an": an, "data": None, "titlu": t or f"Hotărârea nr. {nr}/{an}", "url": u, "doc": True, "k": u, "sigur": True}
                    n += 1
        return n

    def convocare(self, u, t, rand, fis):
        """„Convocare ședință ordinară 22.12.2026, ora 16:00”, „Ordinea de zi a ședinței din 22 decembrie 2026”."""
        for x in (t, rand, fis):
            c = convocare(x)
            if c and c[0] >= DE_LA_SED and (self.al_nostru(u) or DOC.search(u)):
                v = self.sedinte.get(c[0])
                if not v or not v["ora"] and c[1]:
                    self.sedinte[c[0]] = {"ora": c[1], "titlu": fara_rest(x)[:200], "url": u}
                return

    def forme_ascunse(self, r, u, tit, an_pag):
        """O pagină cu hotărâri, fără legături către ele: tabelul cerut de la server, lista din „/api/documente” ori numele fișierelor din script (forme.py)."""
        if re.search(r"proiect|dispozit", norm(tit + " " + unquote(urlparse(u).path)).rsplit("/", 1)[-1]):
            return 0
        n = 0
        try:
            for a, t in forme.randuri_tabel_cerut(self.ses, r, u, self.permis):
                n += self.link(a, t, "", "", tit, an_pag, True)
            if not n and "/hotarari" in u and "ultimele documente incarcate" in norm(r):   # doar platforma care scrie așa deasupra tabelului gol
                for a, t, an in forme.randuri_api_documente(self.ses, r, u, self.permis):
                    n += self.link(a, forme.cu_an(t, an), "", "", tit, an, True)
        except (requests.RequestException, ValueError, AttributeError, TypeError):
            pass
        if not n and re.search(r"hotar|\bhcl\b", norm(tit + " " + unquote(u))):
            F = forme.fisiere_in_script(r, u)
            for a, t in F if len(F) > 2 else []:
                t = forme.cu_an(" ".join(re.sub(r"[_\-]+", " ", t).split()), an_pag)
                h = hotarare((t,), an_pag, self.cj)
                if h and (h[1], h[0]) not in self.hcl and not PERSONALE.search(norm(t)):
                    self.hcl[(h[1], h[0])] = {"nr": h[0], "an": h[1], "data": h[2], "titlu": titlu_bun(t, "", "") or f"Hotărârea nr. {h[0]}/{h[1]}", "url": a, "doc": True, "k": a, "sigur": True}
                    n += 1
        return n

    def din_lista_publica(self):
        """Site-ul vine gol și își cere documentele, ca JSON, de la el însuși (forme.py, „lista publică”)."""
        def ia(cale):
            u = urljoin(self.site, cale)
            if not self.permis(u):
                return None
            self.pagini += 1
            try:
                x = json.loads(self.ses.html(u))
            except (requests.RequestException, ValueError):   # eroare sau o verificare anti-robot: nu insistăm
                return None
            return x if isinstance(x, dict) else None
        L, text = forme.lista_publica(ia, self.site, lambda: time.time() - self.t0 > MAX_SECUNDE - 10)
        registre.cauta(text, self.registre, self.inchise)
        for u, t, tit, ctx in L:
            n = norm(tit + " " + re.sub(r"^.* ", "", ctx))
            if "proiect" in norm(tit) or "proiect" in ctx and "hotarari" not in n and "proiect" not in norm(t):   # fișierul se numește „HCL 12”, dar stă la proiecte
                t = "Proiect de hotărâre " + t
            self.link(u, re.sub(r"^\W*P\.?\s+(?=H\.?C\.?L)", "P", t), ctx, "", tit, an_din(tit), True)

    def wordpress(self):
        """Toate documentele încărcate (wp-json/wp/v2/media), dacă site-ul are interfața deschisă."""
        baza = urljoin(self.site, "/wp-json/wp/v2/media")
        if not self.permis(baza):
            return 0
        n = 0
        for pag in range(1, 61):
            if time.time() - self.t0 > MAX_SECUNDE * 0.6:
                break
            time.sleep(0.3)
            try:
                r = self.ses.s.get(baza, params={"per_page": 100, "page": pag, "media_type": "application", "_fields": "date,title,source_url"}, timeout=40)
                L = r.json() if r.status_code == 200 else []
            except (requests.RequestException, ValueError):
                break
            if not isinstance(L, list) or not L:
                break
            for m in L:
                u = m.get("source_url") or ""
                t = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", (m.get("title") or {}).get("rendered") or "")).split())
                if DOC.search(u):
                    self.link(u, t, "", "")   # fără anul încărcării: la arhive urcate târziu ar fi greșit
                    n += 1
        return n

    def ruleaza(self):
        try:
            return self._ruleaza()
        finally:
            if self.browser:
                self.ses.inchide()

    def _ruleaza(self):
        for x in self.initiale:   # ce a găsit deja verificatorul
            u = x.get("url") or ""
            if u.startswith("http"):
                self.link(u, x.get("text") or "", x.get("ctx") or "", "", x.get("pe") or "")
        self.vazute.clear() if not self.initiale else None
        self.pune(self.site, 100)
        for p in self.u.get("pagini") or []:   # paginile cu hotărâri pe care le știm
            self.pune(p, 95)
        stare = "ok"
        prima = True
        wp = pierdut = 0
        while self.coada and self.pagini < MAX_PAGINI and time.time() - self.t0 < MAX_SECUNDE * (2 if self.browser else 1):
            _, _, u = heapq.heappop(self.coada)
            if not self.permis(u):
                stare = "robots.txt nu permite citirea" if prima else stare
                prima = False
                continue
            try:
                r = self.ses.html(u)
            except Exception as e:   # noqa: BLE001 - un site care nu răspunde nu oprește județul
                if prima:
                    stare = f"site-ul nu a răspuns ({type(e).__name__})"
                    if not self.coada:
                        break
                prima = False
                continue
            self.pagini += 1
            if prima and domeniu.pierdut(r):   # domeniul a expirat și l-a luat altcineva: nu citim mai departe și nu mai trimitem oamenii acolo
                stare, pierdut = PIERDUT, 1
                break
            registre.cauta(r, self.registre, self.inchise)
            if prima and forme.are_lista_publica(r):
                self.din_lista_publica()
            if prima and re.search(r"wp-content|wp-json|wp-includes", r):
                wp = self.wordpress()
            L = citeste(r, u) if len(r) < 6_000_000 else []
            if prima and len(r) < 3000 and forme.mutare(r, u):   # prima pagină doar trimite mai departe („/ro/”)
                self.pune(forme.mutare(r, u), 99)
            if prima and not L:
                stare = "site-ul cere o verificare anti-robot" if re.search(r"captcha|imunify|one moment|just a moment|checking your browser|bot protection", r[:20000], re.I) else "pagina de start nu se poate citi fără JavaScript"
            prima = False
            tm = re.search(r"<title[^>]*>(.*?)</title>", r, re.S | re.I)
            tit = " ".join(H.unescape(tm.group(1)).split())[:200] if tm else ""
            an_pag = an_din(unquote(u)) or an_din(tit)
            lista = bool(re.search(r"hotar|hcl|monitor.*oficial|consili", norm(tit + " " + unquote(u))))
            inainte = len(self.hcl)
            gasite = sum(self.link(v, t, s, rd, tit, an_pag, lista) for v, t, s, rd in L)
            for v, t in forme.butoane(r, u) + forme.nuxt(r, u):
                self.link(v, t, "", "", tit, an_pag, lista)
            if lista and len(self.hcl) == inainte:
                gasite += self.forme_ascunse(r, u, tit, an_pag)
            if gasite and len(self.hcl) > inainte:
                self.bune += 1
                for v, t, s, rd in L:   # paginarea și anii de pe o pagină cu hotărâri
                    if not DOC.search(v):
                        self.link(v, t, s, rd, tit, an_pag, True)
        din_registre = self.din_registre() if self.registre else 0
        if self.hcl and stare.startswith("pagina de start"):   # venea goală, dar lista publică a dat documentele
            stare = "ok"
        self.din_dosare()
        scurt = re.sub(r"[^a-z]", "", norm(self.u.get("nume") or ""))
        self.inchise = {g: a for g, a in self.inchise.items() if g != "emol.ro" or re.sub(r"[^a-z]", "", a.rsplit("emol.ro/", 1)[-1].rsplit("-", 1)[0].lower()) in (scurt, "comuna" + scurt, "oras" + scurt)}
        if not self.hcl and self.inchise and stare == "ok":
            g = next(iter(self.inchise))
            stare = f"hotărârile sunt publicate pe {g}, " + registre.ALTFEL.get(g, "care nu permite citirea automată")
        hcl = sorted(self.hcl.values(), key=lambda x: (-x["an"], -x["nr"]))
        # un an cu un singur număr mare și nimic altceva vine de obicei dintr-o citare: îl lăsăm, dar numerele peste 600 nu
        hcl = [x for x in hcl if x["nr"] <= 600 or self.cj]
        pe_ani = {}
        for x in hcl:
            pe_ani[str(x["an"])] = pe_ani.get(str(x["an"]), 0) + 1
        ord_ = lambda D: sorted(D.values(), key=lambda x: x["data"] or "", reverse=True)   # noqa: E731
        return {"v": VERSIUNE, "slug": self.u["slug"], "nume": self.u["nume"], "tip": self.u["tip"], "judet": self.u["judet"], "site": self.site, "actualizat": AZI,
                "stare": stare, **({"pierdut": 1} if pierdut else {}), "pagini_citite": self.pagini, "wp_documente": wp, **({"din_registru": din_registre} if din_registre else {}),
                **({"registru": next(iter(([self.registru_citit] if din_registre and self.registru_citit else []) + [x or self.site for x in self.inchise.values()] + list(self.registre)))} if self.registre or self.inchise else {}), "hcl_pe_ani": dict(sorted(pe_ani.items())),
                "hcl": [intregeste([x["nr"], x["an"], x["data"], x["titlu"], x["url"]]) for x in hcl],
                "pv": [[x["data"], x["titlu"], x["url"]] for x in ord_(self.pv)[:300]],
                "proiecte": [[x["data"], x["titlu"], x["url"]] for x in ord_(self.proiecte)[:300]],
                **({"grupe": randul_grupelor(self.grupe.values())} if self.grupe else {}),
                "sedinte": [[d, x["ora"], x["titlu"], x["url"]] for d, x in sorted(self.sedinte.items(), reverse=True)[:30]]}


PIERDUT = "la adresa primăriei apare acum altceva (reclame, un domeniu de vânzare sau un site gol)"


def randul_grupelor(L):
    """Documentele cu mai multe hotărâri: cele mai noi întâi, cel mult 200; același titlu (urcat de două ori) apare o singură dată."""
    D = {}
    for x in L:
        D.setdefault((x[3], x[0], norm(x[1])), x)
    return sorted(D.values(), key=lambda x: (x[0] or f"{x[3]}-00", x[1]), reverse=True)[:200]


def lista(judet):
    with open(os.path.join(JUDETE, judet + ".json"), encoding="utf-8") as f:
        return json.load(f)


def colecteaza(judet, parte, dosar):
    k, n = (int(x) for x in parte.split("/"))
    U = [u for i, u in enumerate(lista(judet)["uat"]) if i % n == k - 1]   # aceeași împărțire ca în tools/verifica_site.js
    os.makedirs(dosar, exist_ok=True)
    for u in U:
        if not u.get("site"):
            continue
        link = os.path.join(dosar, u["slug"] + "-linkuri.json")
        try:
            with open(link, encoding="utf-8") as f:
                L = json.load(f)
        except (OSError, ValueError):
            L = []
        try:
            if u.get("siruta") == "cj-bucuresti":   # pmb.ro merge doar cu JavaScript; hotărârile vin din Monitorul Oficial al Municipiului
                from .pmb import colecteaza as pmb
                r = pmb(u)
            else:
                r = Colectare(u, L).ruleaza()
        except Exception as e:   # noqa: BLE001
            print(f"::warning::{judet}/{u['slug']}: {type(e).__name__}: {e}", flush=True)
            continue
        with open(os.path.join(dosar, u["slug"] + ".loc.json"), "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, separators=(",", ":"))
        print(f"{u['nume']}: {len(r['hcl'])} hotărâri {r['hcl_pe_ani']}, {len(r['pv'])} pv, {len(r['proiecte'])} proiecte, {r['pagini_citite']} pagini, WP {r['wp_documente']}{', din registru ' + str(r['din_registru']) if r.get('din_registru') else ''}; {r['stare']}", flush=True)


def de_reluat(ce, j, I):
    """Localitățile unui județ de recitit în afara rândului: „goale” = cu site, fără nicio hotărâre; „fara_an” = fără hotărâri din anul în curs;
    „necitite” = doar cele fără hotărâri al căror site nu a răspuns, a cerut o verificare sau nu s-a putut citi (nu și cele cu registrul pe un site care nu permite).
    În toate cazuri și cele al căror site s-a schimbat în listă de la ultima citire."""
    J, out = {x["slug"]: x for x in (I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}).get("uat") or []}, []
    for u in lista(j)["uat"]:
        x = J.get(u["slug"]) or {}
        if u.get("inrolat") or x.get("inrolat"):
            continue
        schimbat = bool(x.get("site")) and not acelasi_site(x, u)
        if ce == "necitite" and not schimbat:
            if u.get("site") and not x.get("hcl"):
                r = I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) or {}
                if re.search(r"nu a răspuns|anti-robot|JavaScript|necitit|fără site|altceva", r.get("stare") or "necitit"):
                    out.append(u)
            continue
        if schimbat or u.get("site") and (not x.get("site") or not x.get("hcl") or ce == "fara_an" and not (x.get("ani") or {}).get(str(AN_VAZUT))):
            out.append(u)
    return out


def reia(ce, parte, dosar, numite=()):
    """Recitește doar localitățile alese (fără verificatorul de transparență), câte șase deodată: <dosar>/<județ>/<localitate>.loc.json."""
    from concurrent.futures import ThreadPoolExecutor
    from .intern_ftp import Intern
    k, n = (int(x) for x in parte.split("/"))
    with open(os.path.join(JUDETE, "index.json"), encoding="utf-8") as f:
        toate = [j["slug"] for j in json.load(f)["judete"] if not j.get("consilii")]
    with Intern() as I:
        L = [(j, u) for j in toate for u in lista(j)["uat"] if f"{j}/{u['slug']}" in numite and not u.get("inrolat")] if numite else [(j, u) for j in toate for u in de_reluat(ce, j, I)]
    print("de recitit:", len(L), "localități; partea", parte, flush=True)

    def una(x):
        j, u = x
        try:
            r = Colectare(u, []).ruleaza() if u.get("site") else {"v": VERSIUNE, "slug": u["slug"], "nume": u["nume"], "tip": u["tip"], "judet": u["judet"], "site": None, "actualizat": AZI,
                                                                  "stare": "fără site oficial găsit", "hcl": [], "pv": [], "proiecte": [], "sedinte": [], "hcl_pe_ani": {}}
        except Exception as e:   # noqa: BLE001
            print(f"::warning::{j}/{u['slug']}: {type(e).__name__}: {e}", flush=True)
            return
        os.makedirs(os.path.join(dosar, j), exist_ok=True)
        with open(os.path.join(dosar, j, u["slug"] + ".loc.json"), "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, separators=(",", ":"))
        print(f"{j}/{u['slug']}: {len(r['hcl'])} hotărâri {r['hcl_pe_ani']}; {r['stare']}", flush=True)
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(una, L[k - 1::n]))


def scrie_reluate(dosar):
    """Pune pe hosting ce a citit „reia”: fișa localității și rândul ei din lista județului. Nota de transparență rămâne, dacă site-ul e același."""
    from concurrent.futures import ThreadPoolExecutor
    from .intern_ftp import Intern
    from .subiecte import aplica

    def judetul(j):
        b, castigate, scoase = f"accessinfo/judete/date/{j}", 0, []
        sursa = {u["slug"]: u for u in lista(j)["uat"]}
        with Intern() as I:
            J = I.json(f"{b}/judet.json", None)
            if not J:
                return 0, 0
            sub, X = I.json(f"{b}/subiecte.json", None), {x["slug"]: x for x in J["uat"]}
            for f in sorted(os.listdir(os.path.join(dosar, j))):
                s = f[:-9]
                x, u = X.get(s), sursa.get(s)
                if not f.endswith(".loc.json") or not x or not u or x.get("inrolat"):
                    continue
                with open(os.path.join(dosar, j, f), encoding="utf-8") as g:
                    r = json.load(g)
                vechi, avea = I.json(f"{b}/loc/{s}.json", None), x.get("hcl") or 0
                acelasi = acelasi_site(dict(x, site=x.get("site") or (vechi or {}).get("site")), u)
                if vechi and acelasi and acelasi_site(vechi, u):
                    r = imbina(vechi, r)
                r = aplica(indreapta(r), sub)
                r.update({k: u.get(k) for k in CAMPURI if u.get(k)})
                nou = rand(u, r, x if acelasi else None)
                if not acelasi:
                    scoase.append(s)
                I.scrie(f"{b}/loc/{s}.json", r)
                castigate += bool(nou.get("hcl")) and (not avea or not acelasi)
                x.clear()
                x.update(nou)
            I.scrie(f"{b}/judet.json", J)
            for c in ("accessinfo/clasament", "intern/clasament") if scoase else ():   # nota era a site-ului altei localități
                C = I.json(f"{c}/{j}.json", None)
                if C:
                    C["uat"] = [{k: v for k, v in dict(y, site=sursa[y["slug"]].get("site"), eroare="nescanat").items() if k in ("slug", "nume", "tip", "site", "inrolat", "eroare")}
                                if y["slug"] in scoase else y for y in C["uat"]]
                    for i, y in enumerate((y for y in C["uat"] if "scor" in y), 1):
                        y["loc"] = i
                    C["scanate"] = sum(1 for y in C["uat"] if "scor" in y)
                    I.scrie(f"{c}/{j}.json", C)
            print(f"{J['judet']}: câștigate {castigate}; site schimbat la {len(scoase)}: {', '.join(scoase)}", flush=True)
        reface_judet(j)
        return castigate, len(scoase)
    with ThreadPoolExecutor(3) as ex:
        R = list(ex.map(judetul, sorted(j for j in os.listdir(dosar) if os.path.isdir(os.path.join(dosar, j)))))
    print("localități câștigate:", sum(a for a, _ in R), "| cu alt site decât înainte:", sum(z for _, z in R))


def refa_refuzate(dosar):
    """Localitățile la care ultima citire a fost un refuz și a scris peste ce știam (starea, registrul de pe alt site): se pune la loc citirea bună
    din dosarul unei recitiri dinainte. Nu deschide niciun site."""
    from .intern_ftp import Intern
    n = aflate = 0
    with Intern() as I:
        for j in sorted(x for x in os.listdir(dosar) if os.path.isdir(os.path.join(dosar, x))):
            b, sursa = f"accessinfo/judete/date/{j}", {u["slug"]: u for u in lista(j)["uat"]}
            J, k = I.json(f"{b}/judet.json", None), 0
            for x in (J or {}).get("uat") or []:
                f = os.path.join(dosar, j, x["slug"] + ".loc.json")
                if x.get("inrolat") or x["slug"] not in sursa or not os.path.isfile(f):
                    continue
                with open(f, encoding="utf-8") as g:
                    bun = json.load(g)
                r = I.json(f"{b}/loc/{x['slug']}.json", None)
                if r and site_aflat(r, bun, sursa[x["slug"]]):
                    I.scrie(f"{b}/loc/{x['slug']}.json", r)
                    aflate += 1
                    continue
                if not r or not refuzat(dict(r, hcl=[])) or refuzat(dict(bun, hcl=[])) or not acelasi_site(bun, r):
                    continue
                r.update({c: bun[c] for c in ("stare", "registru", "pagini_citite", "wp_documente", "din_registru") if bun.get(c) is not None}, incercat=r.get("actualizat"), actualizat=bun.get("actualizat"))
                I.scrie(f"{b}/loc/{x['slug']}.json", r)
                nou = rand(sursa[x["slug"]], r, x)
                x.clear()
                x.update(nou)
                k += 1
            if k:
                I.scrie(f"{b}/judet.json", J)
                n += k
    print("puse la loc:", n, "localități; cu site aflat între timp:", aflate)


def site_aflat(r, citire, u):
    """Fișa spune „fără site oficial găsit”, dar site-ul s-a aflat și a refuzat citirea: pagina localității dă legătura și motivul."""
    if "fără site" not in (r.get("stare") or "") or not u.get("site") or not acelasi_site(citire, u) or not refuzat(citire):
        return False
    r.update(site=u["site"], stare=citire["stare"], incercat=citire.get("actualizat"))
    return True


def refuzat(r):
    """Citirea de azi nu a trecut de prima pagină: site-ul nu a răspuns sau a cerut o verificare."""
    return bool(re.search(r"anti-robot|nu a răspuns", (r or {}).get("stare") or "")) and not (r or {}).get("hcl")


def imbina(vechi, nou):
    """Ce s-a găsit înainte nu se pierde dacă azi site-ul a răspuns doar parțial."""
    if not isinstance(vechi, dict):
        return nou
    if refuzat(nou) and not refuzat(vechi) and vechi.get("stare") and vechi["stare"] != "necitit" and "fără site" not in vechi["stare"]:   # azi site-ul nu ne-a răspuns: rămâne tot ce știam, și unde e registrul
        return dict(vechi if vechi.get("v") == nou.get("v") else reciteste(vechi), incercat=nou.get("actualizat"))
    if vechi.get("v") != nou.get("v"):
        if nou.get("hcl"):
            return nou
        vechi = reciteste(vechi)
    H_ = {(x[1], x[0]): x for x in vechi.get("hcl") or []}
    H_.update({(x[1], x[0]): x for x in nou.get("hcl") or []})
    nou = dict(nou, hcl=[H_[k] for k in sorted(H_, reverse=True)])
    pe = {}
    for x in nou["hcl"]:
        pe[str(x[1])] = pe.get(str(x[1]), 0) + 1
    nou["hcl_pe_ani"] = dict(sorted(pe.items()))
    for c in ("pv", "proiecte"):
        D = {x[2]: x for x in vechi.get(c) or []}
        D.update({x[2]: x for x in nou.get(c) or []})
        nou[c] = sorted(D.values(), key=lambda x: x[0] or "", reverse=True)[:300]
    if vechi.get("grupe") or nou.get("grupe"):
        nou["grupe"] = randul_grupelor({x[2]: x for x in (vechi.get("grupe") or []) + (nou.get("grupe") or [])}.values())
    D = {x[0]: x for x in vechi.get("sedinte") or [] if x[0] >= DE_LA_SED}
    D.update({x[0]: x for x in nou.get("sedinte") or []})
    nou["sedinte"] = [D[k] for k in sorted(D, reverse=True)][:30]
    return nou


def reciteste(r):
    """O listă strânsă cu reguli mai vechi: numărul și data se verifică din nou, din titlu și din numele fișierului."""
    H_ = []
    for nr, an, zi, t, u in r.get("hcl") or []:
        fis = nume_fisier(u)
        cj = "judetean" in norm(r.get("tip") or "") or "capitalei" in (r.get("tip") or "")
        if strain(norm(t + " " + fis), cj):
            continue
        h = hotarare((t, fis), an, cj)
        if h and h[:2] != (nr, an) or not h and (R_NR_CJ if cj else R_NR).search(norm(t)):
            continue   # cu regulile noi e alt număr sau o citare; revine la următoarea citire a site-ului
        H_.append([nr, an, h[2] if h else None, titlu_bun(t, "", fis) or f"Hotărârea nr. {nr}/{an}", u])
    pe = {}
    for x in H_:
        pe[str(x[1])] = pe.get(str(x[1]), 0) + 1
    return dict(r, v=VERSIUNE, hcl=H_, hcl_pe_ani=dict(sorted(pe.items())))


def rand(u, r, c):
    """Rândul localității din lista județului (pagina suceava.accessinfo.ro)."""
    x = {k: u.get(k) for k in ("slug", "nume", "tip", "site", "inrolat", "alegatori", "primar_2024", "partid_primar", "ales_la", "judet") if u.get(k)}
    if not str(u.get("siruta") or "").startswith("cj-"):
        x.pop("judet", None)
    if r:
        x.update({"hcl": len(r["hcl"]), "ani": {a: n for a, n in r["hcl_pe_ani"].items()}, "pv": len(r["pv"]), "proiecte": len(r["proiecte"]), "actualizat": r["actualizat"]})
        d = max((h[2] for h in r["hcl"] if h[2]), default=None)
        if d:
            x["ultima"] = d
        g = sum(1 for y in r.get("grupe") or [] if y[3] == AN_VAZUT)
        if g:
            x["grupe"] = g   # documente din anul în curs cu mai multe hotărâri la un loc: se arată, nu se numără
    if (r or {}).get("pierdut"):
        x["pierdut"] = 1
    if r and not r["hcl"] and not re.match(r"ok$|fără site", r.get("stare") or ""):
        x["refuz"] = 1   # nu am putut citi site-ul: nu spunem că primăria nu publică
    if c and c.get("scor") is not None:
        x.update({"scor": c["scor"], "nota": c["nota"], "loc": c.get("loc")})
    return x


R_ZI = re.compile(r"20\d\d-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$")   # datele vechi, greșite chiar pe site („31.30.2026”), nu intră în noutăți


def noutati(J, rezultate, monitoare=None, azi=AZI):
    """Ce e nou în județ, pentru pagina lui: ultimele hotărâri, proiectele, calendarul ședințelor. rezultate: {slug: fișa localității};
    monitoare: {slug: sedinte.json al monitorului complet}. O zi în care s-au adoptat hotărâri a fost zi de ședință."""
    nume = {u["slug"]: u["nume"] for u in J["uat"]}
    de_la, dec, pr, zile = (date.fromisoformat(azi) - timedelta(days=400)).isoformat(), [], [], {}

    def zi(d, s, **k):
        if d and de_la <= d <= (date.fromisoformat(azi) + timedelta(days=75)).isoformat():
            v = zile.setdefault((d, s), {"d": d, "s": s, "n": 0})
            for a, b in k.items():
                if b and (a == "n" or not v.get(a)):
                    v[a] = b
    for s in nume:
        r = rezultate.get(s) or {}
        H_ = sorted((x for x in r.get("hcl") or [] if x[2] and R_ZI.match(x[2]) and de_la <= x[2] <= azi), key=lambda x: (x[2], x[0]), reverse=True)
        cate = {}
        for x in H_:
            cate[x[2]] = cate.get(x[2], 0) + 1
        for d, n in cate.items():
            zi(d, s, n=n)
        dec += [[x[2], s, x[0], x[1], x[3][:240], x[4]] for x in H_[:12]]
        for x in r.get("pv") or []:
            if x[0] and x[0] <= azi:
                zi(x[0], s, pv=x[2])
        for x in r.get("sedinte") or []:
            zi(x[0], s, ora=x[1], u=x[3])
        pr += [[x[0], s, x[1][:240], x[2]] for x in (r.get("proiecte") or [])[:40] if x[0] and x[0] >= (date.fromisoformat(azi) - timedelta(days=60)).isoformat()][:5]
        for x in (monitoare or {}).get(s) or []:
            zi(x.get("data"), s, ora=x.get("ora"), u=x.get("pagina") if str(x.get("pagina") or "").startswith("http") else None)
    return {"actualizat": azi, "nume": nume, "decizii": sorted(dec, key=lambda x: (x[0], x[2]), reverse=True)[:240],
            "proiecte": sorted(pr, key=lambda x: x[0], reverse=True)[:60], "sedinte": sorted(zile.values(), key=lambda x: (x["d"], x["s"]))}


def scrie_noutati(I, J, rezultate):
    from . import taxe_an
    mon, liste = {}, {}
    for u in J["uat"]:
        if u.get("inrolat"):
            d = I.json(f"accessinfo/uat/{u['inrolat']}/date/sedinte.json", None) or {}
            mon[u["slug"]] = (d.get("urmatoare") or []) + (d.get("recente") or [])
            liste[u["slug"]] = I.json("date/liste.json" if u["inrolat"] == "radauti" else f"accessinfo/uat/{u['inrolat']}/date/liste.json", None)
    if J["slug"] == "bucuresti":
        liste["bucuresti"] = I.json("accessinfo/uat/bucuresti/date/liste.json", None)
    n = noutati(J, rezultate, mon)
    I.scrie(f"accessinfo/judete/date/{J['slug']}/noutati.json", n)
    I.scrie(f"accessinfo/judete/date/{J['slug']}/cautare.json", {"nume": n["nume"], "r": randuri_cautare(J, rezultate)})
    if J["slug"] != CONSILII:
        I.scrie(f"accessinfo/judete/date/{J['slug']}/taxe.json", taxe_an.judet(J, rezultate, liste, documente=taxe_an.documente_citite(I.json("accessinfo/judete/taxe-citite.json", None))))
    print(J["judet"], "noutăți:", len(n["decizii"]), "hotărâri,", len(n["proiecte"]), "proiecte,", len(n["sedinte"]), "zile de ședință")


def reface_noutati(cerute):
    """Noutățile județelor din datele deja urcate (fără să citească vreun site), câte trei județe deodată."""
    from concurrent.futures import ThreadPoolExecutor
    with open(os.path.join(JUDETE, "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"]]

    def unul(j):
        try:
            reface_judet(j)
            return None
        except Exception as e:   # noqa: BLE001 - un județ care nu merge acum nu le oprește pe celelalte
            print(f"::warning::noutățile {j}: {type(e).__name__}: {e}", flush=True)
            return j
    with ThreadPoolExecutor(3) as ex:
        cazute = [j for j in ex.map(unul, [x for x in L if not cerute or x in cerute]) if j]
    for j in cazute:   # încă o dată, pe rând; dacă nici acum nu merge, rularea se vede ca eșuată
        reface_judet(j)


def reface_judet(j):
    from .intern_ftp import Intern
    from .subiecte import aplica
    with Intern() as I:
        J = I.json(f"accessinfo/judete/date/{j}/judet.json", None)
        if J:
            D = {u["slug"]: I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) for u in J["uat"] if u.get("hcl") or u.get("pv") or u.get("inrolat")}
            ani, sub = {}, I.json(f"accessinfo/judete/date/{j}/subiecte.json", None)   # obiectul și data citite din documente (subiecte.py)
            din_lista = {u["slug"]: u.get("ultima") for u in J["uat"] if not u.get("inrolat")}
            for s, r in D.items():   # datele strânse înainte de „intregeste” și „indreapta”
                if r and r.get("hcl"):
                    n = indreapta(dict(r, hcl=[intregeste(x) for x in r["hcl"]]), lambda t, s=s: print("  ", s, t))
                    n = aplica(n, sub)
                    if n["hcl"] != r["hcl"]:
                        D[s] = n
                        I.scrie(f"accessinfo/judete/date/{j}/loc/{s}.json", n)
                    ultima = max((x[2] for x in n["hcl"] if x[2]), default=None)
                    if s in din_lista and n.get("hcl_pe_ani") and (n["hcl_pe_ani"] != r.get("hcl_pe_ani") or ultima and ultima != din_lista[s]):
                        ani[s] = (n["hcl_pe_ani"], ultima)
            if ani:   # lista județului se citește din nou chiar înainte de scriere: între timp o poate schimba colectarea
                J = I.json(f"accessinfo/judete/date/{j}/judet.json", None) or J
                for u in J["uat"]:
                    if u["slug"] in ani and not u.get("inrolat"):
                        pe, ultima = ani[u["slug"]]
                        u["ani"], u["hcl"] = pe, sum(pe.values())
                        if ultima:
                            u["ultima"] = ultima
                I.scrie(f"accessinfo/judete/date/{j}/judet.json", J)
                print(j, "anul sau ultima dată, îndreptate la", len(ani), "localități")
            scrie_noutati(I, J, D)


# ---------- căutarea în hotărârile din toată țara (monitor.accessinfo.ro/hotarari/) ----------
# o hotărâre poate avea cel mult două teme; ordinea contează (prima găsită e cea principală)
TEME = [
    ("taxe", r"impozit\w*\b(?! pe venit)|\btax[ae]\w*\b(?! de participare| pe valoare)"),
    ("scoli", r"\bscol|\bscoal|gradinit|\bliceu|\belev[iu]|\bcres[ae]\b|\bcrese|invatamant|\bburse"),
    ("sanatate", r"\bspital|dispensar|cabinet\w* medical|\bmedic|sanat[ao]"),
    ("salubritate", r"salubri|deseu|gunoi|depozit\w* ecolog"),
    ("apa", r"\bapa\b|\bapei\b|canalizar|\bapa-canal|statie\w* de epurare|\bfose?\b"),
    ("energie", r"iluminat|fotovolt|energetic|gaze? natural|termoficar|\benergie|energia"),
    ("drumuri", r"\bdrum|\bstrazi|\bstrad[aei]|trotuar|asfalt|\bpod(ul|uri|et|ete|etul)?\b|parcar|circulat\w* rutier|transport\w* (public|local)|trafic"),
    ("urbanism", r"\bp\.?u\.?[zdg]\b|plan\w* urbanistic|urbanism|nomenclator\w* stradal"),
    ("terenuri", r"\bteren|concesion|inchiri|vanzar|domeniul\w* (public|privat)|\bimobil|parcel|\bizlaz|pasun|pajist"),
    ("cultura", r"\bsport|cultur|festival|\bzilele\b|zilei\b|bibliotec|\bmuze|sarbator|cetatean de onoare|cetatenie de onoare|eveniment"),
    ("social", r"asisten\w* social|servicii\w* social|actiuni\w* .*interes local|locuint|ajutor|handicap|varstnic|venitul\w* minim"),
    ("investitii", r"investit|tehnico|p\.?n\.?r\.?r|nerambursab|fezabilitate|\bd\.?a\.?l\.?i\b|modernizar|reabilitar|construire|cofinantar|fonduri europene"),
    ("buget", r"\bbuget|rectific|executi\w* bugetar|excedent|imprumut"),
    ("personal", r"organigram|stat\w* de functii|functii\w* publice|salari|functionar"),
    ("ordine", r"politi\w* local|camer\w* (video|de supraveghere)|supraveghere video|\bcaini|ordin\w* public|situatii de urgenta|p\.?s\.?i\b"),
]
TEME = [(k, re.compile(r)) for k, r in TEME]
R_PROCEDURA = re.compile(r"presedinte\w* de sedinta|alegerea\w* (unui )?presedinte|ordin\w+ de zi|proces\w*[- ]verbal\w* (al|a|de)|validarea|incetarea\w* (de drept|mandat)|comisi\w+ de specialitate")
R_ANI_CAUTARE = 3
# prenumele lângă alt cuvânt scris cu majusculă („lui Bojan Adrian”); numele de străzi, școli sau stadioane nu sunt persoane vizate de act
PRENUME = frozenset("""adela adelina adina adrian adriana agata alex alexandra alexandru alin alina ana anca andra andreea andrei anton antonia aurel aurelia aurelian aurica avram beatrice bianca bogdan calin camelia carmen catalin catalina cecilia cezar ciprian claudia claudiu constantin corina cornel cornelia cosmin costel costica cristi cristian cristina cristinel dan daniel daniela danut darius david delia denisa diana dinu doina dorel dorin dorina doru dorut dragos dumitra dumitru ecaterina eduard elena eleonora elisabeta elvira emanuel emil emilia emilian eugen eugenia eva felicia felix filip flavius florentina florica florin florina gabi gabriel gabriela gavril george georgeta georgian georgiana gheorghe gheorghita grigore horatiu horia iacob ileana ilie ilinca ioan ioana ion ionel ionela ionica ionut irina istvan iulia iulian iuliana iuliu ivan janos jozsef lacramioara larisa laszlo laura laurentiu lavinia lenuta leontina lidia ligia liliana livia liviu loredana lorena lucia lucian luciana lucica ludovic luminita madalin madalina magda manuela marcel marcela maria marian mariana maricica marilena marin marinela marius marta matei mihaela mihai mihail mihaita mircea mirela miron miruna monica nadia narcisa natalia neculai nelu nicolae nicoleta nicu niculina nicusor oana octavian olga olimpia otilia ovidiu paraschiva patricia paul paula pavel petre petrica petronela petru radu raluca ramona rares raul razvan rebeca remus robert rodica romeo romulus roxana sabin sabina sanda sandor sandu sebastian septimiu serban sergiu silvia silviana silviu simina simion simona sofia sorin sorina stefan stefania stefanita stela stelian steliana tatiana teodor teodora teofil tiberiu titu toader toma traian tudor valentin valentina valer valeria valeriu vasile vasilica veronica veta victor vioara violeta viorel viorica virgil virginia vlad vladimir zamfir zoltan""".split())
R_LOC_NUMIT = re.compile(r"\b(str(ada|azii|azile)?|bd|bulevard\w*|calea|aleea|piata|parc\w*|cartier\w*|scoal\w*|scolii|liceu\w*|colegiu\w*|gradini\w*|spital\w*|stadion\w*|teatr\w*|muzeu\w*|biblioteci\w*|casa|centru\w*|sala|salii|fundati\w*|monument\w*|bust\w*|satul\w*|localitat\w*|biseric\w*|parohi\w*|manastir\w*|premi\w*|festival\w*|concurs\w*|sf|sfant\w*|nr|nationale?)\b(?:(?!\b(?:catre|beneficiar|proprietar|chirias|concesionar|in favoarea|mostenitor|cumparator))[^,;]){0,45}$"
                         r"|\b(comun(?:a|ei)|com\.|uat|u\.a\.t\.?|primari(?:a|ei))$")   # „comunei Mihai Eminescu”: numele comunei, lipit de cuvânt


R_ROL = re.compile(r"\b(?:[Ee]valuator(?:ul|ului)?(?:\s+[Aa]utorizat)?|[Aa]rhitect(?:ul|ului)?|[Aa]vocat(?:ul|ului|a|ei)?|[Dd]octor(?:ul|ului)?|[Ii]ng\.|[Aa]rh\.|[Aa]v\.)\s+[A-ZĂÂÎȘȚŞŢ][\w-]+\s+[A-ZĂÂÎȘȚŞŢ]")


def numeste_persoana(t):
    """Titlul numește o persoană: după „numitul”, „dl.”, „minorul” sau un prenume lipit de alt nume, când nu e numele unei străzi sau al unei instituții."""
    if R_NUME.search(t):
        return True
    m = R_ROL.search(t)   # „Expert Evaluator Robu Doruț”
    if m and not R_LOC_NUMIT.search(norm(t[max(0, m.start() - 60):m.start()])):
        return True
    for m in re.finditer(r"(?=\b([A-ZĂÂÎȘȚŞŢ][\w-]+)\s+([A-ZĂÂÎȘȚŞŢ][\w-]+)\b)", t):
        a, b = norm(m.group(1)), norm(m.group(2))
        if (PRENUME.intersection(a.split("-")[:1] + b.split("-"))) and not R_LOC_NUMIT.search(norm(t[max(0, m.start() - 60):m.start()])):
            return True
    return False


R_CU_OBIECT = re.compile(r"\bprivind|\bpentru|\baprob|\breferito|\bcu privire|\bmodific|\bstabil|\bacord|\binsus|\brectific|\bactualiz")


def teme(t):
    n = norm(t)
    if R_PROCEDURA.search(n):
        return []
    return [k for k, r in TEME if r.search(n)][:2]


def randuri_cautare(J, rezultate, azi=AZI):
    """Hotărârile din ultimii ani ale unui județ, pentru căutarea națională: [data, localitatea, nr, an, titlul, adresa]. Doar cele al căror
    obiect se înțelege din titlu; actele care numesc o persoană rămân doar pe pagina localității, ca să nu poată fi căutate după nume."""
    de_la, out, vazut = f"{int(azi[:4]) - R_ANI_CAUTARE}{azi[4:]}", [], set()
    for u in J["uat"]:
        for nr, an, zi, t, adr in (rezultate.get(u["slug"]) or {}).get("hcl") or []:
            t = " ".join((t or "").split())
            if not zi or not de_la <= zi <= azi or len(re.sub(r"[\W\d]+", "", t)) < 30 or not R_CU_OBIECT.search(norm(t)) or numeste_persoana(t):
                continue
            c = (u["slug"], nr, an, zi)
            if c not in vazut:
                vazut.add(c)
                out.append([zi, u["slug"], nr, an, t[:300], adr])
    return out


def cautare(P, nume, azi=AZI):
    """P = {județ: rândurile lui}, nume = {județ: {slug: nume}}. Întoarce (index, date, teme): „index” are câte un rând scurt, fără diacritice, pentru
    fiecare hotărâre (cele noi întâi), cu locul rândului complet din „date”; PHP-ul citește doar indexul și sare la rândurile găsite."""
    L = sorted(((x[0], j, x) for j, R in P.items() for x in R), key=lambda x: (x[0], x[1], x[2][1], x[2][2]), reverse=True)
    idx, date_, loc, d30 = [], [], 0, (date.fromisoformat(azi) - timedelta(days=30)).isoformat()
    T = {k: {"n30": 0, "loc30": set(), "n": 0, "ex": []} for k, _ in TEME}
    for zi, j, (_, s, nr, an, t, adr) in L:
        n = (nume.get(j) or {}).get(s, s)
        r = "\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in (zi, j, s, n, nr, an, t, adr)) + "\n"
        q = teme(t)
        idx.append(f"{loc} {zi} |{j}|{s}| #{'#'.join(q) or 'alte'}# " + " ".join(re.findall(r"[a-z0-9]+", norm(n + " " + t))) + " \n")
        b = r.encode()
        date_.append(b)
        loc += len(b)
        for k in q:
            T[k]["n"] += 1
            if zi >= d30:
                T[k]["n30"] += 1
                T[k]["loc30"].add((j, s))
                if len(T[k]["ex"]) < 3 and s not in {x[2] for x in T[k]["ex"]} and k == q[0] and len(t) > 50:
                    T[k]["ex"].append([zi, j, s, n, t[:230], adr])
    return "".join(idx).encode("ascii", "ignore"), b"".join(date_), {
        "actualizat": azi, "total": len(L), "localitati": len({(j, x[1]) for _, j, x in L}), "de_la": L[-1][0] if L else None,
        "teme": [{"k": k, "n": v["n"], "n30": v["n30"], "loc30": len(v["loc30"]), "ex": v["ex"]} for k, v in T.items()]}


def scrie_cautare():
    from .intern_ftp import Intern
    with open(os.path.join(JUDETE, "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"]]
    with Intern() as I:
        _scrie_cautare(I, L)


def _scrie_cautare(I, L):
    P, nume = {}, {}
    for j in L:
        d = I.json(f"accessinfo/judete/date/{j}/cautare.json", None)
        if d:
            P[j], nume[j] = d["r"], d["nume"]
    if not P:
        return
    idx, dat, T = cautare(P, nume)
    for f, b in (("hotarari.dat", dat), ("hotarari.idx", idx)):
        I.scrie("accessinfo/judete/" + f, b)
    I.scrie("accessinfo/judete/teme.json", T)
    print("căutare:", T["total"], "hotărâri din", T["localitati"], "localități,", len(P), "județe;", len(idx) >> 20, "MB index,", len(dat) >> 20, "MB date;",
          ", ".join(f"{x['k']} {x['n30']}" for x in sorted(T["teme"], key=lambda x: -x["n30"])))


def azi_in_tara(N, S, azi=AZI):
    """Prima pagină națională: N = {județ: noutati.json}, S = {județ: stiri/judet.json}. Din fiecare județ puțin, ca să se vadă toată țara."""
    d7, d14 = (date.fromisoformat(azi) - timedelta(days=7)).isoformat(), (date.fromisoformat(azi) + timedelta(days=21)).isoformat()
    dec, sed, sti, noi, total = [], [], [], {}, {"hotarari7": 0, "sedinte": 0, "stiri": 0}

    def randuri(L, cate):   # pe rânduri: întâi câte unul de la fiecare județ, apoi al doilea
        out = []
        for i in range(cate):
            out += sorted((x[i] for x in L if len(x) > i), key=lambda x: x[0], reverse=True)
        return out
    pe_jud, pe_st, tari = [], [], []
    d21 = (date.fromisoformat(azi) - timedelta(days=21)).isoformat()
    for j, n in N.items():
        if not n or j == "consilii-judetene":
            continue
        nume, vazut, L = n.get("nume") or {}, set(), []
        noi[j] = sum(x["n"] for x in n.get("sedinte") or [] if d7 <= x["d"] <= azi)   # harta din capul primei pagini
        total["hotarari7"] += noi[j]
        for x in n.get("decizii") or []:
            if x[1] in vazut or x[0] > azi or not R_ZI.match(x[0]) or len(re.sub(r"[\W\d]+", "", x[4])) < 40 or not re.search(r"\bprivind|\bpentru|\baprob|referito", norm(x[4])):
                continue   # câte una de la fiecare localitate, doar cele al căror obiect se înțelege
            vazut.add(x[1])
            L.append([x[0], j, x[1], nume.get(x[1], x[1]), x[2], x[3], x[4][:230], x[5]])
        pe_jud.append(L[:4])
        v = [x for x in n.get("sedinte") or [] if azi <= x["d"] <= d14 and not x["n"]]
        total["sedinte"] += len(v)
        sed += [[x["d"], x.get("ora"), j, x["s"], nume.get(x["s"], x["s"])] for x in v]
    for j, s in S.items():
        L = [x for x in (s or {}).get("stiri") or [] if x.get("l") and x["d"][:10] >= d7]
        total["stiri"] += len(L)
        nume = (N.get(j) or {}).get("nume") or {}
        for x in (s or {}).get("stiri") or []:   # banii și deciziile comunității, din toată țara, stau primele
            if x.get("l") and x.get("i", 0) >= 3 and x["d"][:10] >= d21:
                tari.append((x["i"], x["d"], [x["d"], j, x["l"][0], nume.get(x["l"][0], ""), x["t"], x["s"], x["u"]]))
        pe_st.append([[x["d"], j, x["l"][0], nume.get(x["l"][0], ""), x["t"], x["s"], x["u"]] for x in sorted(L, key=lambda x: (x["d"][:10], x.get("a", 0)), reverse=True)][:4])
    dec, sti = randuri(pe_jud, 3), randuri(pe_st, 3)
    prime, loc = [], set()
    for _, _, x in sorted(tari, key=lambda y: (y[0], y[1]), reverse=True):
        if x[1] not in loc and len(prime) < 12:   # una de județ
            loc.add(x[1])
            prime.append(x)
    sti = prime + [x for x in sti if x not in prime]
    return {"actualizat": azi, "total": total, "judete": noi, "decizii": dec[:70], "sedinte": sorted(sed, key=lambda x: (x[0], x[1] or "99"))[:60], "stiri": sti[:70]}


def scrie_azi():
    from . import taxe_an
    from .intern_ftp import Intern
    with open(os.path.join(JUDETE, "index.json"), encoding="utf-8") as f:
        L = [j["slug"] for j in json.load(f)["judete"]]
    with Intern() as I:
        b = "accessinfo/judete/date/"
        T = azi_in_tara({j: I.json(f"{b}{j}/noutati.json", None) for j in L}, {j: I.json(f"{b}{j}/stiri/judet.json", None) for j in L})
        I.scrie("accessinfo/judete/azi.json", T)
        X = taxe_an.tara({j: I.json(f"{b}{j}/taxe.json", None) for j in L if j != CONSILII})
        if X["localitati"]:
            I.scrie("accessinfo/judete/taxe.json", X)
    print("azi în țară:", T["total"], len(T["decizii"]), "decizii,", len(T["sedinte"]), "ședințe,", len(T["stiri"]), "știri; taxele pe", X["an"], "votate la", X["votat"], "localități, proiect la", X["proiect"])


CAMPURI = ("alegatori", "primar_2024", "partid_primar", "ales_la", "consiliu_2024", "voturi_2024", "inrolat")


def urca(judet, dosar):
    from .clasament import construieste, din_anterior
    from .intern_ftp import Intern
    from .subiecte import aplica
    D = lista(judet)
    try:
        din_anterior(dosar, os.path.join(JUDETE, judet + ".json"))
    except Exception as e:   # noqa: BLE001 - fără rapoartele vechi, doar ce a răspuns acum
        print(f"::notice::rapoartele anterioare nu au putut fi citite: {e}")
    C, _ = construieste(dosar, os.path.join(JUDETE, judet + ".json"))
    clas = {x["slug"]: x for x in C["uat"]}
    b = f"accessinfo/judete/date/{judet}"
    with open(os.path.join(RAD, "surse", "uat", "uat.json"), encoding="utf-8") as f:
        INR = {(u["judet"], norm(u["nume"])): u["slug"] for u in json.load(f)["uat"] if u.get("vizibil") == "public"}
    randuri, toate = [], {}
    with Intern() as I:
        sub = I.json(f"{b}/subiecte.json", None)
        for u in D["uat"]:
            u = dict(u)
            s = INR.get((D["judet"], norm(u["nume"])))
            if s:
                u["inrolat"] = s
            cale, r = os.path.join(dosar, u["slug"] + ".loc.json"), None
            if os.path.isfile(cale):
                with open(cale, encoding="utf-8") as f:
                    r = json.load(f)
            vechi = I.json(f"{b}/loc/{u['slug']}.json", None)
            if vechi and not acelasi_site(vechi, u):   # între timp am aflat că site-ul oficial e altul (sau că acela nu era al primăriei)
                vechi = None
            r = imbina(vechi, r) if r else vechi
            if r:
                r = aplica(indreapta(r), sub)
                r.update({k: u.get(k) for k in CAMPURI if u.get(k)})
            else:
                r = {"slug": u["slug"], "nume": u["nume"], "tip": u["tip"], "judet": u["judet"], "site": u.get("site"), "stare": "fără site oficial găsit" if not u.get("site") else "necitit",
                     "hcl": [], "pv": [], "proiecte": [], "hcl_pe_ani": {}, "actualizat": AZI,
                     **{k: u.get(k) for k in CAMPURI if u.get(k)}}
            x = rand(u, r, clas.get(u["slug"]))
            if s:   # monitor complet: numărul de hotărâri din colectarea lui
                st = I.json(f"accessinfo/uat/{s}/stare.json", None)
                if isinstance(st, dict) and st.get("hcl"):
                    x["hcl"], x["ani"] = st["hcl"], st.get("hcl_pe_ani") or {}
            I.scrie(f"{b}/loc/{u['slug']}.json", r)
            toate[u["slug"]] = r
            randuri.append(x)
        J = {"v": VERSIUNE, "judet": D["judet"], "slug": judet, "actualizat": AZI, "uat": randuri}
        I.scrie(f"{b}/judet.json", J)
        try:
            scrie_noutati(I, J, toate)
        except Exception as e:   # noqa: BLE001 - noutățile se refac și zilnic
            print(f"::warning::noutățile {judet}: {type(e).__name__}: {e}")
    print(D["judet"], len(randuri), "localități;", sum(1 for x in randuri if x.get("hcl")), "cu hotărâri;", sum(x.get("hcl") or 0 for x in randuri), "hotărâri")


def acelasi_site(vechi, u):
    """Hotărârile strânse de pe un site rămân cât timp el e site-ul localității din listă. „alias” = adresa veche a aceluiași site, care duce la cea nouă."""
    from .clasament import gazda
    a, b = gazda(vechi.get("site")), gazda(u.get("site"))
    return not a or bool(b) and (a == b or a in (u.get("alias") or []) or a.endswith("." + b) or b.endswith("." + a))


def corecteaza(U, sursa):
    """Rândurile unui județ, după lista de acum: fără datele luate de pe un site care nu e al primăriei și fără note nesigure.
    Întoarce slug-urile ale căror hotărâri trebuie scoase."""
    from .clasament import SCOR_NESIGUR
    scoase, schimbat = [], False
    for x in U:
        u = sursa.get(x["slug"])
        if x.get("inrolat") or not u:
            continue
        if x.get("site") and not acelasi_site(x, u):
            for k in ("hcl", "ani", "ultima", "pv", "proiecte", "scor", "nota", "loc", "refuz", "site"):
                x.pop(k, None)
            if u.get("site"):
                x["site"] = u["site"]
            scoase.append(x["slug"])
            schimbat = True
        if not x.get("site") and u.get("site") and not x.get("hcl"):   # i-am aflat site-ul, dar încă nu s-a lăsat citit: pagina localității dă măcar legătura
            x["site"] = u["site"]
            scoase.append(x["slug"])
            schimbat = True
        if x.get("scor") is not None and x["scor"] < SCOR_NESIGUR:
            for k in ("scor", "nota", "loc"):
                x.pop(k, None)
            schimbat = True
    if schimbat:
        for i, x in enumerate(sorted((x for x in U if x.get("scor") is not None), key=lambda x: (-x["scor"], x["nume"])), 1):
            x["loc"] = i
    return scoase, schimbat


def index():
    """accessinfo/judete/date/index.json: rezumatul fiecărui județ, pentru lista județelor și pentru rândul la colectare."""
    from .intern_ftp import Intern
    with open(os.path.join(JUDETE, "index.json"), encoding="utf-8") as f:
        L = json.load(f)["judete"]
    out, t0 = {}, time.time()
    with Intern() as I:
        for j in L:
            J = I.json(f"accessinfo/judete/date/{j['slug']}/judet.json", None)
            U = (J or {}).get("uat") or []
            if J and J.get("v", 1) < VERSIUNE and time.time() - t0 < 1500:   # restul județelor, la rularea următoare
                for x in U:
                    cale = f"accessinfo/judete/date/{j['slug']}/loc/{x['slug']}.json"
                    r = I.json(cale, None) if x.get("hcl") else None
                    if r and r.get("v", 1) < VERSIUNE:
                        r = reciteste(r)
                        I.scrie(cale, r)
                        if not x.get("inrolat"):
                            x["hcl"], x["ani"] = len(r["hcl"]), r["hcl_pe_ani"]
                        x.pop("ultima", None)
                        d = max((h[2] for h in r["hcl"] if h[2]), default=None)
                        if d:
                            x["ultima"] = d
                J["v"] = VERSIUNE
                I.scrie(f"accessinfo/judete/date/{j['slug']}/judet.json", J)
                print("recitit cu regulile noi:", j["nume"])
            sursa = {u["slug"]: u for u in lista(j["slug"])["uat"]} if U else {}
            scoase, schimbat = corecteaza(U, sursa)
            for s in scoase:
                cale = f"accessinfo/judete/date/{j['slug']}/loc/{s}.json"
                r = I.json(cale, None)
                if r:
                    I.scrie(cale, dict(r, site=sursa[s].get("site"), hcl=[], pv=[], proiecte=[], hcl_pe_ani={},
                                       stare="site-ul nu a răspuns la citirea automată" if not r.get("site") and r.get("incercat") else "necitit"))
            if schimbat:
                I.scrie(f"accessinfo/judete/date/{j['slug']}/judet.json", J)
                print("corectat:", j["nume"], "site schimbat la", len(scoase), "localități")
            cu = [x["scor"] for x in U if x.get("scor") is not None]
            out[j["slug"]] = {"nume": j["nume"], "numar": j["numar"], **({"consilii": True} if j.get("consilii") else {}), "cu_hotarari": sum(1 for x in U if x.get("hcl")), "hcl": sum(x.get("hcl") or 0 for x in U),
                              "verificate": len(cu), "scor": round(sum(cu) / len(cu)) if cu else None, "actualizat": (J or {}).get("actualizat")}
        I.scrie("accessinfo/judete/date/index.json", {"judete": out})
    print(sum(1 for x in out.values() if x["actualizat"]), "județe cu date;", sum(x["hcl"] for x in out.values()), "hotărâri")


def stadiu(toate, ses=None):
    """{județ: {"actualizat": zi}} din datele publice, prin https: hostingul nu răspunde la FTP unor servere GitHub
    (22.12.2026: două rulări pierdute la acest pas). Fără răspuns, întoarce {}, iar alege() ia grupul următor după numărul rulării."""
    ses, b, d = ses or requests.Session(), "https://monitor.accessinfo.ro/judete/", {}
    ses.headers["User-Agent"] = config.USER_AGENT

    def ia(cale):
        try:
            r = ses.get(b + cale, timeout=20)
            return r.json() if r.status_code == 200 else {}
        except (requests.RequestException, ValueError):
            return None
    d = ia("index.json")
    if d is None:
        print("::warning::monitor.accessinfo.ro nu răspunde acestui server; iau grupul următor după numărul rulării")
        return {}
    d = d.get("judete") or {}
    for j in toate:   # rezumatul poate rămâne în urmă: la județele care lipsesc din el se uită direct
        if j not in d:
            x = ia(j + "/date/judet.json")
            d[j] = {"actualizat": (x or {}).get("actualizat")}
    return d


def stadiu_ftp():
    """Același rezumat, prin FTP, când site-ul cere serverului GitHub o verificare. Fără răspuns, întoarce {}."""
    from .intern_ftp import Intern
    os.environ["MC_FTP_INCERCARI"] = "2"
    try:
        with Intern() as I:
            return (I.json("accessinfo/judete/date/index.json", None) or {}).get("judete") or {}
    except Exception as e:   # noqa: BLE001 - nici FTP nu răspunde: rămâne grupul după numărul rulării
        print(f"::warning::nici prin FTP: {type(e).__name__}")
        return {}
    finally:
        os.environ.pop("MC_FTP_INCERCARI", None)


def alege(n, cerute=""):
    """Județele de colectat acum: cele cerute, altfel cele fără date, apoi cele mai vechi. Scrie matricea pentru GitHub Actions."""
    with open(os.path.join(JUDETE, "index.json"), encoding="utf-8") as f:
        toate = [j["slug"] for j in json.load(f)["judete"]]
    if cerute.strip():
        A = [x for x in re.split(r"[\s,]+", cerute.strip().lower()) if x in toate]
        ramase = 0
    else:
        d = stadiu(toate) or stadiu_ftp()
        prim = [CONSILII, "suceava", "ilfov", "botosani", "iasi", "neamt", "cluj", "bucuresti"]   # la prima trecere, în ordinea asta
        cheie = lambda j: ((d.get(j) or {}).get("actualizat") or "", prim.index(j) if j in prim else 99, j)   # noqa: E731
        A = sorted(toate, key=cheie)[:n]
        if not d:   # nu știm ce s-a strâns: pe rând, ca să nu se reia mereu aceleași
            k = int(os.environ.get("GITHUB_RUN_NUMBER", "0")) * n % len(toate)
            A = (toate[k:] + toate[:k])[:n]
        # „fără date” doar dacă știm sigur: la 30.12.2026 site-ul n-a răspuns, toate păreau fără date, iar lanțul pornea singur încă o rundă, degeaba
        ramase = sum(1 for j in toate if not (d.get(j) or {}).get("actualizat") and j not in A) if d else 0
        if d and int(os.environ.get("TURA") or 1) > 1 and all((d.get(j) or {}).get("actualizat") for j in toate):   # pornită de lanț, dar nu mai e nimic de adăugat
            A = []
    parti = 8
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/stdout"), "a", encoding="utf-8") as f:
        f.write("judete=" + json.dumps(A) + "\n")
        f.write("scanari=" + json.dumps([{"judet": j, "parte": p} for j in A for p in range(1, parti + 1)]) + "\n")
        f.write(f"ramase={ramase}\n")
    print("de colectat:", ", ".join(A), "| rămase fără date:", ramase)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ce", choices=("colecteaza", "urca", "reia", "scrie", "refa", "index", "alege", "noutati", "azi", "cautare"))
    ap.add_argument("judet", nargs="?", default="")
    ap.add_argument("dosar_", nargs="?")
    ap.add_argument("--parte", default="1/1")
    ap.add_argument("--dosar", default="parte")
    a = ap.parse_args()
    if a.ce == "colecteaza":
        colecteaza(a.judet, a.parte, a.dosar)
    elif a.ce == "reia":
        reia(a.judet or "goale", a.parte, a.dosar, os.environ.get("LOCALITATI", "").split())
    elif a.ce == "scrie":
        scrie_reluate(a.judet or a.dosar)
    elif a.ce == "refa":
        refa_refuzate(a.judet or a.dosar)
    elif a.ce == "index":
        index()
    elif a.ce == "noutati":
        reface_noutati([x for x in re.split(r"[\s,]+", a.judet.strip()) if x])
        scrie_azi()
        scrie_cautare()
        import resource   # la 31.12.2026 mașina a pierdut legătura cu GitHub la jumătatea rulării: se vede de aici dacă nu cumva rămânea fără memorie
        print("vârful de memorie:", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss >> 10, "MB")
    elif a.ce == "cautare":
        scrie_cautare()
    elif a.ce == "azi":
        scrie_azi()
    elif a.ce == "alege":
        alege(int(os.environ.get("CATE", "6")), a.judet)
    else:
        urca(a.judet, a.dosar_ or a.dosar)
    sys.exit(0)
