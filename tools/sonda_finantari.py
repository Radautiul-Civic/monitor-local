"""Ce liste oficiale de proiecte finanțate se pot citi: python tools/sonda_finantari.py ADRESA...
   pagină: legăturile către fișiere și cele care pomenesc un program; .xlsx/.csv/.zip: foile, capul de tabel și câteva rânduri; ckan:CUVINTE = căutare pe data.gov.ro"""
import csv
import io
import json
import os
import re
import sys
import zipfile
from urllib.parse import quote, urljoin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from monitor_colector.finantari import adu  # noqa: E402

CUV = re.compile(r"saligny|pnrr|pndl|afm|iluminat|contract|proiect|beneficiar|finant|finanț|lista|list[ăe]|stadiu|date deschise|raport", re.I)
def tabel(b, nume):
    import openpyxl
    w = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
    for f in w.worksheets:
        R = []
        n = 0
        for r in f.iter_rows(values_only=True):
            if any(c is not None for c in r):
                n += 1
                if len(R) < 9:
                    R.append([str(c)[:44] for c in r if c is not None][:22])
        print("  foaia", repr(f.title), "rânduri:", n)
        for r in R:
            print("     ", " | ".join(r))


def forma(d, nume="", nivel=0):
    """Structura unui JSON: cheile, lungimile și câte două rânduri de exemplu din liste."""
    pre = "   " + "  " * nivel
    if isinstance(d, dict):
        s = {k: v for k, v in d.items() if not isinstance(v, (dict, list))}
        if s:
            print(pre, nume, json.dumps(s, ensure_ascii=False)[:900])
        for k, v in list(d.items())[:14]:
            if isinstance(v, (dict, list)) and nivel < 5:
                forma(v, k, nivel + 1)
    elif isinstance(d, list):
        print(pre, nume, "listă:", len(d))
        for x in d[:2] if nivel else d[:3]:
            if isinstance(x, (dict, list)):
                forma(x, "-", nivel + 1)
            else:
                print(pre, "  ", str(x)[:200])


def main():
    ADR = {u: "https://data.gov.ro/api/3/action/package_search?rows=25&sort=metadata_modified+desc&q=" + quote(u[5:]) if u.startswith("ckan:") else u for u in sys.argv[1:]}
    D = adu(ADR.values())
    for u, adr in ADR.items():
        stare, t, b = D[adr]
        print("\n##", u)
        print("  ", stare, t, len(b or b""))
        if not b:
            continue
        try:
            if u.startswith("ckan:"):
                d = json.loads(b)["result"]
                print("  seturi:", d["count"])
                for p in d["results"]:
                    print("  -", p["title"][:110], "|", (p.get("organization") or {}).get("title", "")[:50], "|", p["metadata_modified"][:10])
                    for r in p["resources"][-8:]:
                        print("       ", r.get("format"), r["url"][:260])
            elif b[:2] == b"PK" and ("sheet" in t or re.search(r"xlsx", u, re.I)):
                tabel(b, u)
            elif b[:2] == b"PK":
                for n in zipfile.ZipFile(io.BytesIO(b)).namelist()[:20]:
                    print("   zip:", n)
            elif b[:4] == b"%PDF":
                import pdfplumber
                with pdfplumber.open(io.BytesIO(b)) as P:
                    print("   pagini:", len(P.pages))
                    if os.environ.get("CAUTA"):   # locurile dintr-un ghid unde scrie cine poate cere banii
                        tot = re.sub(r"\s+", " ", " ".join((pg.extract_text() or "") for pg in P.pages))
                        for m in list(re.finditer(os.environ["CAUTA"], tot, re.I))[:9]:
                            print("     >", tot[max(0, m.start() - 160):m.end() + 420])
                        continue
                    for pg in P.pages[:2]:
                        print("\n".join("     | " + x[:230] for x in (pg.extract_text() or "(fără text)").splitlines()[:28]))
            elif b[:4] == b"\xd0\xcf\x11\xe0":
                import xlrd
                w = xlrd.open_workbook(file_contents=b)
                for f in w.sheets():
                    print("  foaia", repr(f.name), "rânduri:", f.nrows)
                    for i in range(min(f.nrows, 9)):
                        print("     ", " | ".join(str(c)[:44] for c in f.row_values(i) if c not in ("", None)))
            elif b[:2] == b"\x1f\x8b" or b.lstrip()[:1] in (b"{", b"["):
                import gzip
                d = json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
                forma(d)
            elif "csv" in t or u.lower().endswith(".csv"):
                x = b.decode("utf-8", "replace").splitlines()
                print("   rânduri:", len(x))
                for q in list(csv.reader(x[:4], delimiter=";" if x[0].count(";") > x[0].count(",") else ",")):
                    print("     ", " | ".join(c[:40] for c in q))
            else:
                h = b.decode("utf-8", "replace")
                print("   titlu:", (re.search(r"<title>(.*?)</title>", h, re.S | re.I) or [0, "-"])[1].strip()[:120], "| scripturi:", h.count("<script"))
                V = set()
                for a, x in re.findall(r"<a[^>]+href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", h, re.S | re.I):
                    x = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
                    a = urljoin(adr, a)
                    if a not in V and (re.search(r"\.(xlsx?|csv|zip|ods|pdf)(\?|$)", a, re.I) or CUV.search(x + " " + a)):
                        V.add(a)
                        if len(V) < 90:
                            print("   ", x[:110], "->", a[:210])
                print("    scripturi:", re.findall(r"<script[^>]+src=[\"']([^\"']+)", h)[-12:])
                print("    cadre:", re.findall(r"<iframe[^>]+src=[\"']([^\"']+)", h)[:6])
                print("    date:", sorted(set(re.findall(r"[\"'(]([^\"'() ]{3,140}\.(?:json|geojson|csv|xlsx)[^\"'() ]{0,30})[\"')]", h)))[:20], sorted(set(re.findall(r"[\"'](/?(?:https?://[^\"']+/)?(?:api|wp-json)/[^\"' ]{3,120})[\"']", h)))[:15])
        except Exception as e:   # noqa: BLE001
            print("   eroare:", type(e).__name__, str(e)[:160])


if __name__ == "__main__":
    main()
