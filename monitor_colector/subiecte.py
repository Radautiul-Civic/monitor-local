"""Hotărâri cu subiect și dată, la localitățile care le publică doar cu număr („HCL 124 / 2026”).

    python -m monitor_colector.subiecte proba cluj/turda ilfov/otopeni   # doar arată ce ar găsi
    python -m monitor_colector.subiecte aduna --parte 1/8 --minute 90    # scrie date/<județ>/subiecte.json

La cele mai noi hotărâri ale fiecărei localități, documentul primăriei se deschide o singură dată, se citește antetul (textul PDF-ului ori,
la scanări, recunoașterea primei pagini) și se păstrează doar obiectul („privind aprobarea ...”) și data adoptării. Documentul și textul lui
nu se păstrează nicăieri. Rândurile localităților le completează `aplica`, la colectare și la noutățile zilnice (national.py).

Prudent: dacă numărul din document e altul, dacă textul recunoscut e stricat ori dacă obiectul numește o persoană sau o locuință, hotărârea
rămâne cu numărul. Se respectă robots.txt; un site care refuză (403, 429, verificare anti-robot) e lăsat în pace două săptămâni.
"""
import argparse
import difflib
import hashlib
import html as H
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import urljoin, urlparse

import requests

from . import config
from . import national as N
from .alte_orase import PERSONALE, Sesiune
from .documents import din_pagina, text_office
from .parse import norm

VERSIUNE = 2   # se mărește când se schimbă citirea antetului: documentele nelămurite se mai citesc o dată
AZI = date.today().isoformat()
CATE, INTAI = 30, 12   # hotărâri de localitate; întâi primele 12 ale tuturor, apoi restul
ZILE = 550   # cât de vechi poate fi un exemplu în „Învață pe viu”
MAX_OCTETI = 30_000_000
OCR = threading.BoundedSemaphore(max(1, os.cpu_count() or 1))
R_ROBOT = re.compile(rb"captcha|imunify|one moment, please|just a moment|checking your browser|bot protection", re.I)


def plat(t):
    """Fără diacritice și cu litere mici, dar cu fiecare semn la locul lui (aceleași poziții ca în textul dat)."""
    out = []
    for c in t:
        d = unicodedata.normalize("NFD", c)[0].lower()
        out.append(d if len(d) == 1 else c)
    return "".join(out)


R_RASFIRAT = re.compile(r"\bH[ \t]?O[ \t]?T[ \t]?[ĂAÃ][ \t]?R[ \t]?[ÂAÎI][ \t]?R[ \t]?E(?:[ \t]?A)?\b")
R_CAP = re.compile(r"^[^\w\n]{0,12}(proiect(?:ul)?\s+(?:de\s+)?)?hotar[ai]rea?\b", re.M)
R_CAP2 = re.compile(r"^[^\n]{0,60}\bconsiliul\s+local\b", re.M)   # la scanări, titlul „HOTĂRÂRE” scris mare nu se citește mereu: rămâne „CONSILIUL LOCAL ... privind”
R_INTRE = re.compile(r"\b(?:avand\s+in|in\s+temeiul|vazand|luand|intrunit|analizand|hotaraste|adopta)\b|guvern|judecator|tribunal|\blege")
R_START = re.compile(r"\b(?:privind|privitoa?re?\s+la|pentru|referitoa?re?\s+la|cu\s+privire\s+la|prin\s+care|de\s+(?:aprobare|modificare|rectificare|stabilire)|(?:aprobarea|modificarea|rectificarea|stabilirea|completarea|actualizarea|insusirea|acordarea)\b)")
STOP = r"avand\s+in\s+vedere|in\s+temeiul|in\s+baza\s+(?:prevederilor|art)|vazand\b|luand\s+(?:in|act)|in\s+conformitate|tinand\s+(?:cont|seama)|analizand|examinand|intrunit[ao]?\s+in|hotaraste|adopta\s+prezenta|primarul\s+(?:com|oras|municip)|(?:precum\s+si\s+)?raportul\w*\s+(?:de\s+specialitate|compartiment)|referatul\w*\s+de\s+(?:aprobare|specialitate)|expunerea\s+de\s+motive|documente?\s*:|continutul\s+hotararii|se\s+aproba\b"
R_STOP = re.compile(r"\b(?:" + STOP + r")|\n\s*(?:consiliul\s+(?:local|judetean|general)\b|art(?:icolul|\.)|potrivit\b|ca\s+urmare\b|urmare\s+a?\b|in\s+baza\b|expunerea\b|referatul\b|raportul\b|presedinte)"
                    r"|\n\s*\n\s*(?:primarul?\b|judetul\b|comuna\b|orasul\b|municipiul\b|nr\b|roman)")
R_LOCUINTA = re.compile(r"\bap(?:art(?:ament\w*)?)?\.?\s*(?:nr\.?\s*)?\d|\b[1-9]\d{12}\b|\bc\.?n\.?p\b|\bserie\w*\s+[a-z]{2}\b")
R_OM = re.compile(r"\b(?:[Cc]onsilier\w*(?:\s+local\w*)?|[Vv]iceprimar\w*|[Ss]ecretar\w*(?:\s+general\w*)?|[Dd]omni\w*|[Dd]oamn\w*|[Dd]omnul\w*|[Dd]lui|lui|[Mm]oștenitor\w*|[Ss]oți\w*|[Pp]ersoan\w*|[Tt]itular\w*|[Pp]roprietar\w*|[Cc]hiriaș\w*|[Bb]eneficiar\w*|[Cc]oncesionar\w*|[Nn]umit\w*)[\s,:]+"
                  r"[A-ZĂÂÎȘȚ][\w-]+\s+[A-ZĂÂÎȘȚ][\w-]+")
# acte despre un singur om (ajutor, însoțitor, mandat): rămân cu numărul, oricum ar fi scris numele
R_UN_OM = re.compile(r"\b(?:locuint\w*\s+situat|titular\w*\s+(?:de\s+)?contract|contract\w*\s+de\s+inchiriere\s+(?:nr|al)|numit(?:ul|ei|a|ului)|d-?n(?:ul|ei|a|ului)|d-?lui|doamn(?:a|ei)|domnul(?:ui)?|minor(?:ul|ei|ului|a)|insotitor\w*|handicap|dizabilitat\w*|deced|deces|validarea\s+mandat|incetarea\b.{0,40}\bmandat|vacantarea|loc\w*\s+de\s+consilier)")
ACRONIME = frozenset("pnrr puz pud pug uat srl sa hcl adi tva dn dj dc sf pnl psd usr aur cni afir afm anl isu suv sts sms cfr ocpi gal dali sf uvat spclep svsu".split()) - {"sa", "sf", "aur", "gal", "dali"}


def fara_majuscule(t, nume=""):
    """Antetul scris tot cu majuscule, cu litere mici; numele localității și prescurtările își păstrează majusculele."""
    lit = [c for c in t if c.isalpha()]
    if not lit or sum(c.isupper() for c in lit) <= 0.6 * len(lit):
        return t
    t = t.lower()
    t = re.sub(r"[a-z]+", lambda m: m.group(0).upper() if m.group(0) in ACRONIME else m.group(0), t)
    if nume:
        p, n = plat(t), re.escape(plat(nume)).replace(r"\ ", r"[\s-]").replace(r"\-", r"[\s-]")
        for m in reversed(list(re.finditer(rf"(?<!\w){n}(?!\w)", p))):
            t = t[:m.start()] + nume + t[m.end():]
    return t


R_LEGAT = re.compile(r"\b(?:de|din|la|in|pe|cu|si|a|al|ale|ai|pentru|privind|catre|prin|sau|nr|unui|unei|art|catre|ca|lui|spre|sub|intre)\W*$")   # propoziția nu se poate opri aici


def persoana(t):
    """Obiectul e despre un om anume ori despre o locuință: nu se preia."""
    p = plat(t)
    return bool(R_LOCUINTA.search(p) or R_UN_OM.search(p) or R_OM.search(t) or N.numeste_persoana(t))


def _curat(t):
    t = re.sub(r"(\w)[-\u00ad]\s*\n\s*(?=[a-zăâîșț])", r"\1", t)   # cuvânt rupt la capăt de rând
    t = " ".join(t.split()).strip(" .,;:-–_*|\"'„”«»")
    t = re.sub(r"^(\w+)(\s+\1\b)+", r"\1", t, flags=re.I)   # „privind privind aprobarea”
    t = re.sub(r"\s\.?\s?p\s?r\s?i\s?m\s?a\s?r\s?i\s?a\s?[\w\s-]*\.\s?ro$", "", t)   # adresa site-ului, din subsolul foii
    return re.sub(r"[\s,]+(?:jud|str|com|loc|jude[tț]ul)$", "", t)


CUVINTE = {}   # cuvintele din titlurile bune ale tuturor localităților (câte localități le folosesc), ca să se vadă textul recunoscut greșit


def invata_cuvinte(P):
    """P: rândurile de căutare ale județelor. Un cuvânt contează dacă apare la cel puțin trei localități."""
    C = {}
    for j, R in P.items():
        for x in R:
            for w in set(re.findall(r"[a-z]{4,}", norm(x[4]))):
                C.setdefault(w, set()).add((j, x[1]))
    CUVINTE.clear()
    CUVINTE.update({w: len(v) for w, v in C.items() if len(v) >= 3})
    DESE[:] = [w for w, n in CUVINTE.items() if n >= 12]


DESE = []
VAZUTE = None   # doar la probă: începutul documentelor nelămurite, cu cuvintele rare ascunse (jurnalele rulărilor sunt publice)


def mascat(t):
    f = lambda m: m.group(0) if norm(m.group(0)) in CUVINTE and norm(m.group(0)) not in N.PRENUME or len(m.group(0)) < 4 and not m.group(0)[0].isupper() else "#"   # noqa: E731
    return re.sub(r"\n\s*", " / ", re.sub(r"\w+", f, t).strip())[:420]




def stricate(o):
    """Cât de greșit pare recunoscut textul: 1 pentru un cuvânt care seamănă cu unul obișnuit, dar nu e scris ca el („rectiticarii”) și pentru
    un semn rătăcit ($, |), 1/2 pentru un cuvânt neîntâlnit la nicio altă localitate."""
    if not CUVINTE:
        return 0
    n = len(re.findall(r"[$§|!^~{}<>=\\]|\d'|'\w\b|\w'\d|\b[gq]i\b|\bunul 20\d\d|\b[ai]nui?i\b", o))
    for w in re.findall(r"\w+", o):
        p = norm(w)
        if len(p) < 5 or not p[0].isalpha() or p in CUVINTE or w[:1].isupper() and not o.isupper():
            continue
        if re.search(r"\d", p) or difflib.get_close_matches(p, [x for x in DESE if abs(len(x) - len(p)) < 3 and (x[0] == p[0] or x[1:4] == p[1:4])], 1, 0.75):
            n += 1
        else:
            n += 0.5
    return n


def prea_stricat(o):
    k = len(o.split())
    return stricate(o) > max(0.5 if k < 25 else 1, 0.05 * k)


def amprenta(o):
    return hashlib.sha1(" ".join(o.split())[:200].encode()).hexdigest()[:12]


def revizuieste(L):
    """Ce s-a citit înainte, trecut prin regulile de acum: un obiect care nu mai trece se scoate, iar amprenta lui rămâne, ca `aplica` să-l scoată
    și din titlul deja scris. Întoarce câte s-au schimbat."""
    n = 0
    for e in L.values():
        o = e.get("o")
        if o and (persoana(o) or prea_stricat(o)):
            e["s"], e["scos"] = "persoana" if persoana(o) else "stricat", amprenta(o)
            del e["o"]
            n += 1
    return n


def antet(text, nr, nume="", strict=False):
    """(obiect, stare) din antetul unei hotărâri. stare: ok, alt (alt număr decât pe site), persoana, stricat, fara.
    strict: documentul cuprinde mai multe hotărâri, deci numărul trebuie să se vadă în antet."""
    t = R_RASFIRAT.sub("HOTĂRÂREA", text.replace("ş", "ș").replace("ţ", "ț").replace("Ş", "Ș").replace("Ţ", "Ț").replace("\r", ""))[:6000]
    p, stare = plat(t), "fara"
    for m in [*R_CAP.finditer(p[:3500]), *R_CAP2.finditer(p[:700])]:
        s = R_START.search(p, m.end(), m.end() + 260)
        if not s:
            continue
        intre = p[m.end():s.start()]
        if R_INTRE.search(intre):
            continue
        z = re.search(r"\b(?:nr|numarul?)\W{0,6}(\d{1,4})\b", intre)
        if m.re is R_CAP2:
            if re.search(r"referat|raport|aviz|comisi|dispozi|proiect|hotar|catre", p[:s.start()]) or "\n" not in intre:
                continue
            z = z or re.search(r"(?<![\d./])(\d{1,3})(?![\d./])", intre)
        if z and int(z.group(1)) != nr or strict and not z:
            stare = "alt"
            continue
        coada = p[s.start():s.start() + 700]
        sf = next((e.start() for e in R_STOP.finditer(coada, 15) if not R_LEGAT.search(coada[:e.start()])), None)
        # rândul gol încheie obiectul doar când textul își schimbă felul: după majuscule vin litere mici ori după litere mici, un rând nou cu majusculă
        for g in re.finditer(r"\n\s*\n\s*", coada[:sf or 700]):
            a, b = t[s.start():s.start() + g.start()], t[s.start() + g.end():s.start() + g.end() + 60]
            if len(a.strip()) < 25 or not b.strip() or R_LEGAT.search(plat(a)):
                continue
            mari = lambda x: sum(c.isupper() for c in x) > 0.6 * max(1, sum(c.isalpha() for c in x))   # noqa: E731
            if mari(a) != mari(b) or not mari(a) and b.lstrip(" „\"")[:1].isupper():
                sf = g.start()
                break
        if sf is None or sf > 520:
            continue
        o = _curat(t[s.start():s.start() + sf])
        litere = sum(c.isalpha() for c in o)
        cuv = o.split()
        ciudate = sum(1 for c in cuv if re.search(r"[^\w.,;:()/\-–„”\"'’%&+°*]", c) or re.search(r"[a-zăâîșț]\d|[a-zăâîșț][A-ZĂÂÎȘȚ]", c))
        if R_LEGAT.search(plat(o)) or litere < 25 or len(cuv) < 4 or litere < 0.65 * len(o.replace(" ", "")) or ciudate > 0.12 * len(cuv):
            stare = "stricat"
            continue
        o = re.sub(r"^(\w+(?:\s+\w+){0,2})\s*:\s*", r"\1 ", o)   # „privind: aprobarea ...”
        if re.search(r"\b(?:data\s+de|luna|anul|nr\.?)\s+consiliul", plat(o)):
            stare = "stricat"
            continue
        if persoana(o):
            return None, "persoana"
        if prea_stricat(o):
            stare = "stricat"
            continue
        o = fara_majuscule(o, nume)
        return o[0].lower() + o[1:], "ok"
    return None, stare


_ZI = r"(\d{1,2}\s?[./-]\s?\d{1,2}\s?[./-]\s?20\d\d|\d{1,2}\s+(?:" + "|".join(N.LUNI_T) + r")\s+20\d\d)"


def data_actului(text, nr, an):
    """(data, anul din antet). Data: lângă numărul hotărârii sau a ședinței în care s-a adoptat. Anul din document e cel bun când lângă număr scrie o
    zi de la sfârșitul anului dinainte (taxele pentru 2026, votate în decembrie 2025) sau un an mai vechi, iar anul știut nu apare deloc în antet."""
    t = " ".join(norm(text).split())
    cap = t[:1800]

    def z(m):
        d = N.data_text(re.sub(r"\s*([./-])\s*", ".", m.group(1)))
        return d if d and d <= AZI else None
    for rx, loc in ((rf"\bhotar[ai]rea?\b.{{0,60}}?\bnr\W{{0,4}}0*{nr}\b\W{{0,4}}(?:din\W{{0,3}})?(?:data\s*(?:de)?\W{{0,3}})?" + _ZI, cap),
                    (rf"\bnr\W{{0,4}}0*{nr}\b\W{{0,4}}(?:din\W{{0,3}})?(?:data\s*(?:de)?\W{{0,3}})?" + _ZI, cap),
                    (_ZI + rf"\W{{0,4}}nr\W{{0,4}}0*{nr}\b", cap + " " + t[-2500:]),
                    (r"\bhotar[ai]rea?\b\W{0,4}(?:nr\W{0,12})?(?:din\W{0,3})(?:data\s*(?:de)?\W{0,3})?" + _ZI, cap[:700]),
                    (r"\bsedint\w+\b.{0,70}?\b(?:din|de|la)\s+(?:data\s*(?:de)?\W{0,3})?" + _ZI, cap),
                    (r"\badoptat\w*\b.{0,160}?\b(?:din|de|la|in)\s+(?:data\s*(?:de)?\W{0,3})?" + _ZI, t[-2500:])):
        for m in re.finditer(rx, loc):
            if "sedint" in rx and re.search(r"proces\w*|verbal|convoc", loc[max(0, m.start() - 70):m.start()] + loc[m.start():m.start(1)]):
                continue   # „procesul-verbal al ședinței din ...”: ședința dinainte
            d = z(m)
            if d and d[:4] == str(an):
                return d, an
            if d and "nr" in rx and str(nr) in rx and (int(d[:4]) == an - 1 and d[5:7] >= "10" or 2008 <= int(d[:4]) < an and str(an) not in cap and t.count(d[:4]) > 1):
                return d, int(d[:4])
    return None, None


def fara_subiect(t):
    """Din titlu nu se înțelege despre ce e hotărârea (aceeași măsură ca la căutarea națională)."""
    n = norm(t or "")
    if N.R_SECTIUNE.search(n) or "click to view" in n:
        return True
    lit = len(re.sub(r"[\W\d_]+", "", n))
    return not N.R_CU_OBIECT.search(n) and lit < 60 or lit < 30


def an_vechi(o, an):
    """Documentul vorbește doar despre ani demult trecuți („bugetul pe anul 2022”, la o hotărâre trecută în 2026): anul luat de pe site e nesigur, iar titlul
    trebuie să o arate, ca să nu ajungă exemplu."""
    a = [int(x) for x in re.findall(r"\b20[0-3]\d\b", o)]
    return bool(a) and max(a) < an - 1


def de_citit(r, stiute, azi=AZI):
    """Rândurile care au nevoie de document: cele mai noi 30 ale localității, din ultimele 18 luni, fără subiect sau fără dată."""
    de_la = (date.fromisoformat(azi) - timedelta(days=ZILE)).isoformat()
    H_ = sorted((x for x in r.get("hcl") or [] if (x[2] or f"{x[1]}-12-31") >= de_la), key=lambda x: (-x[1], -x[0]))[:CATE]
    de_cate = {}
    for x in r.get("hcl") or []:
        de_cate[x[4]] = de_cate.get(x[4], 0) + 1
    out = []
    for i, x in enumerate(H_):
        u = x[4] or ""
        if not u.startswith("http") or de_cate[u] > 1 or x[2] and not fara_subiect(x[3]) or PERSONALE.search(norm(x[3])):
            continue   # un document cu mai multe hotărâri nu lămurește care e care
        e = stiute.get(u)
        if e and e.get("nr") == x[0]:
            if e["s"] in ("ok", "persoana") or e["s"] != "eroare" and e.get("v") == VERSIUNE or e["s"] == "eroare" and (e.get("n", 1) >= 3 or e["d"] == azi):
                continue
        out.append((i, x))
    return out


def aplica(r, sub):
    """Rândurile localității, completate cu obiectul și data citite din documente. Se poate rula de oricâte ori."""
    sub = (sub or {}).get(r.get("slug")) or {}
    if not sub or not r.get("hcl"):
        return r
    H_, noi, are = [], {}, {(x[1], x[0]): x[4] for x in r["hcl"]}
    for x in r["hcl"]:
        nr, an, zi, t, u = x
        e = sub.get(u)
        if e and e.get("nr") == nr:
            if e.get("an") and e["an"] != an and e.get("z"):   # documentul spune că s-a adoptat în alt an decât cel luat de pe site
                if are.get((e["an"], nr)) == u:
                    continue   # rândul e deja la anul lui
                if (e["an"], nr) not in are:
                    an, zi = e["an"], None
                    are[(an, nr)] = u
            if e.get("z") and (not zi or zi == e["z"]) and e["z"][:4] == str(an):
                noi.setdefault(an, set()).add(nr)
                zi = e["z"]
            m = re.match(r"Hotărârea nr\. \d+(?:/\d{4})? ", t) if e.get("scos") else None
            if m and amprenta(t[m.end():]) == e["scos"]:
                t = f"Hotărârea nr. {nr}/{an}" if zi else f"Hotărârea nr. {nr}"
            if e.get("o") and (fara_subiect(t) or not zi and an_vechi(e["o"], an)):
                t = (f"Hotărârea nr. {nr}/{an} " if zi else f"Hotărârea nr. {nr} ") + e["o"]
                t = t[:260]
        H_.append([nr, an, zi, t, u])
    for an, S in noi.items():   # numerele cresc odată cu zilele: o dată citită greșit iese din șir
        L = sorted((x[0], x[2]) for x in H_ if x[1] == an and x[2])
        bune = sir(L, S)
        for x in H_:
            if x[1] == an and x[0] in S and x[0] not in bune:
                x[2] = None
    H_.sort(key=lambda x: (-x[1], -x[0]))
    if H_ == r["hcl"]:
        return r
    pe = {}
    for x in H_:
        pe[str(x[1])] = pe.get(str(x[1]), 0) + 1
    return dict(r, hcl=H_, hcl_pe_ani=dict(sorted(pe.items())))


def sir(L, noi):
    """Cel mai greu șir crescător de date (o dată de pe site cântărește cât trei citite din documente): numerele care rămân."""
    best = []
    for i, (nr, d) in enumerate(L):
        g = 1 if nr in noi else 3
        k = max((j for j in range(i) if L[j][1] <= d), key=lambda j: best[j][0], default=None)
        best.append((g + (best[k][0] if k is not None else 0), k))
    out, i = set(), max(range(len(L)), key=lambda j: best[j][0], default=None)
    while i is not None:
        out.add(L[i][0])
        i = best[i][1]
    return out


class Refuz(Exception):
    """Site-ul nu vrea cititori automați: nu insistăm."""


class Cititor:
    """Documentele unei localități: unul câte unul, cu pauză."""
    def __init__(self, pauza=1.0):
        self.ses, self.robots, self.pauza = Sesiune(delay=pauza), {}, pauza

    def permis(self, url):
        p = urlparse(url)
        k = f"{p.scheme}://{p.netloc}"
        if k not in self.robots:
            R = urllib.robotparser.RobotFileParser()
            try:
                r = self.ses.s.get(k + "/robots.txt", timeout=15)
                R.parse(r.text.splitlines() if r.status_code == 200 and "<html" not in r.text[:500].lower() else [])
            except requests.RequestException:
                R.parse([])
            self.robots[k] = R
        return self.robots[k].can_fetch(config.USER_AGENT, url)

    def ia(self, url):
        if not self.permis(url):
            raise Refuz("robots.txt")
        time.sleep(self.pauza)
        try:
            r = self.ses.s.get(url, timeout=(15, 60), stream=True)
        except requests.exceptions.SSLError:
            if self.ses.s.verify is not True:
                raise
            self.ses.lant_complet(url)
            r = self.ses.s.get(url, timeout=(15, 60), stream=True)
        with r:
            if r.status_code in (401, 403, 429, 503):
                raise Refuz(f"stare {r.status_code}")
            r.raise_for_status()
            b, t0 = bytearray(), time.time()
            for c in r.iter_content(65536):
                b += c
                if len(b) > MAX_OCTETI or time.time() - t0 > 150:
                    raise ValueError("document prea mare")
        return bytes(b)

    def texte(self, url, adanc=True):
        """Textele de încercat, pe rând: întâi stratul de text, apoi (numai dacă e nevoie) recunoașterea primei pagini."""
        b = self.ia(url)
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "a")
            if b"%PDF" in b[:1024]:
                f += ".pdf"
            elif b[:2] == b"PK":
                f += ".odt" if b"opendocument.text" in b[:200] else ".docx"
            elif b[:4] == b"\xd0\xcf\x11\xe0":
                f += ".doc"
            elif b"<" in b[:200]:
                f += ".html"
            else:
                return
            with open(f, "wb") as g:
                g.write(b)
            if f.endswith(".pdf"):
                t = subprocess.run(["pdftotext", "-l", "3", "-enc", "UTF-8", f, "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
                if sum(c.isalpha() for c in t) > 200:
                    yield t
                for pag in ("1", "2"):
                    yield self.ocr(f, pag, d)
            elif f.endswith(".html"):
                if R_ROBOT.search(b[:20000]) or len(b) < 40000 and not re.search(rb"<a\s[^>]*href", b, re.I):   # o pagină scurtă, fără nicio legătură, nu e a primăriei
                    raise Refuz("verificare anti-robot")
                doc, t = din_pagina(f, url)
                if doc and adanc:
                    yield from self.texte(urljoin(url, doc), False)
                yield H.unescape(t)
            else:
                yield text_office(f)

    @staticmethod
    def ocr(f, pag, d):
        with OCR:
            try:
                subprocess.run(["pdftoppm", "-r", "200", "-gray", "-f", pag, "-l", pag, "-singlefile", "-png", f, os.path.join(d, "p" + pag)], check=True, capture_output=True, timeout=90)
                return subprocess.run(["tesseract", os.path.join(d, "p" + pag + ".png"), "stdout", "-l", config.OCR_LANG, "--psm", "1"], check=True, capture_output=True, text=True,
                                      errors="replace", timeout=120, env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout
            except (subprocess.SubprocessError, OSError):
                return ""

    def hotararea(self, x, nume=""):
        """{"nr", "z", "o", "s", "d", "v"}: ce spune documentul despre hotărârea x = [nr, an, data, titlu, url]."""
        nr, an, zi, t, u = x
        e = {"nr": nr, "d": AZI, "v": VERSIUNE}
        o, s, z, an_doc = None, "fara", None, an
        g = re.search(rf"(?<!\d)0*{nr}\s*(?:[-_\u2013 ]|%20|si)+\s*(\d{{1,3}})(?!\d)", norm(N.nume_fisier(u)))   # „HCL-46-53.pdf”: mai multe hotărâri într-un document
        strict = bool(g and nr < int(g.group(1)) <= nr + 60)
        for txt in self.texte(u):
            if not txt.strip():
                continue
            if VAZUTE is not None:
                VAZUTE.setdefault(u, []).append(mascat(txt[:900]))
            if not o:
                o, s2 = antet(txt, nr, nume, strict)
                s = s2 if s2 != "fara" or s == "fara" else s
            if not z and s != "alt":
                z, a = data_actului(txt, nr, an)
                an_doc = a or an_doc
            if s in ("persoana", "alt") or o and (z or zi):
                break
        e["s"] = s
        if an_doc != an and not zi and s != "alt":
            e["an"] = an_doc
        if o:
            e["o"] = o[:330]
        if z and not zi and s != "alt":
            e["z"] = z
        return e


def localitatea(r, stiute, pana, cate=None):
    """({url: ce s-a citit}, refuzat?) pentru o localitate."""
    C, out, erori = Cititor(), {}, 0
    for i, x in de_citit(r, stiute):
        if cate and i >= cate:
            break
        if time.time() > pana:
            break
        try:
            out[x[4]] = C.hotararea(x, r.get("nume") or "")
            erori = 0
        except Refuz as ex:
            return out, str(ex)
        except Exception as ex:   # noqa: BLE001 - un document care nu se deschide nu oprește localitatea
            v = stiute.get(x[4]) or {}
            out[x[4]] = {"nr": x[0], "s": "eroare", "d": AZI, "v": VERSIUNE, "n": v.get("n", 0) + 1, "e": type(ex).__name__}
            erori += 1
            if erori >= 3:   # site-ul nu răspunde acum
                break
    return out, None


def _judetele():
    with open(os.path.join(N.JUDETE, "index.json"), encoding="utf-8") as f:
        return [j["slug"] for j in json.load(f)["judete"]]


def _cuvinte(I):
    P = {j: (I.json(f"accessinfo/judete/date/{j}/cautare.json", None) or {}).get("r") or [] for j in _judetele()}
    invata_cuvinte(P)
    print(sum(len(R) for R in P.values()), "titluri bune,", len(CUVINTE), "cuvinte cunoscute", flush=True)


def _uite(j, slug, r, noi):
    for x in r["hcl"]:
        e = noi.get(x[4])
        if e:
            print(f"   {j}/{slug} nr. {x[0]}/{x[1]} | {x[2] or '-'} | {'[titlu cu nume]' if persoana(x[3]) else x[3][:60]!r} -> {e['s']} | {e.get('z', '-')} | {e.get('o', '')[:200]}{e.get('e', '')}{' ' + x[4] if e['s'] in ('fara', 'eroare', 'alt', 'stricat') else ''}{' anul ' + str(e['an']) if e.get('an') else ''}", flush=True)
            for t in (VAZUTE or {}).get(x[4]) or [] if e["s"] == "fara" else []:
                print("        :", t, flush=True)


def aduna(parte, minute, cerute=(), arata=False):
    from .intern_ftp import Intern
    k, n = (int(x) for x in parte.split("/"))
    J = [j for j in _judetele() if not cerute or j in cerute][k - 1::n]
    pana, F, T, schimbate = time.time() + minute * 60, {}, {}, set()
    vechi = (date.today() - timedelta(days=14)).isoformat()
    with Intern() as I:
        _cuvinte(I)
        for j in J:
            d = I.json(f"accessinfo/judete/date/{j}/judet.json", None)
            if not d:
                continue
            T[j] = I.json(f"accessinfo/judete/date/{j}/subiecte.json", None) or {}
            scoase = sum(revizuieste(L2) for s, L2 in T[j].items() if s != "_refuz")
            if scoase:
                print(j, "scoase cu regulile de acum:", scoase)
                schimbate.add(j)
            for u in d["uat"]:
                if u.get("hcl") and not u.get("inrolat") and any(int(a) >= date.today().year - 1 for a in u.get("ani") or {}):
                    r = I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None)
                    if r and de_citit(r, T[j].get(u["slug"]) or {}) and ((T[j].get("_refuz") or {}).get(u["slug"]) or "") < vechi:
                        F[(j, u["slug"])] = r
    print(len(F), "localități cu hotărâri de lămurit,", sum(len(de_citit(r, T[j].get(s) or {})) for (j, s), r in F.items()), "documente", flush=True)
    S, L = threading.Lock(), {"scris": time.time()}
    cifre, motive = {}, {}

    def una(k2, cate):
        j, s = k2
        if time.time() > pana or s in (T[j].get("_refuz") or {}) and T[j]["_refuz"][s] == AZI:
            return
        noi, refuz = localitatea(F[k2], dict(T[j].get(s) or {}), pana, cate)
        with S:
            for e in noi.values():
                cifre[e["s"]] = cifre.get(e["s"], 0) + 1
                cifre["cu dată"] = cifre.get("cu dată", 0) + bool(e.get("z"))
            if refuz:
                T[j].setdefault("_refuz", {})[s] = AZI
                motive[f"{refuz} | {urlparse(F[k2]['hcl'][0][4]).hostname}"] = motive.get(f"{refuz} | {urlparse(F[k2]['hcl'][0][4]).hostname}", 0) + 1
                cifre["refuz"] = cifre.get("refuz", 0) + 1
            if noi or refuz:
                T[j].setdefault(s, {}).update(noi)
                schimbate.add(j)
            if arata:
                _uite(j, s, F[k2], noi)
            if time.time() - L["scris"] > 900:   # din când în când, ca o oprire să nu piardă tot
                L["scris"] = time.time()
                scrie()

    def scrie():
        if arata or not schimbate:
            return
        try:
            with Intern() as I:
                for j in sorted(schimbate):
                    I.scrie(f"accessinfo/judete/date/{j}/subiecte.json", T[j])
            schimbate.clear()
        except Exception as ex:   # noqa: BLE001 - se mai încearcă la rândul următor
            print(f"::warning::scrierea: {type(ex).__name__}: {ex}", flush=True)
    for cate in (INTAI, None):
        with ThreadPoolExecutor(10) as ex:
            list(ex.map(lambda k2: una(k2, cate), sorted(F, key=lambda x: x[1])))
        print("primele", cate or CATE, "ale fiecărei localități:", dict(sorted(cifre.items())), flush=True)
    scrie()
    print("refuzuri:", sorted(motive.items(), key=lambda x: -x[1])[:60])
    citite = [(j, s, e) for j in J for s, L2 in (T.get(j) or {}).items() if s != "_refuz" for e in L2.values() if e.get("o") and e["d"] == AZI]
    for j, s, e in random.sample(citite, min(40, len(citite))):   # de citit cu ochiul
        print(f"   {j}/{s} nr. {e['nr']} | {e.get('z', '-')} | {e['o']}")
    if schimbate and not arata:
        sys.exit("rezultatele nu s-au putut scrie pe hosting")


def proba(L, doar=None):
    from .intern_ftp import Intern
    global VAZUTE
    VAZUTE = {}
    with Intern() as I:
        if len(L) == 1 and L[0].isdigit():   # atâtea, la întâmplare, dintre cele care au ceva de lămurit
            n, L, J = int(L[0]), [], random.sample(_judetele(), 14)
            for j in J:
                U = [u for u in (I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {}).get("uat") or [] if u.get("hcl") and not u.get("inrolat") and (u.get("ani") or {}).get(AZI[:4])]
                for u in random.sample(U, min(len(U), 12)):
                    r = I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None)
                    if r and len(de_citit(r, {})) >= 5 and sum(x.startswith(j + "/") for x in L) < 3 and len(L) < n:
                        L.append(f"{j}/{u['slug']}")
        _cuvinte(I)
        F = [(x.split("/")[0], x.split("/")[1], I.json(f"accessinfo/judete/date/{x.split('/')[0]}/loc/{x.split('/')[1]}.json", None)) for x in L]
    with ThreadPoolExecutor(6) as ex:
        for (j, s, r), y in zip(F, ex.map(lambda x: localitatea(x[2], {}, time.time() + 600, INTAI) if x[2] else ({}, "fără date"), F)):
            print("##", j, s, "| refuz:" if y[1] else "|", y[1] or f"{len(y[0])} citite", flush=True)
            if r:
                _uite(j, s, r, {u: e for u, e in y[0].items() if not doar or e["s"] == doar})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ce", choices=("proba", "aduna"))
    ap.add_argument("ce_anume", nargs="*")
    ap.add_argument("--parte", default="1/1")
    ap.add_argument("--minute", type=float, default=90)
    ap.add_argument("--doar", help="la probă: doar cele cu starea asta (fara, stricat, alt, persoana)")
    ap.add_argument("--arata", action="store_true", help="doar arată, fără să scrie")
    a = ap.parse_args()
    if a.ce == "proba":
        proba([x for y in a.ce_anume for x in y.split()], a.doar)
    else:
        aduna(a.parte, a.minute, [x for y in a.ce_anume for x in y.split()], a.arata)
