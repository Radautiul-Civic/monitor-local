"""Banii nerambursabili atrași de primării: listele oficiale de proiecte (PNRR, Anghel Saligny, PNDL, AFM, fonduri europene), legate de localități.
Regulile secțiunii: docs/FINANTARI.md."""
import hashlib
import json
import os
import sys
import time

from .intern_ftp import Intern

DOSAR = "verificator-date/finantari"


def adu(adrese, minute=45):
    """{adresa: (stare, tip, bytes) sau (0, motiv, None)}. Le descarcă serverul nostru din România (site_accessinfo/verifica/descarca.php, la 5 minute)."""
    adrese = list(dict.fromkeys(adrese))
    nr = hashlib.sha1(json.dumps([adrese, time.time()]).encode()).hexdigest()[:12]
    with Intern() as I:
        for f in I.lista(DOSAR):
            if f.endswith(".bin"):
                I.sterge(f"{DOSAR}/{f}")
        I.scrie(f"{DOSAR}/cerute.json", {"id": nr, "u": adrese})
    out, t0 = {}, time.time()
    while len(out) < len(adrese) and time.time() - t0 < minute * 60:
        time.sleep(60)
        with Intern() as I:
            S = I.json(f"{DOSAR}/stare.json", None) or {}
            if S.get("id") != nr:
                continue
            for u, r in S["f"].items():
                if u in out:
                    continue
                if r.get("eroare"):
                    out[u] = (0, r["eroare"], None)
                    continue
                out[u] = (r["stare"], r.get("tip") or "", I.citeste(f"{DOSAR}/{r['f']}"))
                I.sterge(f"{DOSAR}/{r['f']}")
    with Intern() as I:
        I.sterge(f"{DOSAR}/cerute.json")
    for u in adrese:
        out.setdefault(u, (0, "serverul nu a apucat să o descarce", None))
    return out


# ---------- sursele ----------
DG = "https://data.gov.ro/dataset/"
SALIGNY = DG + "b87105b2-ed8a-4102-9ff9-735989ab29ed/resource/489bb564-29a1-4462-afce-370b8d843019/download/stadiu-implementare-pni-anghel-saligny-30-iunie-2026.xlsx"
PNDL = DG + "5c3fc14b-7ad8-487d-9da4-b2b4036627cf/resource/7326635c-7eb9-402b-b6cd-9f1bfbb4cceb/download/stadiu-implementare-pndl-30-iunie-2026.xlsx"
PNRR = "https://mfe.gov.ro/pnrr-dashboard/generator/data/"
HARTA = "https://mfe.gov.ro/map2021/"
AFM = "https://www.afm.ro/"
AFM_PAGINI = {   # program: (pagini cu liste; „aprobate” sau „respinse” se vede din adresă)
    "iluminat": ["iluminat_public_cereri_aprobate.php", "iluminat_public_cereri_respinse.php", "iluminat_public_contestatii_aprobate.php"],
    "apa": ["canalizare_cereri_aprobate.php", "canalizare_cereri_respinse.php", "canalizare_contestatii_aprobate.php"],
    "statii": ["statii_reincarcare_cereri_aprobate.php", "statii_reincarcare_cereri_respinse.php", "statii_putere_normala_cereri_aprobate.php", "statii_putere_normala_cereri_respinse.php",
               "infrastructura_alimentare_rezultate_analiza_cereri_aprobate.php", "infrastructura_alimentare_rezultate_analiza_cereri_respinse.php"],
    "cladiri": ["eficienta_energetica_cladiri_publice_cereri_aprobate.php", "eficienta_energetica_cladiri_publice_cereri_respinse.php"],
    "microbuze": ["microbuze_cereri_aprobate.php", "microbuze_cereri_respinse.php"],
    "piste": ["piste_biciclete_cereri_aprobate.php", "piste_biciclete_cereri_respinse.php", "piste_biciclete_contestatii_aprobate.php"],
}
R_UAT = r"^\W*(u\.?\s?a\.?\s?t\.?\b|unitatea administrativ|comun[ae]i?\b|ora[sș]\w*\b|munici?piu\w*\b|jude[tț]ul\b|consiliul jude[tț]ean|prim[aă]ria\b|sector\w*\s*[1-6]\b)"


LUNI = "ianuarie februarie martie aprilie mai iunie iulie august septembrie octombrie noiembrie decembrie".split()


def stadiu_la(u):
    """„…-30-iunie-2026.xlsx” -> 2026-06-30"""
    import re
    m = re.search(r"(\d{1,2})[-_](%s)[-_](20\d\d)" % "|".join(LUNI), (u or "").lower())
    return f"{m.group(3)}-{LUNI.index(m.group(2)) + 1:02d}-{int(m.group(1)):02d}" if m else ""


def cea_mai_noua(cunoscuta, pagina_set):
    """Ministerul adaugă listele noi în același set de pe data.gov.ro: se ia cea cu data cea mai nouă în nume; altfel rămâne adresa știută."""
    A = [a for _, a in _html_legaturi(pagina_set or b"", DG) if a.lower().endswith(".xlsx") and a.startswith(DG) and "stadiu-implementare" in a.lower()]
    return max(A + [cunoscuta], key=stadiu_la)


def _html_legaturi(b, baza):
    import html
    import re
    from urllib.parse import urljoin
    h = b.decode("utf-8", "replace")
    return [(re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip(), urljoin(baza, html.unescape(a)).replace(" ", "%20")) for a, x in re.findall(r"<a[^>]+href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", h, re.S | re.I)]


def tabele_pdf(b):
    """Rândurile tabelelor dintr-un PDF; fără tabel, rândurile de text."""
    import io

    import pdfplumber
    R = []
    with pdfplumber.open(io.BytesIO(b)) as P:
        for p in P.pages:
            T = p.extract_tables()
            if T:
                R += [[" ".join((c or "").split()) for c in r] for t in T for r in t]
            else:
                R += [[x] for x in (p.extract_text() or "").splitlines()]
            p.flush_cache()
    return R


def foaie(b, cap):
    """Rândurile unei foi Excel ca dicționare; capul de tabel e rândul care conține `cap`."""
    import io

    import openpyxl
    for f in openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True).worksheets:
        C = None
        out = []
        for r in f.iter_rows(values_only=True):
            if C is None:
                v = [" ".join(str(c or "").split()) for c in r]
                if cap in v and len([x for x in v if x]) > 5:
                    C = v
                continue
            if any(c is not None for c in r):
                out.append({k: (x.isoformat() if hasattr(x, "isoformat") else x) for k, x in zip(C, r) if k and x is not None})
        if C:
            return out
    return []


def brut(dosar):
    """Toate listele, aduse și curățate: doar primării, consilii județene și sectoare; firmele și persoanele fizice nu se păstrează."""
    import gzip
    import re
    os.makedirs(dosar, exist_ok=True)

    def pune(nume, d):
        with gzip.open(os.path.join(dosar, nume + ".json.gz"), "wt", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        print(nume, len(d), "rânduri", flush=True)
    seturi = {x: x.split("/resource/")[0] for x in (SALIGNY, PNDL)}
    D = adu(list(seturi.values()) + [PNRR + "contains.json", HARTA] + [AFM + p for L in AFM_PAGINI.values() for p in L])
    noi = {x: cea_mai_noua(x, D[p][2]) for x, p in seturi.items()}
    for u, (s, t, b) in D.items():
        if s != 200:
            print("::warning::nu s-a putut aduce", u, s, t)
    F = [x["file"] for x in json.loads(D[PNRR + "contains.json"][2] or b'{"files":[]}')["files"]]
    alese = [PNRR + max(x for x in F if x.endswith(k)) for k in ("-progres_tehnic_proiecte.json.gz", "-masuri.json.gz") if any(x.endswith(k) for x in F)]
    harti = sorted(re.findall(rb"value/(\d{8})-funds\.json", D[HARTA][2] or b""), key=lambda x: x[4:] + x[2:4] + x[:2])
    if harti:
        alese.append(HARTA + "value/" + harti[-1].decode() + "-funds.json")
    pagini, liste = [], []
    for prog, L in AFM_PAGINI.items():
        for p in L:
            for x, a in _html_legaturi(D[AFM + p][2] or b"", AFM + p):
                if re.search(r"(aprob|respin|admis)\w*[-_]?20\d\d(_20\d\d)?\.php$", a):
                    pagini.append((prog, p, a))
                elif a.lower().endswith(".pdf") and "gdpr" not in a and "intrebari" not in a:
                    liste.append((prog, p, x, a))
    E = adu(list(noi.values()) + alese + [a for _, _, a in pagini])
    for x, nume, cap in ((SALIGNY, "saligny", "ID_nr"), (PNDL, "pndl", "SIRUTA")):
        s, t, b = E[noi[x]]
        if b and s == 200:
            pune(nume, [dict(r, sursa=noi[x]) for r in foaie(b, cap)])
        else:
            print("::warning::nu s-a putut aduce", noi[x], s, t)
    for prog, p, pg in pagini:
        for x, a in _html_legaturi(E[pg][2] or b"", pg):
            if a.lower().endswith(".pdf") and "gdpr" not in a and "intrebari" not in a:
                liste.append((prog, p, x, a))
    for a in alese:
        s, t, b = E[a]
        if s != 200:
            print("::warning::nu s-a putut aduce", a, s, t)
            continue
        d = json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
        if "progres" in a:
            pune("pnrr", [dict(x, sursa=a) for x in d if x.get("tip_beneficiar") == "UAT" or re.match(R_UAT, x.get("denumire_beneficiar") or "", re.I)])
        elif "masuri" in a:
            pune("masuri", d)
        else:
            C = {}
            for j in d:
                for k in (j, j.get("extras") or {}):
                    for r in k.get("rows") or []:
                        if re.match(R_UAT, r.get("LIDER") or "", re.I) or "administrativ" in (r.get("TIP_ORGANIZAIE") or "").lower():
                            C[r.get("COD_SMIS")] = dict(r, sursa=a)
            pune("coeziune", list(C.values()))
    A = {a: (prog, p, x) for prog, p, x, a in liste}
    P = adu(list(A), 60)
    out = []
    for a, (prog, p, x) in A.items():
        s, t, b = P[a]
        i = (b or b"")[:2048].find(b"%PDF")
        b = b[i:] if i > 0 else b
        if i < 0:
            print("::warning::listă AFM necitită", a, s, t)
            continue
        out.append({"program": prog, "pagina": p, "titlu": x, "url": a, "randuri": tabele_pdf(b)})
    pune("afm", out)


# ---------- legarea de localități ----------
def curat(s):
    import re
    import unicodedata
    s = unicodedata.normalize("NFD", str(s or "").replace("\u00a0", " ")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(c0muna|comnuna|comuuna|comuna comuna)\b", "comuna", re.sub(r"\b(muncipiu|municpiu|muncipi)", "municipiu", re.sub(r"^\W*c\.?\s?j\.?\s", "consiliul judetean ", s)))
    s = re.sub(r"\btg\b", "targu", re.sub(r"[^a-z0-9]+", " ", s))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


TIPURI = {"comuna": "comună", "comunei": "comună", "comune": "comună", "com": "comună", "oras": "oraș", "orasul": "oraș", "orasului": "oraș", "municipiu": "municipiu", "municipiul": "municipiu", "municipiului": "municipiu", "municipul": "municipiu"}


class Localitati:
    """Localitatea unui beneficiar: după SIRUTA, după codul fiscal (învățat din potrivirile sigure) sau după tip, nume și județ."""

    def __init__(self):
        rad = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "judete")
        with open(os.path.join(rad, "index.json"), encoding="utf-8") as f:
            J = [j for j in json.load(f)["judete"] if not j.get("consilii")]
        self.siruta, self.nume, self.cui, self.info, self.jud = {}, {}, {}, {}, {curat(j["nume"]): j["slug"] for j in J}
        self.jud["municipiul bucuresti"] = "bucuresti"
        for j in J:
            with open(os.path.join(rad, j["slug"] + ".json"), encoding="utf-8") as f:
                for u in json.load(f)["uat"]:
                    k = (j["slug"], u["slug"])
                    self.info[k] = u
                    if u.get("siruta"):
                        self.siruta[str(u["siruta"])] = k
                    self.nume.setdefault((j["slug"], curat(u["nume"])), []).append((u["tip"], k))

    def judet(self, s):
        s = curat(s)
        s = s[7:] if s.startswith("judetul ") else s
        return self.jud.get(s) or self.jud.get(s.replace(" ", "")) or next((v for k, v in self.jud.items() if k.replace(" ", "") == s.replace(" ", "")), None)

    def dupa_nume(self, s, judet):
        import re
        j = self.judet(judet) if judet else None
        n = curat(s)
        n = re.sub(r"^(unitatea? administrativ teritoriala?|u a t|uat|primaria|consiliul local( al)?)\s+", "", n)
        n = re.sub(r"^(unitatea? administrativ teritoriala?|u a t|uat|primaria)\s+", "", n)
        m = re.search(r"\bsector\w* (?:nr )?([1-6])\b", n)
        if m and (j in (None, "bucuresti") or "bucuresti" in n):
            return ("bucuresti", "sectorul-" + m.group(1))
        if re.match(r"(judetul|consiliul? judetean|judet) ", n):
            x = re.sub(r"^(judetul|consiliul? judetean(?: al judetului)?|judet) ", "", n)
            x = re.split(r" (?:prin|consiliul|cj) ?", x)[0]
            return ("consilii-judetene", self.judet(x) or j) if self.judet(x) or j else None
        if n in ("municipiul bucuresti", "bucuresti", "primaria municipiului bucuresti", "municipiul bucuresti primaria municipiului bucuresti"):
            return ("consilii-judetene", "bucuresti")
        tip = None
        c = n.split()
        if c and c[0] in TIPURI and len(c) > 1:
            tip, n = TIPURI[c[0]], " ".join(c[1:])
        n = re.split(r" (?:judetul|jud|prin|judet) ", n + " ")[0].strip()
        if not j:
            return None
        L = self.nume.get((j, n)) or [x for (jj, k), v in self.nume.items() if jj == j and k.replace(" ", "") == n.replace(" ", "") for x in v]
        if not L:   # î/â scrise altfel: „Sîngeorz”, „Tîrgu”
            f = re.sub(r"\btirgu\b", "targu", n)
            L = [x for (jj, k), v in self.nume.items() if jj == j and k.translate(str.maketrans("a", "i")) == f.translate(str.maketrans("a", "i")) for x in v]
        if not L:   # „Călmățuiul de Sus”, „Valea Râmniculuii”
            f = re.sub(r"(u|i)[li]\b", r"\1", n)
            L = [x for (jj, k), v in self.nume.items() if jj == j and re.sub(r"(u|i)[li]\b", r"\1", k) == f for x in v]
        if len({k for _, k in L}) > 1:
            L = [x for x in L if x[0] == tip]
        return L[0][1] if len({k for _, k in L}) == 1 else None

    def unic(self, s):
        """Fără județ în listă: doar dacă numele, cu tipul lui, e unic în toată țara."""
        c = curat(s).split()
        c = c[1:] if c and c[0] == "uat" else c
        if len(c) < 2 or c[0] not in TIPURI:
            return None
        K = {k for (j, n), v in self.nume.items() if n == " ".join(c[1:]) for t, k in v if t == TIPURI[c[0]]}
        return next(iter(K)) if len(K) == 1 else None

    def gaseste(self, nume, judet, cui=None, siruta=None):
        import re
        cui = re.sub(r"\D", "", str(cui or "")).lstrip("0")
        k = self.siruta.get(str(siruta)) if siruta else None
        k = k or self.cui.get(cui) or self.dupa_nume(nume, judet)
        return k

    def invata(self, randuri):
        """Codul fiscal al fiecărei primării, din rândurile unde numele și județul spun limpede care e."""
        import collections
        import re
        V = collections.defaultdict(collections.Counter)
        for nume, judet, cui in randuri:
            c, k = re.sub(r"\D", "", str(cui or "")).lstrip("0"), self.dupa_nume(nume, judet)
            if c and k:
                V[c][k] += 1
        for c, x in V.items():
            (k, n), rest = x.most_common(1)[0], sum(x.values())
            if n >= 0.8 * rest:
                self.cui[c] = k


def lei(s):
    """Suma dintr-un text: „10.586.586,59”, „1 434 027.350”, „731,084.71”, „1777263.63077869”, „570.000”. Ultimul semn e zecimal dacă e altul decât
    cel al miilor sau dacă grupele nu sunt de câte trei cifre."""
    import re
    if isinstance(s, (int, float)):
        return float(s)
    s = re.sub(r"[^\d.,\s]", "", str(s or "")).strip()
    if not re.search(r"\d", s) or re.search(r"\d[.,]\d+\s+\d+[\d\s]*[.,]\d", s):   # două sume lipite în aceeași căsuță
        return 0.0
    mii = " " in s
    s = re.sub(r"\s", "", s)
    m = re.search(r"[.,](\d*)$", s)
    if m:
        inainte, semn = s[:m.start()], s[m.start()]
        alt = re.search(r"[.,]", inainte)
        zecimal = mii or (alt is not None and alt.group(0) != semn) or (alt is None and (len(m.group(1)) != 3 or len(inainte) > 3))
        s = re.sub(r"[.,]", "", inainte) + "." + (m.group(1) or "0") if zecimal else re.sub(r"[.,]", "", s)
    return float(s or 0)


# ---------- prelucrarea ----------
# ce se construiește: domeniile, pe înțelesul tuturor (numele lor: site/assets/bani.js)
DOM_SALIGNY = {"Drumuri": "drumuri", "Poduri": "drumuri", "Drumuri + poduri": "drumuri", "Canalizare": "apa", "Alimentare apă": "apa", "Apă + canalizare": "apa", "Gaze": "gaze", "Gaze (POIM)": "gaze"}
DOM_PNDL = [("drum", "drumuri"), ("pod", "drumuri"), ("ap", "apa"), ("canal", "apa"), ("scol", "scoli"), ("gradin", "scoli"), ("sanitar", "sanatate"), ("iluminat", "energie"), ("cultur", "cultura"), ("institut", "cladiri")]
DOM_PNRR = {"C15": "scoli", "C10/I1": "transport", "C10/I2": "locuinte", "C10/I3": "cladiri", "C10/I4": "digital", "C5": "cladiri", "C3": "mediu", "C13": "social", "C12": "sanatate", "C1": "apa", "C11": "cultura", "C2": "mediu", "C7": "digital", "C6": "energie"}
DOM_UE = [("RSO1", "digital"), ("RSO2.1", "cladiri"), ("RSO2.2", "energie"), ("RSO2.4", "mediu"), ("RSO2.5", "apa"), ("RSO2.6", "mediu"), ("RSO2.7", "mediu"), ("RSO2.8", "transport"), ("RSO3", "drumuri"), ("RSO4.2", "scoli"), ("RSO4.5", "sanatate"), ("RSO4.6", "cultura"),
          ("RSO4", "social"), ("RSO5", "centru"), ("ESO4.5", "scoli"), ("ESO4.6", "scoli"), ("ESO", "social")]
DOM_AFM = {"iluminat": "energie", "apa": "apa", "statii": "transport", "cladiri": "cladiri", "microbuze": "scoli", "piste": "transport"}
NUME_AFM = {"iluminat": "Iluminat public cu LED", "apa": "Apă și canalizare", "statii": "Stații de încărcare pentru mașini electrice", "cladiri": "Clădiri publice cu consum mic de energie", "microbuze": "Microbuze pentru elevi", "piste": "Piste pentru biciclete"}
TOATE = ["comună", "oraș", "municipiu", "sector"]
G = "https://www.afm.ro/main/programe/"
C10 = "https://siretromania.ro/web/wp-content/uploads/2023/10/ANEXA-1-Criterii-de-eligibilitate_Fondul-local.pdf"
# Cine putea cere: fiecare rând are temeiul scris în ghidul oficial. „da” = tipurile de localități numite acolo; „cond” = putea, cu o condiție în plus.
PUTEA = [
    {"k": "saligny", "n": "Anghel Saligny: drumuri, apă, canalizare, gaze", "da": TOATE, "t": "OUG nr. 95/2021, art. 2 și art. 4", "u": "https://www.mdlpa.ro/subarticles/8/anghelsaligny", "ce": "Orice unitate administrativ-teritorială. Drumurile, doar unde apa și canalizarea sunt făcute, în lucru sau nu sunt rentabile."},
    {"k": "p-transport", "n": "PNRR: transport verde, stații de încărcare, piste", "da": TOATE, "t": "Ghidul PNRR, Componenta 10, Anexa 1, lit. A-F", "u": C10, "ce": "Toate tipurile de localități. Autobuzele și microbuzele, doar împreună cu o localitate vecină."},
    {"k": "p-cladiri", "n": "PNRR: renovarea clădirilor publice", "da": ["comună", "oraș"], "nu": ["municipiu", "sector"], "t": "Ghidul PNRR, Componenta 10, Anexa 1, lit. E și F", "u": C10, "ce": "Doar orașele și comunele, pentru clădiri construite înainte de anul 2000."},
    {"k": "p-urbanism", "n": "PNRR: planul urbanistic în format digital", "da": ["comună", "oraș", "municipiu"], "nu": ["sector"], "t": "Ghidul PNRR, Componenta 10, Anexa 1, lit. A, D, E și F", "u": C10, "ce": "Municipiile, orașele și comunele."},
    {"k": "p-locuinte", "n": "PNRR: locuințe pentru tineri, medici și profesori", "cond": TOATE, "t": "Ghidul PNRR, Componenta 10, Anexa 1, investiția I.2", "u": C10, "ce": "Localitatea trebuia să fie în Atlasul zonelor marginalizate, pe lista din anexa ghidului sau să îndeplinească alte condiții scrise acolo."},
    {"k": "a-iluminat", "n": "AFM: iluminat public cu LED", "da": ["comună", "oraș", "municipiu"], "nu": ["sector"], "t": "Ordinul nr. 1.866/2021, ghidul, art. 8 alin. (1)", "u": G + "iluminat_public/2026/ordin_2612-2026_12_17.pdf", "ce": "Comunele, orașele și municipiile, cu taxele către stat plătite la zi."},
    {"k": "a-cladiri", "n": "AFM: clădiri publice cu consum mic de energie", "da": TOATE[:3], "cond": ["sector"], "t": "Ordinul nr. 2.057/2020, ghidul, art. 8 alin. (1) lit. a)", "u": G + "eficienta_energetica/2023/ordin_2641_2023-ghid_finantare-eficienta_cladiri_publice-2023_10_20.pdf", "ce": "Comunele, orașele și municipiile, pentru clădiri pe care le dețin sau le administrează."},
    {"k": "a-statii", "n": "AFM: stații de încărcare pentru mașini electrice", "da": TOATE, "t": "Ordinul nr. 1.962/2021, ghidul, art. 9 alin. (1)", "u": G + "statii_reincarcare/2021/ordin_1962-21_12_2021-aprobare_ghid_finantare_statii_reincarcare.pdf", "ce": "Toate unitățile administrativ-teritoriale, cu un teren disponibil."},
    {"k": "a-piste", "n": "AFM: piste pentru biciclete", "da": TOATE, "t": "Ordinul nr. 2.506/2022, ghidul, art. 7 alin. (1) lit. a)", "u": G + "piste_biciclete/2022/ordin_2506-2022_09_22.pdf", "ce": "Toate tipurile de localități, pe terenul lor."},
    {"k": "ue", "n": "Fonduri europene 2021-2027", "cond": TOATE, "t": "Ghidul fiecărui apel de proiecte", "u": HARTA, "ce": "Depinde de apel: unele sunt doar pentru orașe, altele doar pentru comune."},
]


MICI = set("de din la cu si pe in sus jos mare mari mica nou noua noi vechi vechea valea dealu deal poiana moara satu sat targu podu gura baia baile lunca izvoarele floresti gradina piatra strada drum vama frumos rosu alba negru lacul stejaru teiu".split())


def _titlu(t, inlocuitor, *nume):
    """Titlul proiectului; cel scris tot cu MAJUSCULE devine text obișnuit, cu numele proprii știute (localitatea, județul, prenumele) cu literă mare."""
    import re

    from .national import PRENUME, R_NUME
    t = re.sub(r"\s+", " ", str(t or "")).strip(" „”\"'.,;-“")
    L = re.sub(r"[^A-Za-zĂÂÎȘȚăâîșțŞŢşţ]", "", t)
    if len(L) > 12 and sum(c.isupper() for c in L) > 0.7 * len(L):
        N = {w for n in nume for w in curat(n).split() if len(w) > 2} | {w for n in nume for w in curat(n).split() if w not in MICI}
        P = [w for w in re.split(r"(\W+)", t.lower())]
        for i, w in enumerate(P):
            c = curat(w)
            dupa = curat(P[i - 2]) if i > 1 else ""
            if c in N or (c in PRENUME and c not in MICI) or dupa in ("str", "strada", "comuna", "judetul", "orasul", "municipiul", "localitatea", "satul", "sat", "bdul", "bulevardul", "gimnaziala", "piata") and len(c) > 3 and c not in ("din", "pentru", "prin", "judetul", "comuna", "strada", "sediul"):
                P[i] = w[:1].upper() + w[1:]
            elif i > 1 and curat(P[i - 2]) in PRENUME and P[i - 2][:1].isupper() and P[i - 1] == " " and len(c) > 3 and c not in ("comuna", "judetul", "orasul", "municipiul", "localitatea", "satul", "strada", "corp", "pentru", "prin"):
                P[i] = w[:1].upper() + w[1:]
            elif re.fullmatch(r"(i{1,3}|iv|vi{1,3}|ix|dn|dj|dc|uat|pug|gis|led|spclep|adi|cav|p\d*)", w) and w not in ("i",):
                P[i] = w.upper()
        t = "".join(P)
        t = t[:1].upper() + t[1:]
    t = re.sub(r"\s+([,;])(?=\s)", r"\1", re.sub(r"(?:,,|<<|„)\s*([^,„”\"<>]{3,60}?)\s*(?:,,|''|”|\"|>>)", r"„\1”", t))
    if len(re.sub(r"\W|\d", "", t)) < 6 or R_NUME.search(t):
        return inlocuitor
    return t if len(t) <= 230 else t[:225].rsplit(" ", 1)[0].rstrip(".,;:- ") + "…"


def _an(s):
    import re
    m = re.search(r"\b(20[0-3]\d)\b", str(s or ""))
    return int(m.group(1)) if m and 2007 <= int(m.group(1)) <= 2027 else None


CAP_AFM = ("solicitant", "beneficiar", "denumire solicitant", "denumirea solicitantului", "denumire beneficiar")


def _afm(X, afm):
    """Dosarele AFM: {număr dosar: rândul cel mai nou}. O contestație admisă după o respingere înseamnă aprobat."""
    import re
    D, nelegate = {}, 0
    for f in afm:
        d = re.findall(r"(20\d\d)[_-](\d\d)[_-](\d\d)", f["url"]) or [re.match(r"(..)(..)(....)", x).groups()[::-1] for x in re.findall(r"(\d{8})\.pdf", f["url"])]
        data = "-".join(d[-1]) if d else (_an(f["url"].rsplit("/", 2)[-2]) and f"{_an(f['url'].rsplit('/', 2)[-2])}-01-01") or ""
        bun = "respin" not in f["url"].rsplit("/", 1)[-1]
        cap, gresit = None, False   # „gresit”: în listă, coloana județului e amestecată (câteva liste AFM); atunci contează doar numele unice în țară
        C, ne, nt = None, 0, 0
        for r in f["randuri"]:
            v = [curat(c) for c in r]
            if any(c in CAP_AFM for c in v):
                C = v
            elif C and len(r) == len(C):
                u, j = X.unic(next((r[i] for i, c in enumerate(C) if c in CAP_AFM), "")), X.judet(next((r[i] for i, c in enumerate(C) if c.startswith("jude")), ""))
                nt += bool(u and j)
                ne += bool(u and j and j != u[0])
        gresit = ne >= 5 and ne > 0.05 * nt
        for r in f["randuri"]:
            v = [curat(c) for c in r]
            if any(c in CAP_AFM for c in v):
                cap = v
                continue
            if cap is None or len(r) < 4 or len(r) != len(cap):
                continue
            def col(*k):
                return next((r[i] for i, c in enumerate(cap) if any(x in c for x in k)), "")
            sol = col("solicitant", "beneficiar")
            jud = next((r[i] for i, c in enumerate(cap) if c.startswith("jude")), "")
            if not sol or curat(sol).startswith("total"):
                continue
            jd = jud or None
            k = X.unic(sol) if gresit else X.dupa_nume(sol, jd) or X.unic(sol)
            if not k:
                nelegate += 1
                continue
            nr = next((c for c in r if re.search(r"[A-Z]{3,5}\d{8,}|\d+/SRM", c)), "") or f"{k}{f['program']}{data[:4]}"
            nr = re.search(r"[A-Z]{3,5}\d{8,}|\d+/SRM|.+", nr).group(0)
            suma = lei(col("suma propus", "suma aprobat", "valoare aprobat", "suma finantat", "valoare aprobata"))
            e = {"loc": k, "prog": f["program"], "data": data, "da": bun, "suma": suma, "motiv": "" if bun else col("motiv"), "url": f["url"], "ob": col("denumireaob", "obiectiv")}
            v0 = D.get(nr)
            if not v0 or (data, bun) >= (v0["data"], v0["da"]):
                if v0 and bun and not e["suma"]:
                    e["suma"] = v0["suma"]
                D[nr] = e
    print("AFM:", len(D), "dosare,", sum(1 for e in D.values() if e["da"]), "aprobate;", nelegate, "rânduri nelegate")
    return D


def banda(u):
    """Localități asemănătoare: același tip, un număr apropiat de alegători."""
    v, t = u.get("alegatori") or 0, u["tip"]
    if t == "comună":
        return "comună-" + ("1" if v < 1500 else "2" if v < 2500 else "3" if v < 4000 else "4")
    if t == "oraș":
        return "oraș-" + ("1" if v < 8000 else "2")
    if t == "municipiu":
        return "municipiu-" + ("1" if v < 40000 else "2" if v < 100000 else "3")
    return t


def prelucreaza(dosar):
    """{județ: {localitate: {"p": proiecte, "r": cereri respinse}}} și cifrele pe țară. Proiect: [program, linia din PUTEA, domeniu, titlu, valoare, nerambursabil, grad, stadiu, an, prin asociație]."""
    import collections
    import gzip
    import re
    import statistics
    L = {}
    for n in ("saligny", "pndl", "pnrr", "coeziune", "afm", "masuri"):
        with gzip.open(os.path.join(dosar, n + ".json.gz"), "rt", encoding="utf-8") as f:
            L[n] = json.load(f)
    X = Localitati()
    X.invata([(x["denumire_beneficiar"], x["judet_implementare"], x["cui"]) for x in L["pnrr"]] + [(x["LIDER"], (x.get("ADRESA_LIDER") or "").split(",")[-1], x["CUI_LIDER"]) for x in L["coeziune"]])
    O = collections.defaultdict(lambda: {"p": [], "r": []})
    pus = collections.Counter()

    def adauga(k, *x):
        pus[(x[0], bool(k))] += 1
        if k:
            O[k]["p"].append(list(x))
    for x in L["saligny"]:
        v, dec = lei(x.get("Suma contractată (lei)")) or lei(x.get("Suma alocată prin ordin - actualizat (lei)")), lei(x.get("Suma decontată (lei)"))
        st = str(x.get("Stadiu obiectiv") or "")
        d = DOM_SALIGNY.get(x.get("Domeniu_simplif"), "altele")
        adauga(X.gaseste(f"{x['Categorie Beneficiar']} {x['Beneficiar']}", x["Județul"], None, x.get("Siruta_nr")), "saligny", "saligny", d, _titlu(x.get("Denumirea obiectivului de investiții"), "Proiect fără titlu clar", x["Beneficiar"], x["Județul"]), v, v, round(min(1, dec / v), 2) if v else 0,
               "f" if st.startswith("Finaliz") else "l" if lei(x.get("Suma contractată (lei)")) else "a", _an(st) if st.startswith("Finaliz") else None, 1 if "ADI" in x["Categorie Beneficiar"] else 0)
    for x in L["pndl"]:
        v, dec = lei(next((x[c] for c in x if c.startswith("Alocat")), 0)), lei(next((x[c] for c in x if c.startswith("Decontat")), 0))
        st, dm = str(x.get("Stadiu obiectiv") or ""), curat(x.get("Domeniu"))
        adauga(X.gaseste(f"{x['Categorie beneficiar']} {x['UAT Beneficiar']}", x["Județul"], None, x.get("SIRUTA")), "pndl", "", next((d for c, d in DOM_PNDL if c in dm), "altele"), _titlu(x.get("Denumirea obiectivului de investiții"), "Proiect fără titlu clar", x["UAT Beneficiar"], x["Județul"]), v, v,
               round(min(1, dec / v), 2) if v else 0, "f" if st.startswith("Finaliz") else "l", _an(x.get("Nr contract")), 0)
    LIN = {"C10/I1": "p-transport", "C10/I2": "p-locuinte", "C10/I3": "p-cladiri", "C10/I4": "p-urbanism"}
    PN = {}   # un contract plătit din mai multe investiții ale PNRR (școlile: mobilier și calculatoare) are câte un rând pentru fiecare: se adună
    for x in L["pnrr"]:
        y = PN.setdefault(x["id_angajament"], dict(x, valoare_total=0, valoare_neeligibil=0, _p=0))
        t = lei(x.get("valoare_total"))
        y["valoare_total"] += t
        y["valoare_neeligibil"] += lei(x.get("valoare_neeligibil"))
        y["_p"] += t * min(1, x.get("progres_fizic") or 0)
        if x["stadiu"] != "FINALIZAT" and y["stadiu"] == "FINALIZAT":
            y["stadiu"] = x["stadiu"]
    for x in PN.values():
        x["progres_fizic"] = x["_p"] / x["valoare_total"] if x["valoare_total"] else x.get("progres_fizic")
        c = f"{x['cod_componenta']}/{x['cod_masura']}"
        t = lei(x.get("valoare_total"))
        adauga(X.gaseste(x["denumire_beneficiar"], x["judet_implementare"], x["cui"]), "pnrr", LIN.get(c, ""), DOM_PNRR.get(c) or DOM_PNRR.get(x["cod_componenta"], "altele"), _titlu(x.get("titlu_contract"), "Proiect PNRR", x["denumire_beneficiar"], x["judet_implementare"]), t, max(0, t - lei(x.get("valoare_neeligibil"))),
               round(min(1, x.get("progres_fizic") or 0), 2), "f" if x["stadiu"] == "FINALIZAT" else "i" if "30%" in x["stadiu"] else "l", _an(x.get("data_angajament")), 0)
    for x in L["coeziune"]:
        ob = x.get("OBIECTIVE_SPECIFICE") or ""
        adauga(X.gaseste(x["LIDER"], (x.get("ADRESA_LIDER") or "").split(",")[-1], x["CUI_LIDER"]), "ue", "ue", next((d for c, d in DOM_UE if ob.startswith(c)), "altele"), _titlu(x.get("TITLU_PROIECT"), "Proiect european", x["LIDER"], (x.get("ADRESA_LIDER") or "")), lei(x.get("VALOARE_TOTAL_PROIECT")), lei(x.get("NERAMBURSABIL_TOTAL")), None,
               "f" if x["STATUS"].startswith("FINAL") else "l", _an(x.get("DATA_NCEPERE_PROIECT")), 0)
    AF = _afm(X, L["afm"])
    for nr, e in AF.items():
        if e["da"]:
            ti = _titlu(e["ob"], NUME_AFM[e["prog"]], e["loc"][1].replace("-", " "), e["loc"][0].replace("-", " ")) if e["ob"] else NUME_AFM[e["prog"]]
            adauga(e["loc"], "afm", "a-" + e["prog"], DOM_AFM[e["prog"]], ti, e["suma"], e["suma"], None, "a", _an(e["data"]), 0)
        else:
            from .national import numeste_persoana
            m = re.sub(r"\s+", " ", e["motiv"]).strip()
            m = "" if numeste_persoana(m) or re.search(r"\d{13}|@", m) else m if len(m) < 300 else m[:290].rsplit(" ", 1)[0] + "…"
            O[e["loc"]]["r"].append(["a-" + e["prog"], _an(e["data"]), m, e["url"]])
    print({f"{k[0]}{'' if k[1] else ' nelegate'}": n for k, n in sorted(pus.items())})
    # același proiect, mutat din PNRR în fonduri europene (sau invers), apare în ambele liste: se numără o dată, la suma mai mare
    muta = 0
    for d in O.values():
        W = [(p, frozenset(w for w in curat(p[3]).split() if len(w) > 2 or w.isdigit())) for p in d["p"] if p[0] in ("pnrr", "ue")]
        for i, (p, a) in enumerate(W):
            for q, b in W[:i]:
                if p[0] != q[0] and not p[9] and not q[9] and len(a) > 5 and len(a & b) / len(a | b) >= 0.85 and {w for w in a if w.isdigit()} == {w for w in b if w.isdigit()}:
                    min(p, q, key=lambda z: z[5])[9] = 2
                    muta += 1
    print("proiecte care apar și în PNRR, și la fonduri europene:", muta)
    # cât au atras localitățile asemănătoare: contracte semnate din 2021 încoace (Anghel Saligny, PNRR, fonduri europene), fără cele prin asociație

    def pe(k):
        t = collections.Counter()
        for p in O[k]["p"] if k in O else []:
            if p[0] in CONTRACTE and not p[9] and p[7] != "a":
                t[p[0]] += p[5]
        return {c: round(v) for c, v in t.items()}
    B, cota = collections.defaultdict(list), {}
    SUM = {k: pe(k) for k in set(X.info) | set(O)}
    for k, u in X.info.items():
        B[banda(u)].append(sum(SUM[k].values()))
    for r in PUTEA:
        for t in TOATE:
            K = [k for k, u in X.info.items() if u["tip"] == t]
            cota[r["k"] + "|" + t] = [sum(1 for k in K if k in O and any(p[1] == r["k"] for p in O[k]["p"])), len(K)]
    J, prog = collections.defaultdict(dict), {}
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "judete", "consilii-judetene.json"), encoding="utf-8") as f:
        CJ = {("consilii-judetene", u["slug"]): u["nume"] for u in json.load(f)["uat"]}
    for k in set(X.info) | set(O):
        d, u = O[k] if k in O else {"p": [], "r": []}, X.info.get(k)
        d["p"].sort(key=lambda p: -(p[4] or 0))
        for p in d["p"]:
            c = prog.setdefault(p[0] + ("" if p[7] != "a" or p[0] == "afm" else "-aprobat"), [0, 0, 0])
            if p[9] != 2:
                c[0] += 1
                c[1] += p[5]
                c[2] += p[7] == "f"
            p[4], p[5] = round(p[4]), round(p[5])
        d["s"] = SUM[k]
        if u:
            t = sum(SUM[k].values())
            d.update(n=u["nume"], tip=u["tip"], b=banda(u), loc=sum(1 for x in B[banda(u)] if x < t))
        elif k in CJ:
            d["n"] = CJ[k]
        J[k[0]][k[1]] = d
    tara = {"putea": PUTEA, "cota": cota, "grup": {b: [round(statistics.median(v)), len(v)] for b, v in B.items()}, "prog": {c: [n, round(v), f] for c, (n, v, f) in prog.items()}, "afm_la": max(e["data"] for e in AF.values())}
    return dict(J), tara


CONTRACTE = ("saligny", "pnrr", "ue")


def scrie(dosar):
    """Datele pe hosting: judete/date/<județ>/finantari.json (tot) și bani.json (doar totalurile, pentru celelalte pagini), plus bani/tara.json."""
    import gzip
    import re

    from .intern_ftp import Intern
    from .uat_intern import Schimbate

    class Bani(Schimbate):
        LOC = "verificator-date/amprente-bani.json"   # lista lui, ca să nu se calce cu publicarea paginilor
    J, tara = prelucreaza(dosar)
    n = sum(len(v["p"]) for d in J.values() for v in d.values())
    if n < 30000 or len(J) < 42:
        raise SystemExit(f"doar {n} proiecte în {len(J)} județe: rămân datele vechi")

    def zi(u):   # data din numele fișierului: 20261207-... sau 17122026-...
        m = re.search(r"/(20\d\d)(\d\d)(\d\d)-|/(\d\d)(\d\d)(20\d\d)-", u)
        return "-".join(m.groups()[:3] if m.group(1) else m.groups()[:2:-1]) if m else ""
    tara["la"] = {}
    for k, f, x in (("pnrr", "pnrr", ""), ("ue", "coeziune", ""), ("saligny", "saligny", SALIGNY), ("pndl", "pndl", PNDL)):
        with gzip.open(os.path.join(dosar, f + ".json.gz"), "rt", encoding="utf-8") as g:
            u = json.load(g)[0].get("sursa") or x
            tara["la"][k] = stadiu_la(u) or zi(u)
    tara["la"]["afm"] = tara["afm_la"]
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "surse", "finantari", "deschise.json"), encoding="utf-8") as f:
        tara["deschise"] = json.load(f)
    with Intern() as I:
        v = (I.json("accessinfo/bani/tara.json", None) or {}).get("prog") or {}
        for k, x in v.items():   # o listă venită pe jumătate nu le înlocuiește pe cele bune
            if not k.endswith("-aprobat") and tara["prog"].get(k, [0])[0] < 0.9 * x[0]:
                raise SystemExit(f"{k}: {tara['prog'].get(k, [0])[0]} proiecte, față de {x[0]} înainte; rămân datele vechi")
        Z = Bani(I)
        for j, d in J.items():
            Z.scrie(f"accessinfo/judete/date/{j}/finantari.json", d)
            Z.scrie(f"accessinfo/judete/date/{j}/bani.json", {s: [sum(v["s"].values()), sum(1 for p in v["p"] if p[9] != 2)] for s, v in d.items()})
        Z.scrie("accessinfo/bani/tara.json", tara)
        Z.gata()


if __name__ == "__main__":
    if sys.argv[1:2] == ["brut"]:
        brut(sys.argv[2] if len(sys.argv) > 2 else "finantari-brut")
    elif sys.argv[1:2] == ["scrie"]:
        scrie(sys.argv[2])
