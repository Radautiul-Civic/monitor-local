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
    D = adu([SALIGNY, PNDL, PNRR + "contains.json", HARTA] + [AFM + p for L in AFM_PAGINI.values() for p in L])
    for u, (s, t, b) in D.items():
        if s != 200:
            print("::warning::nu s-a putut aduce", u, s, t)
    if D[SALIGNY][2]:
        pune("saligny", foaie(D[SALIGNY][2], "ID_nr"))
    if D[PNDL][2]:
        pune("pndl", foaie(D[PNDL][2], "SIRUTA"))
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
    E = adu(alese + [a for _, _, a in pagini])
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
        if not b or b[:4] != b"%PDF":
            print("::warning::listă AFM necitită", a, s, t)
            continue
        out.append({"program": prog, "pagina": p, "titlu": x, "url": a, "randuri": tabele_pdf(b)})
    pune("afm", out)


# ---------- legarea de localități ----------
def curat(s):
    import re
    import unicodedata
    s = unicodedata.normalize("NFD", str(s or "").replace("\u00a0", " ")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\bc0muna", "comuna", s)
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
    """„10.586.586,59”, „19 999 393.26”, „731,084.71” -> 10586586.59 ..."""
    import re
    if isinstance(s, (int, float)):
        return float(s)
    s = re.sub(r"[^\d.,]", "", str(s or ""))
    m = re.search(r"[.,](\d{1,2})$", s)
    try:
        return float(re.sub(r"[.,]", "", s[:m.start()] if m else s) + "." + (m.group(1) if m else "0"))
    except ValueError:
        return 0.0


if __name__ == "__main__":
    if sys.argv[1:2] == ["brut"]:
        brut(sys.argv[2] if len(sys.argv) > 2 else "finantari-brut")
