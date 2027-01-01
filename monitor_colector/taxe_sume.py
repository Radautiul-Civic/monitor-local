"""Comparatorul de taxe: nivelurile din hotărârile anuale despre impozite și taxe locale, citite din documentul primăriei (fără model de limbaj, doar reguli).

    python -m monitor_colector.taxe_sume inventar            # câte hotărâri avem pentru fiecare an
    python -m monitor_colector.taxe_sume texte --parte 1/8   # textele, pentru lucrul la cititor (se criptează în flux)
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import urljoin, urlparse

from . import national as N
from . import taxe_an as T
from .documents import din_pagina, text_office
from .subiecte import OCR, R_ROBOT, Cititor, Refuz

AZI = date.today().isoformat()
ANI = range(2020, 2028)
MAX_PAG = 70


def documente(H, P, an):
    """Hotărârea anuală pentru taxele anului `an`: [[data, nr, fel, url, titlu]], cea de bază întâi. Doar cele votate; proiectele nu sunt taxe în vigoare."""
    x = T.localitate(H, P, an, min(AZI, f"{an}-04-30"))
    if x["s"] not in ("votat", "posibil"):
        return []
    L = [[h[0], h[1], h[2], h[5], h[4], x["s"]] for h in x["h"] if h[5]]
    return sorted(L, key=lambda h: h[2] != "n")


def judetul(I, j):
    """{slug: (rândul din județ, hotărârile, proiectele)}"""
    J, out = I.json(f"accessinfo/judete/date/{j}/judet.json", None) or {"uat": []}, {}
    for u in J["uat"]:
        H, P = [], []
        if u.get("inrolat"):
            b = "date" if u["inrolat"] == "radauti" else f"accessinfo/uat/{u['inrolat']}/date"
            H, P = T._randuri(I.json(f"{b}/liste.json", None) or {})
        if not H and u.get("hcl"):
            r = I.json(f"accessinfo/judete/date/{j}/loc/{u['slug']}.json", None) or {}
            H, P = r.get("hcl") or [], r.get("proiecte") or []
        if H:
            out[u["slug"]] = (u, [h for h in H if h[1]], P)
    return out


def _judetele():
    with open(os.path.join(N.JUDETE, "index.json"), encoding="utf-8") as f:
        return [x["slug"] for x in json.load(f)["judete"] if not x.get("consilii")]


def lista(judete):
    """[(județ, slug, nume, tip, an, documente)] pentru toți anii."""
    from .intern_ftp import Intern

    def unul(j):
        with Intern() as I:
            return [(j, s, u["nume"], u.get("tip"), an, D) for s, (u, H, P) in judetul(I, j).items() for an in ANI for D in [documente(H, P, an)] if D]
    with ThreadPoolExecutor(3) as ex:
        return [x for L in ex.map(unul, judete) for x in L]


class Documente(Cititor):
    def fisier(self, b, d, n):
        f = os.path.join(d, f"d{n}")
        if b"%PDF" in b[:1024]:
            return f + ".pdf"
        if b[:2] == b"PK":
            return f + (".odt" if b"opendocument.text" in b[:200] else ".xlsx" if b"xl/workbook" in b else ".docx")
        if b[:4] == b"\xd0\xcf\x11\xe0":
            return f + ".doc"
        return f + ".html" if b"<" in b[:300] else None

    def intreg(self, url, adanc=True):
        """(textul întreg, cum s-a citit). Scanările trec prin recunoaștere, pagină cu pagină, cu coloanele păstrate."""
        b = self.ia(url)
        with tempfile.TemporaryDirectory() as d:
            f = self.fisier(b, d, 0)
            if not f or f.endswith(".xlsx"):
                return "", "format"
            with open(f, "wb") as g:
                g.write(b)
            if f.endswith(".html"):
                if R_ROBOT.search(b[:20000]):
                    raise Refuz("verificare anti-robot")
                doc, t = din_pagina(f, url)
                if doc and adanc:
                    return self.intreg(urljoin(url, doc), False)
                return t or "", "pagina"
            if not f.endswith(".pdf"):
                return text_office(f) or "", "office"
            t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", f, "-"], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
            P = t.split("\f")
            slabe = [i + 1 for i, p in enumerate(P[:-1] if len(P) > 1 else P) if sum(c.isalpha() for c in p) < 120]
            if not slabe:
                return t, "text"
            if len(slabe) > MAX_PAG:
                return t, "prea lung"
            for i in slabe:
                P[i - 1] = self.pagina(f, i, d)
            return "\f".join(P), "scan" if len(slabe) > len(P) / 2 else "amestec"

    @staticmethod
    def pagina(f, i, d):
        p = os.path.join(d, f"p{i}")
        with OCR:
            try:
                subprocess.run(["pdftoppm", "-r", "200", "-gray", "-f", str(i), "-l", str(i), "-singlefile", "-png", f, p], check=True, capture_output=True, timeout=90)
                return subprocess.run(["tesseract", p + ".png", "stdout", "-l", "ron", "--psm", "6", "-c", "preserve_interword_spaces=1"], check=True, capture_output=True, text=True,
                                      errors="replace", timeout=150, env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout
            except (subprocess.SubprocessError, OSError):
                return ""
            finally:
                if os.path.exists(p + ".png"):
                    os.remove(p + ".png")


def inventar():
    L = lista(_judetele())
    ani, tip, gazde, loc = {}, {}, {}, {}
    for j, s, n, t, an, D in L:
        k = (an, D[0][5])
        ani[k] = ani.get(k, 0) + 1
        tip[(an, t)] = tip.get((an, t), 0) + 1
        loc.setdefault((j, s), []).append(an)
        if an >= 2026:
            h = urlparse(D[0][3]).hostname
            gazde[h] = gazde.get(h, 0) + 1
    for k in sorted(ani):
        print("an", *k, ani[k])
    for k in sorted(tip, key=str):
        print("tip", *k, tip[k])
    print("localități:", len(loc), "| cu 2026 și 2027:", sum({2026, 2027} <= set(a) for a in loc.values()), "| cu cel puțin 4 ani:", sum(len(a) >= 4 for a in loc.values()))
    print("gazde:", sorted(gazde.items(), key=lambda x: -x[1])[:25])


def texte(parte, minute, ani, cate=None, iesire="/tmp/texte"):
    k, n = (int(x) for x in parte.split("/"))
    L = [x for x in lista(_judetele()[k - 1::n]) if x[4] in ani]
    os.makedirs(iesire, exist_ok=True)
    pana, cifre = time.time() + minute * 60, {}
    pe = {}
    for x in L:
        pe.setdefault(x[:2], []).append(x)
    K = sorted(pe)[:cate] if cate else sorted(pe)

    def una(kk):
        C = Documente()
        for j, s, nume, tip, an, D in sorted(pe[kk], key=lambda x: -x[4]):
            if time.time() > pana:
                return
            out = []
            for zi, nr, fel, url, titlu, st in D[:2]:
                try:
                    t, cum = C.intreg(url)
                except Refuz as e:
                    cifre["refuz"] = cifre.get("refuz", 0) + 1
                    print(f"{j}/{s} refuz: {e}", flush=True)
                    return
                except Exception as e:   # noqa: BLE001
                    t, cum = "", type(e).__name__
                cifre[cum] = cifre.get(cum, 0) + 1
                out.append({"zi": zi, "nr": nr, "fel": fel, "url": url, "titlu": titlu, "stare": st, "cum": cum, "text": t})
            with open(os.path.join(iesire, f"{j}__{s}__{an}.json"), "w", encoding="utf-8") as f:
                json.dump({"j": j, "s": s, "nume": nume, "tip": tip, "an": an, "doc": out}, f, ensure_ascii=False)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(una, K))
    print(len(K), "localități,", len(os.listdir(iesire)), "hotărâri anuale;", cifre)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ce", choices=("inventar", "texte"))
    ap.add_argument("--parte", default="1/1")
    ap.add_argument("--minute", type=float, default=60)
    ap.add_argument("--ani", default="2026 2027")
    ap.add_argument("--cate", type=int)
    a = ap.parse_args()
    if a.ce == "inventar":
        inventar()
    else:
        texte(a.parte, a.minute, {int(x) for x in a.ani.split()}, a.cate)
