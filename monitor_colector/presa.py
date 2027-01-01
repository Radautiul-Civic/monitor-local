"""Știrile fiecărei localități, din presa județeană: titlul, data, publicația și legătura spre articol. Textul nu se copiază.

    python -m monitor_colector.presa proba [județ ...]    # ce publicații au flux activ și câte articole se potrivesc
    python -m monitor_colector.presa urca [județ ...]     # adaugă articolele noi în accessinfo/judete/date/<județ>/stiri/

Un articol ajunge la o localitate doar dacă o numește limpede, în titlu sau în rezumatul din flux („comuna Marginea”, „la Marginea”,
„Primăria Marginea”). Faptele diverse (accidente, infracțiuni, decese) nu se preiau: pagina e despre comunitate și administrație,
iar astfel de titluri numesc adesea persoane private.
"""
import calendar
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
    if re.search(r"[\[(]\s*(?:P|A|Adv|publicitate|advertorial)\s*[\])]|\badvertorial|\bcazino|\bcasino|pariuri", titlu, re.I):   # reclame
        return False
    return not DIVERS.search(fara_diacritice(titlu).lower()) and not re.search(r"accident(?:ul)? (?:rutier|grav)|a (?:murit|decedat)|dosar penal|perchezi", fara_diacritice(rezumat).lower())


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
                pe.setdefault(k, []).append({"t": t[:220], "u": l, "d": z.strftime("%Y-%m-%d"), "s": nume, **({"a": 1} if ADMIN.search(fara_diacritice(t).lower()) else {})})
    if arata:
        for k in sorted(pe, key=lambda k: -len(pe[k]))[:14]:
            print("   ", k, len(pe[k]), "|", " || ".join(x["t"][:85] for x in pe[k][:4]))
    return pe, surse


def imbina(vechi, noi):
    prag = (datetime.now(timezone.utc) - timedelta(days=ZILE)).strftime("%Y-%m-%d")
    out, v, tt = [], set(), []
    for x in sorted(noi + vechi, key=lambda x: x["d"], reverse=True):
        c = {w for w in re.findall(r"\w+", fara_diacritice(x["t"]).lower()) if len(w) > 2}
        if x["u"] in v or any(len(c & y) >= 0.6 * max(1, min(len(c), len(y))) for y in tt) or x["d"] < prag or not potrivit(x["t"], ""):
            continue
        v.add(x["u"])
        tt.append(c)   # același subiect, la altă publicație: rămâne o singură dată
        out.append(x)
    return out[:CATE]


def main():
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
            b = f"accessinfo/judete/date/{j}/stiri"
            idx = (I.json(f"{b}/index.json", None) or {}).get("localitati", {})
            tot = {}   # știrile județului, cu localitățile despre care vorbesc: coloana de știri din pagina județului
            for k in sorted(set(pe) | set(idx)):
                v = (I.json(f"{b}/{k}.json", None) or {}).get("stiri", []) if k in idx else []
                n = imbina(v, pe.get(k, []))
                if n != v:
                    I.scrie(f"{b}/{k}.json", {"stiri": n})
                idx[k] = len(n)
                for x in n:
                    tot.setdefault(x["u"], dict(x, l=[]))["l"].append(k)
            I.scrie(f"{b}/judet.json", {"actualizat": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "stiri": sorted(tot.values(), key=lambda x: x["d"], reverse=True)[:60]})
            I.scrie(f"{b}/index.json", {"actualizat": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "surse": surse, "localitati": {k: n for k, n in idx.items() if n}})
        print("  localități cu știri:", sum(1 for n in idx.values() if n))


if __name__ == "__main__":
    main()
