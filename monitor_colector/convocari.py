"""Convocările Consiliului Local, verificate la fiecare jumătate de oră (zona internă).

Colectarea zilnică rulează o dată pe zi, iar GitHub o pornește uneori cu ore de întârziere. Ședințele convocate de îndată
se anunță cu o zi sau cu câteva ore înainte: pe 10.12.2026, dispoziția de convocare a apărut pe site în dimineața ședinței
(postarea poartă data din ziua precedentă, dar PDF-ul a fost urcat la 08:39 și postarea modificată la 08:41).

De aceea, fluxul „Convocări” întreabă API-ul WordPress al primăriei după postările din registrul dispozițiilor
modificate în ultimele zile. Pentru fiecare convocare nouă (sau modificată) descarcă PDF-ul, îi scoate textul (OCR dacă
e scanat), citește ordinea de zi și scrie totul în intern/date/convocari.json. Panoul intern o arată la „Ședințe” și la
„De făcut” până intră în datele colectării zilnice.

Pentru fiecare convocare se păstrează și momentul în care am văzut-o prima dată pe site („vazut_la”) și data reală a
modificării postării („modificat”), ca să se poată spune când a fost publicată, nu doar ce dată poartă.

  python -m monitor_colector.convocari verifica      # doar API-ul (rapid); scrie convocari-noi.json dacă e ceva de făcut
  python -m monitor_colector.convocari proceseaza    # descarcă PDF-urile, OCR, ordinea de zi, scrie în zona internă
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone

import requests

from . import config
from .cetateni import clean_title, ordinea_de_zi, parse_convocare

FISIER = "intern/date/convocari.json"
NOI = "convocari-noi.json"
CATEGORIE = int(os.environ.get("MC_CATEGORIE_DISPOZITII", "53"))   # registrul dispozițiilor primarului
ZILE = 5


def acum():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sesiune():
    s = requests.Session()
    s.headers["User-Agent"] = config.USER_AGENT
    return s


def postari(s, zile=ZILE, baza=config.BASE_URL):
    """Postările din registrul dispozițiilor modificate în ultimele `zile` zile (data modificării, nu cea afișată:
    primăria pune uneori pe postare o dată anterioară publicării)."""
    dupa = (datetime.now(timezone.utc) - timedelta(days=zile)).strftime("%Y-%m-%dT%H:%M:%S")
    r = s.get(f"{baza}/wp-json/wp/v2/posts", params={"categories": CATEGORIE, "modified_after": dupa, "per_page": 50,
                                                    "_fields": "id,date,modified,modified_gmt,title,link,content"}, timeout=60)
    r.raise_for_status()
    return r.json()


def pdf_din(html):
    """Linkurile PDF din conținutul postării, fără dubluri, în ordinea apariției."""
    out = []
    for u in re.findall(r'(?:href|data)="([^"]+\.pdf)"', html or "", flags=re.I):
        u = u.replace("\\/", "/")
        if u not in out:
            out.append(u)
    return out


def de_facut(posts, stare, azi):
    """Convocările care trebuie (re)procesate: noi sau cu postarea modificată de la ultima procesare.
    Ședințele de acum mai mult de 2 zile nu mai contează aici: le are colectarea zilnică."""
    out = []
    for p in posts:
        titlu = clean_title((p.get("title") or {}).get("rendered") or "")
        c = parse_convocare(titlu)
        if not c or not c.get("data") or c["data"] < (azi - timedelta(days=2)).isoformat():
            continue
        vechi = stare.get(str(p["id"])) or {}
        if vechi.get("modificat") == p.get("modified") and vechi.get("ordinea_de_zi"):
            continue
        out.append({"wp_id": p["id"], "titlu": titlu, "pagina": p.get("link"), "postat": p.get("date"), "modificat": p.get("modified"),
                    "pdf": pdf_din((p.get("content") or {}).get("rendered")), **c})
    return out


def text_pdf(s, url):
    """Textul PDF-ului: stratul de text, sau OCR dacă e scanat."""
    with tempfile.TemporaryDirectory() as tmp:
        f = os.path.join(tmp, "d.pdf")
        r = s.get(url, timeout=120)
        r.raise_for_status()
        with open(f, "wb") as o:
            o.write(r.content)
        t = subprocess.run(["pdftotext", "-layout", f, "-"], capture_output=True, text=True).stdout
        if len(re.findall(r"\w{3,}", t)) >= 60:
            return t, "text"
        from .documents import ocr_pdf
        return ocr_pdf(f), "ocr"


def proceseaza(s, lista, stare):
    """Completează stare[wp_id] cu ordinea de zi; întoarce câte au fost procesate."""
    n = 0
    for c in lista:
        vechi = stare.get(str(c["wp_id"])) or {}
        rec = dict(vechi, **{k: v for k, v in c.items() if k != "pdf"})
        rec["pdf"] = c["pdf"][-1] if c["pdf"] else vechi.get("pdf")   # ultima variantă urcată (ex. „...-1.pdf”)
        rec.setdefault("vazut_la", acum())
        rec["procesat_la"] = acum()
        if rec.get("pdf"):
            try:
                t, fel = text_pdf(s, rec["pdf"])
                rec["ordinea_de_zi"] = ordinea_de_zi(t)
                rec["text_din"] = fel
                if not rec["ordinea_de_zi"]:   # documentul e public: fragmentul în jurnal ajută la reglarea citirii
                    print(f"fără puncte ({fel}, {len(t)} caractere); fragment:\n{t[:2500]}", flush=True)
                rec.pop("eroare", None)
            except Exception as e:   # noqa: BLE001 - o convocare care nu se citește nu le oprește pe celelalte
                rec["eroare"] = str(e)[:300]
        stare[str(c["wp_id"])] = rec
        n += 1
        print(f"{rec['data']} {rec.get('ora') or ''} {rec.get('tip') or ''}: {len(rec.get('ordinea_de_zi') or [])} puncte"
              f" (postată cu data {rec.get('postat')}, modificată {rec.get('modificat')}; pdf: {rec.get('pdf')})"
              + (f"; eroare: {rec['eroare']}" if rec.get("eroare") else ""), flush=True)
    return n


def _intern():
    from .intern_ftp import Intern
    return Intern()


def _ftp(fn, incercari=3, pauza=30):
    """FTP-ul hostingului mai are pauze (10.12.2026: mai multe conexiuni expirate într-o oră): reîncercăm."""
    for i in range(incercari):
        try:
            with _intern() as I:
                return fn(I)
        except Exception as e:   # noqa: BLE001
            if i == incercari - 1:
                raise
            print(f"::warning::FTP: {e}; reîncerc în {pauza} s", flush=True)
            time.sleep(pauza)


def main(argv=None):
    a = (argv if argv is not None else sys.argv[1:]) or ["verifica"]
    s = _sesiune()
    azi = datetime.now(timezone.utc).date()
    if a[0] == "verifica":
        try:
            stare = _ftp(lambda I: I.json(FISIER, {})) or {}
        except Exception as e:   # noqa: BLE001 - hostingul nu răspunde: încercăm la rularea următoare, fără e-mail de eroare
            print(f"::warning::zona internă nu răspunde ({e}); verificarea se reia peste o jumătate de oră")
            return 0
        try:
            P = postari(s)
        except (ValueError, requests.RequestException) as e:   # site-ul primăriei a dat o pagină anti-bot sau nu răspunde
            print(f"::warning::site-ul primăriei n-a dat lista postărilor ({e}); verificarea se reia peste o jumătate de oră")
            return 0
        lista = de_facut(P, stare, azi)
        with open(NOI, "w", encoding="utf-8") as f:
            json.dump(lista, f, ensure_ascii=False)
        print(f"convocări de procesat: {len(lista)}")
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a") as f:
                f.write(f"nou={'da' if lista else 'nu'}\n")
        return 0
    if a[0] == "proceseaza":
        lista = json.load(open(NOI, encoding="utf-8")) if os.path.exists(NOI) else de_facut(postari(s), {}, azi)
        stare = _ftp(lambda I: I.json(FISIER, {})) or {}
        n = proceseaza(s, lista, stare)
        stare = {k: v for k, v in stare.items() if (v.get("data") or "") >= (azi - timedelta(days=60)).isoformat()}
        _ftp(lambda I: I.scrie(FISIER, stare))
        print(f"procesate: {n}; în evidență: {len(stare)}")
        return 0
    sys.exit("folosire: python -m monitor_colector.convocari verifica|proceseaza")


if __name__ == "__main__":
    sys.exit(main())
