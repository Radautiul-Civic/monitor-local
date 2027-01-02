"""Știrile fiecărei localități, din presa județeană: titlul, data, publicația și legătura spre articol. Textul nu se copiază.

    python -m monitor_colector.presa proba [județ ...]    # ce publicații au flux activ și câte articole se potrivesc
    python -m monitor_colector.presa urca [județ ...]     # adaugă articolele noi în accessinfo/judete/date/<județ>/stiri/
    python -m monitor_colector.presa tara [proba] [zile]  # publicațiile naționale: articolul își găsește localitatea și când titlul nu o numește

Un articol ajunge la o localitate doar dacă o numește limpede, în titlu sau în rezumatul din flux („comuna Marginea”, „la Marginea”,
„Primăria Marginea”). Faptele diverse (accidente, infracțiuni, decese) nu se preiau: pagina e despre comunitate și administrație,
iar astfel de titluri numesc adesea persoane private.
"""
import calendar
import functools
import html
import json
import os
import re
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlparse

import requests

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (compatible; MonitorLocal/1.0; +https://monitor.accessinfo.ro)", "Accept": "application/rss+xml, application/xml, text/html;q=0.8"}
ZILE, CATE = 120, 40   # cât păstrăm la fiecare localitate
DIVERS = re.compile(r"accident|acros|carambol|izbit|spulber|rasturnat|\bmort\b|\bmoart|\bmori|\bmurit|deced|deces|\bucis|omor|\bcrim[aei]|\bviol(?!et)|sinuci|spanzur|injungh|batut|bataie|agres|arest|retinut|perchezi|\bfur[at]|\bhot(?:i|ii|ul|ului)?\b|"
                    r"drog|canabis|cocain|tragedi|tragic|cadavr|inmorm|doliu|condoleant|talhar|inselator|inselat|escro|politi[aes]|jandarm|penal|procuror|condamnat|puscari|penitenciar|"
                    r"dispar|\bbeat\b|alcool la volan|volan|coliziune|impact|ranit|resuscit|victim|incatus|santaj|pedofil|minor[ae]?\b|abuz|scandal|horoscop|decese|comemor|s-a stins|s-a inecat|inecat|contraband|tigari|incendi|flacari|luat foc|\bars\b|\barde|hipoterm|ebriet|confisc|lovit|\bprins[ae]?\b|surprins|diagnosticat|bolnav|leucem|garsonier|camere|ce casa|dintr-un apartament|fictiv|evacuat|insolvent|judecat|inchisoare|palmuit|imbranc|ciocni|cap de pod|contrasens|in afara carosabilului")
DIVERS2 = re.compile(r"palmui|ciocnire|ciocnit|fara permis|alcoolemi|mg/l|imbranc|\blovit[aei]?\b|agresat|amenintat|moped|trotinet|\bcutit|impuscat|explozi|intoxica|ambulant[ae]|smurd|descarcerar|elicopter|inghetat|\bdna\b|\bmit[aei]\b|corupti|\bsuspect|\bcercetat|\banchet|urlat|iesit din minti|ferrari|exploatat o persoana")
BLAND = re.compile(r"scandal|abuz|impact|politia locala|volan(?!.*(?:sofer|masin))")   # singure, nu fac dintr-un articol despre primărie un fapt divers
BANI = re.compile(r"\b\d[\d.,]*\s*(?:de\s+)?(?:mii|milioane|mil\.?|miliarde)?\s*(?:de\s+)?(?:lei|euro|ron)\b|\d\s*€|€\s*\d|\bbani(?:i|lor)?\b")
PUTERE = re.compile(r"\bprimar(?:ul|ului|ita|i|ii)?\b|primari[aei]|\bconsilier|consiliul(?:ui)? (?:local|judetean)|viceprimar|\bedil|\bbuget|bani publici|\bhotarar|licitat|\bcontract(?:e|ul)?\b|\btax[ae]|impozit|referendum|curtea de conturi|prefect")
ADMIN = re.compile(r"primar|consili|hotarar|buget|investit|proiect|licitat|finant|fonduri|pnrr|asfalt|modern|reabilit|canaliz|\bapa\b|gaze|scoal|gradinit|spital|dispensar|taxe|impozit|urbanis|transport|deseuri|salubri|iluminat|termoficar|locuint|parc\b|drum")
INAINTE = r"(?:comun(?:a|ei|ele)|oras(?:ul|ului)?|municipi(?:ul|ului)|localitat(?:ea|ii)|satul(?:ui)?|statiun(?:ea|ii)|primari(?:a|ei|ile)|primarul(?:ui)?|consiliul(?:ui)? local|din|la|in|spre|langa|pentru|catre|intre)"
STRICT = r"(?:oras(?:ul|ului)?|municipi(?:ul|ului)|primari(?:a|ei)|primarul(?:ui)?|consiliul(?:ui)? local|spitalul(?:ui)? (?:municipal|orasenesc))"


def fara_diacritice(s):
    return unicodedata.normalize("NFD", (s or "").replace("ș", "s").replace("ț", "t").replace("Ș", "S").replace("Ț", "T")).encode("ascii", "ignore").decode()


def curat(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(s or ""))).split())


class Judet:
    def __init__(self, slug):
        with open(os.path.join(RAD, "surse", "judete", slug + ".json"), encoding="utf-8") as f:
            d = json.load(f)
        with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
            J = {j["slug"]: fara_diacritice(j["nume"]) for j in json.load(f)["judete"]}
        self.slug, self.nume = slug, J[slug]
        self.altele = [n for s, n in J.items() if s != slug and s != "bucuresti"]
        self.loc = []
        for u in d["uat"]:
            n = fara_diacritice(u["nume"])
            strict = n == self.nume or n in J.values()   # „Suceava” e și județul: aici cerem „municipiul/Primăria Suceava”
            nume = re.escape(n).replace(r"\ ", r"[\s-]+").replace(r"\-", r"[\s-]")
            inainte = STRICT if strict else INAINTE
            if u["tip"] == "sector":
                r = rf"\bSector(?:ul|ului)?\s*{n[-1]}\b"
            else:
                # numele cu majusculă, după un cuvânt de loc; „Baia” nu e „Baia Mare”
                r = rf"\b(?i:{inainte})\s+(?:(?i:comunei|orasului|municipiului|de\s+la|din)\s+)?{nume}\b(?!\s+(?:(?:de|din|cu|lui)\s+)?[A-Z][a-z])(?!-[A-Z])"
            self.loc.append((u["slug"], re.compile(r)))
        if slug == "bucuresti":   # Primăria Capitalei și Consiliul General
            self.loc.append(("bucuresti", re.compile(r"\bPrimari(?:a|ei) (?:Capitalei|Bucuresti|Generala|Municipiului Bucuresti)\b|\bPMB\b|\bCGMB\b|\bConsiliul(?:ui)? General\b|\b(?i:primarul(?:ui)? general|primarul Capitalei)\b")))

    def localitati(self, titlu, rezumat):
        t = fara_diacritice(titlu) + " . " + fara_diacritice(rezumat)
        if re.search(r"\bjudet(?:ul|ului)\s+(?:" + "|".join(map(re.escape, self.altele)) + r")\b", t) and not re.search(rf"\bjudet(?:ul|ului)\s+{re.escape(self.nume)}\b", t):
            return []
        titl = [s for s, r in self.loc if r.search(fara_diacritice(titlu))]
        return titl or [s for s, r in self.loc if r.search(t)][:3]   # un rezumat care înșiră multe localități nu e despre niciuna


def potrivit(titlu, rezumat):
    if re.search(r"[\[(]\s*(?:P|A|Adv|publicitate|advertorial)\s*[\])]|\badvertorial|\bcazino|\bcasino|pariuri|^\W*(?:anun[tțţ]|mesaj(?:ul)?|felicitar\w*|urar\w*)\b|la mul[tțţ]i ani", titlu, re.I):   # reclame, anunțuri și urări plătite
        return False
    t = fara_diacritice(titlu).lower()
    if PUTERE.search(t):   # „Scandal la primărie pe banii pentru drum” e despre administrație
        t = BLAND.sub(" ", t)
    return not DIVERS.search(t) and not DIVERS2.search(t) and not re.search(r"accident(?:ul)? (?:rutier|grav)|a (?:murit|decedat)|dosar penal|perchezi", fara_diacritice(rezumat).lower())


def importanta(titlu, rezumat="", tara=False):
    """0-4: cât de mult ține articolul de banii și deciziile comunității. De la 3 în sus stă primul, până la 30 de zile."""
    t, r = fara_diacritice(titlu).lower(), fara_diacritice(rezumat).lower()
    if NATIONAL.search(re.sub(r"[\s-]+", " ", t)) or PARTID.search(t):   # partidele nu stau primele, oricâți bani ar fi în titlu
        return 1
    return min(4, 2 * bool(BANI.search(t)) + (2 if PUTERE.search(t) else 1 if ADMIN.search(t) or PUTERE.search(r) else 0) + (1 if tara else 0))


def flux(xml):
    """Articolele dintr-un flux RSS 2.0 sau Atom: [(titlu, legătură, dată, rezumat)]."""
    if b"<!ENTITY" in xml[:4000]:
        raise ValueError("flux cu entități proprii")
    r = ET.fromstring(xml.lstrip())
    loc = lambda e: e.tag.rsplit("}", 1)[-1]
    out = []
    for e in r.iter():
        if loc(e) not in ("item", "entry"):
            continue
        x = {}
        for c in e:
            k = loc(c)
            if k == "link" and c.get("href") and c.get("rel", "alternate") == "alternate":
                x["link"] = c.get("href")
            elif k in ("title", "link", "pubDate", "published", "updated", "date", "description", "summary") and k not in x:
                x[k] = c.text or ""
        d = x.get("pubDate") or x.get("published") or x.get("updated") or x.get("date") or ""
        try:
            z = parsedate_to_datetime(d) if "," in d or re.match(r"\d{1,2} \w{3}", d) else datetime.fromisoformat(d.strip().replace("Z", "+00:00"))
            z = datetime.fromtimestamp(calendar.timegm(z.utctimetuple()), timezone.utc)
        except (ValueError, TypeError, IndexError):
            continue
        t, l = curat(x.get("title")), (x.get("link") or "").strip()
        if t and l.startswith("http"):
            out.append((t, l, z, curat(x.get("description") or x.get("summary"))[:900]))
    return out


def citeste_publicatia(site):
    """(nume, adresa fluxului, articole) sau motivul pentru care nu merge."""
    s = requests.Session()
    s.headers.update(UA)
    baza, ultima = None, "fără flux"
    for b in (f"https://{site}/", f"https://www.{site}/"):
        try:
            r = s.get(b, timeout=60)
        except requests.RequestException as e:
            ultima = type(e).__name__
            continue
        if r.status_code != 200:
            ultima = f"HTTP {r.status_code}"
            continue
        baza = r.url
        break
    if not baza:
        return None, ultima, []
    if site.split(".")[-2] not in urlparse(baza).netloc:
        return None, "adresa duce în altă parte", []
    m = re.search(r"<meta[^>]+og:site_name[^>]+content=[\"']([^\"']+)", r.text) or re.search(r"<title[^>]*>([^<|–-]+)", r.text)
    nume = curat(m.group(1)) if m else site
    if len(nume) > 34 or re.search(r"(?i)[sșş]tiri|Ã|È|portalul|www\.|^acas", nume):   # titlu de site, nu nume de publicație
        nume = site
    F = [urljoin(baza, html.unescape(u)) for t in re.findall(r"<link[^>]+>", r.text) if re.search(r"application/(rss|atom)\+xml", t) and "comment" not in t.lower() for u in re.findall(r"href=[\"']([^\"']+)", t)][:2]
    for u in dict.fromkeys(F + [urljoin(baza, "/feed/"), urljoin(baza, "/rss"), urljoin(baza, "/rss.xml")]):
        try:
            x = s.get(u, timeout=25)
            if x.status_code == 200:
                A = flux(x.content)
                if A:
                    for p in (2, 3, 4):   # WordPress: și paginile mai vechi ale fluxului
                        if not u.rstrip("/").endswith("/feed"):
                            break
                        time.sleep(1)
                        y = s.get(u, params={"paged": p}, timeout=25)
                        if y.status_code != 200:
                            break
                        B = flux(y.content)
                        if not B or B[0][1] == A[0][1]:
                            break
                        A += B
                    return nume, u, A
        except (requests.RequestException, ET.ParseError, ValueError) as e:
            ultima = type(e).__name__
    return nume, ultima, []


CITITE = {}


def colecteaza(slug, candidate, arata=False):
    J, acum = Judet(slug), datetime.now(timezone.utc)
    pe, surse = {}, []
    for site in candidate:
        regional, site = site.startswith("~"), site.lstrip("~")
        nume, u, A = CITITE.setdefault(site, None) or citeste_publicatia(site)
        CITITE[site] = (nume, u, A)   # posturile regionale sunt la mai multe județe: se citesc o dată
        if not A:
            print(f"  {site}: {u}")
            continue
        nou = max(a[2] for a in A)
        L = [(a, J.localitati(a[0], a[3])) for a in A if acum - timedelta(days=ZILE) < a[2] < acum + timedelta(hours=3)]
        if regional:   # același nume de comună e în mai multe județe: articolul trebuie să spună și județul
            L = [(a, k if re.search(rf"\b{re.escape(J.nume)}\b", fara_diacritice(a[0] + " " + a[3])) else []) for a, k in L]
        cu = [(a, k) for a, k in L if k]
        jud = sum(bool(k) or J.nume in fara_diacritice(a[0] + " " + a[3]) for a, k in L)
        bun = acum - nou < timedelta(days=10) and (regional and cu or jud >= max(3, 0.12 * len(L)))
        pastrate = [(a, k) for a, k in cu if potrivit(a[0], a[3])] if bun else []
        print(f"  {site} ({nume}): {len(A)} articole, ultimul {nou:%d.%m}, {jud} despre județ, {len(cu)} cu localitate, {len(pastrate)} păstrate{'' if bun else ' - NU INTRĂ'}")
        if not bun:
            continue
        surse.append({"nume": nume, "site": site, "flux": u})
        for (t, l, z, r), ks in pastrate:
            for k in ks:
                pe.setdefault(k, []).append({"t": t[:220], "u": l, "d": z.strftime("%Y-%m-%d"), "s": nume, **({"a": 1} if ADMIN.search(fara_diacritice(t).lower()) else {}), **({"i": n} if (n := importanta(t, r)) > 1 else {})})
    if arata:
        for k in sorted(pe, key=lambda k: -len(pe[k]))[:14]:
            print("   ", k, len(pe[k]), "|", " || ".join(x["t"][:85] for x in pe[k][:4]))
    return pe, surse


@functools.lru_cache(1)
def _nationale():
    with open(os.path.join(RAD, "surse", "presa", "publicatii.json"), encoding="utf-8") as f:
        return frozenset(x["nume"] for x in json.load(f).get("nationale", []))


def imbina(vechi, noi):
    prag = (datetime.now(timezone.utc) - timedelta(days=ZILE)).strftime("%Y-%m-%d")
    out, v, tt = [], set(), []
    for x in sorted(noi + vechi, key=lambda x: x["d"], reverse=True):
        x.pop("i", None)
        i = importanta(x["t"], "", x.get("s") in _nationale())   # după regula de acum, și la cele vechi
        if i > 1:
            x["i"] = i
        c = {w for w in re.findall(r"\w+", fara_diacritice(x["t"]).lower()) if len(w) > 2}
        if x["u"] in v or any(len(c & y) >= 0.6 * max(1, min(len(c), len(y))) for y in tt) or x["d"] < prag or not potrivit(x["t"], ""):
            continue
        v.add(x["u"])
        tt.append(c)   # același subiect, la altă publicație: rămâne o singură dată
        out.append(x)
    return out[:CATE]


def scrie(I, j, pe, surse=None):
    """Articolele noi ale unui județ, puse lângă cele vechi. Întoarce câte localități au știri."""
    b = f"accessinfo/judete/date/{j}/stiri"
    X = I.json(f"{b}/index.json", None) or {}
    idx, tot = X.get("localitati", {}), {}   # tot: știrile județului, cu localitățile despre care vorbesc (coloana din pagina județului)
    for k in sorted(set(pe) | set(idx)):
        v = (I.json(f"{b}/{k}.json", None) or {}).get("stiri", []) if k in idx else []
        n = imbina(v, pe.get(k, []))
        if n != v:
            I.scrie(f"{b}/{k}.json", {"stiri": n})
        idx[k] = len(n)
        for x in n:
            tot.setdefault(x["u"], dict(x, l=[]))["l"].append(k)
    acum, prag = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    T = sorted(tot.values(), key=lambda x: x["d"], reverse=True)
    T = T[:60] + [x for x in T[60:] if x.get("i", 0) >= 3 and x["d"] >= prag][:10]
    I.scrie(f"{b}/judet.json", {"actualizat": acum, "stiri": T})
    I.scrie(f"{b}/index.json", {"actualizat": acum, "surse": surse if surse is not None else X.get("surse", []), "localitati": {k: n for k, n in idx.items() if n}})
    return sum(1 for n in idx.values() if n)


# ---------- publicațiile naționale (2.01.2027: articolul din Observator despre luminițele de la Isaccea, „Un oraș cu 4.500 de oameni...”, fusese ratat) ----------
PARTID = re.compile(r"\bpartid|\bbaron|\bliberal\w*\b|social[- ]democrat|trucat")
LOCAL = re.compile(PUTERE.pattern + r"|\bcomun[ae]i?\b|\bsat(?:ul|ului|e|ele|elor)?\b|\bsaten|\boras(?:ul|ului|e|el)?\b|\blocalitat|\bmunicipi|\blocuitor|\boamenii?\b.*\b(?:apa|canalizare|drum|bani)\b|luminit|beculet|"
                   r"brad(?:ul)? de craciun|ornament|targ(?:ul)? de craciun|termoficare|salubri|\bgunoi|\bstrad[ae]|\bstrazi|asfalt|\bscoal|gradinit|dispensar|canalizare|\bparc(?:ul|uri)?\b")
STRAIN = re.compile(r"/(?:extern[ae]?|international|sport|showbiz|monden|horoscop|lifestyle|stiri-externe|fotbal|retete|vremea|mapamond|entertainment|vedete|sanatate|tech|auto)(?:/|-)")
# politica națională ajunge la o localitate doar dacă titlul o numește: „Kelemen Hunor: ... impozitele” nu e despre Cluj
NATIONAL = re.compile(r"\bguvern|\bpremier|\bministr|parlament|\bsenat|\bdeputat|\b(?:psd|pnl|usr|aur|udmr)\b|cotroceni|\bccr\b|consiliul europei|motorin|carburant|benzin|comasar|comaseaz|reforma administrativa|\bromanii\b|apartamentelor|candidat|alegeri")
TARE = r"(?:comun(?:a|ei|ele)|oras(?:ul|ului)?|orasel(?:ul|ului)?|municipi(?:ul|ului)|localitat(?:ea|ii)|satul(?:ui)?|primari(?:a|ei|ile)|primarul(?:ui)?|primarita|consiliul(?:ui)? local|consilier(?:ul|ului|ii|ilor)?(?:\s+locali?)?)"
MOALE = r"(?:din|la|in|spre|langa)"
NUME_LOC = r"([A-Z][a-z]+(?:[\s-]+(?:(?:de|din|cu|lui|la|pe|sub)[\s-]+)?[A-Z][a-z]+){0,4})"


class Tara:
    """Localitatea despre care vorbește un articol, căutată în toate județele."""
    def __init__(self):
        with open(os.path.join(RAD, "surse", "judete", "index.json"), encoding="utf-8") as f:
            self.judete = {j["slug"]: fara_diacritice(j["nume"]) for j in json.load(f)["judete"] if not j.get("consilii")}
        self.loc = {}
        for j in self.judete:
            with open(os.path.join(RAD, "surse", "judete", j + ".json"), encoding="utf-8") as f:
                for u in json.load(f)["uat"]:
                    if u["tip"] != "sector":
                        self.loc.setdefault(re.sub(r"[\s-]+", " ", fara_diacritice(u["nume"])).lower(), []).append((j, u["slug"], u["tip"]))
        self.nume = {(j, k): n for n, L in self.loc.items() for j, k, _ in L}
        self.r = re.compile(rf"\b(?:((?i:{TARE}))\s+(?:(?i:comunei|orasului|municipiului|comunal|local|orasenesc|de\s+la|din|in|al|ai)\s+){{0,2}}|((?i:{MOALE}))\s+){NUME_LOC}")

    def _judet(self, t):
        return [j for j, n in self.judete.items() if re.search(rf"\b(?:judet\w*\s+{re.escape(n)}|{re.escape(n)}\s+county|\(\s*{re.escape(n)}\s*\)|,\s*(?:judetul\s+)?{re.escape(n)}\b)", t)]

    def gaseste(self, titlu, text):
        """[(județ, localitate)], cel mult două; nimic dacă numele e al mai multor localități, iar județul nu se înțelege."""
        t = fara_diacritice(titlu) + " . " + fara_diacritice(text)
        J, P = None, {}
        for m in self.r.finditer(t):
            w = re.split(r"[\s-]+", m.group(3))
            n = " ".join(w).lower()
            if n not in self.loc:   # „la Isaccea” urmat de alt nume propriu nu se ghicește
                continue
            p = P.setdefault(n, [0, 0, m.start()])
            p[0] += bool(m.group(1))
            p[1] += 1
        out = []
        for n, (tari, toate, loc) in sorted(P.items(), key=lambda x: (-x[1][0], -x[1][1], x[1][2])):
            L = self.loc[n]
            resedinta = n in {x.lower() for x in self.judete.values()}   # „din Suceava” poate fi și județul
            if not tari and (resedinta or toate < 3) or tari and toate < 2 and loc > 1500 or resedinta and tari < 2 and loc > len(titlu):
                continue
            if len(L) > 1:
                J = self._judet(t) if J is None else J
                L = [x for x in L if x[0] in J]
            if len(L) == 1:
                out.append((L[0][0], L[0][1], tari, toate))
        if len(out) > 4:   # o înșirare de localități nu e despre niciuna
            return []
        return [(j, k) for j, k, a, b in out if a + b >= 0.5 * (out[0][2] + out[0][3])][:2]


def textul(h):
    """(titlu, data, text) dintr-o pagină de articol. Textul se folosește doar ca să se afle localitatea și nu se păstrează."""
    def meta(k):
        m = re.search(rf"<meta[^>]+(?:property|name|itemprop)=[\"']{k}[\"'][^>]*content=[\"']([^\"']+)", h) or re.search(rf"<meta[^>]+content=[\"']([^\"']+)[\"'][^>]*(?:property|name|itemprop)=[\"']{k}[\"']", h)
        return html.unescape(m.group(1)) if m else ""
    d = meta("article:published_time") or meta("datePublished") or (re.search(r'"datePublished"\s*:\s*"([^"]+)', h) or [0, ""])[1]
    corp = re.sub(r"(?is)<(script|style|nav|footer|header|aside|form|figure)\b.*?</\1>", " ", h)
    P = [curat(x) for x in re.findall(r"(?is)<(?:p|h2)\b[^>]*>(.*?)</(?:p|h2)>", corp)]
    t = re.sub(r"\s+(?:[|•]|-\s+(?=Știrile ProTV|Stirile ProTV))\s*[^|•]{2,40}$", "", curat(meta("og:title") or (re.search(r"(?is)<h1[^>]*>(.*?)</h1>", h) or [0, ""])[1]))
    return t, d[:10], curat(meta("og:description")) + " " + " ".join(x for x in P if len(x) > 40)[:9000]


class Nationala:
    """O publicație națională: articolele recente din flux (sau din harta site-ului, pentru zilele trecute), cu pauză și cu robots.txt respectat."""
    def __init__(self, x):
        import urllib.robotparser

        from .alte_orase import randuri_robots
        self.x, self.s = x, requests.Session()
        self.s.headers.update(UA)
        b = self.s.get(f"https://{x['site']}/robots.txt", timeout=25)
        self.R = urllib.robotparser.RobotFileParser()
        self.R.parse(randuri_robots(b.text) if b.status_code == 200 else [])

    def ia(self, u):
        if not self.R.can_fetch(UA["User-Agent"], u):
            raise PermissionError("robots.txt")
        time.sleep(1)
        r = self.s.get(u, timeout=30)
        if r.status_code in (401, 403, 429, 503):
            raise PermissionError(f"HTTP {r.status_code}")
        r.raise_for_status()
        return r

    def recente(self):
        return [(t, u, z.strftime("%Y-%m-%d"), rez) for t, u, z, rez in flux(self.ia(self.x["flux"]).content)]

    def istoric(self, de_la):
        """Adresele din harta site-ului, de la o dată încoace; titlul se citește din adresă până se deschide articolul."""
        H, out = [self.x["harta"]] if self.x.get("harta") else [], []
        if H and "{" in H[0]:
            a = datetime.now(timezone.utc)
            H = [H[0].format(a=z.year, l=z.month) for z in {(a.year, a.month): a, **{((a - timedelta(days=30)).year, (a - timedelta(days=30)).month): a - timedelta(days=30)}}.values()]
        elif H:
            L = re.findall(r"<loc>\s*([^<\s]+)", self.ia(H[0]).text)
            N = sorted((int(m.group(1)), u) for u in L for m in [re.search(r"(\d+)\.xml$", u)] if m and self.x.get("bucata", "") in u)
            H = [u for _, u in N[-2:]]
        for h in H:
            for b in re.findall(r"(?s)<url>(.*?)</url>", self.ia(h).text):
                u, d = re.search(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]\s]+)", b), re.search(r"<(?:lastmod|news:publication_date)>\s*(\d{4}-\d\d-\d\d)", b)
                if u and (not d or d.group(1) >= de_la):
                    w = re.sub(r"[-_]+", " ", re.sub(r"(?:-?\d{4,})?(?:\.html?)?/?$", "", u.group(1)).rsplit("/", 1)[-1])
                    out.append((w, u.group(1), "", ""))
        return out


def tara(proba=False, zile=0):
    from .intern_ftp import Intern
    with open(os.path.join(RAD, "surse", "presa", "publicatii.json"), encoding="utf-8") as f:
        S = json.load(f)["nationale"]
    T, VAZ = Tara(), "accessinfo/judete/date/stiri-vazute.json"
    azi, prag = datetime.now(timezone.utc), (datetime.now(timezone.utc) - timedelta(days=ZILE)).strftime("%Y-%m-%d")
    with Intern() as I:
        V = I.json(VAZ, None) or {}
    pe, cifre = {}, {}

    def una(x):
        c, out = {"articole": 0, "deschise": 0, "gasite": 0}, []
        try:
            N = Nationala(x)
            A = N.istoric((azi - timedelta(days=zile)).strftime("%Y-%m-%d")) if zile else N.recente()
            c["articole"] = len(A)
            for t, u, d, rez in A:
                if u in V or STRAIN.search(urlparse(u).path) or not potrivit(t, rez) or c["deschise"] >= (700 if zile else 120):
                    continue
                n = fara_diacritice(t + " " + rez).lower()
                L = T.gaseste(t, rez) if rez else []
                if not L and LOCAL.search(n):
                    c["deschise"] += 1
                    try:
                        t2, d2, text = textul(N.ia(u).text)
                    except (requests.RequestException, ValueError):
                        continue
                    t, d = t2 or t, d2 or d
                    if not potrivit(t, ""):
                        V[u] = azi.strftime("%Y-%m-%d")
                        continue
                    L, rez = T.gaseste(t, text), text[:600]
                V[u] = azi.strftime("%Y-%m-%d")
                tt = re.sub(r"[\s-]+", " ", fara_diacritice(t)).lower()
                if NATIONAL.search(tt):
                    L = [x for x in L if T.nume[x] in tt]
                if L and re.match(r"20\d\d-\d\d-\d\d$", d) and d >= prag and importanta(t, rez) >= 1:
                    c["gasite"] += 1
                    out.append((L, {"t": t[:220], "u": u, "d": d, "s": x["nume"], "i": importanta(t, rez, True), "a": 1}))
        except Exception as e:   # noqa: BLE001 - o publicație care nu răspunde nu le oprește pe celelalte
            c["oprit"] = f"{type(e).__name__} {e}"[:80]
        return x["nume"], c, out
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:
        for nume, c, out in ex.map(una, S):
            print(" ", nume, c, flush=True)
            for L, a in out:
                for j, k in L:
                    pe.setdefault(j, {}).setdefault(k, []).append(a)
                    if proba or zile:
                        print("     ", a["d"], f"{j}/{k} [{a['i']}]", a["t"][:130], flush=True)
    if proba:
        return
    from .intern_ftp import Intern
    for j in sorted(pe):
        with Intern() as I:
            scrie(I, j, pe[j])
    with Intern() as I:
        I.scrie(VAZ, {u: d for u, d in V.items() if d >= (azi - timedelta(days=45)).strftime("%Y-%m-%d")})
    print("județe cu știri din presa națională:", len(pe), "| articole:", sum(len(x) for v in pe.values() for x in v.values()))


def main():
    if sys.argv[1] == "tara":
        return tara("proba" in sys.argv, next((int(x) for x in sys.argv[2:] if x.isdigit()), 0))
    with open(os.path.join(RAD, "surse", "presa", "publicatii.json"), encoding="utf-8") as f:
        C = json.load(f)["candidate"]
    ce, vrute = sys.argv[1], [x for x in sys.argv[2:] if x in C] or list(C)
    if ce == "proba":
        for j in vrute:
            print("=====", j)
            pe, _s = colecteaza(j, C[j], arata=True)
            print("  localități cu știri:", len(pe))
        return
    from .intern_ftp import Intern
    for j in vrute:
        print("=====", j)
        pe, surse = colecteaza(j, C[j])
        if not surse:
            continue
        with Intern() as I:
            print("  localități cu știri:", scrie(I, j, pe, surse))


if __name__ == "__main__":
    main()
