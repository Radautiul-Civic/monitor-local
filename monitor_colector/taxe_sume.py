"""Comparatorul de taxe: nivelurile din hotărârile anuale despre impozite și taxe locale, citite din documentul primăriei (fără model de limbaj, doar reguli).

    python -m monitor_colector.taxe_sume inventar            # câte hotărâri avem pentru fiecare an
    python -m monitor_colector.taxe_sume texte --parte 1/8   # textele, pentru lucrul la cititor (se criptează în flux)
"""
import argparse
import hashlib
import html as H
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import unquote, urljoin, urlparse

from . import national as N
from . import taxe_an as T
from .documents import din_pagina, text_office
from .parse import norm
from .registre import _tabel, rand_regista
from .subiecte import OCR, Cititor, Refuz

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
            m = I.json(f"{b}/liste.json", None) or {}
            H, P = T._randuri(dict(m, hcl=[dict(h, pagina=h.get("pdf") or h.get("pagina")) for h in m.get("hcl") or []]))   # documentul, nu pagina cu lista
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


R_ROMANA = re.compile(r"\b(?:de|si|pentru|lei|sau|din|care|la|in|cu|pe|prin|art|nr|mp|taxa|alin|impozit\w*)\b")


def limpede(t):
    """Cât din text sunt cuvinte românești obișnuite: o pagină întoarsă dă aproape zero."""
    return len(R_ROMANA.findall(norm(t))) / max(8, len(t.split()))


def e_verificare(h):
    """Pagina e o verificare anti-robot, nu a primăriei? Un formular cu captcha într-o pagină obișnuită nu e o verificare."""
    n = len(re.findall(r"<a\s[^>]*href", h, re.I))
    return bool(re.search(r"imunify|one moment, please|just a moment|checking your browser|bot protection", h[:20000], re.I) and n < 8 or re.search("captcha", h[:20000], re.I) and n < 3)


NUME = {}   # adresa documentului: numele fișierului și textul legăturii


def nume_pagina(url, nr):
    """Pagina e a unei singure hotărâri? Adresa ei are numărul, vorbește despre taxe ori duce la un articol anume."""
    u = norm(unquote(url))
    return nr is None or bool(re.search(rf"(?<!\d)0*{nr}(?!\d)|impoz|tax|[?&](?:p|id)=\w|get-file", u))


def documentele_paginii(h, url, nr=None):
    """Documentele dintr-o pagină a hotărârii: hotărârea și anexele ei, fără proiect, referat sau raport. O listă cu multe hotărâri dă doar
    documentele care poartă numărul cerut; fără el nu se alege nimic, ca să nu se citească taxele altui an."""
    if len(h) < 3000 and "window.location" in h:   # emitent.ro: pagina doar trimite mai departe, la document
        L = re.findall(r"""https?://[^"'\s=]+\.(?:pdf|docx?|odt)(?=["'])""", h, re.I)
        if L:
            return L[:1]
    h = re.sub(r"(?is)<!--.*?-->|<(script|style|noscript|svg|nav|header|footer|form|aside)\b.*?</\1>", " ", h)
    L = [(a, re.sub(r"<[^>]+>", " ", x)) for a, x in re.findall(r"""(?is)<a\b[^>]*href=["']([^"']+)["'][^>]*>(.*?)</a>""", h)]
    L += [(a, "") for a in re.findall(r"""(?is)<(?:iframe|embed|object)\b[^>]*(?:src|data)=["']([^"']+)["']""", h)]
    bune, altele = [], []
    for a, x in L:
        a = H.unescape(a).strip()
        m = re.search(r"[?&](?:url|file|src)=(https?[^&]+)", a)
        u = urljoin(url, unquote(m.group(1)) if m else a)
        n = norm(unquote(u.split("/")[-1]) + " " + x)
        if not u.startswith("http") or not (N.DOC.search(u) or re.search(r"\bdescarca\b|\bdownload\b", n)) or u in bune + altele or re.search(r"proiect|referat|raport|expunere|anunt|convocator|proces.verbal", n) and not re.search(r"\bhcl\b", n):
            continue
        NUME[u] = n
        (bune if re.search(r"hcl|hotar|\bhot\b|anex|tax|impoz|\bitl\b", n) else altele).append(u)
    if len(bune) > 6 or not nume_pagina(url, nr):
        r = re.compile(rf"(?<!\d)0*{nr}(?!\d)") if nr else None
        return [u for u in bune if r and r.search(NUME.get(u, ""))][:4]
    return bune or altele[:2]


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

    def regista(self, url):
        """Registrul regista.ro: documentul are o adresă doar în rândul lui din tabel („Descarcă”), valabilă cât e deschis tabelul."""
        baza, nr, an = re.match(r"(.*)#hcl-(\d+)-(\d+)$", url).groups()
        h = self.ia(baza).decode("utf-8", "replace")
        col = [c for c in re.findall(r'"data"\s*:\s*"([^"]*)"', h.split("var columns", 1)[-1])][:8]
        for start in range(0, 1500, 100):
            j = _tabel(self.ses, baza, col, start, 100)
            for r in j.get("data") or []:
                x = rand_regista(r, baza, AZI, N.hotarare)
                m = re.search(r'href="([^"]*download[^"]*)"', str(r.get("5") or "")) or re.search(r'href="([^"]*download[^"]*)"', json.dumps(r).replace('\\"', '"'))
                if x and (x[0], x[1]) == (int(nr), int(an)):
                    return urljoin(baza, H.unescape(m.group(1)).replace("\\/", "/")) if m else None
            if start + 100 >= int(j.get("recordsFiltered") or 0):
                return None
        return None

    def intreg(self, url, adanc=True, nr=None):
        """(textul întreg, cum s-a citit). Scanările trec prin recunoaștere, pagină cu pagină, cu coloanele păstrate."""
        if "regista.ro/" in url and "#hcl-" in url:
            u = self.regista(url)
            return self.intreg(u, False) if u else ("", "fara fisier")
        if "#hcl-" in url:
            return "", "registru"
        b = self.ia(url)
        with tempfile.TemporaryDirectory() as d:
            f = self.fisier(b, d, 0)
            if not f or f.endswith(".xlsx"):
                return "", "format"
            with open(f, "wb") as g:
                g.write(b)
            if f.endswith(".html"):
                h = b.decode("utf-8", "replace")
                if e_verificare(h):
                    raise Refuz("verificare anti-robot")
                D = documentele_paginii(h, url, nr) if adanc else []
                T = []
                for u in D[:6]:
                    try:
                        T.append(self.intreg(u, False))
                    except Refuz:
                        raise
                    except Exception as e:   # noqa: BLE001 - o anexă care nu se deschide nu le pierde pe celelalte
                        T.append(("", type(e).__name__))
                if any(x for x, _ in T):
                    return "\f".join(x for x, _ in T), "+".join(sorted({c for x, c in T if x}))
                return (din_pagina(f, url)[1] or "", "pagina") if nume_pagina(url, nr) else ("", "lista")
            if not f.endswith(".pdf"):
                return text_office(f) or "", "office"
            t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", f, "-"], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
            P = t.split("\f")
            slabe = [i + 1 for i, p in enumerate(P[:-1] if len(P) > 1 else P) if sum(c.isalpha() for c in p) < 120]
            if not slabe:
                return t, "text"
            for i in slabe[:MAX_PAG]:
                P[i - 1] = self.pagina(f, i, d)
            return "\f".join(P), "lung" if len(slabe) > MAX_PAG else "scan" if len(slabe) > len(P) / 2 else "amestec"

    rotire = 0   # cum era întoarsă ultima pagină: tabelele late stau de obicei toate la fel

    def pagina(self, f, i, d):
        """Recunoașterea unei pagini. Anexele late sunt des scanate pe lat: dacă nu iese text românesc, pagina se întoarce."""
        p = os.path.join(d, f"p{i}.png")
        try:
            subprocess.run(["pdftoppm", "-r", "200", "-gray", "-f", str(i), "-l", str(i), "-singlefile", "-png", f, p[:-4]], check=True, capture_output=True, timeout=90)
            ales = ("", -1.0)
            for g in [self.rotire] + [x for x in (0, 270, 90, 180) if x != self.rotire]:
                t = self._ocr(p, g)
                s = limpede(t)
                if s > ales[1]:
                    ales = (t, s)
                    bun = g
                if s >= 0.09 or g == self.rotire and sum(c.isalpha() for c in t) < 60:
                    break
            if ales[1] >= 0.09:
                self.rotire = bun
            return ales[0]
        except (subprocess.SubprocessError, OSError):
            return ""
        finally:
            if os.path.exists(p):
                os.remove(p)

    @staticmethod
    def _ocr(p, g):
        with OCR:
            q = p
            if g:
                from PIL import Image
                q = p[:-4] + f"r{g}.png"
                with Image.open(p) as im:
                    im.rotate(g, expand=True).save(q, dpi=(200, 200))
            try:
                return subprocess.run(["tesseract", q, "stdout", "-l", "ron", "--psm", "6", "-c", "preserve_interword_spaces=1"], check=True, capture_output=True, text=True,
                                      errors="replace", timeout=150, env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout
            except (subprocess.SubprocessError, OSError):
                return ""
            finally:
                if q != p and os.path.exists(q):
                    os.remove(q)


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


def texte(parte, minute, ani, cate=None, iesire="/tmp/texte", fara="", judete=""):
    """Cu `judete`, doar ale lor, și lângă texte ce arată pagina azi (publicat-<județ>.json): controlul pe documentul original."""
    k, n = (int(x) for x in parte.split("/"))
    J = [j for j in _judetele() if not judete or j in judete.split()][k - 1::n]
    if not J:
        os.makedirs(iesire, exist_ok=True)
        return print("niciun județ în partea asta")
    L = [x for x in lista(J) if x[4] in ani]
    os.makedirs(iesire, exist_ok=True)
    if judete:
        from .intern_ftp import Intern
        with Intern() as I:
            for j in J:
                with open(os.path.join(iesire, f"publicat-{j}.json"), "w", encoding="utf-8") as f:
                    json.dump({x: I.json(f"accessinfo/judete/date/{j}/{x}.json", None) for x in ("taxe", "taxe-cifre")}, f, ensure_ascii=False)
    AVUTE = set(open(fara).read().split()) if fara else set()
    L = [x for x in L if hashlib.sha1(f"{x[0]}__{x[1]}__{x[4]}".encode()).hexdigest()[:6] not in AVUTE]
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
                    t, cum = C.intreg(url, nr=nr)
                    if len(t) < 1500 and "regista" not in url:
                        print(f"   scurt: {cum} {len(t)} {urlparse(url).hostname}", flush=True)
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


def aduna(minute, ani):
    """Zilnic: hotărârile anuale care nu sunt încă în comparator. Se păstrează doar cifrele și citatul lor; documentul și textul lui nu se păstrează."""
    from .intern_ftp import Intern
    from .taxe_cifre import cifre
    from .taxe_comparator import NOI, citeste
    L = [x for x in lista(_judetele()) if x[4] in ani]
    with Intern() as I:
        stiute, noi = citeste(I), I.json(NOI, None) or {}
    inc, fel = noi.setdefault("_incercate", {}), noi.setdefault("_documente", {})
    veche = (date.today() - timedelta(days=14)).isoformat()
    F = {}
    for j, s, nume, tip, an, D in L:
        x = (stiute.get(f"{j}/{s}") or {}).get(str(an)) or {}
        if x.get("u") == D[0][3] or inc.get(D[0][3], "") > veche:
            continue
        F.setdefault((j, s), []).append((an, D))
    print(len(L), "hotărâri anuale;", sum(map(len, F.values())), "de citit", flush=True)
    pana, cate = time.time() + minute * 60, {"citite": 0, "cu cifre": 0, "refuz": 0, "eroare": 0}

    def una(k):
        C, j_s = Documente(), "/".join(k)
        for an, D in sorted(F[k], key=lambda x: -x[0]):
            if time.time() > pana:
                return
            T_ = []
            try:
                for d in D[:2]:
                    t = C.intreg(d[3], nr=d[1])[0]
                    f = T.felul_documentului(t)
                    if f == "proiect" or f and "#hcl-" not in d[3]:   # în registrele regista.ro rândul poate fi al altui document. Un proiect sau alt document decât spune titlul: nu se iau cifre din el, iar pagina nu-l mai dă drept vot (taxe_an.dupa_document)
                        fel[d[3]] = f
                        print(f"{j_s} {an}: documentul e „{f}”", flush=True)
                    else:
                        T_.append(t)
            except Refuz:
                cate["refuz"] += 1
                inc[D[0][3]] = AZI
                return
            except Exception:   # noqa: BLE001 - un document care nu se deschide se mai încearcă peste două săptămâni
                cate["eroare"] += 1
            inc[D[0][3]] = AZI
            cate["citite"] += bool(T_)
            x = cifre(T_, an) if T_ else {}
            if x:
                cate["cu cifre"] += 1
                noi.setdefault("/".join(k), {})[str(an)] = dict(x, u=D[0][3], nr=D[0][1], z=D[0][0])
                print(f"{k[0]}/{k[1]} {an}:", {a: b for a, b in x.items() if a != "ref"}, flush=True)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(una, sorted(F)))
    print(cate)
    noi["_incercate"] = {u: z for u, z in inc.items() if z > veche}
    with Intern() as I:
        I.scrie(NOI, noi)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ce", choices=("inventar", "texte", "aduna"))
    ap.add_argument("--parte", default="1/1")
    ap.add_argument("--minute", type=float, default=60)
    ap.add_argument("--ani", default="2026 2027")
    ap.add_argument("--cate", type=int)
    ap.add_argument("--fara", default="")
    ap.add_argument("--judete", default="")
    a = ap.parse_args()
    if a.ce == "inventar":
        inventar()
    elif a.ce == "aduna":
        aduna(a.minute, {int(x) for x in a.ani.split()})
    else:
        texte(a.parte, a.minute, {int(x) for x in a.ani.split()}, a.cate, fara=a.fara, judete=a.judete)
