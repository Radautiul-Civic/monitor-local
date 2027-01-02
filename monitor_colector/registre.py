"""Monitorul oficial local ținut pe alt site decât al primăriei: registrele care se pot citi și cele care nu permit citirea automată.

Legătura se urmează doar dacă e pe site-ul oficial al primăriei. robots.txt al registrului se respectă ca oriunde (`permis`), iar un refuz
(403, 429) rămâne refuz. Fiecare cititor întoarce rânduri [nr, an, data, titlu, adresa]; documentele nu se descarcă.

  regista.ro        registrul hotărârilor, cu tabelul pe care îl cere pagina (JSON public): număr, titlu, data adoptării
  regis-online.ro   tabel pe pagini: număr, data, titlu, fișier
  hirama            site-urile făcute de Hirama Tech (Nuxt), cu monitorul oficial chiar în site: lista pe care o cere pagina (JSON public, robots.txt permite)
  mol-uat.ro        monitorul oficial mai vechi al aceleiași firme: lista pe care o cere pagina

  aqpa              registrul multor comune din Bihor, pus într-un cadru pe pagina primăriei: lista pe ședințe, pe care o cere cadrul
  cityon            <comuna>.cityon.ro: registrul hotărârilor, pe ani (numărul, data, titlul)
  emitent           lista emitent.ro pusă într-un cadru, pe ani

  edigitalizare     mol.edigitalizare.ro: pagina publică a comunei, deschisă într-un browser; cele mai multe documente nu au număr și dată, deci ies puține

softpublic.ro (multe comune din Vrancea) cere dovada că ești om: nu o ocolim.

Nu permit citirea automată (27.12.2026) și sunt lăsate în pace: emol.ro (403), citymanager.online și aceeași aplicație
ținută pe domeniul primăriei, app.<primărie>.ro/_Extern/ (robots.txt).
"""
import html as H
import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo

import requests

from . import prin_browser
from .parse import norm

BUC = ZoneInfo("Europe/Bucharest")
R_DESCHIS = re.compile(r"https?://([\w-]+)\.(regista|regis-online|mol-uat)\.ro(?=[/\"'?\s#]|$)", re.I)
R_INCHIS = re.compile(r"https?://(?:www\.)?(?:(emol\.ro)/[a-z][\w-]*[a-z]/?|(?:app\.)?(citymanager\.online)/_Extern/lista\w+\.aspx\?ID=[\w-]+|(mol\.edigitalizare\.ro)/\w+)", re.I)
R_HIRAMA = re.compile(r'"@type":"WebSite"[^{}]*?"url":"(https?://[^"/]+)')
R_AQPA = re.compile(r"https?://primarii\.aqpa\.ro/hcl/formulare/list1\.php\?ic=[\w~\-.%]+", re.I)
R_CITYON = re.compile(r"https?://([\w-]+)\.cityon\.ro/MonitorulOficialLocal", re.I)
R_CITYMANAGER = re.compile(r"https?://(?!(?:[\w-]+\.)?citymanager\.online)[\w.\-]+/_Extern/listaHotarari\.aspx\?ID=[\w-]+", re.I)
R_EMITENT = re.compile(r"https?://(?:www\.)?emitent\.ro/[\w/]+/module\.php\?[^\"'\s<>]*\bmod=monitor_hcl[^\"'\s<>]*", re.I)
R_SOFTPUBLIC = re.compile(r"https?://api\.softpublic\.ro/assets/js/", re.I)   # pagina e făcută în întregime de softpublic.ro (multe comune din Vrancea)
R_EDIGITALIZARE = re.compile(r"https?://(?:mol\.edigitalizare\.ro|your-mol\.herokuapp\.com)/[^\s\"'<>\\]{3,80}", re.I)
# publicate, dar fără să le putem trece la noi. Pagina edigitalizare se deschide în browser (edigitalizare(), mai jos), însă la cele mai multe comune documentele
# nu au nici număr, nici dată; softpublic cere dovada că ești om (2.01.2027) și nu o ocolim
ALTFEL = {"mol.edigitalizare.ro": "unde lista nu arată numărul și data fiecăreia", "softpublic.ro": "care cere dovada că ești om"}
API_HIRAMA = "https://apiprimarii.hirama.ro/api"
MAX_RANDURI = 1500


def cauta(h, gasite, inchise):
    """Din HTML-ul unei pagini a primăriei: adresele registrelor de pe alte site-uri."""
    h = h.replace("\\u002F", "/").replace("\\/", "/")   # meniul site-urilor cu JavaScript stă în datele paginii
    m = R_HIRAMA.search(h) if "apiprimarii.hirama.ro" in h else None
    if m:
        gasite.setdefault(m.group(1).lower(), "hirama")
    for m in R_DESCHIS.finditer(h):
        if m.group(1).lower() not in ("www", "app", "api", "cdn", "static"):
            gasite.setdefault(m.group(0).lower().replace("http://", "https://"), m.group(2).lower())
    for m in R_INCHIS.finditer(h):
        inchise.setdefault((m.group(1) or m.group(2) or m.group(3)).lower(), m.group(0))
    for m in R_EDIGITALIZARE.finditer(H.unescape(h)) if prin_browser.exista() else ():
        gasite.setdefault(m.group(0).split("#")[0].replace("http://", "https://").replace("your-mol.herokuapp.com", "mol.edigitalizare.ro"), "edigitalizare")
    if R_SOFTPUBLIC.search(h):
        inchise.setdefault("softpublic.ro", "")
    for m in R_AQPA.finditer(h):
        gasite.setdefault(m.group(0), "aqpa")
    for m in R_CITYON.finditer(h):
        if m.group(1).lower() not in ("www", "app", "api"):
            gasite.setdefault(f"https://{m.group(1).lower()}.cityon.ro", "cityon")
    for m in R_CITYMANAGER.finditer(h):
        inchise.setdefault(urlparse(m.group(0)).hostname, m.group(0))
    for m in R_EMITENT.finditer(H.unescape(h)):
        a = re.sub(r"&(?:t|an|m_extins)=[^&]*", "", m.group(0))
        if "proiect" not in a:
            gasite.setdefault(a, "emitent")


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


def rand_mol(nr, zi, t, adresa, azi, hotarare):
    """Un rând din registrul hotărârilor, cu numărul și data în coloanele lor. Titlul are întâietate doar dacă are același număr."""
    t = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", t or "")).replace("_", " ").split())
    m = re.match(r"\D{0,8}0*(\d{1,3})(?!\d)", str(nr or ""))
    if not t or not m or not int(m.group(1)) or re.search(r"^\W*anexa|proces\w*[- ]verbal|^\W*proiect", norm(t)[:60]):
        return None
    n, d = int(m.group(1)), hotarare((t,))
    if d and d[0] == n:
        an, data = d[1], d[2] or (zi if (zi or "")[:4] == str(d[1]) else None)
    elif zi and zi <= azi:
        an, data = int(zi[:4]), zi
    else:
        return None
    return [n, an, data if not data or data <= azi else None, t, adresa]


def _json(ses, url, antete=None, **p):
    time.sleep(max(ses.delay, 0.8))
    r = ses.s.get(url, params=p, headers={"Accept": "application/json", **(antete or {})}, timeout=40)
    r.raise_for_status()
    return r.json()


def _pagini(ia, pana, cate=100):
    """Toate rândurile unei liste pe pagini: {"items": [...], "pagination": {"total": n}}."""
    out, vazute = [], set()
    for pag in range(1, MAX_RANDURI // cate + 1):
        if time.time() > pana:
            break
        try:
            D = ia(pag).get("items") or []
        except (requests.RequestException, ValueError, AttributeError):
            if pag == 1:
                raise
            break
        noi = [x for x in D if isinstance(x, dict) and x.get("id") not in vazute]
        vazute |= {x.get("id") for x in noi}
        out += noi
        if not noi or len(D) < 10:   # sub zece rânduri: ultima pagină, oricâte ar da serverul pe pagină
            break
    return out


def hirama(ses, adresa, permis, azi, hotarare, pana, nume):
    """Registrul din site-urile Hirama. Cererile sunt cele ale paginii, cu tot cu filtrul ei: doar ce arată site-ul oricărui vizitator."""
    if not permis(API_HIRAMA + "/mol-categories") or not permis(adresa + "/mol/main-menu/client"):
        return []
    A, out = {"x-tenant": urlparse(adresa).hostname}, []
    C = _json(ses, API_HIRAMA + "/mol-categories", A, sort="-created_at", itemsPerPage=15, page=1).get("items") or []
    for c in [c for c in C if "hotar" in norm(f"{c.get('key')} {c.get('name')}")][:2]:
        for g in _json(ses, f"{API_HIRAMA}/mol-registries/{int(c['id'])}", A, sort="order", itemsPerPage=15, page=1).get("items") or []:
            if g.get("table_type") != "hotarari" or "proiect" in norm(g.get("name") or ""):
                continue
            baza = f"{adresa}/mol/client/{c.get('key')}/{g.get('key')}"
            for x in _pagini(lambda pag, i=int(g["id"]): _json(ses, API_HIRAMA + "/mol-documents", A, **{"sort": "", "filter[show_on_home]": 1, "itemsPerPage": 100, "page": pag, "mol_registry_id": i}), pana):
                f = next((y.get("src") for y in x.get("gallery") or [] if isinstance(y, dict) and str(y.get("src") or "").startswith("http")), None)
                r = rand_mol(x.get("number"), (x.get("date") or "")[:10] or None, x.get("title"), f, azi, hotarare)
                if r:
                    r[4] = r[4] or f"{baza}#hcl-{r[0]}-{r[1]}"
                    out.append(r)
    return out


def mol_uat(ses, adresa, permis, azi, hotarare, pana, nume):
    slug = "registrul-pentru-evidenta-hotararilor-autoritatii-deliberative"
    if not permis(adresa + "/api/records/1") or not permis(adresa + "/assets/registru"):
        return []
    if not al_localitatii(" ".join(str(c.get("name")) for c in _json(ses, adresa + "/api/categories")), nume):
        raise ValueError("registrul altei localități")
    out = []
    for g in _json(ses, f"{adresa}/api/registries/{slug}")[:1]:
        for x in _pagini(lambda pag: _json(ses, f"{adresa}/api/records/{int(g['id'])}", page=pag, itemsPerPage=100, searchQuery="", filterQuery="{}"), pana):
            zi = None
            try:   # „2025-06-25T21:00:00Z” e 26 iunie, ora României
                zi = datetime.fromisoformat((x.get("display_date") or "").replace("Z", "+00:00")).astimezone(BUC).date().isoformat()
            except ValueError:
                pass
            r = None if "respins" in norm(x.get("state") or "") else rand_mol(x.get("number"), zi, x.get("name"), x.get("src"), azi, hotarare)
            if r:
                r[4] = r[4] if str(r[4] or "").startswith("http") else f"{adresa}/assets/registru?slug={slug}#hcl-{r[0]}-{r[1]}"
                out.append(r)
    return out


def _luna(t):
    from .national import data_text
    return data_text(norm(t))


def randuri_aqpa(h, baza, azi):
    """„<h3>Ședință ordinară 30 Octombrie 2026</h3> ... <a href=../doc/x.pdf>H.C.L. nr. 90</a><br><b>„HCL privind ...”</b>”: data e a ședinței."""
    out = []
    for bloc in re.split(r"(?=<h3\b)", h, flags=re.I)[1:]:
        cap, rest = (re.split(r"</h3>", bloc, maxsplit=1, flags=re.I) + [""])[:2]
        zi = _luna(H.unescape(re.sub(r"<[^>]+>", " ", cap)))
        for a, t, dupa in re.findall(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>(.*?)(?=<a\b|$)", rest, re.S | re.I):
            t, dupa = (" ".join(H.unescape(re.sub(r"<[^>]+>", " ", x)).split()) for x in (t, dupa))
            m = re.fullmatch(r"\W*h\W?c\W?l\W*nr\W*0*(\d{1,3})\W*", norm(t))
            if not zi or zi > azi or not m or not int(m.group(1)):
                continue
            nr, an = int(m.group(1)), int(zi[:4])
            ob = re.split(r"‟|\|#\||↳", dupa.strip(" „”‟\"“"))[0].strip()   # după ghilimeaua de încheiere vin săgețile și paginarea
            c = re.match(r"\W*(?:h\.?\s?c\.?\s?l\.?|hot[aăâ]r[aâă]re\w?)\W*(?:nr\W*)?0*(\d{1,3})(?!\d)(?:\s*(?:/|din)\s*[\d./\-]+)?\W*", ob, re.I)
            if c and int(c.group(1)) != nr:   # titlul numește alt număr decât registrul: nu știm care e bun
                continue
            ob = ob[c.end():] if c else re.sub(r"^\W*(?:h\.?\s?c\.?\s?l\.?|hot[aă]r[aâ]re\w?)\W*(?=privind|pentru|referit|cu privire)", "", ob, flags=re.I)
            out.append([nr, an, zi, f"Hotărârea nr. {nr}/{an} {ob}".strip(), urljoin(baza, a)])
    return out


def aqpa(ses, adresa, permis, azi, hotarare, pana, nume):
    cerere = urljoin(adresa, "hcl.php")
    if not permis(adresa) or not permis(cerere):
        return []
    h = ses.html(adresa)
    if not al_localitatii(h, nume):
        raise ValueError("registrul altei localități")
    camp = lambda i: (re.search(r"id=['\"]%s['\"][^>]*value=['\"]([^'\"]*)" % i, h) or [None, ""])[1]   # noqa: E731
    tot, out = int(camp("pag_tot8") or 1), []
    for pag in range(1, min(tot, 40) + 1):
        if time.time() > pana:
            break
        time.sleep(max(ses.delay, 0.6))
        r = ses.s.post(cerere, data={"ic": camp("idd"), "p": pag, "t": tot}, headers={"X-Requested-With": "XMLHttpRequest"}, timeout=40)
        r.raise_for_status()
        r.encoding = "utf-8"
        out += randuri_aqpa(r.text, cerere, azi)
    return out


def rand_cityon(x, baza, azi, hotarare=lambda T: None):
    t, zi = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", str(x.get("titlu") or ""))).split()), str(x.get("data") or "")[:10]
    m = re.match(r"0*(\d{1,3})(?!\d)", str(x.get("numar") or ""))
    if not t or not m or not int(m.group(1)) or not re.fullmatch(r"20\d\d-\d\d-\d\d", zi) or zi > azi or re.search(r"respins|retras|anulat|initiat", norm(str(x.get("stareDocumentText") or ""))):
        return None
    nr, an, d = int(m.group(1)), int(zi[:4]), hotarare((t,))
    if d and d[0] != nr:   # titlul numește alt număr decât registrul
        return None
    if d and d[1:] != (an, zi):   # „Hotărârea nr. 26 din 31.05.2022”, trecută în registru la altă dată
        an, zi = d[1], d[2]
    return [nr, an, zi, fara_proiect(t, nr, an), f"{baza}#hcl-{nr}-{an}"]


def cityon(ses, adresa, permis, azi, hotarare, pana, nume):
    baza, api = adresa + "/MonitorulOficialLocal/RegistruHotarari", adresa + "/api/services/app/RegistruMonitorulOficialLocal/IncarcaRegistruHotarari"
    if re.sub(r"[^a-z]", "", norm(nume))[:6] not in urlparse(adresa).hostname.replace("-", ""):
        raise ValueError("registrul altei localități")
    if not permis(baza) or not permis(api):
        return []
    ses.html(baza)   # dă și cookie-ul obișnuit împotriva cererilor false, pe care îl trimite înapoi orice browser
    ant = {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}
    if ses.s.cookies.get("XSRF-TOKEN"):
        ant["X-XSRF-TOKEN"] = ses.s.cookies.get("XSRF-TOKEN")
    out = []
    for an in range(int(azi[:4]), int(azi[:4]) - 7, -1):
        for start in range(0, 600, 100):
            if time.time() > pana:
                return out
            time.sleep(max(ses.delay, 0.6))
            r = ses.s.post(api, json={"filter": "", "deLaData": None, "panaLaData": None, "an": str(an), "idCategorieDocument": 6, "maxResultCount": 100, "skipCount": start}, headers=ant, timeout=40)
            r.raise_for_status()
            D = (r.json().get("result") or {}).get("items") or []
            out += [x for x in (rand_cityon(y, baza, azi, hotarare) for y in D) if x]
            if len(D) < 100:
                break
    return out


def emitent(ses, adresa, permis, azi, hotarare, pana, nume):
    from .national import DOC, citeste, nume_fisier
    out, vazute = [], set()
    for an in range(int(azi[:4]), int(azi[:4]) - 7, -1):
        u = f"{adresa}&an={an}"
        if not permis(u) or time.time() > pana:
            break
        time.sleep(max(ses.delay, 0.8))
        h = ses.html(u)
        if not out and re.sub(r"[^a-z]", "", norm(nume))[:6] not in re.sub(r"[^a-z]", "", adresa.lower()) and not al_localitatii(h, nume):
            raise ValueError("registrul altei localități")
        for a, t, _, rd in citeste(h, u):
            m = re.match(r"\W*(?:\d\d-\d\d-20\d\d\W+)?(h\.?c\.?l\.?|hot\w*)\W*(?:nr\W*)?\d", norm(rd))
            d = hotarare((rd[:330],), an) if m and DOC.search(a) and not re.search(r"\banexa", norm(nume_fisier(a))) else None
            if d and d[:2] not in vazute:
                vazute.add(d[:2])
                t = re.sub(r"\s\d\d-\d\d-20\d\d(?:\s.*)?$", "", re.sub(r"^\W*\d\d-\d\d-20\d\d\W+(?=h)", "", rd[:330], flags=re.I))
                out.append([d[0], d[1], d[2], t, a])
    return out


def randuri_edigitalizare(L, baza, hotarare):
    """Lista pe care o primește pagina: [{"id", "name", "category"}]. Doar dosarul hotărârilor; un proiect sau un proces-verbal nu e hotărâre."""
    out = []
    for x in L:
        c, t = norm(x.get("category") or ""), " ".join(str(x.get("name") or "").split())
        if "hotarar" not in c or re.search(r"proiect|procese|minut", c) or not t or re.match(r"\W*(anexa|proiect|proces)", norm(t)):
            continue
        d = hotarare((t,))
        if d:
            out.append([d[0], d[1], d[2], fara_proiect(t, d[0], d[1]), f"{baza}#hcl-{d[0]}-{d[1]}"])
    return out


def edigitalizare(ses, adresa, permis, azi, hotarare, pana, nume):
    """mol.edigitalizare.ro: pagina publică a comunei, deschisă într-un browser ca de un vizitator; lista vine singură în pagină (cheia ei nu o atingem)."""
    if not permis(adresa):
        return []
    b = prin_browser.PrinBrowser(delay=1.0)
    try:
        text, L = b.primite(adresa, r"/api/file/client/slim/\d+$")
    finally:
        b.inchide()
    if not al_localitatii(text, nume):
        raise ValueError("registrul altei localități")
    return randuri_edigitalizare([x for y in L if isinstance(y, list) for x in y if isinstance(x, dict)], adresa, hotarare)


CITITORI = {"edigitalizare": edigitalizare, "aqpa": aqpa, "cityon": cityon, "emitent": emitent, "regista": regista, "regis-online": regis_online, "hirama": hirama, "mol-uat": mol_uat}
