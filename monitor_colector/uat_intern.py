"""Datele unui UAT din pilot (alte municipii decât Rădăuți), urcate în zona internă, ca să se vadă în panou.

Fiecare UAT colectat de fluxul „Colectare alte municipii” are folderul lui de date (MC_DATA_DIR). Fișierele JSON de
la rădăcina lui (indicatori, liste, ședințe, noutăți etc.) se urcă la intern/uat/<slug>/date/, plus o fișă a
stadiului colectării (intern/uat/<slug>/stare.json: câte hotărâri pe ani, câte documente, câte au textul extras).
Panoul intern are un selector de UAT care citește de acolo. Nimic nu ajunge pe site-ul public.

Aceleași fișiere merg și în accessinfo/uat/<slug>/, folderul din care servește monitor.accessinfo.ro (pagina cu
selectorul de UAT-uri, site_accessinfo/). Doar dacă monitor.accessinfo.ro cere parola (HTTP 401); altfel nu se urcă
nimic acolo. Pe hosting ajung doar listele (JSON), cu trimitere la documentele originale; copiile documentelor
celorlalte UAT-uri nu se păstrează pe hosting (decizie 15.12.2026: spațiul rămâne pentru Rădăuți).

  python -m monitor_colector.uat_intern <slug>
  python -m monitor_colector.uat_intern --pagina [--copiaza]   # pagina accessinfo; --copiaza: intern/uat -> accessinfo/intern/uat (doar dacă cere parola)
"""
import glob
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
import time
import unicodedata
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from . import config

ACCESSINFO_URL = os.environ.get("ACCESSINFO_URL", "https://monitor.accessinfo.ro/")
RADACINA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINA = ("index.html", "date.php")   # niciodată .htaccess: acolo stă parola pusă din cPanel
VERIFICA = ("index.html", "motor.js", "obligatii.json", "scanare.php", "scanare_lib.php", "descarca.php", "corectii.php")

MAX = 40 * 1024 * 1024
NU = {"monitor.sqlite"}
# ce ajunge pe monitor.accessinfo.ro (public): aceeași listă ca la Rădăuți (tools/publica.py, public_date). Litigiile,
# declarațiile, semnalele și rapoartele de verificare rămân doar în zona internă (intern/uat/<oraș>/date).
PUBLIC = {"liste.json", "urbanism.json", "sicap.json", "sicap-explorer.json", "buget.json", "concursuri.json", "sedinte.json",
          "noutati.json", "acasa.json", "componenta.json", "teme.json", "termoficare.json", "indicatori.json", "voturi.json"}
PASTRATE = {"fisiere.json", "transparenta-istoric.json"}   # scrise pe accessinfo de alte fluxuri


def public_json(f, d):
    """Forma publică a unui fișier: indicatorii fără litigii și fără ce e de verificat; componența fără declarații."""
    if f == "indicatori.json":
        d = dict(d)
        for k in ("litigii", "hcl_numere_lipsa", "stadiu"):
            d.pop(k, None)
        d["hcl_probleme"] = [p for p in d.get("hcl_probleme") or [] if p.get("verificare") == "confirmat"]
    elif f == "componenta.json":
        d = dict(d, consilieri=[{k: v for k, v in x.items() if k not in ("avere", "interese")} for x in d.get("consilieri") or []])
    return d


def _slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def inrolate(doar_publice=False):
    """UAT-urile din surse/uat/uat.json; doar_publice: fără cele încă în verificare (vizibil: intern)."""
    with open(os.path.join(RADACINA, "surse", "uat", "uat.json"), encoding="utf-8") as f:
        U = json.load(f)["uat"]
    p = os.path.join(RADACINA, "surse", "uat", "steme.json")
    if os.path.exists(p):   # stema: assets/steme/<județ>/<localitate>.webp (tools/embleme_uat.py)
        with open(p, encoding="utf-8") as f:
            S = json.load(f)["steme"]
        for u in U:
            k = f"{_slug(u['judet'])}/{_slug(u['nume'])}"
            if k in S:
                u["stema"] = k
    return [u for u in U if not doar_publice or u.get("vizibil") == "public"]


# cum se numește administrația, la genitiv: „bugetul municipiului”, „bugetul sectorului”
GENITIV = {"comună": "comunei", "oraș": "orașului", "sector": "sectorului", "capitala": "Capitalei"}


def stare(db_path, slug):
    s = {"slug": slug, "actualizat": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if not os.path.exists(db_path):
        return s
    c = sqlite3.connect(db_path)
    q = lambda sql: c.execute(sql).fetchall()   # noqa: E731
    try:
        s["hcl_pe_ani"] = {str(a): n for a, n in q("SELECT year, count(*) FROM hcl WHERE year <= strftime('%Y','now') + 0 GROUP BY year ORDER BY year")}
        s["hcl"] = sum(s["hcl_pe_ani"].values())
    except sqlite3.Error:
        pass
    try:
        s["documente"], s["cu_text"] = q("SELECT count(*), coalesce(sum(text_path IS NOT NULL), 0) FROM documents")[0]
        s["descarcate"] = q("SELECT count(*) FROM documents WHERE local_path IS NOT NULL")[0][0]
    except sqlite3.Error:
        pass
    try:
        s["surse"] = {k: n for k, n in q("SELECT source, count(*) FROM posts GROUP BY source")}
        s["ultima_postare"] = q("SELECT max(date) FROM posts")[0][0]
    except sqlite3.Error:
        pass
    return s


def protejat(url=ACCESSINFO_URL, htaccess="accessinfo/.htaccess"):
    """True dacă monitor.accessinfo.ro e închis cu parolă.

    Întâi prin HTTP (401). Firewall-ul hostingului răspunde însă uneori altfel unei adrese de GitHub (16.12.2026:
    HTTP 200 pentru runner, deși în browser pagina cerea parola), deci, dacă nu vedem 401, ne uităm direct la
    regula de parolă pusă din cPanel (Directory Privacy): accessinfo/.htaccess, citit prin FTP."""
    import time
    for i in range(2):
        try:
            r = urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (MonitorLocal-publicare)"}), timeout=30)
            print(f"::notice::{url} răspunde HTTP {r.status} fără parolă (adresa finală {r.geturl()}, server {r.headers.get('server')}); "
                  f"încercarea {i + 1}", flush=True)
        except HTTPError as e:
            if e.code == 401:
                return True
            print(f"::notice::{url} răspunde HTTP {e.code}; încercarea {i + 1}", flush=True)
        except Exception as e:
            print(f"::notice::nu pot verifica {url}: {e}; încercarea {i + 1}", flush=True)
        if i == 0:
            time.sleep(10)
    if parola_in_htaccess(cale=htaccess):
        print(f"::notice::{htaccess} cere parola (Directory Privacy); răspunsul HTTP de mai sus vine de la firewall", flush=True)
        return True
    return False


def parola_in_htaccess(text=None, cale="accessinfo/.htaccess"):
    """True dacă .htaccess-ul dat are regula de parolă a cPanel (AuthType, AuthUserFile, require valid-user)."""
    if text is None:
        try:
            from .intern_ftp import Intern
            with Intern() as I:
                b = I.citeste(cale)
        except Exception as e:
            print(f"::warning::nu pot citi {cale}: {e}", flush=True)
            return False
        text = (b or b"").decode("utf-8", "replace")
    linii = [x.split("#", 1)[0].strip().lower() for x in text.splitlines()]
    return (any(x.startswith("authtype ") for x in linii) and any(x.startswith("authuserfile ") for x in linii)
            and any(x.startswith("require ") and "valid-user" in x for x in linii))


# monitor.accessinfo.ro/intern/ (cu parolă, din 18.12.2026): monitoarele interne ale orașelor, cu toate datele.
# Se urcă acolo doar dacă folderul cere parola (Directory Privacy pe accessinfo/intern).
INTERN_AI = "accessinfo/intern"


def intern_ai_protejat():
    return protejat(ACCESSINFO_URL.rstrip("/") + "/intern/", f"{INTERN_AI}/.htaccess")


def urca(slug, data_dir=None, db_path=None):
    from .intern_ftp import Intern
    data_dir = data_dir or config.DATA_DIR
    db_path = db_path or config.DB_PATH
    st = stare(db_path, slug)
    # intern/uat: pentru panoul de pe monitor.radautiulcivic.ro; accessinfo/uat: public, doar setul public;
    # accessinfo/intern/uat: monitoarele interne ale orașelor, toate datele, doar cu parolă
    dosare = ["intern/uat", "accessinfo/uat"] + ([f"{INTERN_AI}/uat"] if intern_ai_protejat() else [])
    fisiere = [f for f in sorted(os.listdir(data_dir)) if f not in NU and f.endswith(".json")
               and os.path.isfile(os.path.join(data_dir, f)) and os.path.getsize(os.path.join(data_dir, f)) <= MAX]
    st["fisiere"] = len(fisiere)
    este_public = any(u["slug"] == slug for u in inrolate(True))
    if not este_public:   # datele se verifică întâi în zona cu parolă
        dosare.remove("accessinfo/uat")
    surse = {f: os.path.join(data_dir, f) for f in fisiere}
    # voturile și consilierii (la Rădăuți, în zona internă): paginile orașelor noi sunt deocamdată toate cu parolă
    for f in ("voturi.json",):
        p = os.path.join(data_dir, "intern-date", f)
        if f not in surse and os.path.isfile(p) and os.path.getsize(p) <= MAX:
            surse[f] = p
    fisiere = sorted(surse)
    st["fisiere"] = len(fisiere)
    marimi = {f: os.path.getsize(surse[f]) for f in fisiere}   # ce secțiuni arată monitorul UAT-ului
    with Intern() as I:
        for d in dosare:
            public = d == "accessinfo/uat"
            for f in fisiere:
                if public and f not in PUBLIC:
                    continue
                if public and f in ("indicatori.json", "componenta.json"):
                    with open(surse[f], encoding="utf-8") as fh:
                        I.scrie(f"{d}/{slug}/date/{f}", public_json(f, json.load(fh)))
                    continue
                I.urca(surse[f], f"{d}/{slug}/date/{f}")
            I.scrie(f"{d}/{slug}/date/fisiere.json", {f: n for f, n in marimi.items() if not public or f in PUBLIC})
            I.scrie(f"{d}/{slug}/stare.json", st)
            I.scrie(f"{d}/index.json", {"uat": inrolate(public)})   # lista UAT-urilor înrolate, pentru selector
    st["dosare"] = dosare
    print(json.dumps(st, ensure_ascii=False))
    return st


def are_transcrieri(slug):
    p = os.path.join(RADACINA, "surse", "uat", "inregistrari.json")
    if not os.path.exists(p):
        return False
    with open(p, encoding="utf-8") as f:
        return slug in json.load(f)


def text_capitala(t):
    """La Primăria Capitalei hotărăște Consiliul General, nu un consiliu local: aceeași aplicație, cu numele lui."""
    for a, b in (("Consiliului Local", "Consiliului General"), ("consiliului local", "Consiliului General"), ("Consiliul Local", "Consiliul General"),
                 ("Consiliul local", "Consiliul General"), ("consiliul local", "Consiliul General")):
        t = t.replace(a, b)
    return t


def _fara(s):
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()).strip()


def loc_national(u):
    """(județul, localitatea) orașului înrolat, din lista națională; None pentru Capitală."""
    if u.get("tip") != "capitala":
        for f in sorted(glob.glob(os.path.join(RADACINA, "surse", "judete", "*.json"))):
            with open(f, encoding="utf-8") as g:
                d = json.load(g)
            if isinstance(d, dict) and d.get("judet") == u.get("judet") and d.get("uat"):
                for x in d["uat"]:
                    if _fara(x["nume"]) == _fara(u["nume"]):
                        return os.path.basename(f)[:-5], x["slug"]
    return None


def adresa_invata(u):
    """„Învață pe viu” pentru orașul ăsta (site_accessinfo/invata/): județul și localitatea din lista națională."""
    x = loc_national(u)
    return "https://monitor.accessinfo.ro/invata/" + (f"?judet={x[0]}&amp;loc={x[1]}" if x else "")


def adresa_oras(u):
    """Pagina orașului pe portal (judete/index.php); la București, chiar bucuresti.accessinfo.ro. Monitorul complet e la ea, la /detalii/."""
    x = loc_national(u)
    if not x:
        return "https://bucuresti.accessinfo.ro/"
    return f"https://sector{x[1][-1]}.accessinfo.ro/" if x[0] == "bucuresti" else f"https://{x[0]}.accessinfo.ro/{x[1]}/"


# secțiunea deschisă, marcată în meniul de sus
MENIU_JS = """<script>(function(){function m(){var h=location.hash,c=/^#consiliu\\/(hcl|proiecte)/.test(h)?"m-hotarari":/^#bani/.test(h)?"m-bani":/^#consiliu/.test(h)?"m-consiliul":"";Array.prototype.forEach.call(document.querySelectorAll("nav.meniu a"),function(a){if(a.className===c)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current")})}addEventListener("hashchange",m);m()})()</script>"""


def meniu(u):
    """Același meniu ca pe paginile portalului: primele trei cuvinte duc în secțiunile monitorului complet, celelalte la pagina orașului."""
    a = adresa_oras(u)
    L = (("acasa", a, "Acasă"), ("hotarari", "#consiliu/hcl", "Hotărâri"), ("bani", "#bani", "Bani"), ("consiliul", "#consiliu", "Consiliul"), ("implica", a + "#implica", "Implică-te"))
    return '<nav class="meniu" aria-label="Meniu">' + "".join(f'<a class="m-{k}" href="{h}">{t}</a>' for k, h, t in L) + "</nav>" + MENIU_JS


SEMN = '''<img src="{rad}assets/img/accessinfo.svg" alt="" width="46" height="38"><span class="nm"><b>AccessInfo</b><small>Monitor local</small></span>'''   # logoul, același ca în antetul portalului


def pagina_uat(u, toate, v, intern=False):
    """index.html al monitorului unui UAT: public pe accessinfo/<slug>/, sau intern (cu parolă) pe
    monitor.radautiulcivic.ro/intern/uat/<slug>/, cu toate datele, litigiile incluse. Aplicația e cea de la Rădăuți."""
    with open(os.path.join(RADACINA, "site", "index.html"), encoding="utf-8") as f:
        t = f.read()
    nume, slug = u["nume"], u["slug"]
    date = "../date.php?f=" if u.get("principal") else f"../uat/{slug}/date/"   # intern: accessinfo/intern/uat/<oraș>/date/
    rad = "../../" if intern else "../"   # de la accessinfo/intern/<oraș>/ la rădăcina accessinfo
    t = re.sub(r'\s*<meta (name="description"|property="og:[^"]+"|name="twitter:card")[^>]*>', "", t)
    t = re.sub(r'\s*<link rel="alternate"[^>]*>', "", t)
    t = t.replace('<meta name="viewport" content="width=device-width, initial-scale=1">',
                  '<meta name="viewport" content="width=device-width, initial-scale=1">\n<meta name="robots" content="noindex, nofollow">')
    t = re.sub(r"<title>[^<]*</title>", f"<title>Monitor local {html.escape(nume)}</title>", t)
    t = t.replace('href="assets/app.css"', f'href="{rad}assets/app.css?v={v}"').replace('<script src="assets/app.js"', ("" if intern or u.get("principal") else f'<script src="{rad}assets/titlu.js?v={v}"></script>\n') + f'<script src="{rad}assets/app.js?v={v}"')
    t = t.replace('"assets/', f'"{rad}assets/')
    t = re.sub(r"<body[^>]*>", f'<body data-base="{rad}" data-mode="public" data-uat="{html.escape(slug)}" data-invata="{adresa_invata(u)}" data-oras="{html.escape(nume)}" data-admin="{GENITIV.get(u.get("tip"), "municipiului")}" data-stema="{"" if u.get("principal") else "assets/embleme/bucuresti.png" if u.get("judet") == "București" else f"assets/steme/{u['stema']}.webp" if u.get("stema") else ""}" data-presa="{"" if u.get("principal") else _slug(u.get("judet") or "") + "/stiri/" + _slug(nume)}" data-judet="{_slug(u.get("judet") or "")}" data-date="{html.escape(date)}">', t)
    t = t.replace("<span>Rădăuți · Asociația Rădăuțiul Civic</span>", f"<span>{html.escape(nume)} · Asociația Rădăuțiul Civic</span>")
    def adresa(x):   # Rădăuți are monitorul lui, pe monitor.radautiulcivic.ro (intern: /intern/)
        if x.get("principal") and intern:
            return "https://monitor.radautiulcivic.ro/intern/"
        return f"../{x['slug']}/"
    opt = f'<option value="../">{"← Toate orașele (intern)" if intern else "← Toate monitoarele"}</option>' + "".join(
        f'<option value="{html.escape(adresa(x))}"{" selected" if x["slug"] == slug else ""}>{html.escape(x["nume"])}</option>' for x in toate)
    t = t.replace('<nav class="main" id="nav"', '<select class="uat-sel" aria-label="Alege localitatea" onchange="if(this.value)location.href=this.value" '
                  'style="font:inherit;padding:6px 8px;border-radius:8px;border:1px solid #c9d3df;margin-right:8px;max-width:200px">' + opt + "</select>\n  "
                  '<nav class="main" id="nav"', 1)
    if not intern:   # stilul și meniul portalului (1.01.2027); monitor.radautiulcivic.ro nu le are
        t = t.replace("</head>", f'<link rel="stylesheet" href="{rad}assets/stil-oras.css?v={v}">\n</head>', 1)
        t = t.replace('<header class="top">', f'<div class="ai-bar"><div class="wrap"><a class="ai" href="https://monitor.accessinfo.ro/">{SEMN.replace("{rad}", rad)}</a>\n  '
                      f'<a class="oras-b" href="{adresa_oras(u)}"><span>{html.escape(nume)}</span></a>\n  {meniu(u)}</div></div>\n<header class="top">', 1)
    if intern:
        t = re.sub(r"(<body[^>]*>)", r'\1\n<div style="background:#7a1f1f;color:#fff;padding:6px 16px;font-size:.85rem">Versiune internă, cu parolă: '
                   r'pe lângă ce e public, are litigiile. <a href="../" style="color:#fff">Toate orașele (intern)</a> · <a href="../../" style="color:#fff">Varianta publică</a>' + (f' · <a href="../uat/{slug}/sedinte/" style="color:#fff">Transcrierile ședințelor</a>' if are_transcrieri(slug) else "") + "</div>", t, count=1)
    if not u.get("principal"):
        site = html.escape(u.get("site", ""))
        t = re.sub(r"<footer>.*?</footer>", (
            '<footer>\n    <p id="actualizat"></p>\n'
            f'    <p>Monitorul {"Capitalei" if u.get("tip") == "capitala" else "" if u.get("tip") == "sector" else GENITIV.get(u.get("tip"), "municipiului") + " "}{"" if u.get("tip") == "capitala" else html.escape(nume)}: date strânse automat de pe site-ul primăriei, în curs de verificare. '
            f'Sursa: <a href="{site}" rel="noopener">{site.replace("https://", "")}</a>; fiecare intrare duce la documentul publicat de primărie. '
            '<a href="../">Toate UAT-urile</a> · un proiect al <a href="https://radautiulcivic.ro">Asociației Rădăuțiul Civic</a>.</p>\n  </footer>'), t, flags=re.S)
    else:
        t = t.replace("<footer>", '<footer>\n    <p><a href="../">Toate UAT-urile</a></p>', 1)
    if intern:
        t = t.replace('<a href="../">Toate UAT-urile</a>', '<a href="../">Toate orașele (intern)</a>')
    t = re.sub(r'<link rel="alternate" type="application/rss\+xml"[^>]*>\n?', "", t)   # fluxul RSS se publică doar la Rădăuți
    if u.get("tip") == "capitala":
        t = text_capitala(t).replace("assets/app.js?", "assets/app-capitala.js?")
    return t


class Schimbate:
    """Urcă doar ce s-a schimbat de la publicarea trecută (amprentele stau într-un folder închis): altfel fiecare publicare ținea un sfert de oră."""
    LOC = "verificator-date/amprente-pagina.json"

    def __init__(self, I):
        self.I, self.a, self.urcate = I, I.json(self.LOC, None) or {}, 0

    def _nou(self, p, b):
        h = hashlib.sha1(b).hexdigest()[:16]
        if self.a.get(p) == h:
            return False
        self.a[p] = h
        self.urcate += 1
        return True

    def urca(self, local, p):
        with open(local, "rb") as f:
            b = f.read()
        if self._nou(p, b):
            self.I.urca(local, p)

    def scrie(self, p, d):
        b = d if isinstance(d, bytes) else (json.dumps(d, ensure_ascii=False, separators=(",", ":")) if isinstance(d, (dict, list)) else d).encode("utf-8")
        if self._nou(p, b):
            self.I.scrie(p, b)

    def gata(self):
        self.I.scrie(self.LOC, self.a)
        print("fișiere schimbate:", self.urcate, "din", len(self.a))


def pagina(copiaza=False):
    """Pagina monitor.accessinfo.ro (site_accessinfo/) și, la cerere, datele deja urcate în intern/uat/."""
    from .intern_ftp import Intern
    toate, publice = inrolate(), inrolate(True)
    assets = os.path.join(RADACINA, "site", "assets")
    with open(os.path.join(assets, "app.js"), "rb") as f1, open(os.path.join(assets, "app.css"), "rb") as f2, open(os.path.join(assets, "stil-oras.css"), "rb") as f3:
        v = hashlib.sha1(f1.read() + f2.read() + f3.read()).hexdigest()[:10]
    with Intern() as I:
        Z = Schimbate(I)
        # întâi stilul și scripturile, apoi paginile: altfel, câteva minute, o pagină nouă se vede cu stilul vechi (1.01.2027)
        with open(os.path.join(assets, "app.js"), encoding="utf-8") as f:
            Z.scrie("accessinfo/assets/app-capitala.js", text_capitala(f.read()))
        for dirpath, _, names in os.walk(assets):   # aplicația (aceeași ca pe monitor.radautiulcivic.ro)
            rel = os.path.relpath(dirpath, assets)
            for n in names:
                Z.urca(os.path.join(dirpath, n), "accessinfo/assets/" + ("" if rel == "." else rel.replace(os.sep, "/") + "/") + n)
        for n in PAGINA:
            Z.urca(os.path.join(RADACINA, "site_accessinfo", n), f"accessinfo/{n}")
        Z.urca(os.path.join(RADACINA, "site_accessinfo", "hotarari", "index.html"), "accessinfo/hotarari/index.html")   # căutarea în hotărârile din toată țara
        Z.urca(os.path.join(RADACINA, "site_accessinfo", "localitatea-mea", "index.html"), "accessinfo/localitatea-mea/index.html")   # anul localității, misiunile, afișul
        Z.urca(os.path.join(RADACINA, "site_accessinfo", "bani", "index.html"), "accessinfo/bani/index.html")   # banii atrași; datele le scrie finantari.py
        Z.urca(os.path.join(RADACINA, "site_accessinfo", "taxe", "index.html"), "accessinfo/taxe/index.html")   # taxele pe anul viitor; datele le scrie taxe_an.py
        Z.urca(os.path.join(RADACINA, "site_accessinfo", "participa", "index.html"), "accessinfo/participa/index.html")   # ce poți influența acum; datele le scrie propuneri.py
        Z.urca(os.path.join(RADACINA, "site_accessinfo", "invata", "index.html"), "accessinfo/invata/index.html")   # educație civică pe datele localității
        for n in ("index.html", "mesaj.php"):   # cine îl face, cum lucrăm, datele personale, formularul de contact
            Z.urca(os.path.join(RADACINA, "site_accessinfo", "despre", n), f"accessinfo/despre/{n}")
        for n in VERIFICA:   # verificatorul de transparență (accessinfo/verifica/)
            Z.urca(os.path.join(RADACINA, "site_accessinfo", "verifica", n), f"accessinfo/verifica/{n}")
        I.sterge("accessinfo/verifica/fisier.php")   # o oră, la 26.12.2026; locul lui l-a luat descarca.php, care nu răspunde pe web
        for n in ("lansare.php", "index.php", "cauta.php", "misiuni.php", "judet.html", ".htaccess"):   # paginile județelor (accessinfo/judete/, și <județ>.accessinfo.ro)
            Z.urca(os.path.join(RADACINA, "site_accessinfo", "judete", n), f"accessinfo/judete/{n}")
        Z.urca(os.path.join(RADACINA, "surse", "judete", "index.json"), "accessinfo/judete/judete.json")
        Z.urca(os.path.join(RADACINA, "surse", "judete", "consilii-judetene.json"), "accessinfo/judete/consilii.json")
        with open(os.path.join(RADACINA, "surse", "locuri-judete.json"), encoding="utf-8") as f:   # vecinii: știrile „din zonă” din pagina localității
            for j, L in json.load(f).items():
                Z.scrie(f"accessinfo/judete/date/{j}/vecini.json", {s: x[2] for s, x in L.items()})
        with open(os.path.join(RADACINA, "surse", "judete", "index.json"), encoding="utf-8") as f:   # căutarea de pe prima pagină: toate localitățile
            T = []
            for j in json.load(f)["judete"]:
                if j["slug"] != "consilii-judetene":
                    with open(os.path.join(RADACINA, "surse", "judete", j["slug"] + ".json"), encoding="utf-8") as g:
                        T.append([j["slug"], j["nume"], [[u["nume"], u["slug"], u["tip"][0], u.get("alegatori") or 0] for u in json.load(g)["uat"]]])
        Z.scrie("accessinfo/judete/localitati.json", T)
        # datele lui de lucru (cache, limită, corecții), închise pentru web; scanare_lib.php scrie aceeași regulă
        I.scrie("verificator-date/.htaccess", "# verificatorul de transparență: date de lucru, nu se servesc pe web\n<IfModule mod_authz_core.c>\nRequire all denied\n</IfModule>\n"
                "<IfModule !mod_authz_core.c>\nOrder allow,deny\nDeny from all\n</IfModule>\n")
        I.scrie("verificator-date/index.html", "")
        for u in publice:   # oraș trecut de curând pe „public”: setul public se ia din datele deja strânse în intern/uat/
            b, sl = f"accessinfo/uat/{u['slug']}/date", u["slug"]
            if u.get("principal") or I.lista(b):
                continue
            F = [f for f in I.lista(f"intern/uat/{sl}/date") if f in PUBLIC]
            for f in F:
                x = I.json(f"intern/uat/{sl}/date/{f}", None)
                if x is not None:
                    I.scrie(f"{b}/{f}", public_json(f, x) if f in ("indicatori.json", "componenta.json") else x)
            if F:
                m = I.json(f"intern/uat/{sl}/date/fisiere.json", {}) or {}
                I.scrie(f"{b}/fisiere.json", {f: n for f, n in m.items() if f in PUBLIC})
                print("date publice puse pentru", sl, len(F), "fișiere")
        for u in publice:   # stadiul colectării (hotărârile pe ani, de pe cardul orașului): la trecerea pe public nu era copiat
            c = f"uat/{u['slug']}/stare.json"
            if not u.get("principal") and not I.json("accessinfo/" + c, None):
                x = I.json("intern/" + c, None)
                if x:
                    I.scrie("accessinfo/" + c, x)
                    print("stadiul pus pentru", u["slug"])
        publice = [u for u in publice if u.get("principal") or I.lista(f"accessinfo/uat/{u['slug']}/date")]   # doar orașele care au deja date
        I.scrie("accessinfo/uat/index.json", {"uat": publice})
        # monitor.accessinfo.ro e public (18.12.2026): din datele urcate înainte, cât era cu parolă, scoatem ce rămâne intern
        for u in toate:
            if u.get("principal"):
                continue
            b = f"accessinfo/uat/{u['slug']}/date"
            try:
                existente = [os.path.basename(x) for x in I.lista(b)]
            except Exception:   # noqa: BLE001 - orașul n-are încă date pe accessinfo
                continue
            for f in existente:
                if f.endswith(".json") and f not in PUBLIC and f not in PASTRATE:
                    I.sterge(f"{b}/{f}")
            fis = I.json(f"{b}/fisiere.json", None)
            if isinstance(fis, dict):
                I.scrie(f"{b}/fisiere.json", {f: n for f, n in fis.items() if f in PUBLIC})
            for f in ("indicatori.json", "componenta.json"):
                x = I.json(f"{b}/{f}", None)
                if isinstance(x, dict):
                    I.scrie(f"{b}/{f}", public_json(f, x))
        for u in publice:
            Z.scrie(f"accessinfo/{u['slug']}/index.html", pagina_uat(u, publice, v))
        if intern_ai_protejat():   # monitor.accessinfo.ro/intern/: pagina orașelor și monitoarele lor interne
            with open(os.path.join(RADACINA, "site_accessinfo", "index.html"), encoding="utf-8") as f:
                t = f.read()
            t = t.replace('"hotarari/', '"../hotarari/').replace('"invata/', '"../invata/').replace('"localitatea-mea/', '"../localitatea-mea/').replace('"bani/', '"../bani/').replace('"taxe/', '"../taxe/').replace('"participa/', '"../participa/').replace('"assets/', '"../assets/').replace("url(\"assets/", "url(\"../assets/").replace('"verifica/', '"../verifica/').replace('"despre/', '"../despre/')
            t = t.replace("<body>", '<body data-rad="../" data-intern>\n<div style="background:#7a1f1f;color:#fff;padding:6px 16px;font-size:.85rem">'
                          'Versiune internă, cu parolă: monitoarele orașelor au și litigiile. <a href="stadiu/" style="color:#fff">Stadiul citirii: ce avem și ce lipsește</a>&nbsp;&nbsp; <a href="articole/" style="color:#fff">Articole de aprobat</a>&nbsp;&nbsp; <a href="../" style="color:#fff">Varianta publică</a></div>', 1)
            I.scrie(f"{INTERN_AI}/index.html", t)
            for u in toate:
                if not u.get("principal"):
                    Z.scrie(f"{INTERN_AI}/{u['slug']}/index.html", pagina_uat(u, toate, v, intern=True))
            I.scrie(f"{INTERN_AI}/uat/index.json", {"uat": toate})
            with open(os.path.join(RADACINA, "site_accessinfo", "stadiu", "index.html"), encoding="utf-8") as f:   # tabloul de bord al citirii; datele: stadiu_citire.py
                I.scrie(f"{INTERN_AI}/stadiu/index.html", f.read())
            for n in ("index.html", "api.php"):   # aprobarea articolelor scurte (docs/ARTICOLE.md)
                I.urca(os.path.join(RADACINA, "site_accessinfo", "articole", n), f"{INTERN_AI}/articole/{n}")
            print("intern: monitor.accessinfo.ro/intern/ cu", ", ".join(u["slug"] for u in toate if not u.get("principal")))
        else:
            print("::notice::monitor.accessinfo.ro/intern/ nu cere parola: nu urc acolo nimic intern")
        Z.gata()
        print("pagina urcată:", ", ".join(PAGINA), "+ verifica/ + aplicația pentru", ", ".join(u["slug"] for u in publice))
        if copiaza and intern_ai_protejat():   # datele complete din intern/uat/ în monitor.accessinfo.ro/intern/ (cu parolă)
            for slug in I.lista("intern/uat"):
                if "." in slug:
                    continue
                st = I.citeste(f"intern/uat/{slug}/stare.json")
                if st is None:
                    continue
                marimi = {}
                for f in I.lista(f"intern/uat/{slug}/date"):
                    if f.endswith(".json") and f != "fisiere.json":
                        b = I.citeste(f"intern/uat/{slug}/date/{f}")
                        if b is not None:
                            I.scrie(f"{INTERN_AI}/uat/{slug}/date/{f}", b)
                            marimi[f] = len(b)
                I.scrie(f"{INTERN_AI}/uat/{slug}/date/fisiere.json", marimi)
                I.scrie(f"{INTERN_AI}/uat/{slug}/stare.json", st)
                print("copiat:", slug, json.dumps(marimi))
    return 0


if __name__ == "__main__":
    if "--pagina" in sys.argv:
        sys.exit(pagina(copiaza="--copiaza" in sys.argv))
    if len(sys.argv) < 2:
        sys.exit("folosire: python -m monitor_colector.uat_intern <slug> | --pagina [--copiaza]")
    urca(sys.argv[1])
