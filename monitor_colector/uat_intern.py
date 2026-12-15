"""Datele unui UAT din pilot (alte municipii decât Rădăuți), urcate în zona internă, ca să se vadă în panou.

Fiecare UAT colectat de fluxul „Colectare alte municipii” are folderul lui de date (MC_DATA_DIR). Fișierele JSON de
la rădăcina lui (indicatori, liste, ședințe, noutăți etc.) se urcă la intern/uat/<slug>/date/, plus o fișă a
stadiului colectării (intern/uat/<slug>/stare.json: câte hotărâri pe ani, câte documente, câte au textul extras).
Panoul intern are un selector de UAT care citește de acolo. Nimic nu ajunge pe site-ul public.

  python -m monitor_colector.uat_intern <slug>
"""
import json
import os
import sqlite3
import sys
import time

from . import config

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


def urca(slug, data_dir=None, db_path=None):
    from .intern_ftp import Intern
    data_dir = data_dir or config.DATA_DIR
    db_path = db_path or config.DB_PATH
    st = stare(db_path, slug)
    n = 0
    with Intern() as I:
        for f in sorted(os.listdir(data_dir)):
            p = os.path.join(data_dir, f)
            if f in NU or not f.endswith(".json") or not os.path.isfile(p) or os.path.getsize(p) > MAX:
                continue
            I.urca(p, f"intern/uat/{slug}/date/{f}")
            n += 1
        st["fisiere"] = n
        I.scrie(f"intern/uat/{slug}/stare.json", st)
        reg = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "uat", "uat.json")
        if os.path.exists(reg):   # lista UAT-urilor înrolate, pentru selectorul din panou
            I.urca(reg, "intern/uat/index.json")
    print(json.dumps(st, ensure_ascii=False))
    return st


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("folosire: python -m monitor_colector.uat_intern <slug>")
    urca(sys.argv[1])
