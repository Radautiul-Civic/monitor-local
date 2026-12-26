"""Ce liste oficiale de proiecte finanțate se pot citi: python tools/sonda_finantari.py ADRESA...
   pagină: legăturile către fișiere și cele care pomenesc un program; .xlsx/.csv/.zip: foile, capul de tabel și câteva rânduri; ckan:CUVINTE = căutare pe data.gov.ro"""
import csv
import io
import re
import sys
import urllib.robotparser
import zipfile
from urllib.parse import quote, urljoin, urlparse

import requests

UA = "MonitorLocal/1.0 (+https://monitor.accessinfo.ro)"
S = requests.Session()
S.headers["User-Agent"] = UA
CUV = re.compile(r"saligny|pnrr|pndl|afm|iluminat|contract|proiect|beneficiar|finant|finanț|lista|list[ăe]|stadiu|date deschise|raport", re.I)
RB = {}
NOI = "https://monitor.accessinfo.ro/verifica/"


class Raspuns:
    def __init__(self, stare, tip, b, url):
        self.status_code, self.headers, self.content, self.url = stare, {"content-type": tip}, b, url
        self.text = b.decode("utf-8", "replace")

    def json(self):
        import json
        return json.loads(self.text)


def ia(u, timeout=90):
    """Site-urile instituțiilor care răspund doar cererilor din România: prin serverul nostru (verifica/scanare.php pentru pagini, fisier.php pentru fișiere)."""
    if not re.search(r"//([\w-]+\.)*(mdlpa|afm|gov|fonduri-ue|cni\.com|mmediu|edu)\.ro(/|$)", u):
        return S.get(u, timeout=timeout)
    if re.search(r"\.(xlsx?|csv|zip|ods|pdf)(\?|$)", u, re.I):
        r = S.get(NOI + "fisier.php", params={"u": u}, timeout=260)
        return Raspuns(r.status_code, r.headers.get("x-tip-sursa") or r.headers.get("content-type", ""), r.content, u)
    j = S.get(NOI + "scanare.php", params={"u": u}, timeout=60).json()
    if j.get("eroare"):
        raise requests.ConnectionError(j["eroare"])
    return Raspuns(j.get("status"), j.get("tip") or "", (j.get("corp") or "").encode(), j.get("url") or u)


def permis(u):
    g = urlparse(u)
    b = f"{g.scheme}://{g.netloc}"
    if b not in RB:
        r = urllib.robotparser.RobotFileParser()
        try:
            x = ia(b + "/robots.txt", 20)
            r.parse(x.text.splitlines() if x.status_code == 200 and "<html" not in x.text[:300].lower() else [])
        except requests.RequestException:
            r.parse([])
        RB[b] = r
    return RB[b].can_fetch(UA, u)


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


def main():
    for u in sys.argv[1:]:
        print("\n##", u)
        try:
            if u.startswith("ckan:"):
                d = ia("https://data.gov.ro/api/3/action/package_search?rows=25&sort=metadata_modified+desc&q=" + quote(u[5:]), timeout=60).json()["result"]
                print("  seturi:", d["count"])
                for p in d["results"]:
                    print("  -", p["title"][:110], "|", (p.get("organization") or {}).get("title", "")[:50], "|", p["metadata_modified"][:10])
                    for r in p["resources"][:6]:
                        print("       ", r.get("format"), r["url"][:200])
                continue
            if not permis(u):
                print("  robots.txt nu permite")
                continue
            r = ia(u)
            t = r.headers.get("content-type", "")
            print("  ", r.status_code, t, len(r.content), r.url if r.url != u else "")
            b = r.content
            if b[:2] == b"PK" and (u.lower().endswith("xlsx") or "sheet" in t):
                tabel(b, u)
            elif b[:2] == b"PK":
                for n in zipfile.ZipFile(io.BytesIO(b)).namelist()[:20]:
                    print("   zip:", n)
            elif "csv" in t or u.lower().endswith(".csv"):
                x = b.decode("utf-8", "replace").splitlines()
                print("   rânduri:", len(x))
                for q in list(csv.reader(x[:4], delimiter=";" if x[0].count(";") > x[0].count(",") else ",")):
                    print("     ", " | ".join(c[:40] for c in q))
            elif "html" in t:
                h = r.text
                print("   titlu:", (re.search(r"<title>(.*?)</title>", h, re.S | re.I) or [0, "-"])[1].strip()[:120], "| scripturi:", h.count("<script"))
                V = set()
                for a, x in re.findall(r"<a[^>]+href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", h, re.S | re.I):
                    x = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
                    a = urljoin(r.url, a)
                    if a not in V and (re.search(r"\.(xlsx?|csv|zip|ods|pdf)(\?|$)", a, re.I) or CUV.search(x + " " + a)):
                        V.add(a)
                        if len(V) < 90:
                            print("   ", x[:110], "->", a[:210])
                print("    apeluri de date:", sorted(set(re.findall(r"[\"'](/?(?:https?://[^\"']+/)?api/[^\"' ]{3,90})[\"']", h)))[:15])
        except Exception as e:   # noqa: BLE001
            print("   eroare:", type(e).__name__, str(e)[:160])


if __name__ == "__main__":
    main()
