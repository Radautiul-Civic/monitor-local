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
  python -m monitor_colector.uat_intern --pagina [--copiaza]   # pagina accessinfo; --copiaza: intern/uat -> accessinfo/uat
"""
import json
import os
import sqlite3
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from . import config

ACCESSINFO_URL = os.environ.get("ACCESSINFO_URL", "https://monitor.accessinfo.ro/")
RADACINA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINA = ("index.html", "date.php")   # niciodată .htaccess: acolo stă parola pusă din cPanel

MAX = 40 * 1024 * 1024
NU = {"monitor.sqlite"}


def stare(db_path, slug):
    s = {"slug": slug, "actualizat": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if not os.path.exists(db_path):
        return s
    c = sqlite3.connect(db_path)
    q = lambda sql: c.execute(sql).fetchall()   # noqa: E731
    try:
        s["hcl_pe_ani"] = {str(a): n for a, n in q("SELECT year, count(*) FROM hcl GROUP BY year ORDER BY year")}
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


def protejat(url=ACCESSINFO_URL):
    """True doar dacă adresa cere autentificare (HTTP 401)."""
    try:
        r = urlopen(Request(url, headers={"User-Agent": "MonitorLocal-publicare"}), timeout=30)
        print(f"::warning::{url} răspunde HTTP {r.status} fără parolă; nu urc nimic acolo", flush=True)
        return False
    except HTTPError as e:
        return e.code == 401
    except Exception as e:
        print(f"::warning::nu pot verifica {url}: {e}", flush=True)
        return False


def urca(slug, data_dir=None, db_path=None):
    from .intern_ftp import Intern
    data_dir = data_dir or config.DATA_DIR
    db_path = db_path or config.DB_PATH
    st = stare(db_path, slug)
    dosare = ["intern/uat"] + (["accessinfo/uat"] if protejat() else [])
    fisiere = [f for f in sorted(os.listdir(data_dir)) if f not in NU and f.endswith(".json")
               and os.path.isfile(os.path.join(data_dir, f)) and os.path.getsize(os.path.join(data_dir, f)) <= MAX]
    st["fisiere"] = len(fisiere)
    reg = os.path.join(RADACINA, "surse", "uat", "uat.json")
    with Intern() as I:
        for d in dosare:
            for f in fisiere:
                I.urca(os.path.join(data_dir, f), f"{d}/{slug}/date/{f}")
            I.scrie(f"{d}/{slug}/stare.json", st)
            if os.path.exists(reg):   # lista UAT-urilor înrolate, pentru selector
                I.urca(reg, f"{d}/index.json")
    st["dosare"] = dosare
    print(json.dumps(st, ensure_ascii=False))
    return st


def pagina(copiaza=False):
    """Pagina monitor.accessinfo.ro (site_accessinfo/) și, la cerere, datele deja urcate în intern/uat/."""
    if not protejat():
        print("::error::monitor.accessinfo.ro nu cere parola; nu urc nimic (UAT-urile sunt deocamdată doar interne)")
        return 1
    from .intern_ftp import Intern
    with Intern() as I:
        for n in PAGINA:
            I.urca(os.path.join(RADACINA, "site_accessinfo", n), f"accessinfo/{n}")
        reg = os.path.join(RADACINA, "surse", "uat", "uat.json")
        I.urca(reg, "accessinfo/uat/index.json")
        print("pagina urcată:", ", ".join(PAGINA))
        if copiaza:
            for slug in I.lista("intern/uat"):
                if "." in slug:
                    continue
                st = I.citeste(f"intern/uat/{slug}/stare.json")
                if st is None:
                    continue
                for f in I.lista(f"intern/uat/{slug}/date"):
                    if f.endswith(".json"):
                        b = I.citeste(f"intern/uat/{slug}/date/{f}")
                        if b is not None:
                            I.scrie(f"accessinfo/uat/{slug}/date/{f}", b)
                I.scrie(f"accessinfo/uat/{slug}/stare.json", st)
                print("copiat:", slug)
    return 0


if __name__ == "__main__":
    if "--pagina" in sys.argv:
        sys.exit(pagina(copiaza="--copiaza" in sys.argv))
    if len(sys.argv) < 2:
        sys.exit("folosire: python -m monitor_colector.uat_intern <slug> | --pagina [--copiaza]")
    urca(sys.argv[1])
