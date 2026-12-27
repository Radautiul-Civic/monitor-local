"""Monitorul oficial local ținut pe alt site decât al primăriei: registrele care se pot citi și cele care nu permit citirea automată.

Legătura se urmează doar dacă e pe site-ul oficial al primăriei. robots.txt al registrului se respectă ca oriunde (`permis`), iar un refuz
(403, 429) rămâne refuz. Fiecare cititor întoarce rânduri [nr, an, data, titlu, adresa]; documentele nu se descarcă.

  regista.ro        registrul hotărârilor, cu tabelul pe care îl cere pagina (JSON public): număr, titlu, data adoptării
  regis-online.ro   tabel pe pagini: număr, data, titlu, fișier

Nu permit citirea automată (27.12.2026) și sunt lăsate în pace: emol.ro (403), citymanager.online (robots.txt).
"""
import html as H
import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo

import requests

from .parse import norm

BUC = ZoneInfo("Europe/Bucharest")
R_DESCHIS = re.compile(r"https?://([\w-]+)\.(regista|regis-online)\.ro(?=[/\"'?\s#]|$)", re.I)
R_INCHIS = re.compile(r"https?://(?:www\.)?(?:(emol\.ro)/[a-z][\w-]*[a-z]/?|(?:app\.)?(citymanager\.online)/_Extern/lista\w+\.aspx\?ID=[\w-]+)", re.I)
MAX_RANDURI = 1500


def cauta(h, gasite, inchise):
    """Din HTML-ul unei pagini a primăriei: adresele registrelor de pe alte site-uri."""
    for m in R_DESCHIS.finditer(h):
        if m.group(1).lower() not in ("www", "app", "api", "cdn", "static"):
            gasite.setdefault(m.group(0).lower().replace("http://", "https://"), m.group(2).lower())
    for m in R_INCHIS.finditer(h):
        inchise.setdefault((m.group(1) or m.group(2)).lower(), m.group(0))


def al_localitatii(h, nume):
    """Registrul e chiar al localității? Unele site-uri au rămas cu legătura din șablon, către registrul altei primării."""
    n = " ".join(re.findall(r"[a-z]+", norm(nume)))
    return bool(n) and f" {n} " in " " + " ".join(re.findall(r"[a-z]+", norm(re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", " ", h, flags=re.S | re.I)))) + " "


def zi_unix(x):
    """Data din celula tabelului: „moment.unix(1795730400).format("L")”, la ora României."""
    m = re.search(r"unix\((\d{9,10})\)", x or "")
    return datetime.fromtimestamp(int(m.group(1)), timezone.utc).astimezone(BUC).date().isoformat() if m else None


def _camp(r, *chei):
    for c in chei:
        v = r
        for k in c.split("."):
            v = v.get(k) if isinstance(v, dict) else None
        if isinstance(v, (str, int)) and str(v).strip():
            return str(v)
    return ""


R_CA_PROIECT = re.compile(r"\W*(?:proiect(?:ul)?(?:(?: d?e)? h ?o ?t ?[aă] ?r ?[aâî] ?r ?[ei]\w*|(?: de)? hot\w*\.?|(?= (?:privind|nr|pentru|referitor)))|pr\.?(?: de)? hot\w*\.?|ph)(?=\W|$)\W*(?:(?:nr\W*)?\d+(?:\s*(?:din|/)\s*[\d./\-]+)?\W*)?", re.I)


def fara_proiect(t, nr, an):
    """Registrul hotărârilor adoptate, dar titlul a rămas cel al proiectului („PROIECT DE HOTĂRÂRE Nr. 43 din 26.09.2025 privind ...”, cu alt număr)."""
    m = R_CA_PROIECT.match(t)
    return f"Hotărârea nr. {nr}/{an} {t[m.end():]}".strip() if m else t


def rand_regista(r, baza, azi, hotarare):
    """Un rând din registrul regista.ro. Data adoptării e în registru; la cele mai vechi de iulie 2021 e doar data publicării, deci rămâne doar anul."""
    t = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", _camp(r, "councilDecisionMetadata.approvedCouncilDecisionTitle", "otherDetails"))).split())
    m = re.match(r"\D{0,14}0*(\d{1,3})(?!\d)", _camp(r, "approvedRegistrationNumberPattern", "registrationIdWithPattern"))
    adoptat, publicat = zi_unix(_camp(r, "councilDecisionMetadata.debateDate")), zi_unix(_camp(r, "registrationDate"))
    if not t or re.search(r"^\W*anexa|proces\w*[- ]verbal", norm(t)[:60]) or not adoptat and R_CA_PROIECT.match(t):
        return None
    d = hotarare((t,))
    if d and (not m or int(m.group(1)) == d[0]):   # „HCL 29-31.05.2021-valorificarea ...”: scrie chiar în titlu
        nr, an, zi = d
        zi = zi or (adoptat if (adoptat or "")[:4] == str(an) else None)
    elif m and int(m.group(1)) and adoptat and adoptat <= azi:
        nr, an, zi = int(m.group(1)), int(adoptat[:4]), adoptat
    elif m and int(m.group(1)) and publicat and publicat[5:7] != "01" and publicat <= azi:   # în ianuarie se publică și cele din decembrie
        nr, an, zi = int(m.group(1)), int(publicat[:4]), None
    else:
        return None
    return [nr, an, zi, fara_proiect(t, nr, an), f"{baza}#hcl-{nr}-{an}"]


def _tabel(ses, url, coloane, start, cate):
    p = {"draw": 1, "start": start, "length": cate, "search[value]": "", "search[regex]": "false"}
    for i, c in enumerate(coloane):
        p.update({f"columns[{i}][data]": c, f"columns[{i}][name]": "", f"columns[{i}][searchable]": "true", f"columns[{i}][orderable]": "false",
                  f"columns[{i}][search][value]": "", f"columns[{i}][search][regex]": "false"})
    time.sleep(max(ses.delay, 1.0))
    r = ses.s.get(url, params=p, headers={"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}, timeout=40)
    r.raise_for_status()
    return r.json()


def regista(ses, adresa, permis, azi, hotarare, pana, nume):
    from .national import citeste
    start = adresa.rstrip("/") + "/monitorul-oficial-local"
    if not permis(start):
        return []
    h = ses.html(start)
    if not al_localitatii(h, nume):
        raise ValueError("registrul altei localități")
    L = citeste(h, start)
    reg = [u for u, t, _, _ in L if re.search(r"evidenta.{0,3} hotararilor|^\W*(?:[a-z]\) )?hotararile autoritatii deliberative\W*$", norm(t)) and "proiect" not in norm(t) and "hotar" in u]
    out = []
    for baza in list(dict.fromkeys(reg))[:2]:
        for u in (baza, baza + "/old"):
            if not permis(u) or time.time() > pana:
                continue
            try:
                h = ses.html(u)
            except requests.RequestException:
                continue   # „/old” nu există peste tot
            col = [c for c in re.findall(r'"data"\s*:\s*"([^"]*)"', h.split("var columns", 1)[-1])][:8] if "var columns" in h else []
            if not col:
                continue
            start_, total = 0, 1
            while start_ < min(total, MAX_RANDURI) and time.time() < pana:
                try:
                    j = _tabel(ses, u, col, start_, 100)
                except (requests.RequestException, ValueError):
                    break
                D = j.get("data") or []
                total = int(j.get("recordsFiltered") or 0)
                out += [x for x in (rand_regista(r, u, azi, hotarare) for r in D) if x]
                if not D:
                    break
                start_ += len(D)
    return out


def randuri_tabel(h, baza):
    """[(celulele, [(adresa, textul)])] pentru fiecare rând de tabel."""
    out = []
    for m in re.finditer(r"<tr\b[^>]*>(.*?)</tr>", h, re.S | re.I):
        C = [" ".join(H.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<td\b[^>]*>(.*?)</td>", m.group(1), re.S | re.I)]
        A = [(urljoin(baza, H.unescape(u)), " ".join(H.unescape(re.sub(r"<[^>]+>", " ", t)).split())) for u, t in re.findall(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", m.group(1), re.S | re.I)]
        if C:
            out.append((C, A))
    return out


def rand_regis(C, A, hotarare):
    """„52 | 11/12/2026 | HOTĂRÂRE NR 52 PRIVIND ... | ... | fișierul”: anul din dată, ziua doar dacă o spune titlul (data din tabel e a publicării)."""
    d = next((re.match(r"(\d\d)/(\d\d)/(20\d\d)$", c) for c in C[:3] if re.match(r"\d\d/\d\d/20\d\d$", c)), None)
    T = [c for c in C if len(re.sub(r"[\W\d]+", "", c)) > 5 and norm(c) != "afiseaza"]
    if not d or not T or not A or re.search(r"\bproiect|\banexa|\bph\b|\bpr\W{0,2}h|\bbuget rectificat|proces\w*[- ]verbal|dispozit", norm(" ".join(T[:2]))[:90]):
        return None
    h = hotarare((T[0],), int(d.group(3)))
    if not h or not re.match(r"\W*(h\.?\s?c\.?\s?l|hotar)", norm(T[0])):
        return None
    nod = next((u for u, t in A if norm(t) == "afiseaza"), A[0][0])
    return [h[0], h[1], h[2], max(T[:2], key=len), nod]


def regis_online(ses, adresa, permis, azi, hotarare, pana, nume):
    baza, out, vazut = adresa.rstrip("/") + "/?q=ro/monitorul-oficial-local", [], set()
    for pag in range(40):
        u = baza + (f"&page={pag}" if pag else "")
        if not permis(u) or time.time() > pana:
            break
        time.sleep(0.7)
        try:
            h = ses.html(u)
        except requests.RequestException:
            break
        if not pag and not al_localitatii(h, nume):
            raise ValueError("registrul altei localități")
        R = randuri_tabel(h, u)
        chei = {tuple(c) for c, _ in R}
        if not R or chei <= vazut:
            break
        vazut |= chei
        out += [x for x in (rand_regis(C, A, hotarare) for C, A in R) if x]
        if f"page={pag + 1}" not in h:
            break
    return out


CITITORI = {"regista": regista, "regis-online": regis_online}
