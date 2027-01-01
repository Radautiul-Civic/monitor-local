"""Pagini care își arată hotărârile altfel decât prin legături obișnuite (30.12.2026, grupa a): ce adrese și ce rânduri au totuși în ele.

  mutarea imediată     <meta http-equiv="refresh" content="0; url=/ro/">: prima pagină e doar o trimitere
  butoane              onclick="location.href='ari2_5311-hotarari_2024.html'" (site-urile Pancarpatica, multe în Iași, Vaslui și Galați)
  datele paginii       __NUXT_DATA__: categoriile și articolele site-urilor Hirama, „Monitorul oficial” al site-urilor din Olt (gis4terra)
  tabele cerute        DataTables cu „serverSide”: pagina își cere rândurile de la propria adresă, ca JSON; la fel „/api/documente/<pagina>”
  lista publică        site-urile care vin goale și își cer conținutul de la /api/categories, /api/articles/show și /api/client/mol (1.01.2027: Culciu, Ardud, Cășeiu, Căpușu Mare...)
  liste în script      numele fișierelor stau într-un tablou din pagină, iar legăturile le face browserul

Se cer doar adresele pe care le cere și browserul unui vizitator, pe site-ul primăriei, cu robots.txt respectat (`permis`).
"""
import html as H
import json
import re
from urllib.parse import quote, unquote, urljoin, urlparse

from .parse import norm

R_MUTARE = re.compile(r"<meta[^>]+http-equiv=[\"']?refresh[\"']?[^>]+content=[\"']\s*0*\d?\s*;\s*url=['\"]?([^\"'>]+)", re.I)
R_BUTON = re.compile(r"(?:window\.|document\.)?location(?:\.href)?\s*=\s*(?:'|&#0?39;|&quot;|\")([^'\"&<>\s]{4,250})(?:'|&#0?39;|&quot;|\")", re.I)
R_NUXT = re.compile(r"<script[^>]*id=\"__NUXT_DATA__\"[^>]*>(.*?)</script>", re.S)
R_TABEL = re.compile(r"\"ajax\"\s*:\s*\{\s*\"url\"\s*:\s*\"([^\"]+)\"")
R_IN_SCRIPT = re.compile(r"[\"'`]([^\"'`<>\n]{4,220}\.(?:pdf|docx?|odt))[\"'`]", re.I)
R_DE_CITIT = re.compile(r"hotar|\bhc[lj]\b|monitor\w*[\s\-_]*oficial")


def mutare(h, u):
    m = R_MUTARE.search(h[:5000])
    return urljoin(u, H.unescape(m.group(1)).strip()) if m else None


R_DESPRE_HOTARARI = re.compile(r"hotar|\bhc[lj]\b|deliberativ|proces\w*[\s\-]*verbal|proiect\w*[\s\-]*(?:de[\s\-]*)?(?:hot|hcl|acte)|dezbateri|consultare")


def are_lista_publica(h):
    """Pagina goală își trece adresele cererilor chiar în ea: „"articles.show":"api/articles/show"”."""
    return '"api/articles/show"' in (h or "").replace("\\/", "/")


def _cu_fisier(x):
    """Toate fișierele dintr-un răspuns, oriunde ar sta în el."""
    if isinstance(x, dict):
        if x.get("file_name") and x.get("id"):
            yield x
        else:
            for v in x.values():
                yield from _cu_fisier(v)
    elif isinstance(x, list):
        for v in x:
            yield from _cu_fisier(v)


def _articole(x, parinte=""):
    """(slug, titlu) ale paginilor despre hotărâri, proiecte și procese-verbale, din arborele de categorii; despre ce sunt spune titlul lor sau al categoriei."""
    for c in x or []:
        nume = norm(f"{c.get('slug')} {_ro(c.get('name'))}".replace("-", " "))
        ctx = parinte + " " + nume if R_DESPRE_HOTARARI.search(nume) else parinte
        for a in c.get("articles") or []:
            if isinstance(a, dict) and a.get("slug") and R_DESPRE_HOTARARI.search(norm(f"{ctx} {a['slug']} {_ro(a.get('title'))}".replace("-", " "))):
                yield a["slug"], _ro(a.get("title")) or a["slug"], ctx.strip()
        yield from _articole(c.get("children"), ctx)


def _ro(x):
    return str((x.get("ro") or next(iter(x.values()), "")) if isinstance(x, dict) else x or "")


def lista_publica(ia, site, pana, limita=45):
    """[(adresa fișierului, numele lui, titlul paginii, despre ce e)] și textul răspunsurilor (pentru legăturile spre registre). ia(cale) -> JSON sau None, cu robots.txt respectat."""
    K, N = ia("/api/categories?float=left") or {}, ia("/api/navigator-links") or {}
    A, out = list(dict.fromkeys(_articole(K.get("categories")))), []
    an = lambda x: max([int(y) for y in re.findall(r"20[012]\d", x[0] + " " + x[1])] or [0])   # noqa: E731
    A.sort(key=lambda x: ("hotar" not in norm(x[2] + x[1]) or "proiect" in norm(x[1]), -an(x)))   # întâi hotărârile, de la anul cel mai nou
    for slug, titlu, ctx in A[:limita]:
        if pana():
            break
        for m in _cu_fisier(ia("/api/articles/show?slug=" + quote(slug)) or {}):
            out.append((_fisier(m, site), str(m.get("name") or m["file_name"]), titlu, ctx))
    M = ia("/api/client/mol?slug=hotararile-autoritatii-deliberative") or {} if not pana() else {}
    for a in [x for x in ((M.get("category") or {}).get("articles") or []) if isinstance(x, dict) and x.get("slug")][:12]:
        for pag in range(1, 30):
            R = {} if pana() else ia(f"/api/client/mol/article/attachments?slug={quote(a['slug'])}&page={pag}") or {}
            F = list(_cu_fisier(R))
            noi = [x for x in ((_fisier(m, site), str(m.get("name") or m["file_name"]), _ro(a.get("title")), "hotarari") for m in F) if x not in out]
            out += noi
            if not noi:
                break
    return out, json.dumps([K.get("categories"), N], ensure_ascii=False)


def _fisier(m, site):
    c = m.get("custom_properties")
    return urljoin(site, f"/storage/{(c.get('original_id') if isinstance(c, dict) else None) or m['id']}/{quote(m['file_name'])}")


def butoane(h, u):
    """[(adresa, textul)] din butoanele care schimbă pagina; textul e chiar numele paginii."""
    out = {}
    for x in R_BUTON.findall(h):
        a = urljoin(u, x)
        if a.startswith("http"):
            out.setdefault(a, " ".join(re.sub(r"[_\-]+", " ", re.sub(r"\.\w{3,4}$|^ari\d_\d+-", "", unquote(urlparse(a).path).rsplit("/", 1)[-1])).split()))
    return list(out.items())


def nuxt(h, u):
    """[(adresa, textul)]: categoriile, articolele și monitorul oficial din datele unei pagini făcute cu Nuxt, doar cele despre hotărâri."""
    m = R_NUXT.search(h)
    try:
        L = json.loads(m.group(1)) if m else []
    except ValueError:
        L = []
    if not isinstance(L, list):
        return []

    def v(i):
        x = L[i] if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(L) else None
        return x if isinstance(x, (str, int)) else None
    out = {}
    for x in L:
        if isinstance(x, dict) and "slug" in x:
            s, fel, nr, t = v(x["slug"]), v(x.get("model")), v(x.get("model_id")), v(x.get("name")) or v(x.get("title"))
            if not isinstance(s, str) or not s or not re.search(r"hotar|\bhc[lj]\b", norm(f"{s} {t}")) or re.search(r"electoral|\bbec\b|asociat|actionar", norm(f"{s} {t}").replace("-", " ")):
                continue
            if fel == "category" and nr is not None:
                out.setdefault(urljoin(u, f"/categories/{nr}/view/{quote(s)}"), str(t or s))
            elif fel == "article" or fel is None and x.get("title") is not None:
                out.setdefault(urljoin(u, f"/articles/{quote(s)}"), str(t or s))
        elif isinstance(x, str) and re.search(r"^(?:https?://[\w.\-]+)?/ro/monitor-oficial(?:/hot[^/]*)?$", x, re.I):
            out.setdefault(urljoin(u, quote(unquote(x), safe=":/")), "Monitorul oficial local" if x.endswith("oficial") else "Hotărârile autorității deliberative")
    if L and re.search(r"https?://influx\.", h) and not any("/monitor-oficial" in a for a in out):   # aceeași platformă, când meniul nu e în datele primei pagini
        out[urljoin(u, "/ro/monitor-oficial/hotararile-autoritatii-deliberative")] = "Hotărârile autorității deliberative"
    return list(out.items())


def cu_an(t, an):
    """Anul listei pus lângă număr, când titlul nu-l spune acolo: „HCL 98 privind rețeaua 2024-2025” din 2023 -> „HCL 98/2023 privind ...”."""
    from .national import R_NR, R_NR_AN
    n = norm(t)
    m = R_NR.search(n)
    if not m or not an or len(n) != len(t) or R_NR_AN.match(n[m.end():]) or re.match(r"\W{1,4}(?:din\W+)?\d{1,2}[./\- ]", n[m.end():]):
        return t
    return f"{t[:m.end()]}/{an}{t[m.end():]}"


def _cere(ses, a, **p):
    import time
    time.sleep(max(getattr(ses, "delay", 0), 0.8))
    r = ses.s.get(a, params=p, headers={"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}, timeout=40)
    r.raise_for_status()
    return r.json()


def randuri_tabel_cerut(ses, h, u, permis, cat=5):
    """[(adresa documentului, titlul)] din tabelul pe care pagina îl cere de la server, dacă e al hotărârilor."""
    m = R_TABEL.search(h) if re.search(r"\"serverSide\"\s*:\s*true", h) else None
    if not m:
        return []
    a = urljoin(u, m.group(1).replace("\\/", "/"))
    if urlparse(a).hostname != urlparse(u).hostname or not permis(a):
        return []
    col, out = list(dict.fromkeys(re.findall(r"\"data\"\s*:\s*\"(\w+)\"", h)))[:12], []
    for pag in range(cat):
        p = {"draw": pag + 1, "start": pag * 100, "length": 100, "search[value]": "", "search[regex]": "false"}
        for i, c in enumerate(col):
            p[f"columns[{i}][data]"] = c
        D = _cere(ses, a, **p)
        R = D.get("data") or [] if isinstance(D, dict) else []
        for x in R:
            t = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", str(x.get("title") or x.get("name") or ""))).split()) if isinstance(x, dict) else ""
            f = str(x.get("file") or "") if t else ""
            m = re.search(r"href=[\"']?([^\"'>\s]+)", f)
            f = re.sub(r"^(https?):/(?=\w)", r"\1://", m.group(1)) if m else f
            if t and f and not re.search(r"proiect|dispozit", norm(str(x.get("category") or ""))):   # coloana cu data e, la unele, a urcării: nu o luăm
                out.append((urljoin(u, f), t))
        if len(R) < 100:
            break
    return out


def randuri_api_documente(ses, h, u, permis):
    """[(adresa, titlul, anul)]: site-urile care cer lista de la „/api/documente” + adresa paginii și țin fișierele în „/Documente/<an>/<pagina>/”."""
    cale = urlparse(u).path.rstrip("/")
    if not re.search(r"/hotarari[\w\-]*$", cale) or "proiect" in cale:
        return []
    a = urljoin(u, "/api/documente" + cale)
    if not permis(a):
        return []
    D = _cere(ses, a)
    out = []
    for x in (D.get("data") if isinstance(D, dict) else None) or []:
        if isinstance(x, dict) and x.get("titlu") and x.get("document") and re.fullmatch(r"20\d\d", str(x.get("an") or "")):
            out.append((urljoin(u, f"/Documente/{x['an']}/{cale.rsplit('/', 1)[-1]}/{quote(str(x['document']))}"), " ".join(str(x["titlu"]).split()), int(x["an"])))
    return out


def fisiere_in_script(h, u):
    """[(adresa, numele)]: fișierele numite doar în scriptul unei pagini cu hotărâri. Fără dosar în nume nu știm adresa, deci se trimite la pagină."""
    out = {}
    for s in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", h, re.S | re.I):
        for x in R_IN_SCRIPT.findall(s):
            x = H.unescape(x.replace("\\/", "/").replace("\\u002F", "/"))
            nume = re.sub(r"\.\w{3,4}$", "", unquote(x).rsplit("/", 1)[-1])
            if re.search(r"hotar|\bhcl", norm(re.sub(r"[_\-]+", " ", nume))):
                out.setdefault(x, (urljoin(u, x) if "/" in x else u.split("#")[0] + "#" + quote(x), nume))
    return list(out.values())
