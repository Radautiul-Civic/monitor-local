"""Cum arată registrele de urbanism ale unui oraș: capul de tabel și forma rândurilor, fără conținut (jurnalul e public).

  python tools/proba_registre.py <slug> [slug ...]
"""
import io
import os
import re
import sys

import pdfplumber

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector import cititor, urbanism   # noqa: E402
from monitor_colector.national import Sesiune   # noqa: E402


def masca(x):
    return re.sub(r"\d", "9", re.sub(r"[^\W\d_]", "x", " ".join((x or "").split())))[:45]


for slug in sys.argv[1:]:
    c = cititor.configuratii()[slug]
    ses = Sesiune(delay=c.get("pauza", 0.6))
    for sect in c["sectiuni"]:
        if sect["sursa"] not in ("cu", "ac"):
            continue
        D = cititor.wordpress(ses, sect, c["baza"]) if sect.get("wp") else cititor.pagini(ses, dict(sect, max=min(sect.get("max", 60), 12)), set())
        print("=====", slug, sect["sursa"], len(D), "documente")
        for d in (D[:2] + D[len(D) // 2:len(D) // 2 + 1] + D[-1:]):
            print("--", d["titlu"][:90], "|", d.get("data"), "|", d["url"][-90:])
            try:
                b = ses.s.get(d["url"], timeout=60).content
                with open("/tmp/r.pdf", "wb") as f:
                    f.write(b)
                with pdfplumber.open(io.BytesIO(b)) as pdf:
                    T = pdf.pages[0].extract_tables()
                    print("   pagini", len(pdf.pages), "caractere", len(pdf.pages[0].extract_text() or ""), "tabele", len(T), "format", urbanism.parse_pdf("/tmp/r.pdf")[0])
                    for r in (T[0] if T else [])[:6]:
                        n = urbanism._n(" ".join(x or "" for x in r))
                        antet = bool(re.search(r"nr\. ?crt|solicitant|beneficiar|adresa|denumire", n))
                        print("    ", "ANTET" if antet else "rând ", [" ".join((x or "").split())[:45] if antet else masca(x) for x in r])
            except Exception as e:   # noqa: BLE001
                print("   ", type(e).__name__, str(e)[:120])
